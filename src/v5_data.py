"""v5 verisi: v4 manifest + Wikimedia v5 (günümüz telefonları) + kilitli 2/3 gerçekleri (kullanılmış testler)
+ ek MLLM / Community Forensics + telefon kaydı benzetimi + yalnızca ek değerlendirme setleri. Protokol: results/v5/protokol_v5.md.

  python -m src.v5_data manifest   -> data/processed/v5/manifest.csv, results/v5/bolme_ozeti_v5.json, results/v5/cihaz_tablosu.csv
  python -m src.v5_data sim        -> data/processed/v5/sim_tel/... (2x büyütme + JPEG 87; kalibrasyon benzetimi)
  python -m src.v5_data cache      -> v3 önbelleği (data/processed/v3/c768), v5 meta: data/processed/v5/cache_meta.csv
  python -m src.v5_data boyut      -> results/v5/boyut_dagilimi_v5.{json,md}

Kilitli 1, kilitli 2'nin yapayları ve kilitli 4 HİÇBİR bölmede yoktur.
"""
import csv
import hashlib
import json
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import pillow_heif
from PIL import Image, ImageOps

from src.config import DATA_PROCESSED, DATA_RAW, RESULTS, ROOT
from src.v3_data import CACHE, _cache_one

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = None
V4 = DATA_PROCESSED / "v4"
V5 = DATA_PROCESSED / "v5"
R5 = RESULTS / "v5"
YASAK = [DATA_RAW / "kilitli", DATA_RAW / "kilitli_yedek", DATA_RAW / "kilitli2" / "yapay", DATA_RAW / "kilitli4"]
COLS = ["id", "src", "label", "split", "group", "device", "kaynak", "uretici", "modern", "etiket"]

# ---------------------------------------------------------------- cihaz adı, aile, çıkış yılı
ALIAS = {  # aynı telefonun farklı EXIF adları -> tek ad (eğitim/kalibrasyon sızıntısını önlemek için)
    "xiaomi 2312dra50g": "Xiaomi Redmi Note 13 Pro 5G", "xiaomi redmi note 13 pro 5g": "Xiaomi Redmi Note 13 Pro 5G",
    "xiaomi 23117ra68g": "Xiaomi Redmi Note 13 Pro", "xiaomi redmi note 13 pro": "Xiaomi Redmi Note 13 Pro",
    "xiaomi 2303cra44a": "Xiaomi Redmi Note 12S", "xiaomi 2303era42l": "Xiaomi Redmi Note 12S",
    "xiaomi redmi note 12s": "Xiaomi Redmi Note 12S",
}
SAMSUNG = {"s901": "Galaxy S22", "s906": "Galaxy S22+", "s908": "Galaxy S22 Ultra", "s911": "Galaxy S23",
           "s916": "Galaxy S23+", "s918": "Galaxy S23 Ultra", "s921": "Galaxy S24", "s926": "Galaxy S24+",
           "s928": "Galaxy S24 Ultra", "s931": "Galaxy S25", "s936": "Galaxy S25+", "s938": "Galaxy S25 Ultra",
           "s711": "Galaxy S23 FE", "s721": "Galaxy S24 FE", "a536": "Galaxy A53 5G", "a546": "Galaxy A54 5G",
           "a556": "Galaxy A55 5G", "a566": "Galaxy A56 5G", "a336": "Galaxy A33 5G", "a346": "Galaxy A34 5G",
           "a356": "Galaxy A35 5G", "a236": "Galaxy A23 5G", "a235": "Galaxy A23", "a135": "Galaxy A13",
           "a145": "Galaxy A14", "a146": "Galaxy A14 5G", "a155": "Galaxy A15", "a156": "Galaxy A15 5G",
           "a256": "Galaxy A25 5G", "a175": "Galaxy A17", "a176": "Galaxy A17 5G", "g990": "Galaxy S21 FE",
           "g991": "Galaxy S21", "g996": "Galaxy S21+", "g998": "Galaxy S21 Ultra", "f936": "Galaxy Z Fold4",
           "f946": "Galaxy Z Fold5", "f956": "Galaxy Z Fold6", "f721": "Galaxy Z Flip4", "f731": "Galaxy Z Flip5",
           "f741": "Galaxy Z Flip6", "m336": "Galaxy M33 5G", "m346": "Galaxy M34 5G", "m356": "Galaxy M35 5G"}


