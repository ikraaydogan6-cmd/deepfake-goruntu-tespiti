"""Kilitli test 3 (arkadaş seti): envanter, kopya/çakışma kontrolü ve dışlama önerileri. MODEL ÇALIŞTIRMAZ.

  python -m src.v4_arkadas_envanter                 -> results/v4/kilitli3_envanter.{csv,json,md}
  python -m src.v4_arkadas_envanter --onizleme DIR  -> küçük önizleme sayfaları (yalnız göz kontrolü, proje dışı klasöre)

Kurallar protokol_ek4.md §3.1'den alınır. Dışlama gerekçeleri dosya başına yazılır; elle verilen içerik kararları
results/v4/kilitli3_elle_kararlar.csv dosyasından okunur (dosya, karar, gerekce).
"""
import argparse
import csv
import json
import re
import unicodedata
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pillow_heif
from PIL import Image, ImageOps

from src.config import DATA_RAW, RESULTS
from src.v3_kilitli2_kontrol import dhash, ham, meta, phash, sha256

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = None

SET = DATA_RAW / "arkadas_seti"
OUT = RESULTS / "v4"
KARS = [DATA_RAW / "kilitli", DATA_RAW / "kilitli_yedek", DATA_RAW / "kilitli2", DATA_RAW / "telefon",
        DATA_RAW / "telefon_yedek"]
IMG = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp"}
EDIT_SW = re.compile(r"photoshop|lightroom|snapseed|gimp|picsart|canva|facetune|vsco|meitu|remini|faceapp|"
                     r"pixlr|polarr|airbrush|beautycam|b612|snow|ulike|capcut|instagram|editor", re.I)
# IJG standart parlaklık tablosu (kalite tahmini için)
STD_L = np.array([16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56,
                  14, 17, 22, 29, 51, 87, 80, 62, 18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92,
                  49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99], float)


def jpeg_kalite(im):
    q = getattr(im, "quantization", None)
    if not q or 0 not in q:
        return None
    t = np.array(q[0], float)
    s = np.median(t * 100 / STD_L)  # IJG ölçek yüzdesi
    return int(round((200 - s) / 2)) if s <= 100 else int(round(5000 / s))


def dosya_bilgi(p):
    m = meta(p)
    with Image.open(p) as im:
        kal = jpeg_kalite(im) if im.format == "JPEG" else None
        ex = im.getexif()
        try:
            sub = ex.get_ifd(0x8769)
        except Exception:  # noqa: BLE001
            sub = {}
        iso = sub.get(0x8827)
        lens = str(sub.get(0xA434, ""))[:60]
        dto = str(sub.get(0x9003, "") or ex.get(0x0132, ""))
    b = p.stat().st_size
    return {**{k: m[k] for k in ("bicim", "genislik", "yukseklik", "mp", "exif_var", "exif_etiket_sayisi",
                                 "exif_marka", "exif_model", "exif_yazilim", "c2pa_var", "inputTo_var",
                                 "trainedAlgorithmicMedia", "compositeWithTrained", "google_izi",
                                 "gemini_buyutme", "c2pa_eylemler")},
            "tarih": dto, "iso": str(iso or ""), "lens": lens, "jpeg_kalite": kal, "bayt": b,
            "bayt_piksel": round(b / max(1, m["genislik"] * m["yukseklik"]), 3)}


