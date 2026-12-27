"""CIFAKE JPEG'lerini tek seferlik .npy önbelleğine çevirir ve train/val ayırır.

Kullanım:  python -m src.prepare_data
Çıktı:     data/processed/{train,val,test}_{x,y}.npy
           x: uint8 (N, 32, 32, 3)   y: uint8 (N,)  0=REAL 1=FAKE
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image
from sklearn.model_selection import train_test_split

from src.config import CIFAKE_DIR, CLASSES, DATA_PROCESSED, SEED

VAL_RATIO = 0.10
EXTS = {".jpg", ".jpeg", ".png"}


def load(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.uint8)


def load_split(split):
    paths, labels = [], []
    for label, cls in enumerate(CLASSES):
        files = sorted(p for p in (CIFAKE_DIR / split / cls).iterdir() if p.suffix.lower() in EXTS)
        paths += files
        labels += [label] * len(files)
    print(f"{split}: {len(paths)} dosya okunuyor...", flush=True)
    with ThreadPoolExecutor(max_workers=16) as ex:
        x = np.stack(list(ex.map(load, paths, chunksize=256)))
    return x, np.array(labels, dtype=np.uint8)


def main():
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)

    x, y = load_split("train")
    x_tr, x_val, y_tr, y_val = train_test_split(
        x, y, test_size=VAL_RATIO, stratify=y, random_state=SEED)
    x_te, y_te = load_split("test")

    for name, arr in [("train_x", x_tr), ("train_y", y_tr), ("val_x", x_val),
                      ("val_y", y_val), ("test_x", x_te), ("test_y", y_te)]:
        np.save(DATA_PROCESSED / f"{name}.npy", arr)

    for name, yy in [("train", y_tr), ("val", y_val), ("test", y_te)]:
        print(f"{name:5s}: {len(yy):6d} görüntü  (REAL={int((yy == 0).sum())}, FAKE={int((yy == 1).sum())})")
    print(f"Kaydedildi: {DATA_PROCESSED}")


if __name__ == "__main__":
    main()