MARKA = {"apple": "Apple", "samsung": "Samsung", "google": "Google", "xiaomi": "Xiaomi", "redmi": "Xiaomi",
         "oppo": "OPPO", "vivo": "vivo", "realme": "realme", "oneplus": "OnePlus", "motorola": "motorola",
         "huawei": "HUAWEI", "honor": "HONOR", "sony": "Sony", "nothing": "Nothing", "hmd": "HMD", "nokia": "Nokia"}


def canon(make, model):
    make = (make or "").split()[0] if make else ""
    make = MARKA.get(make.lower(), make)
    model = (model or "").replace("\x00", "").strip()
    if make.upper() == "VISION":
        return f"VISION {model}"
    m = re.match(r"(?i)sm-([a-z]\d{3})", model)
    if make.lower() == "samsung" and m and m.group(1).lower() in SAMSUNG:
        model = SAMSUNG[m.group(1).lower()]
    s = f"{make} {model}".strip()
    if model.lower().startswith(make.lower() + " "):
        s = model
    key = re.sub(r"\s+", " ", s.lower())
    return ALIAS.get(key, s)


def aile(name):
    n = name.lower()
    for a, pat in (("apple", r"apple|iphone"), ("samsung", r"samsung|galaxy"), ("google", r"google|pixel"),
                   ("xiaomi", r"xiaomi|redmi|poco"), ("bbk", r"oppo|vivo|realme|oneplus|cph\d")):
        if re.search(pat, n):
            return a
    return "diger"


