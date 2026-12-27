"""3. aşama: data/raw/yeni_gelenler dosya kontrolü (model ÇALIŞTIRMAZ).

  python -m src.v3_intake check   -> results/v3/yeni_gelenler_kontrol.csv / .md
  python -m src.v3_intake move    -> geçenleri data/raw/kilitli2/gercek'e, kalanları kilitli2/elenen'e taşır

Kontroller: JPEG imzası ve çözülebilirlik, EXIF Make/Model/DateTimeOriginal/Software, EXIF boyutu ile gerçek boyut,
dosya adı kalıpları (WhatsApp, ekran görüntüsü, ~2, IMG_E, kopya), düzenleme yazılımı, SHA-256 çakışması
(data/raw altındaki bütün dosyalar; önce dosya boyutuyla ön eleme), set içi ve ilk kilitli setle dHash yakın kopya.
"""
import csv
import hashlib
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ExifTags

from src.config import DATA_RAW, RESULTS

SRC = DATA_RAW / "yeni_gelenler"
DST = DATA_RAW / "kilitli2"
OUT = RESULTS / "v3"
ALLOWED_MODELS = {"2303CRA44A", "23117RA68G"}
BAD_NAME = re.compile(r"(WA\d{4}|whatsapp|screenshot|ekran|screen|~\d|^IMG_E|\(\d+\)|edit|copy|kopya|snap)", re.I)
EDIT_SW = re.compile(r"(photoshop|lightroom|snapseed|gimp|picsart|canva|editor|vsco|facetune|meitu|instagram|whatsapp)", re.I)
Image.MAX_IMAGE_PIXELS = None  # 200 MP telefon fotoğrafları; draft() ile küçük çözülür
TAGS = {v: k for k, v in ExifTags.TAGS.items()}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def dhash(im, n=16):
    g = np.asarray(im.convert("L").resize((n + 1, n), Image.BILINEAR), dtype=np.int16)
    return (g[:, 1:] > g[:, :-1]).flatten()


def info(p):
    r = {"dosya": p.name, "boyut_bayt": p.stat().st_size}
    with open(p, "rb") as f:
        r["jpeg_imza"] = f.read(3) == b"\xff\xd8\xff"
    im = Image.open(p)
    r["bicim"] = im.format
    r["genislik"], r["yukseklik"] = im.size
    ex = im.getexif()
    sub = ex.get_ifd(0x8769)
    r["make"] = str(ex.get(TAGS["Make"], "")).strip("\x00 ")
    r["model"] = str(ex.get(TAGS["Model"], "")).strip("\x00 ")
    r["software"] = str(ex.get(TAGS["Software"], "")).strip("\x00 ")
    r["tarih"] = str(sub.get(TAGS["DateTimeOriginal"], "")).strip("\x00 ")
    r["exif_gen"], r["exif_yuk"] = sub.get(TAGS["ExifImageWidth"], ""), sub.get(TAGS["ExifImageHeight"], "")
    r["orientation"] = ex.get(TAGS["Orientation"], "")
    q = getattr(im, "quantization", None) or {}
    r["niceleme_ort"] = round(float(np.mean(q[0])), 2) if 0 in q else ""
    im.draft("RGB", (512, 512))
    im = im.convert("RGB")
    im.load()
    r["_dh"] = dhash(im)
    r["sha256"] = sha(p)
    return r


