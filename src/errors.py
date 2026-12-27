"""Bir modelin test setinde en emin olarak yanıldığı görüntüleri gösterir.

Kullanım:  python -m src.errors --model resnet18.a1_in1k
Çıktı:     results/figures/hatalar_<model>.png
"""
import argparse

import matplotlib.pyplot as plt
import numpy as np

from src.config import DATA_PROCESSED, FIGURES, RESULTS

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--n", type=int, default=8, help="her hata türü için gösterilecek görüntü sayısı")
args = ap.parse_args()

x = np.load(DATA_PROCESSED / "test_x.npy")
y = np.load(DATA_PROCESSED / "test_y.npy")
p = np.load(RESULTS / f"test_probs_{args.model}.npy")

fp = np.where((y == 0) & (p >= 0.5))[0]   # gerçek ama "sahte" dendi
fn = np.where((y == 1) & (p < 0.5))[0]    # sahte ama "gerçek" dendi
fp = fp[np.argsort(-p[fp])][:args.n]      # en emin yanılınanlar önce
fn = fn[np.argsort(p[fn])][:args.n]
print(f"Yanlış pozitif (REAL->FAKE): {((y == 0) & (p >= 0.5)).sum()}  "
      f"Yanlış negatif (FAKE->REAL): {((y == 1) & (p < 0.5)).sum()}")

fig, axes = plt.subplots(2, args.n, figsize=(1.6 * args.n, 4.2))
for row, (idx, title) in enumerate([(fp, "Gerçek → 'SAHTE' dendi"), (fn, "Sahte → 'GERÇEK' dendi")]):
    for k in range(args.n):
        ax = axes[row, k]; ax.axis("off")
        if k < len(idx):
            ax.imshow(x[idx[k]]); ax.set_title(f"p(sahte)={p[idx[k]]:.2f}", fontsize=8)
    axes[row, 0].text(-0.15, 0.5, title, transform=axes[row, 0].transAxes, rotation=90,
                      va="center", ha="right", fontsize=9)
fig.suptitle(f"En emin hatalar – {args.model}")
fig.tight_layout(); fig.savefig(FIGURES / f"hatalar_{args.model}.png", dpi=130); plt.close(fig)
print(f"Kaydedildi: {FIGURES / f'hatalar_{args.model}.png'}")
