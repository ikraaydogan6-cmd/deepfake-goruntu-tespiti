"""Kaydedilmiş tüm modelleri test setinin bozulmuş sürümlerinde değerlendirir (dayanıklılık testi).

Koşullar:  normal | gri tonlama | renk kayması (doygunluk x0.5, parlaklık x0.85) | JPEG kalite 60
Kullanım:  python -m src.evaluate
Çıktılar:  results/dayaniklilik.md, results/dayaniklilik.json, results/figures/dayaniklilik.png
"""
import io
import json

import matplotlib.pyplot as plt
import numpy as np
import torch
from PIL import Image

from src.config import DATA_PROCESSED, FIGURES, MODELS, RESULTS
from src.models import get_model
from src.train import metrics, predict, to_gray

RUNS = ["simple_cnn", "efficientnet_b0.ra_in1k", "resnet18.a1_in1k", "resnet18.a1_in1k_color"]
SHORT = {"simple_cnn": "Basit CNN", "efficientnet_b0.ra_in1k": "EfficientNet-B0",
         "resnet18.a1_in1k": "ResNet-18", "resnet18.a1_in1k_color": "ResNet-18 + renk art."}
COND = {"normal": "Normal", "gray": "Gri tonlama", "color_shift": "Renk kayması", "jpeg60": "JPEG q=60"}


def jpeg(x_nhwc, quality=60):
    out = np.empty_like(x_nhwc)
    for i, im in enumerate(x_nhwc):
        buf = io.BytesIO()
        Image.fromarray(im).save(buf, "JPEG", quality=quality)
        out[i] = np.asarray(Image.open(buf))
    return out


def color_shift(x):  # uint8 NCHW tensör -> uint8; sabit (rastgele olmayan) bozulma
    xf = x.float() / 255
    g = to_gray(xf)
    xf = (g + (xf - g) * 0.5) * 0.85
    return (xf.clamp(0, 1) * 255).round().to(torch.uint8)


def main():
    dev = "cuda"
    x_np = np.load(DATA_PROCESSED / "test_x.npy")
    y = torch.from_numpy(np.load(DATA_PROCESSED / "test_y.npy")).float().to(dev)
    to_t = lambda a: torch.from_numpy(a).permute(0, 3, 1, 2).contiguous().to(dev)
    print("JPEG sürümü hazırlanıyor...", flush=True)
    sets = {"normal": to_t(x_np), "jpeg60": to_t(jpeg(x_np))}
    sets["color_shift"] = color_shift(sets["normal"])

    results = {}
    for run in RUNS:
        ckpt = MODELS / f"{run}_best.pt"
        if not ckpt.exists():
            print(f"atlandı (dosya yok): {run}"); continue
        model, cfg = get_model(run.removesuffix("_color"), pretrained=False)
        model.load_state_dict(torch.load(ckpt, map_location=dev, weights_only=True))
        model = model.to(dev).to(memory_format=torch.channels_last)
        cfg["mean_t"] = torch.tensor(cfg["mean"], device=dev).view(1, 3, 1, 1)
        cfg["std_t"] = torch.tensor(cfg["std"], device=dev).view(1, 3, 1, 1)
        r = {
            "normal": metrics(y, predict(model, sets["normal"], cfg)),
            "gray": metrics(y, predict(model, sets["normal"], cfg, grayscale=True)),
            "color_shift": metrics(y, predict(model, sets["color_shift"], cfg)),
            "jpeg60": metrics(y, predict(model, sets["jpeg60"], cfg)),
        }
        results[run] = r
        print(f"{SHORT[run]:24s} " + "  ".join(f"{COND[k]} {v['accuracy'] * 100:.2f}" for k, v in r.items()),
              flush=True)
        del model; torch.cuda.empty_cache()

    json.dump(results, open(RESULTS / "dayaniklilik.json", "w", encoding="utf-8"), indent=2)

    # Markdown tablo: doğruluk (%) ve normal duruma göre düşüş
    lines = ["| Model | " + " | ".join(COND.values()) + " | Ort. düşüş |", "|" + "---|" * (len(COND) + 2)]
    for run, r in results.items():
        base = r["normal"]["accuracy"]
        drops = [base - r[k]["accuracy"] for k in COND if k != "normal"]
        cells = [f"{r['normal']['accuracy'] * 100:.2f}"] + [
            f"{r[k]['accuracy'] * 100:.2f} (−{(base - r[k]['accuracy']) * 100:.1f})" for k in COND if k != "normal"]
        lines.append(f"| {SHORT[run]} | " + " | ".join(cells) + f" | −{np.mean(drops) * 100:.2f} |")
    table = "\n".join(lines)
    (RESULTS / "dayaniklilik.md").write_text(
        "Test doğruluğu (%), parantez içinde normal duruma göre düşüş (puan)\n\n" + table + "\n", encoding="utf-8")
    print("\n" + table)

    fig, ax = plt.subplots(figsize=(9, 4.2))
    w = 0.8 / len(results)
    xs = np.arange(len(COND))
    for i, (run, r) in enumerate(results.items()):
        b = ax.bar(xs + (i - (len(results) - 1) / 2) * w, [r[k]["accuracy"] * 100 for k in COND], w,
                   label=SHORT[run])
        ax.bar_label(b, fmt="%.1f", fontsize=7)
    ax.set_xticks(xs, list(COND.values())); ax.set_ylabel("Test doğruluğu (%)")
    lo = min(r[k]["accuracy"] for r in results.values() for k in COND) * 100
    ax.set_ylim(max(0, lo - 5), 100.5)
    ax.set_title("Dayanıklılık testi – CIFAKE test seti (20.000 görüntü)")
    ax.legend(fontsize=8, loc="lower left")
    fig.tight_layout(); fig.savefig(FIGURES / "dayaniklilik.png", dpi=130); plt.close(fig)
    print(f"\nKaydedildi: {RESULTS / 'dayaniklilik.md'}, {FIGURES / 'dayaniklilik.png'}")


if __name__ == "__main__":
    main()