def check():
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in SRC.iterdir() if p.is_file())
    rows = [info(p) for p in files]
    # SHA-256: data/raw altındaki bütün diğer dosyalar, önce boyutla ön eleme
    sizes = defaultdict(list)
    for q in DATA_RAW.rglob("*"):
        if q.is_file() and SRC not in q.parents:
            sizes[q.stat().st_size].append(q)
    n_other = sum(len(v) for v in sizes.values())
    by_sha = defaultdict(list)
    for r in rows:
        by_sha[r["sha256"]].append(r["dosya"])
        hits = [q for q in sizes.get(r["boyut_bayt"], []) if sha(q) == r["sha256"]]
        r["sha_cakisma_onceki"] = ";".join(q.relative_to(DATA_RAW).as_posix() for q in hits)
    # yakın kopya: ilk kilitli set gerçekleri + telefon gerçekleri + elenenler
    ref = []
    for d in [DATA_RAW / "kilitli" / "gercek", DATA_RAW / "kilitli" / "elenen", DATA_RAW / "telefon" / "gercek"]:
        for q in sorted(d.glob("*")):
            if q.suffix.lower() in (".jpg", ".jpeg", ".png"):
                try:
                    im = Image.open(q); im.draft("RGB", (512, 512))
                    ref.append((q.relative_to(DATA_RAW).as_posix(), dhash(im.convert("RGB"))))
                except Exception:
                    pass
    for r in rows:
        d = [(int((r["_dh"] != h).sum()), n) for n, h in ref]
        dmin, nmin = min(d)
        r["onceki_en_yakin"], r["onceki_dhash_mesafe"] = nmin, dmin
        inn = [(int((r["_dh"] != o["_dh"]).sum()), o["dosya"]) for o in rows if o is not r]
        dmin, nmin = min(inn)
        r["set_ici_en_yakin"], r["set_ici_dhash_mesafe"] = nmin, dmin
    for r in rows:
        why = []
        if not r["jpeg_imza"] or r["bicim"] != "JPEG":
            why.append("JPEG değil")
        if not r["make"] or not r["model"]:
            why.append("EXIF Make/Model yok")
        elif r["model"] not in ALLOWED_MODELS:
            why.append(f"beklenmeyen model {r['model']}")
        if not r["tarih"]:
            why.append("DateTimeOriginal yok")
        if BAD_NAME.search(r["dosya"]):
            why.append("dosya adı kalıbı (WhatsApp/ekran/düzenlenmiş/kopya)")
        if EDIT_SW.search(r["software"]):
            why.append(f"düzenleme yazılımı: {r['software']}")
        if r["exif_gen"] and r["exif_yuk"] and {int(r["exif_gen"]), int(r["exif_yuk"])} != {r["genislik"], r["yukseklik"]}:
            why.append(f"EXIF boyutu farklı ({r['exif_gen']}x{r['exif_yuk']})")
        if r["sha_cakisma_onceki"]:
            why.append("önceki setlerle birebir aynı (SHA-256)")
        if len(by_sha[r["sha256"]]) > 1 and by_sha[r["sha256"]][0] != r["dosya"]:
            why.append(f"set içinde birebir kopya: {by_sha[r['sha256']][0]}")
        r["karar"] = "gecti" if not why else "elendi"
        r["neden"] = "; ".join(why)
    cols = [k for k in rows[0] if not k.startswith("_")]
    with open(OUT / "yeni_gelenler_kontrol.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows({k: r[k] for k in cols} for r in rows)
    return rows, n_other


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        rows, n = check()
        print(f"{len(rows)} dosya; SHA karşılaştırma havuzu {n} dosya")
        for r in rows:
            print(r["dosya"], r["genislik"], r["yukseklik"], r["make"], r["model"], r["software"], r["tarih"],
                  r["niceleme_ort"], r["orientation"], f"onceki={r['onceki_dhash_mesafe']}",
                  f"ici={r['set_ici_dhash_mesafe']}:{r['set_ici_en_yakin']}", r["karar"], r["neden"])
    elif cmd == "move":
        rows = list(csv.DictReader(open(OUT / "yeni_gelenler_kontrol.csv", encoding="utf-8")))
        for r in rows:
            d = DST / ("gercek" if r["karar"] == "gecti" else "elenen")
            d.mkdir(parents=True, exist_ok=True)
            shutil.move(str(SRC / r["dosya"]), str(d / r["dosya"]))
        print("taşındı:", sum(r["karar"] == "gecti" for r in rows), "gerçek,", sum(r["karar"] != "gecti" for r in rows), "elenen")