def cikis_yili(name):
    """Telefon modelinin yaklaşık çıkış yılı (kural tablosu; belirlenemezse None)."""
    n = name.lower()
    if n.startswith("vision ") or "nexus" in n:
        return 2016
    m = re.search(r"\((20\d\d)\)|- (20\d\d)\b", n)
    if m:
        return int(m.group(1) or m.group(2))
    m = re.search(r"iphone (\d+)", n)
    if m:
        k = int(m.group(1))
        return {8: 2017, 10: 2017, 11: 2019, 12: 2020, 13: 2021, 14: 2022, 15: 2023, 16: 2024, 17: 2025}.get(k)
    if re.search(r"iphone (air|se \(3rd)", n):
        return 2025 if "air" in n else 2022
    if re.search(r"iphone (x[rs]?|se)", n):
        return 2018
    m = re.search(r"galaxy s(\d\d)", n)
    if m:
        return 2000 + int(m.group(1)) if int(m.group(1)) >= 20 else None
    m = re.search(r"galaxy z (fold|flip)(\d)", n)
    if m:
        return 2018 + int(m.group(2))
    m = re.search(r"galaxy [amf](\d)(\d)", n)
    if m:
        return {3: 2022, 4: 2023, 5: 2024, 6: 2025, 7: 2025}.get(int(m.group(2)), 2021 if int(m.group(2)) < 3 else None)
    m = re.search(r"pixel (\d+)", n)
    if m:
        return 2015 + int(m.group(1))
    m = re.search(r"\b(2[0-6])([01]\d)\d{2,}[a-z0-9]*\b", n)  # Xiaomi YYMM kodları
    if m and "xiaomi" in n:
        return 2000 + int(m.group(1))
    m = re.search(r"xiaomi (\d\d)t?\b", n)
    if m:
        return {11: 2021, 12: 2022, 13: 2023, 14: 2024, 15: 2025, 17: 2025}.get(int(m.group(1)))
    m = re.search(r"redmi note (\d+)", n)
    if m:
        return {8: 2019, 9: 2020, 10: 2021, 11: 2022, 12: 2023, 13: 2023, 14: 2024, 15: 2025}.get(int(m.group(1)))
    m = re.search(r"redmi (\d+)", n)
    if m:
        return {9: 2020, 10: 2021, 12: 2023, 13: 2024, 14: 2024, 15: 2025}.get(int(m.group(1)))
    m = re.search(r"poco ([fxm])(\d)", n)
    if m:
        return 2018 + int(m.group(2))
    m = re.search(r"poco c(\d)", n)
    if m:
        return {5: 2023, 6: 2024, 7: 2025, 8: 2025}.get(int(m.group(1)), 2021)
    m = re.search(r"cph(\d{4})", n)
    if m:
        k = int(m.group(1))
        return 2022 if 2300 <= k < 2500 else 2023 if 2500 <= k < 2600 else 2024 if k >= 2600 else 2021
    m = re.search(r"reno ?(\d+)", n)
    if m:
        return {5: 2021, 6: 2021, 7: 2022, 8: 2022, 10: 2023, 11: 2024, 12: 2024, 13: 2025, 14: 2025}.get(int(m.group(1)))
    m = re.search(r"find x(\d)", n)
    if m:
        return 2017 + int(m.group(1))
    m = re.search(r"oppo a(\d)(\d)\b", n)
    if m:
        return {7: 2022, 8: 2023, 0: 2024}.get(int(m.group(2)))
    m = re.search(r"vivo v(2[0-6])\d\d(?![0-9])", n)  # vivo model kodları V20xx-V26xx
    if m:
        return 2000 + int(m.group(1))
    m = re.search(r"vivo (v|x)(\d+)", n) or re.search(r"\b(v|x)(\d+)e?\b", n) if "vivo" in n else None
    if m:
        k = int(m.group(2))
        if m.group(1) == "v":
            return 2022 if 25 <= k <= 26 else 2023 if 27 <= k <= 29 else 2024 if 30 <= k <= 49 else 2025 if k >= 50 else 2021
        return 2022 if 80 <= k < 90 else 2023 if 90 <= k < 100 else 2024 if 100 <= k < 200 else 2025 if k >= 300 else 2024 if k >= 200 else 2021
    m = re.search(r"realme (\d+)", n)
    if m:
        return {8: 2021, 9: 2022, 10: 2022, 11: 2023, 12: 2024, 13: 2024, 14: 2025, 15: 2025}.get(int(m.group(1)))
    m = re.search(r"realme c(\d)(\d)", n)
    if m:
        return {3: 2022, 5: 2023, 6: 2024, 7: 2025}.get(int(m.group(1)))
    m = re.search(r"edge (\d0)", n)
    if m:
        return {30: 2022, 40: 2023, 50: 2024, 60: 2025}.get(int(m.group(1)))
    m = re.search(r"moto g(\d)(\d)", n)
    if m:
        return {2: 2022, 4: 2023, 5: 2024, 3: 2023}.get(int(m.group(2))) if m.group(1) != "0" else None
    m = re.search(r"nothing (a0[5-6]\d|a1\d\d|a0[12]\d)", n)
    if m:
        return 2023
    m = re.search(r"oneplus (\d+)", n)
    if m:
        return {9: 2021, 10: 2022, 11: 2023, 12: 2024, 13: 2025}.get(int(m.group(1)))
    m = re.search(r"xperia \d+ (iv|v|vi|vii)\b", n)
    if m:
        return {"iv": 2022, "v": 2023, "vi": 2024, "vii": 2025}[m.group(1)]
    m = re.search(r"nova (\d+)", n)
    if m:
        return {9: 2022, 10: 2022, 11: 2023, 12: 2024, 13: 2024, 14: 2025}.get(int(m.group(1)))
    return None


def modern(name):
    y = cikis_yili(name)
    return bool(y and y >= 2022) or bool(re.search(r"iphone 13\b|pixel 6\b", name.lower()))  # kullanıcı listesi


