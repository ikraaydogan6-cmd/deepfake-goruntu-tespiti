"""3. aşama: OpenFake (Hugging Face, ComplexDataLab/OpenFake, CC BY-NC 4.0) parquet satır gruplarından seçili
üreticilerin görsellerini indirir. Seçim yalnızca 'model' sütununa göre (görüntüye ve model çıktısına bakılmadan).

  python -m src.v3_hf survey  -> results/v3/openfake_hf_rowgroups.json (yalnızca model/label sütunları)
  python -m src.v3_hf  -> data/raw/openfake_hf/<model>/<sha256>.<uzantı>, data/processed/v3/hf_openfake.csv
"""
import csv
import hashlib
import io
import json
import random
import re
import sys
from collections import defaultdict

import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem
from PIL import Image

from src.config import DATA_PROCESSED, DATA_RAW, RESULTS, ROOT, SEED

Image.MAX_IMAGE_PIXELS = None
DST = DATA_RAW / "openfake_hf"
OUTCSV = DATA_PROCESSED / "v3" / "hf_openfake.csv"
PLAN = RESULTS / "v3" / "openfake_hf_plan.json"


def survey():
    """Her satır grubunun 'model' / 'label' sayımı; kesintiye dayanıklı (jsonl'e anında eklenir)."""
    import collections
    import os
    fs = HfFileSystem()
    base = "datasets/ComplexDataLab/OpenFake/core/"
    part = RESULTS / "v3" / "openfake_hf_rowgroups.jsonl"
    done = set()
    if part.exists():
        for line in open(part, encoding="utf-8"):
            try:
                d = json.loads(line); done.add((d["file"], d["rg"]))
            except json.JSONDecodeError:
                pass
    for split, n in [("test", 13), ("validation", 15)]:
        for i in range(n):
            fn = f"{base}{split}-{i:05d}-of-{n:05d}.parquet"
            pf = None
            for g in range(10_000):
                if (fn, g) in done:
                    continue
                pf = pf or pq.ParquetFile(fs.open(fn))
                if g >= pf.metadata.num_row_groups:
                    break
                tb = pf.read_row_group(g, columns=["model", "label"])
                c = collections.Counter(zip(tb.column("model").to_pylist(), tb.column("label").to_pylist()))
                with open(part, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"file": fn, "rg": g, "counts": {f"{k[0]}|{k[1]}": v for k, v in c.items()}}) + "\n")
                    f.flush(); os.fsync(f.fileno())
            print(fn, "tamam", flush=True)
    rows = [json.loads(l) for l in open(part, encoding="utf-8") if l.strip().endswith("}")]
    json.dump(rows, open(RESULTS / "v3" / "openfake_hf_rowgroups.json", "w"))
    tot = collections.Counter()
    for o in rows:
        for k, v in o["counts"].items():
            tot[o["file"].split("/")[-1].split("-")[0] + "|" + k] += v
    for k, v in sorted(tot.items()):
        print(k, v)


N_RG = {"validation": 60, "test": 25}
FILES = {"validation": 15, "test": 13}
KEEP_REAL = {"pexels": "train", "docci": "train"}  # laion / imagenet: düşük çözünürlüklü web görselleri, alınmaz
MIN_SIDE = 512


def main():
    """Sabit tohumla rastgele satır grupları indirir. Kurallar (yalnızca 'model'/'label' sütunu ve görüntü boyutuyla):
    - validation yapayları -> train (üretici eğitimde görülmüş olur); test yapayları (eğitimde olmayan üreticiler) -> cal
    - gerçek: pexels, docci -> train; laion, imagenet alınmaz; kısa kenarı 512'den küçükler alınmaz."""
    import os
    fs = HfFileSystem()
    base = "datasets/ComplexDataLab/OpenFake/core/"
    rng = random.Random(SEED)
    plan = []
    for split in ("validation", "test"):
        allrg = []
        for i in range(FILES[split]):
            fn = f"{base}{split}-{i:05d}-of-{FILES[split]:05d}.parquet"
            n = pq.ParquetFile(fs.open(fn)).metadata.num_row_groups
            allrg += [(split, fn, g) for g in range(n)]
        plan += rng.sample(allrg, N_RG[split])
    rows, done = [], set()
    if OUTCSV.exists():
        rows = list(csv.DictReader(open(OUTCSV, encoding="utf-8")))
    donef = RESULTS / "v3" / "openfake_hf_indirilen_gruplar.txt"
    if donef.exists():
        done = set(open(donef, encoding="utf-8").read().split())
    print(len(plan), "satır grubu;", len(done), "daha önce indirildi", flush=True)
    for k, (split, fn, g) in enumerate(plan, 1):
        key = f"{fn}#{g}"
        if key in done:
            continue
        tb = pq.ParquetFile(fs.open(fn)).read_row_group(g, columns=["image", "model", "label"]).to_pylist()
        new = []
        for t in tb:
            m, lab = t["model"], (0 if str(t["label"]).lower() == "real" else 1)
            if lab == 0 and m not in KEEP_REAL:
                continue
            b = t["image"]["bytes"]
            try:
                with Image.open(io.BytesIO(b)) as im:
                    fmt, (w, h) = im.format, im.size
            except Exception:  # noqa: BLE001
                continue
            ext = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}.get(fmt)
            if not ext or min(w, h) < MIN_SIDE:
                continue
            sha = hashlib.sha256(b).hexdigest()
            p = DST / re.sub(r"[^A-Za-z0-9.]+", "_", m) / f"{sha[:20]}{ext}"
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists():
                tmp = p.with_suffix(".part")
                with open(tmp, "wb") as f:
                    f.write(b); f.flush(); os.fsync(f.fileno())
                os.replace(tmp, p)
            sp = KEEP_REAL[m] if lab == 0 else ("train" if split == "validation" else "cal")
            new.append({"src": p.relative_to(ROOT).as_posix(), "label": lab, "split": sp, "model": m,
                        "w": w, "h": h, "format": fmt, "sha256": sha, "kaynak": key})
        seen = {r["sha256"] for r in rows}
        rows += [r for r in new if r["sha256"] not in seen]
        OUTCSV.parent.mkdir(parents=True, exist_ok=True)
        tmpc = OUTCSV.with_suffix(".tmp")
        with open(tmpc, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, ["src", "label", "split", "model", "w", "h", "format", "sha256", "kaynak"])
            w.writeheader(); w.writerows(rows)
        os.replace(tmpc, OUTCSV)
        with open(donef, "a", encoding="utf-8") as f:
            f.write(key + "\n")
        print(f"{k}/{len(plan)} +{len(new)} toplam {len(rows)}", flush=True)
    # .part kalıntıları
    for q in DST.rglob("*.part"):
        q.unlink()


if __name__ == "__main__":
    survey() if sys.argv[1:] == ["survey"] else main()
