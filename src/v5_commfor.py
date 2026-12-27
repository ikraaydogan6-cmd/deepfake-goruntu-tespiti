"""5. aşama: Community Forensics (Park ve Owens, CVPR 2025; CC BY 4.0) 'Commercial' alt kümesinden dengeli örnek çıkarır.

v4'te alınanlara EK olarak her ticari üreticiden sabit tohumla en çok 300 yeni görsel (v4 satırları hariç). Parquet dosyaları geçici olarak indirilir, örnekler
data/raw/commfor_commercial/<üretici>/ altına özgün baytlarıyla yazılır, sonra parquet silinir (disk sınırlı).
Kayıt: results/v5/commfor_v5_secim.csv. Model çalıştırmaz.
"""
import csv, random
from pathlib import Path
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/raw/commfor_commercial"
TMP = ROOT / "data/raw/_tmp_commfor"
OLD = {(r["parquet"], int(r["satir"])) for r in csv.DictReader(open(ROOT / "results/v4/commfor_secim.csv", encoding="utf-8"))}
N = 300
FILES = ["data/commercial/HFCF_Commercial_0.parquet", "data/commercial/HFCF_Commercial_1.parquet"]


def main():
    log = ROOT / "results/v5/commfor_v5_secim.csv"
    rows = list(csv.DictReader(open(log, encoding="utf-8"))) if log.exists() else []
    done_files = {r["parquet"] for r in rows}
    # üretici başına kotayı iki dosyaya toplam sayıya göre dağıt (Firefly_Image2 iki dosyada)
    counts = {}
    metas = {}
    for f in FILES:
        if f in done_files:
            continue
        p = TMP / Path(f).name  # curl ile diske indirilmiş olmalı (hf_hub_download/xet belleği şişirdi)
        if not p.exists():
            print("yok:", p, flush=True)
            continue
        pf = pq.ParquetFile(p)
        names = pf.read(columns=["model_name"]).column(0).to_pylist()
        metas[f] = (p, names)
        for m in names:
            counts[m] = counts.get(m, 0) + 1
        break  # dosyaları tek tek işle (disk)
    for f, (p, names) in list(metas.items()):
        by = {}
        for i, m in enumerate(names):
            by.setdefault(m, []).append(i)
        # Firefly_Image2: dosya 0'da 1511, dosya 1'de 410 -> toplam 300'ü orana göre böl
        TOT = {"Firefly_Image2": 1921}
        sel = set()
        for m, idx in by.items():
            k = round(N * len(idx) / TOT[m]) if m in TOT else N
            if m not in TOT:  # başka dosyada zaten alınmışsa toplam N'yi aşma
                k = max(0, N - sum(r["uretici"] == m for r in rows))
            idx = [i for i in idx if (f, i) not in OLD]
            sel |= set(random.Random(f"commfor-v5-{m}").sample(idx, min(k, len(idx))))
        pf = pq.ParquetFile(p)
        i0 = 0
        with open(log, "a", newline="", encoding="utf-8") as fo:
            w = csv.writer(fo)
            if not rows and fo.tell() == 0:
                w.writerow(["parquet", "satir", "uretici", "dosya", "format", "cozunurluk", "bayt", "istem"])
            for b in pf.iter_batches(batch_size=32, columns=["image_name", "image_data", "model_name", "format", "resolution", "prompt"]):
                d = b.to_pydict()
                for j in range(len(d["image_name"])):
                    if i0 + j in sel:
                        m = d["model_name"][j]
                        ext = ".png" if d["format"][j] == "PNG" else ".jpg"
                        q = OUT / m / f"{Path(f).stem}_{i0 + j:05d}{ext}"
                        assert not q.exists(), q
                        q.parent.mkdir(parents=True, exist_ok=True)
                        q.write_bytes(d["image_data"][j])
                        w.writerow([f, i0 + j, m, str(q.relative_to(ROOT)).replace("\\", "/"), d["format"][j],
                                    str(d["resolution"][j]), len(d["image_data"][j]), (d["prompt"][j] or "")[:200]])
                i0 += len(d["image_name"])
        del pf, metas  # Windows: açık dosya silinemez
        import gc; gc.collect()
        Path(p).unlink()
        print(f, "bitti:", len(sel), "görsel", flush=True)


if __name__ == "__main__":
    main()
