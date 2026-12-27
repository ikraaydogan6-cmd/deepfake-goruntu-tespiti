"""CIFAKE veri setini inceler: sınıf dağılımı, görüntü boyutları, örnekler, renk istatistikleri.

Kullanım:  python -m src.explore_data
Çıktılar:  results/figures/ altına grafikler
"""
import random
from collections import Counter

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from src.config import CIFAKE_DIR, CLASSES, FIGURES, SEED

EXTS = {".jpg", ".jpeg", ".png"}
random.seed(SEED)
FIGURES.mkdir(parents=True, exist_ok=True)


def list_images(split: str, cls: str):
    d = CIFAKE_DIR / split / cls
    if not d.is_dir():
        raise SystemExit(f"Klasör bulunamadı: {d}\nVeriyi data/raw/cifake/ altına açtığınızdan emin olun.")
    return sorted(p for p in d.iterdir() if p.suffix.lower() in EXTS)


# 1) Sınıf dağılımı
files = {(s, c): list_images(s, c) for s in ("train", "test") for c in CLASSES}
print("== Görüntü sayıları ==")
for (s, c), lst in files.items():
    print(f"  {s:5s} / {c:4s}: {len(lst):6d}")
total = sum(len(v) for v in files.values())
print(f"  TOPLAM      : {total:6d}")

fig, ax = plt.subplots(figsize=(6, 4))
x = np.arange(2)
for i, c in enumerate(CLASSES):
    ax.bar(x + i * 0.35, [len(files[("train", c)]), len(files[("test", c)])], 0.35, label=c)
ax.set_xticks(x + 0.175, ["train", "test"])
ax.set_ylabel("Görüntü sayısı"); ax.set_title("CIFAKE sınıf dağılımı"); ax.legend()
fig.tight_layout(); fig.savefig(FIGURES / "sinif_dagilimi.png", dpi=120); plt.close(fig)

# 2) Boyut / mod / format kontrolü (her sınıftan 500 örnek)
print("\n== Boyut, renk modu, format (örneklem) ==")
for c in CLASSES:
    sample = random.sample(files[("train", c)], min(500, len(files[("train", c)])))
    sizes, modes, fmts = Counter(), Counter(), Counter()
    for p in sample:
        with Image.open(p) as im:
            sizes[im.size] += 1; modes[im.mode] += 1; fmts[im.format] += 1
    print(f"  {c}: boyut={dict(sizes)}  mod={dict(modes)}  format={dict(fmts)}")

# 3) Bozuk dosya kontrolü (train örneklemi + tüm test)
bad = []
for (s, c), lst in files.items():
    check = lst if s == "test" else random.sample(lst, min(2000, len(lst)))
    for p in check:
        try:
            with Image.open(p) as im:
                im.verify()
        except Exception:
            bad.append(p)
print(f"\n== Bozuk dosya: {len(bad)} ==")

# 4) Örnek görüntü ızgarası
fig, axes = plt.subplots(4, 8, figsize=(12, 6.5))
for r, c in enumerate(CLASSES * 2):
    for k, p in enumerate(random.sample(files[("train", c)], 8)):
        ax = axes[r, k]
        ax.imshow(Image.open(p).convert("RGB")); ax.axis("off")
        if k == 0:
            ax.set_title(c, loc="left", fontsize=10, color="tab:blue" if c == "REAL" else "tab:red")
fig.suptitle("CIFAKE örnekleri (32x32) — üst satırlar REAL / FAKE dönüşümlü")
fig.tight_layout(); fig.savefig(FIGURES / "ornekler.png", dpi=120); plt.close(fig)

# 5) Renk istatistikleri + normalizasyon için ortalama/std (her sınıftan 2000)
print("\n== Piksel istatistikleri (0-1 ölçeği) ==")
stats = {}
for c in CLASSES:
    sample = random.sample(files[("train", c)], min(2000, len(files[("train", c)])))
    arr = np.stack([np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255 for p in sample])
    stats[c] = arr
    print(f"  {c}: ortalama(RGB)={arr.mean((0, 1, 2)).round(4)}  std(RGB)={arr.std((0, 1, 2)).round(4)}")
allarr = np.concatenate(list(stats.values()))
print(f"  HEPSİ: ortalama={allarr.mean((0, 1, 2)).round(4)}  std={allarr.std((0, 1, 2)).round(4)}"
      "  <- eğitimde Normalize() için kullanılabilir")

fig, axes = plt.subplots(1, 3, figsize=(12, 3.5))
for i, ch in enumerate("RGB"):
    for c, col in zip(CLASSES, ("tab:blue", "tab:red")):
        axes[i].hist(stats[c][..., i].ravel(), bins=64, alpha=0.5, density=True, label=c, color=col)
    axes[i].set_title(f"{ch} kanalı histogramı")
axes[0].legend(); fig.tight_layout(); fig.savefig(FIGURES / "renk_histogram.png", dpi=120); plt.close(fig)

# 6) Ortalama görüntü ve frekans spektrumu (FFT) — sahte görüntülerde iz arama
fig, axes = plt.subplots(2, 2, figsize=(7, 7))
for j, c in enumerate(CLASSES):
    axes[0, j].imshow(stats[c].mean(0)); axes[0, j].set_title(f"{c} ortalama görüntü"); axes[0, j].axis("off")
    gray = stats[c].mean(-1)
    spec = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(gray), axes=(-2, -1)))).mean(0)
    axes[1, j].imshow(spec, cmap="magma"); axes[1, j].set_title(f"{c} ort. log-FFT"); axes[1, j].axis("off")
fig.tight_layout(); fig.savefig(FIGURES / "ortalama_ve_fft.png", dpi=120); plt.close(fig)

print(f"\nGrafikler kaydedildi: {FIGURES}")
