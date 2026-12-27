"""3. aşama verisi: manifest + sınıftan bağımsız önbellek + Dataset'ler (diskten okur).

  python -m src.v3_data manifest   -> data/processed/v3/manifest.csv
  python -m src.v3_data cache      -> data/processed/v3/c768/<id>.jpg  (kısa kenar <= 768, JPEG 97, herkes için aynı)

Bölmeler (results/v3/protokol.md): train / cal / extra (yalnızca tanımlayıcı). Kilitli setler burada YOKTUR.
"""
import csv
import hashlib
import io
import os
import random
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageOps
from torch.utils.data import Dataset

from src.config import DATA_PROCESSED, DATA_RAW, RESULTS, ROOT, SEED

Image.MAX_IMAGE_PIXELS = None
V3 = DATA_PROCESSED / "v3"
CACHE = V3 / "c768"
CACHE_SHORT, CACHE_Q = 768, 97
TRAIN_S, TRAIN_Q, TRAIN_MIN = (336, 512), (70, 96), 512
EVAL_S, EVAL_Q, CROP = 448, 90, 224
PRE_JPEG_P, PRE_JPEG_Q = 0.5, (60, 95)
HDRPLUS_CAL = {"Google Nexus 5", "Google Nexus 5X"}  # protokol eki 2: özet sırasında en küçük iki cihaz
LOCKED = [DATA_RAW / "kilitli", DATA_RAW / "kilitli_yedek", DATA_RAW / "kilitli2"]


def device_split(device):
    """Cihaz adına göre sabit ayrım: özetin ilk baytı < 64 ise kalibrasyon (~%25)."""
    return "cal" if hashlib.sha256(device.lower().encode()).digest()[0] < 64 else "train"


