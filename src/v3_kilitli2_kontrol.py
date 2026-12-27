"""Kilitli test 2 yapay klasörü: dosya kontrolleri (MODEL ÇALIŞTIRMAZ).

  python -m src.v3_kilitli2_kontrol            -> results/v3/kilitli2_yapay_kontrol.{json,md}
  python -m src.v3_kilitli2_kontrol --onizleme -> küçük önizleme sayfaları (yalnız göz kontrolü için, scratch klasörüne)
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from src.config import DATA_RAW, RESULTS

Image.MAX_IMAGE_PIXELS = None

K2 = DATA_RAW / "kilitli2"
GER, YAP = K2 / "gercek", K2 / "yapay"
CSV = RESULTS / "v3" / "kilitli2_eslesme.csv"
ISTEK = RESULTS / "v3" / "gemini_istekleri.md"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _gray(p, n):
    with Image.open(p) as im:
        im = ImageOps.exif_transpose(im).convert("L")
        return np.asarray(im.resize((n, n), Image.LANCZOS), dtype=np.float64)


def dhash(p):
    a = _gray_rect(p, 9, 8)
    return (a[:, 1:] > a[:, :-1]).flatten()


def _gray_rect(p, w, h):
    with Image.open(p) as im:
        im = ImageOps.exif_transpose(im).convert("L")
        return np.asarray(im.resize((w, h), Image.LANCZOS), dtype=np.float64)


def phash(p):
    a = _gray(p, 32)
    n = 32
    k = np.arange(n)
    D = np.cos(np.pi * (2 * k[None, :] + 1) * k[:, None] / (2 * n))  # DCT-II taban matrisi
    c = D @ a @ D.T
    low = c[:8, :8].flatten()
    return low > np.median(low[1:])


def ham(a, b):
    return int(np.count_nonzero(a != b))


def jpeg_segments(p):
    """JPEG APP segmentlerini (işaret, veri) olarak döndürür."""
    data = Path(p).read_bytes()
    out, i = [], 2
    if data[:2] != b"\xff\xd8":
        return out, data
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            break
        m = data[i + 1]
        if m in (0xD9, 0xDA):
            break
        L = int.from_bytes(data[i + 2:i + 4], "big")
        out.append((m, data[i + 4:i + 2 + L]))
        i += 2 + L
    return out, data


def meta(p):
    segs, data = jpeg_segments(p)
    with Image.open(p) as im:
        ex = im.getexif()
        w, h = im.size
        ori = ex.get(0x0112, 1)
        fmt = im.format
    if ori in (5, 6, 7, 8):
        w, h = h, w
    exif_tags = {k: str(v)[:80] for k, v in ex.items() if k not in (0x8769, 0x8825)}
    try:
        sub = {k: str(v)[:80] for k, v in ex.get_ifd(0x8769).items()}
    except Exception:  # noqa: BLE001
        sub = {}
    app11 = b"".join(d for m, d in segs if m == 0xEB)  # JUMBF / C2PA
    xmp = b"".join(d for m, d in segs if m == 0xE1 and d.startswith(b"http://ns.adobe.com/xap/1.0/"))
    blob = app11 + xmp
    low = blob.lower()
    return {
        "bicim": fmt,
        "genislik": w, "yukseklik": h, "mp": round(w * h / 1e6, 2),
        "exif_var": bool(exif_tags or sub),
        "exif_etiket_sayisi": len(exif_tags) + len(sub),
        "exif_marka": exif_tags.get(0x010F, ""), "exif_model": exif_tags.get(0x0110, ""),
        "exif_yazilim": exif_tags.get(0x0131, ""), "exif_tarih": exif_tags.get(0x0132, "") or sub.get(0x9003, ""),
        "c2pa_var": (b"c2pa" in low) or (b"jumb" in low and len(app11) > 0),
        "app11_bayt": len(app11),
        "xmp_var": len(xmp) > 0,
        "inputTo_var": b"inputto" in low or b"inputto" in data.lower(),
        "parentOf_var": b"parentof" in low,
        "ingredient_var": b"ingredient" in low,
        "trainedAlgorithmicMedia": b"trainedalgorithmicmedia" in low,
        "compositeWithTrained": b"compositewithtrainedalgorithmicmedia" in low,
        "google_izi": b"google" in low,
        "gemini_buyutme": b"resized by google generative ai" in low,  # C2PA eylemi: Gemini tarafında büyütme
        "c2pa_manifest_sayisi": app11.count(b"urn:c2pa:") // 2 or app11.count(b"urn:c2pa:"),
        "c2pa_eylemler": sorted(set(re.findall(rb"c2pa\.[a-z_]+(?:\.[a-z_]+)?", low)))[:12],
    }


def yon(w, h):
    r = w / h
    return "kare" if abs(r - 1) < 0.05 else ("yatay" if r > 1 else "dikey")


def istek_yonleri():
    out = {}
    for line in ISTEK.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d+)\.\s+`(IMG_[\d_]+\.jpg)`\s+—\s+(.*)$", line)
        if m:
            y = re.search(r"(yatay|dikey|kare) \((?:4:3|3:4|1:1)\)", m.group(3))
            y = y.group(1) if y else "?"
            out[int(m.group(1))] = (m.group(2), y)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--onizleme", default="", help="önizleme sayfalarının yazılacağı klasör")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
    sorun, uyari = [], []

    # 1) varlık / fazlalık / tekrar
    ger_files = sorted(p.name for p in GER.iterdir() if p.is_file())
    yap_files = sorted(p.name for p in YAP.iterdir() if p.is_file())
    csv_g = [r["gercek_dosya"] for r in rows]
    csv_y = [r["gemini_dosya"] for r in rows]
    if len(rows) != 52:
        sorun.append(f"CSV satır sayısı {len(rows)} (52 bekleniyordu)")
    if sorted(int(r["istek_no"]) for r in rows) != list(range(1, 53)):
        sorun.append("istek_no 1..52 tam ve tekil değil")
    for nm, lst in (("gercek_dosya", csv_g), ("gemini_dosya", csv_y)):
        d = sorted({x for x in lst if lst.count(x) > 1})
        if d:
            sorun.append(f"CSV'de {nm} tekrarı: {d}")
    eks_g = sorted(set(csv_g) - set(ger_files)); eks_y = sorted(set(csv_y) - set(yap_files))
    faz_g = sorted(set(ger_files) - set(csv_g)); faz_y = sorted(set(yap_files) - set(csv_y))
    for k, v in (("eksik gerçek", eks_g), ("eksik yapay", eks_y), ("CSV'de olmayan gerçek", faz_g),
                 ("CSV'de olmayan yapay", faz_y)):
        if v:
            sorun.append(f"{k}: {v}")

    # gerçek sabitleme ile karşılaştırma
    sab = json.load(open(RESULTS / "v3" / "kilitli2_gercek_sabitleme.json", encoding="utf-8"))
    sab_h = {d["dosya"]: d["sha256"] for d in sab["dosyalar"]}
    g_hash = {f: sha256(GER / f) for f in ger_files}
    deg = [f for f in ger_files if sab_h.get(f) != g_hash[f]]
    if deg or set(sab_h) != set(ger_files):
        sorun.append(f"gerçek sabitleme uyuşmuyor: {deg or sorted(set(sab_h) ^ set(ger_files))}")

    # 2) istek-yön uyumu ve CSV boyutları
    iy = istek_yonleri()
    if len(iy) != 52:
        sorun.append(f"istek dosyasından {len(iy)} istek okundu (52 bekleniyordu)")
    y_hash = {f: sha256(YAP / f) for f in yap_files}
    tablo = []
    for r in rows:
        no = int(r["istek_no"])
        f = r["gemini_dosya"]
        m = meta(YAP / f)
        ig, iyon = iy.get(no, ("?", "?"))
        if ig != r["gercek_dosya"]:
            sorun.append(f"{no}: CSV gerçek dosyası ({r['gercek_dosya']}) istek dosyasındakiyle ({ig}) aynı değil")
        gy = yon(m["genislik"], m["yukseklik"])
        if (m["genislik"], m["yukseklik"]) != (int(r["genislik"]), int(r["yukseklik"])):
            uyari.append(f"{no}: CSV boyutu {r['genislik']}x{r['yukseklik']}, dosya {m['genislik']}x{m['yukseklik']}")
        yon_ok = gy == iyon or gy == "kare"
        if gy != iyon:
            (uyari if gy == "kare" else sorun).append(
                f"{no}: istek {iyon}, görsel {gy} ({m['genislik']}x{m['yukseklik']})")
        if m["inputTo_var"]:
            sorun.append(f"{no}: {f} C2PA/XMP'de inputTo kaydı (yüklenmiş girdi görseli) var")
        tablo.append({"istek_no": no, "gercek_dosya": r["gercek_dosya"], "gemini_dosya": f,
                      "kayit_yolu_csv": r["kayit_yolu"], "istek_yon": iyon, "gorsel_yon": gy, "yon_uyumlu": yon_ok,
                      "sha256": y_hash[f], "not": r["not"], **m})

    # 3) kopya kontrolü: SHA-256 + dHash + pHash (yapay içi, gerçek içi bilgi, yapay-gerçek çapraz)
    hs = {}
    for f in yap_files:
        hs[("yapay", f)] = (dhash(YAP / f), phash(YAP / f))
    for f in ger_files:
        hs[("gercek", f)] = (dhash(GER / f), phash(GER / f))
    all_sha = {}
    for f, h in y_hash.items():
        all_sha.setdefault(h, []).append(("yapay", f))
    for f, h in g_hash.items():
        all_sha.setdefault(h, []).append(("gercek", f))
    sha_dup = [v for v in all_sha.values() if len(v) > 1]
    for v in sha_dup:
        sorun.append(f"SHA-256 aynı: {v}")
    keys = list(hs)
    yakin, en_yakin_capraz = [], []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a_, b_ = keys[i], keys[j]
            dd, pp = ham(hs[a_][0], hs[b_][0]), ham(hs[a_][1], hs[b_][1])
            if a_[0] != b_[0]:
                en_yakin_capraz.append((dd + pp, dd, pp, a_[1], b_[1]))
            if dd <= 6 or pp <= 6:
                yakin.append({"a": a_, "b": b_, "dhash": dd, "phash": pp})
    for y in yakin:
        if y["a"][0] != y["b"][0]:
            sorun.append(f"yapay-gerçek algısal çakışma: {y}")
        elif y["a"][0] == "yapay":
            sorun.append(f"yapay içinde algısal kopya: {y}")
    en_yakin_capraz.sort()

    # önceki setlerle SHA-256 (ilk kilitli set, v3 manifest)
    # data/raw altındaki tüm dosyalar (kilitli2 hariç): önce bayt boyutu, eşleşirse SHA-256
    boy = {}
    for f in yap_files:
        boy.setdefault((YAP / f).stat().st_size, []).append(f)
    onceki, taranan = {}, 0
    for p in DATA_RAW.rglob("*"):
        if not p.is_file() or K2 in p.parents:
            continue
        taranan += 1
        if p.stat().st_size in boy:
            onceki[sha256(p)] = str(p.relative_to(DATA_RAW))
    for f, h in y_hash.items():
        if h in onceki:
            sorun.append(f"yapay {f} önceki bir sette var: {onceki[h]}")

    # 4) boyut ile kayıt yolu ilişkisi
    from collections import Counter
    capraz = Counter((t["kayit_yolu_csv"], f"{t['genislik']}x{t['yukseklik']}", "EXIF" if t["exif_var"] else "EXIF yok")
                     for t in tablo)
    exif_yol = Counter((t["kayit_yolu_csv"], t["exif_var"]) for t in tablo)
    tutarsiz_yol = [t["istek_no"] for t in tablo if (t["kayit_yolu_csv"] == "telefon") != t["exif_var"]]
    if tutarsiz_yol:
        uyari.append(f"CSV kayıt yolu ile EXIF varlığı uyuşmayan satırlar: {tutarsiz_yol}")

    ger_boyut = []
    for d in sab["dosyalar"]:
        ger_boyut.append({"dosya": d["dosya"], "genislik": d["genislik"], "yukseklik": d["yukseklik"],
                          "model": d["model"]})

    rep = {"sorunlar": sorun, "uyarilar": uyari, "temiz": not sorun,
           "sayilar": {"gercek_klasor": len(ger_files), "yapay_klasor": len(yap_files), "csv": len(rows)},
           "kopya": {"sha_ayni": sha_dup, "algisal_yakin_esik6": yakin,
                     "en_yakin_yapay_gercek_5": en_yakin_capraz[:5],
                     "onceki_veri_taranan_dosya": taranan, "boyut_eslesip_sha_bakilan": len(onceki)},
           "kayit_yolu_boyut_exif": {" | ".join(k): v for k, v in sorted(capraz.items())},
           "kayit_yolu_exif": {f"{k[0]} / {'EXIF' if k[1] else 'EXIF yok'}": v for k, v in sorted(exif_yol.items())},
           "gercek_boyutlar": dict(Counter(f"{g['genislik']}x{g['yukseklik']}" for g in ger_boyut)),
           "tablo": tablo}
    json.dump(rep, open(RESULTS / "v3" / "kilitli2_yapay_kontrol.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, default=str)

    L = ["# Kilitli test 2 — yapay klasörü dosya kontrolü", "",
         "Model hiçbir kilitli görselde çalıştırılmadı. Betik: `python -m src.v3_kilitli2_kontrol`.", "",
         f"**Sonuç: {'TEMİZ' if not sorun else 'BAŞARISIZ — test çalıştırılmadı'}**", ""]
    L += ["## Sorunlar", ""] + ([f"- {x}" for x in sorun] or ["- yok"]) + [""]
    L += ["## Uyarılar", ""] + ([f"- {x}" for x in uyari] or ["- yok"]) + [""]
    L += ["## Kayıt yolu × boyut × EXIF", "", "| kayıt yolu | boyut | EXIF | n |", "|---|---|---|---|"]
    L += [f"| {k[0]} | {k[1]} | {k[2]} | {v} |" for k, v in sorted(capraz.items())] + [""]
    L += ["## Dosya tablosu", "",
          "| # | gemini dosyası | kayıt yolu | boyut | yön (istek/görsel) | EXIF | C2PA | inputTo | Gemini büyütme | not |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for t in tablo:
        L.append(f"| {t['istek_no']} | `{t['gemini_dosya']}` | {t['kayit_yolu_csv']} | {t['genislik']}x{t['yukseklik']} | "
                 f"{t['istek_yon']}/{t['gorsel_yon']} | {'var' if t['exif_var'] else 'yok'} | "
                 f"{'var' if t['c2pa_var'] else 'yok'} | {'**VAR**' if t['inputTo_var'] else 'yok'} | "
                 f"{'evet' if t['gemini_buyutme'] else 'hayır'} | {t['not']} |")
    (RESULTS / "v3" / "kilitli2_yapay_kontrol.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    if a.onizleme:
        od = Path(a.onizleme); od.mkdir(parents=True, exist_ok=True)
        T = 150
        for s in range(0, 52, 13):
            part = rows[s:s + 13]
            sheet = Image.new("RGB", (2 * T + 70, T * len(part)), "white")
            from PIL import ImageDraw
            dr = ImageDraw.Draw(sheet)
            for k, r in enumerate(part):
                for c, p in enumerate((GER / r["gercek_dosya"], YAP / r["gemini_dosya"])):
                    with Image.open(p) as im:
                        im = ImageOps.exif_transpose(im).convert("RGB")
                        im.thumbnail((T - 4, T - 4))
                    sheet.paste(im, (70 + c * T, k * T))
                dr.text((4, k * T + 4), r["istek_no"], fill="black")
            sheet.save(od / f"onizleme_{s // 13 + 1}.jpg", quality=80)

    print(json.dumps({k: rep[k] for k in ("sorunlar", "uyarilar", "temiz", "sayilar", "kayit_yolu_boyut_exif",
                                           "kayit_yolu_exif", "gercek_boyutlar")}, ensure_ascii=False, indent=1))
    print("en yakın yapay-gerçek (toplam, dhash, phash):", en_yakin_capraz[:5])
    sys.exit(0)


if __name__ == "__main__":
    main()
