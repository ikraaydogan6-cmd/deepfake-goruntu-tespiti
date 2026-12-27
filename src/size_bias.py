"""Boyut kısayolu analizi (yalnızca OpenFake train/val; test etiketleri kullanılmaz).

1) Görüntüye hiç bakmadan, yalnızca genişlik/yükseklikten sınıf ne kadar tahmin edilebiliyor?
2) Kısa kenar 512'ye getirilirse kaç görsel küçülür / BÜYÜR? (sınıflara göre fark = yeni kısayol)
3) Gerçek ve yapaylar kısa kenara göre eşleştirilirse kaç eğitim görseli kalır, ipucu ne kadar azalır?

Kullanım:  python -m src.size_bias
"""
import random
from collections import defaultdict

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score, roc_auc_score

from src.config import RESULTS, SEED
from src.data_v2 import read_manifest


def wh(rows):
    return np.array([[int(r["orig_w"]), int(r["orig_h"])] for r in rows], dtype=float)


def feats(rows, kind):
    a = wh(rows)
    s, l = a.min(1), a.max(1)
    return s[:, None] if kind == "kısa kenar" else np.stack([a[:, 0], a[:, 1], s, l / s], 1)


def size_only(tr, va, kind):
    clf = HistGradientBoostingClassifier(random_state=SEED).fit(feats(tr, kind), [r["label"] for r in tr])
    p = clf.predict_proba(feats(va, kind))[:, 1]
    y = [r["label"] for r in va]
    return roc_auc_score(y, p), balanced_accuracy_score(y, p >= 0.5)


def match_by_size(rows, key):
    """Aynı boyut grubundaki gerçek ve yapay sayısını eşitler."""
    g = defaultdict(lambda: ([], []))
    for r in rows:
        g[key(r)][r["label"]].append(r)
    out, rng = [], random.Random(SEED)
    for k in sorted(g):
        n = min(len(g[k][0]), len(g[k][1]))
        for lab in (0, 1):
            out += rng.sample(g[k][lab], n)
    return out


def main():
    tr, va = read_manifest({"train"}), read_manifest({"val"})
    md = ["# Boyut kısayolu analizi (OpenFake train/val)\n",
          "## Yalnızca boyuttan sınıf tahmini (görüntü kullanılmaz)\n",
          "| Eğitim verisi | Özellik | n | val AUC | val dengeli doğruluk |", "|---|---|---|---|---|"]

    def short(r):
        return min(int(r["orig_w"]), int(r["orig_h"]))
    sets = {"mevcut": (tr, va),
            "kısa kenara göre eşli (64 px grup)": tuple(match_by_size(x, lambda r: short(r) // 64) for x in (tr, va)),
            "tam boyuta göre eşli (g x y)": tuple(match_by_size(x, lambda r: (r["orig_w"], r["orig_h"])) for x in (tr, va))}
    for name, (a, b) in sets.items():
        for kind in ("kısa kenar", "genişlik+yükseklik+oran"):
            auc, acc = size_only(a, b, kind)
            md.append(f"| {name} | {kind} | {len(a)} / val {len(b)} | {auc:.3f} | %{acc * 100:.1f} |")

    md += ["\n## Kısa kenar 512 yapılırsa (ölçek = 512 / kısa kenar)\n",
           "| Bölme | Grup | n | büyütülür (<512) | aynı (=512) | küçültülür (>512) | ölçek %10 / medyan / %90 |",
           "|---|---|---|---|---|---|---|"]
    for split in ("train", "val", "test_openfake", "test_genimage", "test_phone"):
        grp = defaultdict(list)
        for r in read_manifest({split}):
            g = r["generator"] if split in ("test_genimage", "test_phone") else ("yapay" if r["label"] else "gercek")
            grp[g].append(short(r))
        for g, s in sorted(grp.items()):
            s = np.array(s)
            q = np.percentile(512 / s, [10, 50, 90])
            md.append(f"| {split} | {g} | {len(s)} | %{(s < 512).mean() * 100:.1f} | %{(s == 512).mean() * 100:.1f} | "
                      f"%{(s > 512).mean() * 100:.1f} | {q[0]:.2f} / {q[1]:.2f} / {q[2]:.2f} |")
    text = "\n".join(md) + "\n"
    (RESULTS / "v2" / "boyut_yanlilik.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
