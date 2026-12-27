"""Defactify veri setinden (Hugging Face) DALL·E 3 görsellerini, dosyanın tamamını indirmeden alır.

Uzaktaki parquet dosyasının yalnızca tek bir satır grubu (~100 MB) okunur; Label_B = 4 olanlardan sabit
tohumla rastgele N tane seçilir. Görüntü baytları yeniden kodlanmadan (orijinal formatıyla) yazılır.

Kullanım:  python -m src.fetch_dalle3 [--n 25]
"""
import argparse
import csv
import io
import random

import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem
from PIL import Image

from src.config import PHONE_DIR, RESULTS, SEED

REPO = "datasets/Rajarshi-Roy-research/Defactify_Image_Dataset"
FILE, ROW_GROUP, DALLE3 = "data/validation-00000-of-00002.parquet", 0, 4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=25)
    args = ap.parse_args()
    out = PHONE_DIR / "yapay"
    if list(out.glob("dalle3_*")):
        raise SystemExit("dalle3_* dosyaları zaten var; üzerine yazılmadı.")
    with HfFileSystem().open(f"{REPO}/{FILE}", block_size=2**22) as f:
        t = pq.ParquetFile(f).read_row_group(ROW_GROUP, columns=["Caption", "Image", "Label_B"])
    idx = [i for i, l in enumerate(t["Label_B"].to_pylist()) if l == DALLE3]
    log = []
    for k, i in enumerate(sorted(random.Random(SEED).sample(idx, args.n)), 1):
        data = t["Image"][i].as_py()["bytes"]
        im = Image.open(io.BytesIO(data))
        name = f"dalle3_{k:02d}.{'jpg' if im.format == 'JPEG' else im.format.lower()}"
        (out / name).write_bytes(data)
        log.append([name, i, im.format, *im.size, t["Caption"][i].as_py()])
        print(name, im.format, im.size, f"{len(data) / 1024:.0f} KB")
    (RESULTS / "v2").mkdir(parents=True, exist_ok=True)
    with open(RESULTS / "v2" / "dalle3_kaynak.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["dosya", f"satir ({FILE}, satır grubu {ROW_GROUP})", "format", "genislik", "yukseklik", "caption"])
        w.writerows(log)


if __name__ == "__main__":
    main()