def build_manifest():
    rows = []
    v2 = {r["path"]: r for r in csv.DictReader(open(DATA_PROCESSED / "v2" / "manifest.csv", encoding="utf-8"))}
    src = {r["path"]: r["src"] for r in csv.DictReader(open(DATA_PROCESSED / "v2" / "sources.csv", encoding="utf-8"))}
    for p, r in v2.items():
        lab = int(r["label"])
        if r["source"] == "openfake":
            split = {"train": "train", "val": "cal", "test_openfake": "extra"}[r["split"]]
            group = ("openfake_val_" if split == "cal" else "openfake_") + ("fake" if lab else "real")
            if split == "extra":
                group = "openfake_test_" + ("fake" if lab else "real")
            rows.append(dict(src=src[p], label=lab, split=split, group=group, device=""))
        elif r["source"] == "genimage":
            rows.append(dict(src=src[p], label=lab, split="extra", group="genimage_" + r["generator"], device=""))
        elif r["source"] == "phone":
            g = {"gercek": "galaxy_a17", "gemini": "gemini", "chatgpt": "chatgpt", "dalle3": "dalle3"}[r["generator"]]
            rows.append(dict(src=src[p], label=lab, split="cal", group=g, device="Samsung Galaxy A17" if not lab else ""))
    wl = RESULTS / "v3" / "wikimedia_lisans.csv"
    if wl.exists():
        for r in csv.DictReader(open(wl, encoding="utf-8")):
            dev = f"{r['make'].split()[0]} {r['model']}".strip()
            sp = device_split(dev)
            rows.append(dict(src=(DATA_RAW / r["dosya"]).relative_to(ROOT).as_posix(), label=0, split=sp,
                             group="wiki_phone" if sp == "train" else "wiki_phone_cal", device=dev))
    hp = RESULTS / "v3" / "hdrplus_lisans.csv"
    if hp.exists():
        for r in csv.DictReader(open(hp, encoding="utf-8")):
            dev = f"Google {r['cihaz']}"
            sp = "cal" if dev in HDRPLUS_CAL else "train"  # protokol eki 2
            rows.append(dict(src=r["dosya"], label=0, split=sp, group="hdrplus" if sp == "train" else "hdrplus_cal",
                             device=dev))
    hf = V3 / "hf_openfake.csv"
    if hf.exists():
        for r in csv.DictReader(open(hf, encoding="utf-8")):
            rows.append(dict(src=r["src"], label=int(r["label"]), split=r["split"], group="hf_" + r["model"], device=""))
    for r in rows:
        assert not any(Path(ROOT / r["src"]).resolve().is_relative_to(L.resolve()) for L in LOCKED), r["src"]
    for r in rows:  # kimlik dosya yolundan: veri eklendikçe değişmez (önbellek bununla eşleşir)
        r["id"] = hashlib.sha1(r["src"].encode()).hexdigest()[:16]
    assert len({r["id"] for r in rows}) == len(rows)
    V3.mkdir(parents=True, exist_ok=True)
    cols = ["id", "src", "label", "split", "group", "device"]
    with open(V3 / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows({c: r[c] for c in cols} for r in rows)
    return rows


def _orig_size(im):
    w, h = im.size
    return (h, w) if im.getexif().get(0x0112, 1) in (5, 6, 7, 8) else (w, h)


def _cache_one(r):
    out = CACHE / f"{r['id']}.jpg"
    with Image.open(ROOT / r["src"]) as im:
        ow, oh = _orig_size(im)
        if out.exists():  # kesintiden kalan dosya: doğrula, bozuksa yeniden üret
            try:
                with Image.open(out) as c:
                    c.load()
                    return r["id"], *c.size, ow, oh
            except Exception:  # noqa: BLE001
                out.unlink()
        im = ImageOps.exif_transpose(im).convert("RGB")
    w, h = im.size
    s = min(w, h)
    if s > CACHE_SHORT:
        k = CACHE_SHORT / s
        im = im.resize((round(w * k), round(h * k)), Image.LANCZOS, reducing_gap=3.0)
    tmp = out.with_suffix(".part")
    im.save(tmp, format="JPEG", quality=CACHE_Q)
    os.replace(tmp, out)
    return r["id"], *im.size, w, h


def build_cache(workers=2, splits=("train", "cal")):
    """Kesintiye dayanıklı: her sonuç cache_meta.csv'ye hemen eklenir; tekrar çalışınca kalanlardan sürer."""
    CACHE.mkdir(parents=True, exist_ok=True)
    for q in CACHE.glob("*.part"):
        q.unlink()
    rows = [r for r in read_manifest(with_cache=False) if r["split"] in splits]
    meta = V3 / "cache_meta.csv"
    old = set()
    if meta.exists():
        old = {r["id"] for r in csv.DictReader(open(meta, encoding="utf-8")) if r.get("oh")}
    else:
        open(meta, "w", encoding="utf-8").write("id,cw,ch,ow,oh\n")
    todo = [r for r in rows if r["id"] not in old]
    print(len(rows), "satır,", len(todo), "önbelleğe alınacak", flush=True)
    with Pool(workers, maxtasksperchild=200) as pool, open(meta, "a", encoding="utf-8") as f:
        for k, res in enumerate(pool.imap_unordered(_cache_one, todo, chunksize=4), 1):
            f.write(",".join(map(str, res)) + "\n")
            if k % 200 == 0:
                f.flush(); os.fsync(f.fileno())
            if k % 2000 == 0:
                print(k, flush=True)


def read_manifest(with_cache=True):
    rows = list(csv.DictReader(open(V3 / "manifest.csv", encoding="utf-8")))
    for r in rows:
        r["label"] = int(r["label"])
    if with_cache:
        meta = {r["id"]: r for r in csv.DictReader(open(V3 / "cache_meta.csv", encoding="utf-8")) if r.get("oh")}
        rows = [r for r in rows if r["id"] in meta]
        for r in rows:
            m = meta[r["id"]]
            r.update(cw=int(m["cw"]), ch=int(m["ch"]), ow=int(m["ow"]), oh=int(m["oh"]))
    return rows


def train_rows(rows, groups=None, oversample=None):
    """Eğitim: kısa kenarı >= 512 olanlar; sınıflar sabit tohumla dengelenir (fazla sınıf alt örneklenir).
    oversample {grup: k}: o grubun satırları k kez tekrarlanır (dengelemeden önce)."""
    tr = [r for r in rows if r["split"] == "train" and min(r["cw"], r["ch"]) >= TRAIN_MIN
          and (groups is None or r["group"] in groups)]
    tr = [r for r in tr for _ in range((oversample or {}).get(r["group"], 1))]
    by = [[r for r in tr if r["label"] == k] for k in (0, 1)]
    n = min(map(len, by))
    rng = random.Random(SEED)
    return [r for b in by for r in (rng.sample(b, n) if len(b) > n else b)]


def jpeg(im, q):
    b = io.BytesIO()
    im.save(b, format="JPEG", quality=int(q))
    b.seek(0)
    return Image.open(b).convert("RGB")


def resize_short(im, s):
    w, h = im.size
    if min(w, h) <= s:
        return im
    k = s / min(w, h)
    return im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.BICUBIC, reducing_gap=2.0)