SABIT = {"Apple iPhone 17": "train", "Xiaomi Redmi Note 12S": "cal", "Xiaomi Redmi Note 13 Pro": "cal",
         "Xiaomi Redmi Note 13 Pro 5G": "cal", "Xiaomi Redmi Note 8": "cal", "Samsung Galaxy A17": "cal",
         "Samsung Galaxy A17 5G": "cal"}

GUNCEL_YAPAY = re.compile(r"^(mllm_(Nano_Banana_2|GPT_Image_2|Qwen_Image_2\.1)_(Texture|Structure)|"
                          r"hf_(nano-banana-2|gpt-image-1|imagen-4\.0|imagen-3\.0-002|seedream-v4\.[05]|flux\.2-dev|"
                          r"flux\.2-klein-4b|flux\.2-klein-base-4b)|"
                          r"cf_(Imagen3|Dalle3|FLUX-dev|FLUX-schnell|Firefly_Image3|IdeogramV2|MidjourneyV6_1))$")


def _h(s, k=0):
    return hashlib.sha256(s.encode()).digest()[k]


# ---------------------------------------------------------------- manifest
def exif_dev(p):
    try:
        with Image.open(p) as im:
            ex = im.getexif()
            return str(ex.get(271, "")).strip("\x00 "), str(ex.get(272, "")).strip("\x00 ")
    except Exception:  # noqa: BLE001
        return "", ""


