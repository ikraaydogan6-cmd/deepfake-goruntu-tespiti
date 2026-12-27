"""Manifest'teki bütün train + cal satırları için CLIP özelliklerini önbelleğe alır (model eğitmez).
  python -m src.v3_feats l14 b16"""
import sys

from src.v3_clip import features
from src.v3_data import read_manifest

if __name__ == "__main__":
    rows = [r for r in read_manifest() if r["split"] in ("train", "cal")]
    for tag in sys.argv[1:]:
        f = features(tag, rows)
        print(tag, f.shape, flush=True)