def eval_image(path):
    """Değerlendirme ön işlemi (her sınıf için aynı): kısa kenar 448, JPEG 90."""
    with Image.open(path) as im:
        im = im.convert("RGB")
    return jpeg(resize_short(im, EVAL_S), EVAL_Q)


def grid_boxes(w, h, size=CROP, n=3):
    st = lambda L: [round(k * (L - size) / (n - 1)) for k in range(n)]
    return [(x, y, x + size, y + size) for y in st(h) for x in st(w)]


class TrainDS(Dataset):
    """Rastgele küçültme S ~ U(336, 512) -> JPEG ~ U(70, 96) -> rastgele 224 kırpma + çevirme. Sınıfa bakmaz."""

    def __init__(self, rows, out=CROP):
        self.rows, self.out = rows, out

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        with Image.open(CACHE / f"{r['id']}.jpg") as im:
            im = im.convert("RGB")
        if random.random() < PRE_JPEG_P:  # protokol eki 1: sınıftan bağımsız ön sıkıştırma
            im = jpeg(im, random.randint(*PRE_JPEG_Q))
        im = resize_short(im, random.randint(*TRAIN_S))
        im = jpeg(im, random.randint(*TRAIN_Q))
        w, h = im.size
        x, y = random.randint(0, w - CROP), random.randint(0, h - CROP)
        im = im.crop((x, y, x + CROP, y + CROP))
        if random.random() < 0.5:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        if self.out != CROP:
            im = im.resize((self.out, self.out), Image.BICUBIC)
        a = torch.from_numpy(np.asarray(im).copy()).permute(2, 0, 1)
        return a, torch.tensor(r["label"], dtype=torch.float32)


class EvalPatchDS(Dataset):
    """uint8 (9, 3, 224, 224): kısa kenar 448 + JPEG 90 sonrası 3x3 parça (küçük görsellerde kenar yansıtılır)."""

    def __init__(self, rows, root=CACHE):
        self.rows, self.root = rows, root

    def __len__(self):
        return len(self.rows)

    def path(self, r):
        return r["path"] if "path" in r else self.root / f"{r['id']}.jpg"

    def __getitem__(self, i):
        r = self.rows[i]
        im = eval_image(self.path(r))
        a = np.asarray(im)
        h, w = a.shape[:2]
        if min(h, w) < CROP:
            ph, pw = max(0, CROP - h), max(0, CROP - w)
            a = np.pad(a, ((ph // 2, ph - ph // 2), (pw // 2, pw - pw // 2), (0, 0)), mode="symmetric")
            h, w = a.shape[:2]
        x = np.stack([a[y0:y1, x0:x1] for x0, y0, x1, y1 in grid_boxes(w, h)])
        return torch.from_numpy(x).permute(0, 3, 1, 2).contiguous(), torch.tensor(r["label"], dtype=torch.float32)


class EvalWholeDS(EvalPatchDS):
    """Bütün görsel (CLIP vb.): 448 + JPEG 90 -> kısa kenar `size` -> ortadan `size` kare."""

    def __init__(self, rows, size=224, root=CACHE):
        super().__init__(rows, root)
        self.size = size

    def __getitem__(self, i):
        r = self.rows[i]
        im = ImageOps.fit(eval_image(self.path(r)), (self.size, self.size), Image.BICUBIC)
        return torch.from_numpy(np.asarray(im).copy()).permute(2, 0, 1), torch.tensor(r["label"], dtype=torch.float32)


if __name__ == "__main__":
    if sys.argv[1] == "manifest":
        rows = build_manifest()
        from collections import Counter
        for k, v in sorted(Counter((r["split"], r["group"], r["label"]) for r in rows).items()):
            print(k, v)
    elif sys.argv[1] == "cache":
        build_cache(int(sys.argv[2]) if len(sys.argv) > 2 else 2)
