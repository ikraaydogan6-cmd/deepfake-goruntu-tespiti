"""CIFAKE modeli ile 2. aşama modellerini AYNI gerçek dünya test setlerinde karşılaştırır.

Test setleri: test_openfake (kaynak içi), test_genimage (kaynak dışı, 7 üretici), test_phone (varsa)
Modeller:     CIFAKE ResNet-18 + renk art. (32 px) | v2 ResNet-18 (256 px önbellek -> 224) |
              CLIP linear probe (kayıtlı özelliklerden) | parça ResNet-18 (orijinalden 224 px parçalar)
Kullanım:     python -m src.evaluate_v2 --workers 0
              Modeli ve verisi değişmeyen kayıtlı tahminler yeniden kullanılır (--recompute hepsini yeniler).
Çıktılar:     results/v2/gercek_dunya.md / .json, results/v2/probs_*.npy,
              results/figures/v2_gercek_dunya.png, results/figures/v2_genimage_ureticiler.png
"""
import argparse
import json
from collections import defaultdict

import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import roc_auc_score
from torch.utils.data import DataLoader
from torchvision.transforms import v2 as T

from src.clip_probe import BACKBONES, is_fresh, load_feats
from src.config import MODELS, RESULTS, FIGURES, V2_DIR, V2_INPUT_SIZE
from src.data_v2 import ImageDataset, read_manifest
from src.models import TimmBinary, get_model
from src.patches import (CACHE512, CENTER, EVAL_CROP, PatchEvalDataset, attach_sources, predict_patches,
                         use_cache512)
from src.train import preprocess as cifake_preprocess

SPLITS = {"test_openfake": "OpenFake test (kaynak içi)", "test_genimage": "GenImage (kaynak dışı)",
          "test_phone": "Telefon (54 gerçek + 23 Gemini)"}
NAMES = {"cifake": "CIFAKE ResNet-18 (+renk)", "v2_resnet18": "Yeni ResNet-18 (224px)",
         "clip_b16": "CLIP ViT-B/16 linear probe", "clip_l14": "CLIP ViT-L/14 linear probe",
         "patch9": "Parça ResNet-18 (9 parça ort.)", "patch1": "Parça ResNet-18 (orta parça, ek)",
         "patch512_9": "Parça-512 ResNet-18 (9 parça)", "patch512_1": "Parça-512 (orta parça, ek)",
         "patchscale_9": "Rastgele küçültme † (9 parça)", "patchscale_1": "Rastgele küçültme † (orta parça, ek)"}
POST_HOC = ("† TEST SONUÇLARINI GÖRDÜKTEN SONRA YAPILAN DENEME: önceki modellerin bu üç setteki sonuçları "
            "görüldükten sonra tasarlandı; sonuçları keşif amaçlıdır, bağımsız test sonucu sayılmaz "
            "(bkz. protokol_son_deneme.md).")
CKPT = {"cifake": MODELS / "resnet18.a1_in1k_color_best.pt", "v2_resnet18": MODELS / "v2_resnet18.a1_in1k_best.pt",
        "clip_b16": MODELS / "v2_clip_b16.npz", "clip_l14": MODELS / "v2_clip_l14.npz",
        "patch9": MODELS / "v2_resnet18.a1_in1k_patch_best.pt", "patch1": MODELS / "v2_resnet18.a1_in1k_patch_best.pt",
        "patch512_9": MODELS / "v2_resnet18.a1_in1k_patch512_best.pt",
        "patch512_1": MODELS / "v2_resnet18.a1_in1k_patch512_best.pt",
        "patchscale_9": MODELS / "v2_resnet18.a1_in1k_patchscale_best.pt",
        "patchscale_1": MODELS / "v2_resnet18.a1_in1k_patchscale_best.pt"}
PATCH_KEYS = {"patch": ("patch9", "patch1"), "patch512": ("patch512_9", "patch512_1"),
              "patchscale": ("patchscale_9", "patchscale_1")}  # (9 parça ort., orta parça)
PATCH_METRICS = {f: RESULTS / "v2" / f"metrics_resnet18.a1_in1k_{f}.json" for f in PATCH_KEYS}  # eğitim bitince yazılır
# Telefon setinin ana sonucu yalnızca bunlarla hesaplanır; DALL·E 3 ve ChatGPT ayrı satırda verilir
PHONE_MAIN = {"gercek", "gemini"}
PHONE_GENS = {"gercek": "Gerçek (Galaxy A17)", "gemini": "Gemini", "dalle3": "DALL·E 3", "chatgpt": "ChatGPT"}
OUT = RESULTS / "v2"