def build_manifest():
    rows = []
    # 1) v4 manifest (bölmeler aynı; cihaz adı kanonikleştirilir)
    for r in csv.DictReader(open(V4 / "manifest.csv", encoding="utf-8")):
        d = r["device"]
        if d and not d.startswith("VISION"):
            mk, md = (d.split(" ", 1) + [""])[:2]
            d = canon(mk, md)
        rows.append(dict(src=r["src"], label=int(r["label"]), split=r["split"], group=r["group"], device=d,
                         kaynak=r["kaynak"], uretici=r["uretici"], v4=1))
    v4_side = defaultdict(Counter)
    for r in rows:
        if r["device"] and r["label"] == 0:
            v4_side[r["device"]][r["split"]] += 1
    # 2) Wikimedia v5
    wl = R5 / "wikimedia_v5_lisans.csv"
    if wl.exists():
        for r in csv.DictReader(open(wl, encoding="utf-8")):
            rows.append(dict(src=(DATA_RAW / r["dosya"]).relative_to(ROOT).as_posix(), label=0, split="?",
                             group="wiki5", device=canon(r["make"], r["model"]), kaynak="wikimedia_v5", uretici=""))
    # 3) kilitli 2 gerçekleri (kullanılmış test)
    for p in sorted((DATA_RAW / "kilitli2" / "gercek").iterdir()):
        if p.is_file():
            mk, md = exif_dev(p)
            rows.append(dict(src=p.relative_to(ROOT).as_posix(), label=0, split="?", group="kilitli2_gercek",
                             device=canon(mk, md), kaynak="kilitli2", uretici=""))
    # 4) kilitli 3 gerçekleri (kullanılmış test; yalnızca sabitlenmiş dahil dosyalar)
    sab = json.load(open(RESULTS / "v4" / "kilitli3_sabitleme.json", encoding="utf-8"))
    for f in sab["dosyalar"]:
        if f["sinif"] != "gercek":
            continue
        p = DATA_RAW / "arkadas_seti" / f["dosya"]
        assert p.exists(), p
        rows.append(dict(src=p.relative_to(ROOT).as_posix(), label=0, split="?", group="kilitli3_gercek",
                         device=canon(f["marka"], f["model"]), kaynak="kilitli3", uretici=""))
    # 5) ek MLLM ve Community Forensics
    for r in csv.DictReader(open(R5 / "mllm_v5_secim.csv", encoding="utf-8")) if (R5 / "mllm_v5_secim.csv").exists() else []:
        u = r["uretici"].replace(" ", "_")
        rows.append(dict(src=r["dosya"], label=1, split=r["plan_bolme"], group=f"mllm_{u}_{r['kategori']}", device="",
                         kaynak="mllm2026", uretici=u))
    for r in csv.DictReader(open(R5 / "commfor_v5_secim.csv", encoding="utf-8")) if (R5 / "commfor_v5_secim.csv").exists() else []:
        rows.append(dict(src=r["dosya"], label=1, split="train", group="cf_" + r["uretici"], device="",
                         kaynak="commfor", uretici=r["uretici"]))
    # 6) telefon kaydı benzetimi (kalibrasyon) ve ek değerlendirme setleri (ayrı satır)
    sl = V5 / "sim_tel.csv"
    if sl.exists():
        for r in csv.DictReader(open(sl, encoding="utf-8")):
            rows.append(dict(src=r["dosya"], label=int(r["label"]), split="cal", group=r["grup"], device=r["device"],
                             kaynak="sim_tel", uretici=r["grup"]))
    el = R5 / "ek_degerlendirme_secim.csv"
    if el.exists():
        for r in csv.DictReader(open(el, encoding="utf-8")):
            g = "ek_bitmind_nano_banana" if "bitmind" in r["set"] else "ek_scamai_gpt_image_2"
            rows.append(dict(src=r["dosya"], label=1, split="cal", group=g, device="", kaynak="ek_deg", uretici=g))
    # cihaz bölmesi (§4)
    devs = sorted({r["device"] for r in rows if r["device"] and r["label"] == 0 and r["kaynak"] != "sim_tel"})
    side = {}
    for d in devs:
        if d in SABIT:
            side[d] = SABIT[d]
        elif d in v4_side:
            side[d] = v4_side[d].most_common(1)[0][0]
    yeni = [d for d in devs if d not in side]
    for fam in sorted({aile(d) for d in yeni if modern(d)}):
        lst = sorted([d for d in yeni if modern(d) and aile(d) == fam], key=lambda d: _h("v5-" + d.lower()))
        k = math.ceil(0.4 * len(lst))
        for i, d in enumerate(lst):
            side[d] = "cal" if i < k else "train"
    for d in yeni:
        if d not in side:
            side[d] = "cal" if _h("v5-" + d.lower()) < 77 else "train"
    tasinan = Counter()
    for r in rows:
        if r["device"] and r["label"] == 0 and r["kaynak"] != "sim_tel":
            sp = side[r["device"]]
            if r.get("v4") and sp != r["split"]:
                tasinan[r["device"]] += 1
                r["group"] = {"wiki_phone": "wiki_phone_cal", "wiki_phone_cal": "wiki_phone"}.get(r["group"], r["group"])
            r["split"] = sp
            if r["group"] in ("wiki5", "kilitli3_gercek", "kilitli2_gercek") and sp == "cal":
                r["group"] += "_cal"
    assert all(r["split"] in ("train", "cal") for r in rows)
    # kopya/çakışma dışlamaları
    cx = set()
    for f in (RESULTS / "v4" / "cakisma_haric.txt", R5 / "cakisma_haric_v5.txt"):
        if f.exists():
            cx |= {x.strip() for x in f.read_text(encoding="utf-8").splitlines() if x.strip()}
    n0 = len(rows)
    rows = [r for r in rows if r["src"] not in cx]
    for r in rows:
        assert not any((ROOT / r["src"]).resolve().is_relative_to(L.resolve()) for L in YASAK), r["src"]
        r["id"] = hashlib.sha1(r["src"].encode()).hexdigest()[:16]
        r["modern"] = int(bool(r["device"]) and r["label"] == 0 and modern(r["device"]))
        r["etiket"] = ("modern_gercek" if r["modern"] else "") if r["label"] == 0 else \
            ("guncel_yapay" if GUNCEL_YAPAY.match(r["group"]) else "")
    assert len({r["id"] for r in rows}) == len(rows), "yinelenen kimlik"
    tr_dev = {r["device"] for r in rows if r["split"] == "train" and r["device"]}
    cal_dev = {r["device"] for r in rows if r["split"] == "cal" and r["device"] and r["kaynak"] != "sim_tel"}
    kes = sorted(tr_dev & cal_dev)
    if kes:
        sys.exit(f"HATA: eğitim ve kalibrasyonda ortak cihaz: {kes}")
    V5.mkdir(parents=True, exist_ok=True)
    with open(V5 / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows({c: r[c] for c in COLS} for r in rows)
    with open(R5 / "cihaz_tablosu.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["cihaz", "aile", "cikis_yili", "gunumuz", "bolme", "n", "kaynaklar"])
        cnt = Counter(r["device"] for r in rows if r["device"] and r["label"] == 0 and r["kaynak"] != "sim_tel")
        ks = defaultdict(set)
        for r in rows:
            if r["device"] and r["label"] == 0:
                ks[r["device"]].add(r["kaynak"])
        for d in sorted(cnt):
            w.writerow([d, aile(d), cikis_yili(d) or "", int(modern(d)), side[d], cnt[d], "+".join(sorted(ks[d]))])
    oz = {"toplam": len(rows), "kopya_cakisma_cikan": n0 - len(rows), "v4_cihaz_tasinan_satir": dict(tasinan),
          "bolme_grup": {f"{k[0]} | {k[1]}": v for k, v in sorted(Counter((r["split"], r["group"]) for r in rows).items())},
          "gunumuz_cihaz": {sp: sorted({r["device"] for r in rows if r["split"] == sp and r["modern"]}) for sp in ("train", "cal")},
          "gunumuz_gercek_n": {sp: sum(r["modern"] for r in rows if r["split"] == sp) for sp in ("train", "cal")},
          "etiket_n": dict(Counter((r["split"], r["etiket"]) for r in rows if r["etiket"]).items()) and
          {f"{k[0]} | {k[1]}": v for k, v in Counter((r["split"], r["etiket"]) for r in rows if r["etiket"]).items()},
          "cihaz_kesisim": kes}
    json.dump(oz, open(R5 / "bolme_ozeti_v5.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: oz[k] for k in ("toplam", "kopya_cakisma_cikan", "gunumuz_gercek_n", "cihaz_kesisim")},
                     ensure_ascii=False))
    return rows


# ---------------------------------------------------------------- telefon kaydı benzetimi
def _sim_one(a):
    src, dst = a
    if Path(dst).exists():
        return
    with Image.open(ROOT / src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
    im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
    tmp = Path(dst).with_suffix(".part")
    im.save(tmp, format="JPEG", quality=87)
    os.replace(tmp, dst)


def build_sim():
    """NB2/GPT2 Hybrid kalibrasyon yapayları ve 60 günümüz telefonu kalibrasyon gerçeği: 2x LANCZOS + JPEG 87.
    Gerçeklerde önce kısa kenar 1024'e indirilir (telefonun özgün çözünürlüğü zaten büyük; amaç aynı büyütme izini
    gerçeklere de uygulamak)."""
    rows = read_manifest(with_cache=False)
    out = V5 / "sim_tel"
    lst = []
    for r in rows:
        if r["split"] == "cal" and r["group"] in ("mllm_Nano_Banana_2_Hybrid", "mllm_GPT_Image_2_Hybrid"):
            g = "sim_tel_nb2" if "Nano" in r["group"] else "sim_tel_gpt2"
            lst.append((r["src"], (out / g / f"{r['id']}.jpg").relative_to(ROOT).as_posix(), g, 1, ""))
    mods = sorted([r for r in rows if r["split"] == "cal" and r["modern"] and r["kaynak"] != "sim_tel"],
                  key=lambda r: r["id"])
    for r in random.Random(0).sample(mods, min(60, len(mods))):
        lst.append((r["src"], (out / "sim_tel_gercek" / f"{r['id']}.jpg").relative_to(ROOT).as_posix(),
                    "sim_tel_gercek", 0, r["device"]))
    for g in {x[2] for x in lst}:
        (out / g).mkdir(parents=True, exist_ok=True)
    # gerçekler: önce 1024'e indir (ayrı işlev), sonra 2x
    with Pool(2) as pool:
        pool.map(_sim_one, [(s, ROOT / d) for s, d, g, lab, _ in lst if lab == 1], chunksize=8)
        pool.map(_sim_real, [(s, ROOT / d) for s, d, g, lab, _ in lst if lab == 0], chunksize=4)
    with open(V5 / "sim_tel.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["kaynak_dosya", "dosya", "grup", "label", "device"]); w.writerows(lst)
    print(len(lst), "benzetim dosyası")


def _sim_real(a):
    src, dst = a
    if Path(dst).exists():
        return
    with Image.open(ROOT / src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
    k = 1024 / min(im.size)
    if k < 1:
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
    tmp = Path(dst).with_suffix(".part")
    im.save(tmp, format="JPEG", quality=87)
    os.replace(tmp, dst)


# ---------------------------------------------------------------- önbellek ve okuma
def build_cache(workers=3):
    CACHE.mkdir(parents=True, exist_ok=True)
    for q in CACHE.glob("*.part"):
        q.unlink()
    rows = read_manifest(with_cache=False)
    meta = V5 / "cache_meta.csv"
    have = {}
    for mp in (DATA_PROCESSED / "v3" / "cache_meta.csv", V4 / "cache_meta.csv", meta):
        if mp.exists():
            have.update({r["id"]: r for r in csv.DictReader(open(mp, encoding="utf-8")) if r.get("oh")})
    done = set()
    if meta.exists():
        done = {r["id"] for r in csv.DictReader(open(meta, encoding="utf-8")) if r.get("oh")}
    with open(meta, "a", encoding="utf-8") as f:
        if not done and f.tell() == 0:
            f.write("id,cw,ch,ow,oh\n")
        for r in rows:
            if r["id"] in have and r["id"] not in done:
                m = have[r["id"]]; f.write(f"{r['id']},{m['cw']},{m['ch']},{m['ow']},{m['oh']}\n"); done.add(r["id"])
    todo = [r for r in rows if r["id"] not in done]
    print(len(rows), "satır,", len(todo), "önbelleğe alınacak", flush=True)
    with Pool(workers, maxtasksperchild=100) as pool, open(meta, "a", encoding="utf-8") as f:
        for k, res in enumerate(pool.imap_unordered(_cache_safe, todo, chunksize=2), 1):
            if res:
                f.write(",".join(map(str, res)) + "\n")
            if k % 100 == 0:
                f.flush(); os.fsync(f.fileno()); print(k, flush=True)


def _cache_safe(r):
    try:
        return _cache_one(r)
    except Exception as e:  # noqa: BLE001
        print("önbellek hatası", r["src"], repr(e)[:100], flush=True)
        return None


def read_manifest(with_cache=True):
    rows = list(csv.DictReader(open(V5 / "manifest.csv", encoding="utf-8")))
    for r in rows:
        r["label"] = int(r["label"]); r["modern"] = int(r["modern"])
    if with_cache:
        meta = {r["id"]: r for r in csv.DictReader(open(V5 / "cache_meta.csv", encoding="utf-8")) if r.get("oh")}
        rows = [r for r in rows if r["id"] in meta]
        for r in rows:
            m = meta[r["id"]]
            r.update(cw=int(m["cw"]), ch=int(m["ch"]), ow=int(m["ow"]), oh=int(m["oh"]))
    return rows


# ---------------------------------------------------------------- boyut / biçim / JPEG
STD_LUM = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22,
           29, 51, 87, 80, 62, 18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92, 49, 64, 78, 87, 103,
           121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99]


def jpeg_kalite(p):
    """IJG ölçeğine göre luma tablosundan kalite tahmini (JPEG değilse None)."""
    try:
        with Image.open(p) as im:
            if im.format not in ("JPEG", "MPO"):
                return None
            q = im.quantization.get(0)
    except Exception:  # noqa: BLE001
        return None
    if not q:
        return None
    q = list(q)
    s = sum(q) / sum(STD_LUM) * 100
    return round((200 - s) / 2) if s <= 100 else round(5000 / s)


def boyut():
    import numpy as np
    rows = read_manifest()
    rng = random.Random(0)
    out = {}
    by = defaultdict(list)
    for r in rows:
        by[(r["split"], "yapay" if r["label"] else "gercek", r["kaynak"])].append(r)
    tab = []
    for (sp, lab, k), rr in sorted(by.items()):
        ks = np.array([min(r["ow"], r["oh"]) for r in rr], float)
        ext = Counter(Path(r["src"]).suffix.lower().replace(".jpeg", ".jpg") for r in rr)
        smp = rng.sample(rr, min(150, len(rr)))
        qs = [x for x in (jpeg_kalite(ROOT / r["src"]) for r in smp) if x]
        d = {"n": len(rr), "kisa_kenar_5_50_95": np.percentile(ks, [5, 50, 95]).round().tolist(),
             "mp_ortanca": round(float(np.median([r["ow"] * r["oh"] / 1e6 for r in rr])), 2),
             "kisa_lt512": round(float((ks < 512).mean()), 3), "uzanti": dict(ext),
             "jpeg_kalite_ortanca": int(np.median(qs)) if qs else None,
             "jpeg_orani_ornek": round(len(qs) / len(smp), 2)}
        out[f"{sp} | {lab} | {k}"] = d
        tab.append((sp, lab, k, d))
    for sp in ("train", "cal"):
        for lab in ("gercek", "yapay"):
            rr = [r for (s, l, _), v in by.items() if s == sp and l == lab for r in v]
            ks = np.array([min(r["ow"], r["oh"]) for r in rr], float)
            out[f"TOPLAM {sp} | {lab}"] = {"n": len(rr), "kisa_kenar_5_25_50_75_95": np.percentile(ks, [5, 25, 50, 75, 95]).round().tolist(),
                                          "kisa_lt512": round(float((ks < 512).mean()), 3),
                                          "kisa_ge768": round(float((ks >= 768).mean()), 3)}
    # eğitime giren (kısa kenar >= 512) gerçek/yapay önbellek boyutu
    tr = [r for r in rows if r["split"] == "train" and min(r["cw"], r["ch"]) >= 512]
    for lab in (0, 1):
        c = np.array([min(r["cw"], r["ch"]) for r in tr if r["label"] == lab])
        out[f"EGITIM_ONBELLEK | {'yapay' if lab else 'gercek'}"] = {"n": len(c), "kisa_kenar_5_50_95": np.percentile(c, [5, 50, 95]).tolist(),
                                                                   "kisa_kenar_768_orani": round(float((c == 768).mean()), 3)}
    json.dump(out, open(R5 / "boyut_dagilimi_v5.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = ["# v5 boyut, biçim ve JPEG dağılımı (eğitimden önce)", "",
         "| bölme | sınıf | kaynak | n | kısa kenar 5/50/95 | MP ort. | <512 | uzantılar | JPEG kalite ort. (örnek) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for sp, lab, k, d in tab:
        L.append(f"| {sp} | {lab} | {k} | {d['n']} | {'/'.join(str(int(x)) for x in d['kisa_kenar_5_50_95'])} | "
                 f"{d['mp_ortanca']} | {d['kisa_lt512']:.2f} | {', '.join(f'{a}:{b}' for a, b in d['uzanti'].items())} | "
                 f"{d['jpeg_kalite_ortanca']} ({d['jpeg_orani_ornek']:.0%} JPEG) |")
    L += ["", "## Toplamlar", ""] + [f"- {k}: {v}" for k, v in out.items() if k.startswith(("TOPLAM", "EGITIM"))]
    (R5 / "boyut_dagilimi_v5.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "manifest"
    {"manifest": build_manifest, "sim": build_sim, "cache": build_cache, "boyut": boyut}[cmd]()
