"""Demo modeli önerisi: CLIP B/16 ile rastgele küçültmeli ResNet-18, YALNIZCA OpenFake val üzerinde.

Kural eğitimden önce yazıldı: results/v2/protokol_son_deneme.md. Test setleri burada okunmaz.
Kullanım:  python -m src.select_model
Çıktılar:  results/v2/model_secimi.md / .json
"""
import json

import numpy as np
import torch
from scipy.stats import spearmanr
from sklearn.metrics import log_loss, roc_auc_score
from torch.utils.data import DataLoader

from src.clip_probe import is_fresh, load_feats
from src.config import MODELS, RESULTS, SEED
from src.data_v2 import read_manifest
from src.models import TimmBinary
from src.patches import EVAL_CROP, PatchEvalDataset, attach_sources, predict_patches
from src.size_bias import match_by_size

OUT = RESULTS / "v2"
RUN = "resnet18.a1_in1k_patchscale"
NAMES = {"clip": "CLIP ViT-B/16 linear probe", "scale": "ResNet-18 + rastgele küçültme"}


def bal(y, p):
    ok = (p >= 0.5) == (y == 1)
    return (ok[y == 0].mean() + ok[y == 1].mean()) / 2


def boot_diff(y, pa, pb, n=10_000):
    """Dengeli doğruluk farkı (b - a) ve eşleştirilmiş, sınıf içi bootstrap %95 aralığı."""
    rng = np.random.default_rng(SEED)
    d = ((pb >= 0.5) == (y == 1)).astype(float) - ((pa >= 0.5) == (y == 1)).astype(float)
    s = 0
    for c in (0, 1):
        dc = d[y == c]
        s = s + np.array([dc[rng.integers(0, len(dc), len(dc))].mean() for _ in range(n)])
    lo, hi = np.percentile(s / 2, [2.5, 97.5])
    return bal(y, pb) - bal(y, pa), lo, hi


def main():
    if not (OUT / f"metrics_{RUN}.json").exists():
        raise SystemExit("Yeni modelin eğitimi tamamlanmamış.")
    rows = attach_sources(read_manifest({"val"}))
    y = np.array([r["label"] for r in rows])
    short = np.array([min(int(r["orig_w"]), int(r["orig_h"])) for r in rows])

    if not is_fresh("b16", "val"):
        raise SystemExit("CLIP val özellikleri eski: python -m src.clip_probe")
    x, yc = load_feats("b16", "val")
    assert (np.asarray(yc) == y).all(), "CLIP ve manifest satır sırası farklı"
    z = np.load(MODELS / "v2_clip_b16.npz")
    P = {"clip": 1 / (1 + np.exp(-np.clip(x @ z["w"] + z["b"], -60, 60)))}

    m = TimmBinary("resnet18.a1_in1k", pretrained=False)
    m.load_state_dict(torch.load(MODELS / f"v2_{RUN}_best.pt", map_location="cpu", weights_only=True))
    m = m.cuda().to(memory_format=torch.channels_last)
    c = m.net.pretrained_cfg
    dl = DataLoader(PatchEvalDataset(rows, EVAL_CROP), 8, num_workers=0)
    P["scale"] = predict_patches(m, dl, c["mean"], c["std"]).mean(1).numpy()

    for i, r in enumerate(rows):
        r["i"] = i
    idx = np.array(sorted(r["i"] for r in match_by_size(rows, lambda r: short[r["i"]] // 64)))
    res = {"models": {}}
    for k, p in P.items():
        res["models"][k] = {
            "balanced_acc": bal(y, p), "real_acc": (p[y == 0] < 0.5).mean(), "fake_acc": (p[y == 1] >= 0.5).mean(),
            "auc": roc_auc_score(y, p), "log_loss": log_loss(y, np.clip(p, 1e-6, 1 - 1e-6)),
            "matched_balanced_acc": bal(y[idx], p[idx]), "matched_auc": roc_auc_score(y[idx], p[idx]),
            "spearman_short_real": spearmanr(short[y == 0], p[y == 0])[0],
            "spearman_short_fake": spearmanr(short[y == 1], p[y == 1])[0]}
    full = boot_diff(y, P["clip"], P["scale"])
    sub = boot_diff(y[idx], P["clip"][idx], P["scale"][idx])

    sign = lambda t: 1 if t[1] > 0 else (-1 if t[2] < 0 else 0)  # +1: yeni model, -1: CLIP, 0: belirsiz
    if sign(full) and sign(sub) != -sign(full):
        pick, why = ("scale" if sign(full) > 0 else "clip"), "1. madde: val farkının güven aralığı 0'ı içermiyor"
    else:
        pick, why = "scale", "3. madde: val sonucu belirsiz, yöntemsel gerekçe uygulandı"
    res.update(diff_full=full, diff_matched=sub, n_val=len(y), n_matched=len(idx), pick=pick, reason=why)
    json.dump(res, open(OUT / "model_secimi.json", "w", encoding="utf-8"), indent=2, default=float)

    ci = lambda t: f"{t[0] * 100:+.1f} puan (%95 GA {t[1] * 100:+.1f} … {t[2] * 100:+.1f})"
    md = ["# Demo modeli önerisi (yalnızca OpenFake val)\n",
          "Kural eğitimden önce yazıldı: `protokol_son_deneme.md`. Telefon, GenImage ve OpenFake test kullanılmadı.\n",
          f"n = {len(y)}; kısa kenara göre (64 px) eşleştirilmiş alt küme n = {len(idx)}. Eşik 0,5.\n",
          "| Ölçü | " + " | ".join(NAMES.values()) + " |", "|---|---|---|"]
    for key, label, pct in (("balanced_acc", "**Dengeli doğruluk (ana)**", 1), ("real_acc", "Gerçek doğru", 1),
                            ("fake_acc", "Yapay yakalama", 1), ("auc", "AUC", 0), ("log_loss", "Log kaybı (düşük iyi)", 0),
                            ("matched_balanced_acc", "Boyutu eşli dengeli doğruluk (denetim)", 1),
                            ("matched_auc", "Boyutu eşli AUC", 0),
                            ("spearman_short_real", "Puan–kısa kenar Spearman, gerçekler", 0),
                            ("spearman_short_fake", "Puan–kısa kenar Spearman, yapaylar", 0)):
        v = [res["models"][k][key] for k in NAMES]
        md.append(f"| {label} | " + " | ".join(f"%{a * 100:.1f}" if pct else f"{a:.3f}" for a in v) + " |")
    md += [f"\nFark (yeni − CLIP), tüm val: {ci(full)}", f"\nFark (yeni − CLIP), boyutu eşli alt küme: {ci(sub)}",
           f"\n**Öneri: {NAMES[pick]}** ({why}).",
           "\nNot: val, en iyi epoch'u (ResNet) ve C değerini (CLIP) seçmek için de kullanıldı; sayılar biraz iyimser "
           "olabilir. 64 px'lik eşleştirme boyut ipucunu tam gidermez. Val, eğitimle aynı kaynaktandır; bu öneri "
           "gerçek dünya başarısını kanıtlamaz."]
    text = "\n".join(md) + "\n"
    (OUT / "model_secimi.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