def norm(x, mean, std):
    return (x - torch.tensor(mean, device=x.device).view(1, 3, 1, 1)) / torch.tensor(std, device=x.device).view(1, 3, 1, 1)


def load_models(dev="cuda"):
    """Her biri: uint8 (N,3,256,256) GPU tensörü -> FAKE olasılığı (N,) döndüren fonksiyon."""
    fns = {}
    # 1) CIFAKE modeli: 32x32'ye küçült, kendi ön işlemesiyle (128'e büyütme + ImageNet norm) ver
    m1, cfg1 = get_model("resnet18.a1_in1k", pretrained=False)
    m1.load_state_dict(torch.load(MODELS / "resnet18.a1_in1k_color_best.pt", map_location=dev, weights_only=True))
    m1 = m1.to(dev).eval()
    cfg1["mean_t"] = torch.tensor(cfg1["mean"], device=dev).view(1, 3, 1, 1)
    cfg1["std_t"] = torch.tensor(cfg1["std"], device=dev).view(1, 3, 1, 1)

    def f1(x):
        small = F.interpolate(x.float() / 255, size=32, mode="bicubic", antialias=True).clamp(0, 1)
        return torch.sigmoid(m1(cifake_preprocess((small * 255).round().to(torch.uint8), cfg1)).float())
    fns["cifake"] = f1

    crop = T.CenterCrop(V2_INPUT_SIZE)
    # 2) 2. aşama ResNet-18
    ck = MODELS / "v2_resnet18.a1_in1k_best.pt"
    if ck.exists():
        m2 = TimmBinary("resnet18.a1_in1k", pretrained=False)
        m2.load_state_dict(torch.load(ck, map_location=dev, weights_only=True))
        m2 = m2.to(dev).eval()
        c2 = m2.net.pretrained_cfg
        fns["v2_resnet18"] = lambda x: torch.sigmoid(m2(norm(crop(x).float() / 255, c2["mean"], c2["std"])).float())
    return fns


def prob_path(k, split):
    return OUT / f"probs_{k}_{split}.npy"


def cached(k, split, n):
    """Kayıtlı tahmin; yalnızca modelden ve manifest'ten yeniyse ve satır sayısı tutuyorsa."""
    f = prob_path(k, split)
    deps = [CKPT[k], V2_DIR / "manifest.csv"] + ([V2_DIR / "sources.csv"] if k.startswith("patch") else [])
    deps += [CACHE512 / "DONE.json"] if k.startswith("patch512") else []
    if not f.exists() or any(f.stat().st_mtime <= d.stat().st_mtime for d in deps):
        return None
    p = np.load(f)
    return p if len(p) == n else None


def score_cached_images(keys, rows, split, workers):
    """256 px önbelleği kullanan modeller (cifake, v2_resnet18)."""
    fns = {k: f for k, f in load_models().items() if k in keys}
    probs = {k: [] for k in fns}
    for x, _ in DataLoader(ImageDataset(rows, T.ToImage()), 64, num_workers=workers):
        x = x.cuda(non_blocking=True)
        with torch.autocast("cuda", dtype=torch.bfloat16):
            for k, f in fns.items():
                probs[k].append(f(x).float().cpu())
    for k in fns:
        np.save(prob_path(k, split), torch.cat(probs[k]).numpy())


def score_patches(rows, split, workers, family="patch"):
    """Orijinal dosyalardan 9 parça; ortalama (ana) ve orta parça (ek) birlikte kaydedilir."""
    m = TimmBinary("resnet18.a1_in1k", pretrained=False)
    m.load_state_dict(torch.load(CKPT[PATCH_KEYS[family][0]], map_location="cpu", weights_only=True))
    m = m.cuda().to(memory_format=torch.channels_last)
    c = m.net.pretrained_cfg
    print(f"  parça modeli ({family}): {split} ({len(rows)} görüntü)", flush=True)
    rows = use_cache512(rows) if family == "patch512" else attach_sources(rows)
    ds = PatchEvalDataset(rows, EVAL_CROP) if family == "patchscale" else PatchEvalDataset(rows)
    dl = DataLoader(ds, 8, num_workers=workers)
    p = predict_patches(m, dl, c["mean"], c["std"], log_every=500).numpy()
    k9, k1 = PATCH_KEYS[family]
    np.save(prob_path(k9, split), p.mean(1))
    np.save(prob_path(k1, split), p[:, CENTER])


