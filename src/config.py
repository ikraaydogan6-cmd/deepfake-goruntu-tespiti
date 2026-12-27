"""Proje genelinde kullanılan yol ve ayarlar."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data" / "raw"
CIFAKE_DIR = DATA_RAW / "cifake"          # içinde train/ ve test/ olmalı
DATA_PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"
MODELS = RESULTS / "models"

CLASSES = ["REAL", "FAKE"]  # 0 = gerçek, 1 = yapay zekâ üretimi

# ---- 2. aşama: yüksek çözünürlüklü, çok üreticili veri ----
OPENFAKE_DIR = DATA_RAW / "openfake"              # eğitim + kaynak içi test
GENIMAGE_DIR = DATA_RAW / "genimage_unbiased"     # bağımsız (kaynak dışı) test
PHONE_DIR = DATA_RAW / "telefon"                  # kullanıcının kendi görüntüleri: gercek/ ve yapay/
V2_DIR = DATA_PROCESSED / "v2"                    # 256x256 JPEG önbellek + manifest.csv
V2_CACHE_SIZE = 256
V2_INPUT_SIZE = 224
SEED = 42
