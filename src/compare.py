"""results/metrics_*.json dosyalarındaki tüm modelleri karşılaştırır.

Kullanım:  python -m src.compare
Çıktılar:  results/karsilastirma.md, results/figures/model_karsilastirma.png
"""
import json

import matplotlib.pyplot as plt
import numpy as np

from src.config import FIGURES, RESULTS

runs = [json.load(open(p, encoding="utf-8")) for p in sorted(RESULTS.glob("metrics_*.json"))]
runs.sort(key=lambda r: r["test"]["accuracy"])

header = "| Model | Parametre | Girdi | Süre | Accuracy | Precision | Recall | F1 | ROC-AUC | Gri acc |"
lines = [header, "|" + "---|" * 10]
for r in runs:
    t = r["test"]
    lines.append(
        f"| {r.get('run', r['model'])} | {r['params'] / 1e6:.1f} M | {r['args'].get('img_size', 32)}px | "
        f"{r['train_time_s'] / 60:.1f} dk | {t['accuracy']:.4f} | {t['precision']:.4f} | "
        f"{t['recall']:.4f} | {t['f1']:.4f} | {t['roc_auc']:.4f} | {r['test_grayscale']['accuracy']:.4f} |")
table = "\n".join(lines)
print(table)
(RESULTS / "karsilastirma.md").write_text(table + "\n", encoding="utf-8")

names = [r.get("run", r["model"]).replace(".a1_in1k", "").replace(".ra_in1k", "").replace("_color", "\n+renk art.") for r in runs]
x = np.arange(len(runs))
fig, ax = plt.subplots(figsize=(7, 4))
b1 = ax.bar(x - 0.2, [r["test"]["accuracy"] * 100 for r in runs], 0.4, label="Renkli test")
b2 = ax.bar(x + 0.2, [r["test_grayscale"]["accuracy"] * 100 for r in runs], 0.4, label="Gri tonlamalı test")
ax.bar_label(b1, fmt="%.2f", fontsize=8); ax.bar_label(b2, fmt="%.2f", fontsize=8)
ax.set_xticks(x, names); ax.set_ylabel("Test doğruluğu (%)"); ax.set_ylim(90, 100.5)
ax.set_title("Model karşılaştırması – CIFAKE test seti"); ax.legend(loc="lower right")
fig.tight_layout(); fig.savefig(FIGURES / "model_karsilastirma.png", dpi=120); plt.close(fig)
print(f"\nKaydedildi: {RESULTS / 'karsilastirma.md'}, {FIGURES / 'model_karsilastirma.png'}")