def summarize(y, p, gens):
    pred = (p >= 0.5).astype(int)
    r = {"n": int(len(y)), "accuracy": float((pred == y).mean()),
         "real_acc": float((pred[y == 0] == 0).mean()) if (y == 0).any() else None,   # gerçekleri doğru bilme
         "fake_acc": float((pred[y == 1] == 1).mean()) if (y == 1).any() else None,   # sahteleri yakalama
         "roc_auc": float(roc_auc_score(y, p)) if len(set(y)) == 2 else None}
    if r["real_acc"] is not None and r["fake_acc"] is not None:
        r["balanced_acc"] = (r["real_acc"] + r["fake_acc"]) / 2  # sınıf sayıları eşit olmadığı için
    per = defaultdict(list)
    for g, yy, pp in zip(gens, y, pred):
        per[g].append(pp == yy)
    r["per_generator"] = {g: float(np.mean(v)) for g, v in sorted(per.items())}
    r["per_generator_n"] = {g: [int(np.sum(v)), len(v)] for g, v in sorted(per.items())}  # [doğru, toplam]
    return r


@torch.no_grad()
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=1, help="RAM azsa 0 yapın")
    ap.add_argument("--recompute", action="store_true", help="kayıtlı tahminleri kullanma")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    fns = [k for k in NAMES if CKPT[k].exists()]
    for fam, keys in PATCH_KEYS.items():
        met = PATCH_METRICS[fam]
        if keys[0] in fns and (not met.exists() or met.stat().st_mtime < CKPT[keys[0]].stat().st_mtime):
            print(f"{NAMES[keys[0]]}: eğitim tamamlanmamış, karşılaştırmaya alınmadı.")
            fns = [k for k in fns if k not in keys]
    if "patchscale_9" in fns and not (OUT / "model_secimi.json").exists():
        raise SystemExit("Önce python -m src.select_model: model önerisi testlerden ÖNCE kaydedilmeli.")
    print("Modeller:", ", ".join(NAMES[k] for k in fns), flush=True)
    res = {k: {} for k in fns}
    for split in SPLITS:
        rows = read_manifest({split})
        if not rows:
            print(f"{split}: veri yok, atlandı"); continue
        todo = [k for k in fns if not k.startswith("clip")
                and (args.recompute or cached(k, split, len(rows)) is None)]
        if {"cifake", "v2_resnet18"} & set(todo):
            score_cached_images(set(todo), rows, split, args.workers)
        for fam, keys in PATCH_KEYS.items():
            if set(keys) & set(todo):
                score_patches(rows, split, args.workers, fam)
        for tag in BACKBONES:  # CLIP yüklenmez: kayıtlı özellikler x doğrusal katman
            if f"clip_{tag}" in fns:
                if not is_fresh(tag, split):
                    raise SystemExit(f"{split}: CLIP özellikleri eski; python -m src.clip_probe --backbone {tag}")
                x, _ = load_feats(tag, split)
                z = np.load(CKPT[f"clip_{tag}"])
                np.save(prob_path(f"clip_{tag}", split), 1 / (1 + np.exp(-np.clip(x @ z["w"] + z["b"], -60, 60))))
        y = np.array([r["label"] for r in rows]); gens = [r["generator"] for r in rows]
        for k in fns:
            p = np.load(prob_path(k, split))
            full = summarize(y, p, gens)
            if split == "test_phone":
                m = np.array([g in PHONE_MAIN for g in gens])
                main_r = summarize(y[m], p[m], [g for g in gens if g in PHONE_MAIN])
                main_r["per_generator"], main_r["per_generator_n"] = full["per_generator"], full["per_generator_n"]
                full = main_r
            res[k][split] = full
        print(f"\n== {SPLITS[split]} ({res[next(iter(fns))][split]['n']} görüntü) ==")
        for k in fns:
            r = res[k][split]
            auc = f"{r['roc_auc']:.4f}" if r["roc_auc"] is not None else "-"
            ra = f"{r['real_acc'] * 100:.1f}" if r["real_acc"] is not None else "-"
            fa = f"{r['fake_acc'] * 100:.1f}" if r["fake_acc"] is not None else "-"
            print(f"  {NAMES[k]:28s} acc {r['accuracy'] * 100:6.2f} | dengeli {r['balanced_acc'] * 100:6.2f} | gerçek doğru {ra:>5} | "
                  f"yapay yakalama {fa:>5} | AUC {auc}", flush=True)

    json.dump(res, open(OUT / "gercek_dunya.json", "w", encoding="utf-8"), indent=2)

    # ---- Markdown tablo ----
    md = ["# Gerçek dünya karşılaştırması\n",
          "Eşik 0,5. *Gerçek doğru*: gerçek görüntülerin doğru bilinme oranı; *Yapay yakalama*: yapay "
          "görüntülerin yakalanma oranı.\n"] + ([POST_HOC + "\n"] if "patchscale_9" in fns else [])
    for split, title in SPLITS.items():
        if not any(split in res[k] for k in fns):
            continue
        md += [f"\n## {title}\n", "| Model | Accuracy | Dengeli doğruluk | Gerçek doğru | Yapay yakalama | ROC-AUC |",
               "|---|---|---|---|---|---|"]
        for k in fns:
            r = res[k][split]
            f = lambda v, pct=True: "-" if v is None else (f"{v * 100:.2f}" if pct else f"{v:.4f}")
            md.append(f"| {NAMES[k]} | {f(r['accuracy'])} | {f(r['balanced_acc'])} | {f(r['real_acc'])} | {f(r['fake_acc'])} | "
                      f"{f(r['roc_auc'], False)} |")
    if "test_genimage" in res[next(iter(fns))]:
        gens = list(res[next(iter(fns))]["test_genimage"]["per_generator"])
        md += ["\n## GenImage – üretici başına doğruluk (%)\n", "| Model | " + " | ".join(gens) + " |",
               "|" + "---|" * (len(gens) + 1)]
        for k in fns:
            pg = res[k]["test_genimage"]["per_generator"]
            md.append(f"| {NAMES[k]} | " + " | ".join(f"{pg[g] * 100:.1f}" for g in gens) + " |")
    if "test_phone" in res[next(iter(fns))]:
        counts = res[next(iter(fns))]["test_phone"]["per_generator_n"]
        gens = [g for g in PHONE_GENS if g in counts]
        md += ["\n## Telefon seti – üretici başına doğru / toplam\n",
               "| Model | " + " | ".join(PHONE_GENS[g] for g in gens) + " |", "|" + "---|" * (len(gens) + 1)]
        print("\n== Telefon seti: üretici başına doğru/toplam ==")
        for k in fns:
            pn = res[k]["test_phone"]["per_generator_n"]
            cells = [f"{pn[g][0]}/{pn[g][1]} (%{100 * pn[g][0] / pn[g][1]:.1f})" for g in gens]
            md.append(f"| {NAMES[k]} | " + " | ".join(cells) + " |")
            print(f"  {NAMES[k]:28s} " + " | ".join(f"{PHONE_GENS[g]}: {c}" for g, c in zip(gens, cells)))
    (OUT / "gercek_dunya.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # ---- Grafikler ----
    splits = [s for s in SPLITS if s in res[next(iter(fns))]]
    fig, ax = plt.subplots(figsize=(13, 5))
    w = 0.8 / len(fns); xs = np.arange(len(splits))
    for i, k in enumerate(fns):
        b = ax.bar(xs + (i - (len(fns) - 1) / 2) * w, [res[k][s]["balanced_acc"] * 100 for s in splits], w, label=NAMES[k])
        ax.bar_label(b, fmt="%.1f", fontsize=8)
    ax.axhline(50, color="gray", ls="--", lw=0.8); ax.text(len(splits) - 0.5, 51, "rastgele tahmin", fontsize=7, ha="right")
    ax.set_xticks(xs, [SPLITS[s] for s in splits], fontsize=8); ax.set_ylim(0, 105)
    ax.set_ylabel("Dengeli doğruluk (%)"); ax.set_title("Aynı gerçek dünya test setlerinde karşılaştırma"); ax.legend(fontsize=7, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.16))
    if "patchscale_9" in fns:
        ax.set_xlabel("† Test sonuçlarını gördükten sonra yapılan deneme", fontsize=8)
    fig.tight_layout(); fig.savefig(FIGURES / "v2_gercek_dunya.png", dpi=130); plt.close(fig)

    if "test_genimage" in splits:
        gens = list(res[next(iter(fns))]["test_genimage"]["per_generator"])
        fig, ax = plt.subplots(figsize=(10, 4.2)); xs = np.arange(len(gens))
        for i, k in enumerate(fns):
            ax.bar(xs + (i - (len(fns) - 1) / 2) * w,
                   [res[k]["test_genimage"]["per_generator"][g] * 100 for g in gens], w, label=NAMES[k])
        ax.set_xticks(xs, gens, rotation=20, fontsize=8); ax.set_ylim(0, 105); ax.set_ylabel("Doğruluk (%)")
        ax.set_title("GenImage – üretici başına doğruluk ('gercek' = gerçek fotoğrafları doğru bilme)")
        if "patchscale_9" in fns:
            ax.set_xlabel("† Test sonuçlarını gördükten sonra yapılan deneme", fontsize=8)
        ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(FIGURES / "v2_genimage_ureticiler.png", dpi=130)
        plt.close(fig)
    print(f"\nKaydedildi: {OUT / 'gercek_dunya.md'}, {FIGURES / 'v2_gercek_dunya.png'}")


if __name__ == "__main__":
    main()