def siniflandir(rel, d):
    """Dosya adı / klasör / metaveriden ham etiketler (karar değil, gözlem)."""
    ad = Path(rel).name
    ust = rel.split("/")[0] if "/" in rel else "(kök)"
    yapay_ipucu = []
    if re.search(r"gemini_generated|chatgpt|dall|midjourney|_ai_|aifoti", rel, re.I):
        yapay_ipucu.append("ad/klasör")
    if d["trainedAlgorithmicMedia"] or d["compositeWithTrained"]:
        yapay_ipucu.append("C2PA yapay")
    wa = bool(re.search(r"-WA\d+|whatsapp", ad, re.I))
    ekran = bool(re.search(r"screenshot|ekran|screen", ad, re.I))
    return {"ust_klasor": ust, "yapay_ipucu": "+".join(yapay_ipucu), "wa_adi": wa, "ekran_adi": ekran}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--onizleme", default="")
    a = ap.parse_args()
    files = sorted(p for p in SET.rglob("*") if p.is_file() and p.suffix.lower() in IMG)
    diger = sorted(p for p in SET.rglob("*") if p.is_file() and p.suffix.lower() not in IMG)
    man = json.load(open(OUT / "arkadas_indirme_manifest.json", encoding="utf-8"))
    rows = []
    for p in files:
        rel = str(p.relative_to(SET)).replace("\\", "/")
        try:
            d = dosya_bilgi(p)
            hata = ""
        except Exception as e:  # noqa: BLE001
            d, hata = {}, repr(e)[:120]
        r = {"dosya": rel, "sha256": sha256(p), "okuma_hatasi": hata, **d, **siniflandir(rel, d or {
            "trainedAlgorithmicMedia": False, "compositeWithTrained": False})}
        if not hata:
            r["_dh"], r["_ph"] = dhash(p), phash(p)
        rows.append(r)
        print(len(rows), "/", len(files), end="\r", flush=True)
    print()

    # --- kopyalar: set içi SHA ve algısal
    by_sha = defaultdict(list)
    for r in rows:
        by_sha[r["sha256"]].append(r["dosya"])
    for r in rows:
        r["sha_kopya_ilki"] = by_sha[r["sha256"]][0] if by_sha[r["sha256"]][0] != r["dosya"] else ""
    ok = [r for r in rows if "_dh" in r]
    yakin = []
    for i in range(len(ok)):
        for j in range(i + 1, len(ok)):
            dd, pp = ham(ok[i]["_dh"], ok[j]["_dh"]), ham(ok[i]["_ph"], ok[j]["_ph"])
            if (dd <= 6 or pp <= 6) and ok[i]["sha256"] != ok[j]["sha256"]:
                yakin.append((ok[i]["dosya"], ok[j]["dosya"], dd, pp))
    ilk_yakin = {}
    for x, y, dd, pp in yakin:  # sıralı listede ilk görülen tutulur
        ilk_yakin.setdefault(y, (x, dd, pp))
    for r in rows:
        v = ilk_yakin.get(r["dosya"])
        r["algisal_kopya_ilki"] = f"{v[0]} (d{v[1]}/p{v[2]})" if v else ""

    # --- diğer setlerle algısal çakışma (kilitli 1/2, telefon)
    kar = []
    for root in KARS:
        for p in sorted(root.rglob("*")):
            if p.is_file() and p.suffix.lower() in IMG:
                try:
                    kar.append((str(p.relative_to(DATA_RAW)).replace("\\", "/"), dhash(p), phash(p)))
                except Exception:  # noqa: BLE001
                    pass
    for r in ok:
        best = min(((ham(r["_dh"], k[1]) + ham(r["_ph"], k[2]), ham(r["_dh"], k[1]), ham(r["_ph"], k[2]), k[0])
                    for k in kar), default=None)
        r["en_yakin_onceki"] = f"{best[3]} (d{best[1]}/p{best[2]})" if best else ""
        r["onceki_set_cakisma"] = f"{best[3]}" if best and (best[1] <= 6 or best[2] <= 6) else ""

    # --- data/raw tamamıyla SHA-256 (boyut eşleşmesiyle)
    boy = defaultdict(list)
    for r in rows:
        boy[r["bayt"] if "bayt" in r else -1].append(r)
    taranan, raw_sha = 0, {}
    for p in DATA_RAW.rglob("*"):
        if not p.is_file() or SET in p.parents:
            continue
        taranan += 1
        s = p.stat().st_size
        if s in boy:
            raw_sha[sha256(p)] = str(p.relative_to(DATA_RAW)).replace("\\", "/")
    for r in rows:
        r["raw_sha_cakisma"] = raw_sha.get(r["sha256"], "")

    # --- kilitli test 2 ile aynı etkinlik (aynı Xiaomi modelleri ve 2026:11:01 tarihi)
    for r in rows:
        r["kilitli2_etkinlik"] = (r.get("exif_model", "") in ("2303CRA44A", "23117RA68G")
                                  and str(r.get("tarih", "")).startswith("2026:11:01"))

    # --- elle içerik kararları (önizleme incelemesinden)
    elle = {}
    ep = OUT / "kilitli3_elle_kararlar.csv"
    if ep.exists():
        elle = {unicodedata.normalize("NFC", x["dosya"]): x for x in csv.DictReader(open(ep, encoding="utf-8"))}

    # --- karar
    for r in rows:
        ned = []
        if r["okuma_hatasi"]:
            ned.append("okunamadı")
        if r["sha_kopya_ilki"]:
            ned.append(f"birebir kopya ({r['sha_kopya_ilki']})")
        elif r["algisal_kopya_ilki"]:
            ned.append(f"algısal kopya ({r['algisal_kopya_ilki']})")
        if r.get("onceki_set_cakisma"):
            ned.append(f"önceki setle çakışma ({r['onceki_set_cakisma']})")
        if r["raw_sha_cakisma"]:
            ned.append(f"data/raw içinde aynı dosya ({r['raw_sha_cakisma']})")
        sinif = "yapay" if r["yapay_ipucu"] else "gercek"
        e = elle.get(unicodedata.normalize("NFC", r["dosya"]))  # Drive adları NFD (ü = u + ¨) olabilir
        if e and e.get("sinif"):
            sinif = e["sinif"]
        r["sinif"] = sinif
        if sinif == "yapay" and r.get("inputTo_var"):
            ned.append("yapay: inputTo kaydı")
        if r["ekran_adi"]:
            ned.append("ekran görüntüsü (ad)")
        if r["wa_adi"]:
            ned.append("WhatsApp (ad)")
        sw = r.get("exif_yazilim", "")
        if sw and EDIT_SW.search(sw):
            ned.append(f"düzenleme yazılımı ({sw})")
        if sinif == "gercek" and not r.get("exif_model") and not r["okuma_hatasi"]:
            ned.append("gerçek ama kamera EXIF'i yok (yeniden kaydedilmiş/sıkıştırılmış olabilir)")
        if e and e["karar"] == "dışla":
            ned.append("elle: " + e["gerekce"].replace(";", ",").replace(" (", " - ").replace(")", ""))
        r["dislama"] = "; ".join(ned)
        r["dahil"] = not ned

    cols = ["dosya", "ust_klasor", "sinif", "dahil", "dislama", "sha256", "bicim", "genislik", "yukseklik", "mp", "bayt",
            "bayt_piksel", "jpeg_kalite", "exif_var", "exif_etiket_sayisi", "exif_marka", "exif_model", "exif_yazilim",
            "tarih", "iso", "lens", "c2pa_var", "inputTo_var", "trainedAlgorithmicMedia", "google_izi",
            "gemini_buyutme", "yapay_ipucu", "wa_adi", "ekran_adi", "sha_kopya_ilki", "algisal_kopya_ilki",
            "en_yakin_onceki", "onceki_set_cakisma", "raw_sha_cakisma", "kilitli2_etkinlik", "okuma_hatasi"]
    with open(OUT / "kilitli3_envanter.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)

    cihaz = Counter((r["sinif"], f"{r.get('exif_marka', '')} {r.get('exif_model', '')}".strip() or "(EXIF yok)")
                    for r in rows)
    cihaz_dahil = Counter((r["sinif"], f"{r.get('exif_marka', '')} {r.get('exif_model', '')}".strip() or "(EXIF yok)")
                          for r in rows if r["dahil"])
    klasor = Counter((r["ust_klasor"], r["sinif"], r["dahil"]) for r in rows)
    sebep = Counter(x.split(" (")[0].split(":")[0] for r in rows for x in r["dislama"].split("; ") if x)
    ozet = {"drive_listesi": len(man), "indirilen_ok": sum(m["ok"] for m in man), "goruntu_dosyasi": len(files),
            "goruntu_disi": [str(p.relative_to(SET)) for p in diger], "dahil": sum(r["dahil"] for r in rows),
            "dahil_gercek": sum(r["dahil"] and r["sinif"] == "gercek" for r in rows),
            "dahil_yapay": sum(r["dahil"] and r["sinif"] == "yapay" for r in rows),
            "dislama_nedenleri": dict(sebep), "cihazlar_tum": {f"{k[0]} | {k[1]}": v for k, v in sorted(cihaz.items())},
            "cihazlar_dahil": {f"{k[0]} | {k[1]}": v for k, v in sorted(cihaz_dahil.items())},
            "klasor_sinif_dahil": {f"{k[0]} | {k[1]} | {'dahil' if k[2] else 'dışarıda'}": v
                                   for k, v in sorted(klasor.items())},
            "kilitli2_etkinlik": sum(r["kilitli2_etkinlik"] for r in rows),
            "set_ici_algisal_cift": len(yakin), "data_raw_taranan": taranan,
            "onceki_set_dosya": len(kar)}
    json.dump(ozet, open(OUT / "kilitli3_envanter.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(ozet, ensure_ascii=False, indent=1))

    if a.onizleme:
        from PIL import ImageDraw
        od = Path(a.onizleme); od.mkdir(parents=True, exist_ok=True)
        T, C = 160, 10
        for s in range(0, len(rows), 60):
            part = rows[s:s + 60]
            sh = Image.new("RGB", (C * T, ((len(part) + C - 1) // C) * (T + 14)), "white")
            dr = ImageDraw.Draw(sh)
            for k, r in enumerate(part):
                try:
                    with Image.open(SET / r["dosya"]) as im:
                        im = ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((T - 4, T - 4))
                    sh.paste(im, ((k % C) * T, (k // C) * (T + 14)))
                except Exception:  # noqa: BLE001
                    pass
                dr.text(((k % C) * T + 2, (k // C) * (T + 14) + T - 2), str(s + k), fill="black")
            sh.save(od / f"sayfa_{s // 60 + 1:02d}.jpg", quality=80)
        with open(od / "indeks.txt", "w", encoding="utf-8") as f:
            for i, r in enumerate(rows):
                f.write(f"{i}\t{r['dosya']}\n")
    sys.exit(0)


if __name__ == "__main__":
    main()
