"""Önbellekteki her 256 px görüntüyü ORİJİNAL dosyasına eşler (parça/patch denemesi için).

manifest.csv değiştirilmez: bölmeler, etiketler ve filtreler 256 px deneyleriyle birebir aynı kalır.
Eşleme doğrulanır: tüm dosyalarda etiket + orijinal boyut, rastgele örnekte önbelleğin yeniden üretimi (bayt bayt).
Ayrıca sınıflar arasındaki JPEG sıkıştırma farkını raporlar (olası kısayol).

Kullanım:  python -m src.build_sources
Çıktılar:  data/processed/v2/sources.csv, results/v2/jpeg_yanlilik.md
"""
import csv
import random
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

from src.config import RESULTS, ROOT, SEED, V2_DIR
from src.data_v2 import read_manifest
from src.prepare_v2 import collect, process


def main():
    rows = list(csv.DictReader(open(V2_DIR / "manifest.csv", encoding="utf-8")))
    src_of = {}
    for source in ("openfake", "genimage", "phone"):  # önbellek her kaynak için ayrı (--only) üretildi
        for i, (p, lab, split, s, _) in enumerate(collect(source)):
            src_of[f"{split}/{s}_{i:06d}.jpg"] = (p, lab)

    out, qt = [], {}
    for k, r in enumerate(rows, 1):
        if r["path"] not in src_of:
            raise SystemExit(f"Eşleşme yok: {r['path']}")
        p, lab = src_of[r["path"]]
        with Image.open(p) as im:  # yalnızca başlık okunur
            if lab != int(r["label"]) or im.size != (int(r["orig_w"]), int(r["orig_h"])):
                raise SystemExit(f"Uyuşmazlık: {r['path']} <-> {p}")
            q = getattr(im, "quantization", None)
            qt[r["path"]] = float(np.mean(q[0])) if q else None
        out.append({"path": r["path"], "src": p.relative_to(ROOT).as_posix()})
        if k % 10000 == 0:
            print(f"  {k}/{len(rows)} doğrulandı", flush=True)

    sample = random.Random(SEED).sample(rows, 60) + [r for r in rows if r["source"] == "phone"][:10]
    with tempfile.TemporaryDirectory() as td:
        for k, r in enumerate(sample):
            t = Path(td) / f"{k}.jpg"
            process((src_of[r["path"]][0], t))
            if t.read_bytes() != (V2_DIR / r["path"]).read_bytes():
                raise SystemExit(f"Önbellek yeniden üretilemedi: {r['path']}")
    print(f"Eşleme doğru: {len(out)} dosya (etiket+boyut), {len(sample)} örnek bayt bayt aynı")

    tmp = V2_DIR / "sources.tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["path", "src"]); w.writeheader(); w.writerows(out)
    tmp.replace(V2_DIR / "sources.csv")

    # ---- JPEG sıkıştırma farkı (deneylerde kullanılan, filtrelenmiş satırlar) ----
    grp = defaultdict(list)
    for s in ("train", "val", "test_openfake", "test_genimage", "test_phone"):
        for r in read_manifest({s}):
            grp[(s, "gercek" if r["label"] == 0 else ("yapay" if s != "test_phone" else r["generator"]))].append(r)
    md = ["# Orijinal dosyalarda boyut ve JPEG sıkıştırması\n",
          "Parlaklık niceleme tablosunun ortalaması: **düşük = az sıkıştırma (yüksek kalite)**.\n",
          "| Bölme | Grup | n | Kısa kenar medyan | Kısa kenar < 224 | Niceleme ort. %10 / medyan / %90 |",
          "|---|---|---|---|---|---|"]
    for (s, g), rs in grp.items():
        side = np.array([min(int(r["orig_w"]), int(r["orig_h"])) for r in rs])
        q = np.array([qt[r["path"]] for r in rs if qt[r["path"]] is not None])
        a, b, c = np.percentile(q, [10, 50, 90]) if len(q) else (np.nan,) * 3
        md.append(f"| {s} | {g} | {len(rs)} | {np.median(side):.0f} | {(side < 224).sum()} | {a:.1f} / {b:.1f} / {c:.1f} |")
    (RESULTS / "v2" / "jpeg_yanlilik.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
