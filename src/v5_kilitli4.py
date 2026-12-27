"""Kilitli test 4 hazırlığı: envanter, kopya/çakışma kontrolü, önizleme ve sabitleme. MODEL ÇALIŞTIRMAZ.

  python -m src.v5_kilitli4 envanter            -> results/v5/kilitli4_envanter.{csv,json,md}
  python -m src.v5_kilitli4 onizleme <klasör>   -> küçük önizleme sayfaları (yalnızca göz kontrolü / istek yazımı için;
                                                   proje DIŞI bir klasöre yazın, ör. scratchpad)
  python -m src.v5_kilitli4 sabitle             -> results/v5/kilitli4_sabitleme.json (varsa üzerine YAZMAZ, doğrular)
  python -m src.v5_kilitli4 sabitle --ek        -> yeni Drive linklerinden gelen dosyaları ayrı bir "ekler" partisi olarak ekler
                                                   (önceki kayıtlar değişmez; indirme: python -m src.v5_kilitli4_indir)

Klasör düzeni: data/raw/kilitli4/gercek/[<kişi>/]... ve data/raw/kilitli4/yapay/[<üretici ya da kişi>/]...
Sınıf klasörden alınır. Alt klasör adı "kişi/grup" bilgisi olarak kaydedilir.
Kurallar protokol_v5.md §9.1. Elle içerik kararları: results/v5/kilitli4_elle_kararlar.csv (dosya, karar, gerekce).
Karşılaştırma: kilitli 1/2/3, telefon setleri (dosyanın kendisinden) ve v5 manifestindeki BÜTÜN eğitim/kalibrasyon
dosyaları (önbellek kopyalarından; algısal özetler ölçekten büyük ölçüde bağımsızdır) + data/raw SHA-256.
"""
import csv
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pillow_heif
from PIL import Image, ImageOps

from src.config import DATA_PROCESSED, DATA_RAW, RESULTS
from src.v3_data import CACHE
from src.v3_kilitli2_kontrol import dhash, ham, phash, sha256
from src.v4_arkadas_envanter import EDIT_SW, dosya_bilgi

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = None
SET = DATA_RAW / "kilitli4"
R5 = RESULTS / "v5"
KARS = [DATA_RAW / "kilitli", DATA_RAW / "kilitli_yedek", DATA_RAW / "kilitli2", DATA_RAW / "arkadas_seti",
        DATA_RAW / "telefon", DATA_RAW / "telefon_yedek"]
IMG = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp"}
HDB = R5 / "kilitli4_karsilastirma_ozetleri.npz"


def dosyalar():
    out = []
    for sinif in ("gercek", "yapay"):
        root = SET / sinif
        for p in sorted(root.rglob("*")) if root.exists() else []:
            if p.is_file() and p.suffix.lower() in IMG:
                rel = p.relative_to(SET).as_posix()
                parts = p.relative_to(root).parts
                out.append((p, rel, sinif, parts[0] if len(parts) > 1 else ""))
    return out


def karsilastirma_ozetleri():
    """Önceki setler + v5 manifesti için (ad, dHash, pHash). Hesaplananlar diske yazılır (yeniden kullanım)."""
    if HDB.exists():
        z = np.load(HDB, allow_pickle=True)
        return list(z["ad"]), z["dh"], z["ph"]
    ad, dh, ph = [], [], []
    for root in KARS:
        for p in sorted(root.rglob("*")):
            if p.is_file() and p.suffix.lower() in IMG:
                try:
                    dh.append(dhash(p)); ph.append(phash(p)); ad.append(p.relative_to(DATA_RAW).as_posix())
                except Exception:  # noqa: BLE001
                    pass
    man = DATA_PROCESSED / "v5" / "manifest.csv"
    if man.exists():
        rows = list(csv.DictReader(open(man, encoding="utf-8")))
        for i, r in enumerate(rows):
            c = CACHE / f"{r['id']}.jpg"
            if c.exists():
                try:
                    dh.append(dhash(c)); ph.append(phash(c)); ad.append("v5:" + r["split"] + ":" + r["src"])
                except Exception:  # noqa: BLE001
                    pass
            if i % 2000 == 0:
                print("özet", i, "/", len(rows), flush=True)
    dh, ph = np.array(dh), np.array(ph)
    np.savez(HDB, ad=np.array(ad, dtype=object), dh=dh, ph=ph)
    return ad, dh, ph


def hamv(a, B):
    return (np.asarray(B) != np.asarray(a)[None, :]).sum(1)


def kimlik(p):
    """Kişi/telefon ayrımı için EXIF kimlik ipuçları. Seri numarası gibi kişisel değerler SAKLANMAZ; yalnızca kısa özetleri."""
    import hashlib
    out = {"seri_ozet": "", "uid_onek": "", "lens_model": ""}
    try:
        with Image.open(p) as im:
            ex = im.getexif()
            sub = ex.get_ifd(0x8769)
        ser = str(sub.get(0xA431, "") or "").strip()
        uid = str(sub.get(0xA420, "") or "").strip()
        out["seri_ozet"] = hashlib.sha256(ser.encode()).hexdigest()[:8] if ser else ""
        out["uid_onek"] = uid[:6]
        out["lens_model"] = str(sub.get(0xA434, "") or "")[:60]
    except Exception:  # noqa: BLE001
        pass
    return out



def ham_c2pa(p):
    """Dosyanın bütün baytlarında C2PA/metaveri izleri (PNG caBX, JPEG APP11, XMP). Kişisel değer saklanmaz."""
    b = Path(p).read_bytes().lower()
    return {"c2pa_ham": b"c2pa" in b, "inputTo_ham": b"inputto" in b, "ingredient_ham": b"ingredient" in b,
            "parentOf_ham": b"parentof" in b, "trained_ham": b"trainedalgorithmicmedia" in b,
            "openai_izi": b"openai" in b, "google_izi_ham": b"google" in b,
            "c2pa_eylem_ham": ",".join(sorted({x.decode() for x in __import__("re").findall(rb"c2pa\.(?:created|edited|opened|placed|converted|resized|color_adjustments|cropped|drawing|filtered|orientation|transcoded|repackaged|published)", b)}))}

ISTEK = R5 / "kilitli4_istekleri_olculu.md"
ORAN = {"3:4": 3 / 4, "9:16": 9 / 16, "4:3": 4 / 3}


def istek_tablosu():
    """kilitli4_istekleri_olculu.md -> {no: (üretici klasörü, oran)} (protokol_v5_ek2 §2)."""
    t = {}
    if ISTEK.exists():
        for l in open(ISTEK, encoding="utf-8"):
            m = re.match(r"^(\d+)\. \*\*\[(Gemini|ChatGPT)\]\*\* .* \((\d+:\d+)\) oranında olsun\.\s*$", l.strip())
            if m:
                t[int(m.group(1))] = (m.group(2).lower(), m.group(3))
    return t


def yapay_istek_kontrol(rows):
    """Yapaylar: dosya adındaki istek numarası, üretici klasörü, tekil kullanım ve oran (ek2 §3)."""
    tab = istek_tablosu()
    say = Counter()
    for r in rows:
        if r["sinif"] != "yapay":
            continue
        m = re.match(r"^(\d{1,2})(?!\d)", Path(r["dosya"]).name)
        r["istek_no"] = int(m.group(1)) if m else ""
        if m:
            say[(r["istek_no"])] += 1
    for r in rows:
        if r["sinif"] != "yapay":
            continue
        n, notlar, uyari = r["istek_no"], [], []
        if n == "" or n not in tab:
            notlar.append("istek numarası okunamadı/listede yok")
        else:
            ur, o = tab[n]
            r["istek_uretici"], r["istek_oran"] = ur, o
            if r["grup"].lower() != ur:
                notlar.append(f"istek {n} {ur} için; dosya {r['grup']} klasöründe")
            if say[n] > 1:
                notlar.append(f"istek {n} birden fazla dosyada")
            try:
                w, h = int(r["genislik"]), int(r["yukseklik"])
                yak = min(ORAN, key=lambda k: abs(w / h - ORAN[k]))
                r["oran_gercek"] = f"{w}x{h} (~{yak})" if abs(w / h - ORAN[yak]) < 0.03 else f"{w}x{h}"
                r["oran_uyumu"] = abs(w / h - ORAN[o]) < 0.03
                if not r["oran_uyumu"]:
                    uyari.append(f"oran istenenden farklı ({o} istendi)")
            except Exception:  # noqa: BLE001
                pass
        if not r.get("c2pa_var") and not r["okuma_hatasi"]:
            uyari.append("C2PA yok")
        r["istek_sorunu"] = "; ".join(notlar)
        r["uyari"] = "; ".join(uyari)
    eksik = sorted(set(tab) - set(say))
    return eksik


def envanter():
    fs = dosyalar()
    if not fs:
        print("data/raw/kilitli4 boş"); return
    rows = []
    for p, rel, sinif, grup in fs:
        try:
            d, hata = dosya_bilgi(p), ""
        except Exception as e:  # noqa: BLE001
            d, hata = {}, repr(e)[:120]
        for k in ("exif_marka", "exif_model", "exif_yazilim"):  # bazı Samsung dosyalarında alanlar \x00 ile doldurulmuş
            if isinstance(d.get(k), str):
                d[k] = d[k].replace("\x00", "").strip()
        r = {"dosya": rel, "sinif": sinif, "grup": grup, "sha256": sha256(p), "okuma_hatasi": hata, **d, **kimlik(p)}
        r.update(ham_c2pa(p))
        r["c2pa_var"] = bool(r.get("c2pa_var")) or r["c2pa_ham"]
        r["inputTo_var"] = bool(r.get("inputTo_var")) or r["inputTo_ham"]
        ad = p.name
        r["wa_adi"] = bool(re.search(r"-WA\d+|whatsapp", ad, re.I))
        r["ekran_adi"] = bool(re.search(r"screenshot|ekran|screen", ad, re.I))
        if not hata:
            r["_dh"], r["_ph"] = dhash(p), phash(p)
        rows.append(r)
        print(len(rows), "/", len(fs), end="\r", flush=True)
    print()
    by = defaultdict(list)
    for r in rows:
        by[r["sha256"]].append(r["dosya"])
    for r in rows:
        r["sha_kopya_ilki"] = by[r["sha256"]][0] if by[r["sha256"]][0] != r["dosya"] else ""
    ok = [r for r in rows if "_dh" in r]
    ilk = {}
    for i in range(len(ok)):
        for j in range(i + 1, len(ok)):
            dd, pp = ham(ok[i]["_dh"], ok[j]["_dh"]), ham(ok[i]["_ph"], ok[j]["_ph"])
            if (dd <= 6 or pp <= 6) and ok[i]["sha256"] != ok[j]["sha256"]:
                ilk.setdefault(ok[j]["dosya"], f"{ok[i]['dosya']} (d{dd}/p{pp})")
    for r in rows:
        r["algisal_kopya_ilki"] = ilk.get(r["dosya"], "")
    ger = [r for r in ok if r["sinif"] == "gercek"]
    for r in ok:
        if r["sinif"] == "yapay" and ger:
            u = [(ham(r["_dh"], g["_dh"]) + ham(r["_ph"], g["_ph"]), g["dosya"]) for g in ger]
            m = min(u)
            r["en_yakin_gercek"] = f"{m[1]} (d+p {m[0]})"
    ad, DH, PH = karsilastirma_ozetleri()
    DHa, PHa = np.array([np.asarray(x) for x in DH]), np.array([np.asarray(x) for x in PH])
    for r in ok:
        dd, pp = hamv(r["_dh"], DHa), hamv(r["_ph"], PHa)
        j = int(np.argmin(dd + pp))
        r["en_yakin_onceki"] = f"{ad[j]} (d{dd[j]}/p{pp[j]})"
        r["onceki_cakisma"] = ad[j] if (dd[j] <= 6 or pp[j] <= 6) else ""
    eksik_istek = yapay_istek_kontrol(rows)
    boy = {r.get("bayt") for r in rows}
    raw = {}
    for p in DATA_RAW.rglob("*"):
        if p.is_file() and SET not in p.parents and p.stat().st_size in boy:
            raw[sha256(p)] = p.relative_to(DATA_RAW).as_posix()
    elle = {}
    ep = R5 / "kilitli4_elle_kararlar.csv"
    if ep.exists():
        elle = {unicodedata.normalize("NFC", x["dosya"]): x for x in csv.DictReader(open(ep, encoding="utf-8"))}
    for r in rows:
        r["raw_sha_cakisma"] = raw.get(r["sha256"], "")
        n = []
        if r["okuma_hatasi"]:
            n.append("okunamadı")
        if r["sha_kopya_ilki"]:
            n.append(f"birebir kopya ({r['sha_kopya_ilki']})")
        elif r["algisal_kopya_ilki"]:
            n.append(f"algısal kopya ({r['algisal_kopya_ilki']})")
        if r.get("onceki_cakisma"):
            n.append(f"eğitim/kalibrasyon ya da önceki setle çakışma ({r['onceki_cakisma']})")
        if r["raw_sha_cakisma"]:
            n.append(f"data/raw içinde aynı dosya ({r['raw_sha_cakisma']})")
        if r["sinif"] == "yapay" and r.get("inputTo_var"):
            n.append("yapay: C2PA inputTo (girdi görselli üretim)")
        # protokol_v5_ek3: dosya adlarında istek numarası yok; istek eşleşmesi dışlama nedeni değil (yalnızca bilgi)
        # parentOf/ingredient: Gemini'nin kendi zinciri (oluşturma -> SynthID düzenlemesi); kilitli 2 Gemini'lerinde de var.
        # Girdi görselli üretimin işareti inputTo'dur (yukarıda). Bu yüzden parentOf dışlama nedeni değil.
        if r["sinif"] == "gercek":
            if r["ekran_adi"]:
                n.append("ekran görüntüsü (ad)")
            if r["wa_adi"]:
                n.append("WhatsApp (ad)")
            if not r.get("exif_model") and not r["okuma_hatasi"]:
                n.append("kamera EXIF'i yok")
            if r.get("trainedAlgorithmicMedia") or r.get("compositeWithTrained"):
                n.append("yapay zekâ düzenleme işareti (C2PA/XMP)")
            sw = r.get("exif_yazilim", "")
            if sw and EDIT_SW.search(sw):
                n.append(f"düzenleme yazılımı ({sw})")
        e = elle.get(unicodedata.normalize("NFC", r["dosya"]))
        if e and e["karar"] == "dışla":
            n.append("elle: " + e["gerekce"])
        r["dislama"] = "; ".join(n)
        r["dahil"] = not n
    # eğitimde görülmüş telefon modeli mi? (cihaz tablosu)
    ct = {}
    if (R5 / "cihaz_tablosu.csv").exists():
        from src.v5_data import canon
        ct = {x["cihaz"]: x["bolme"] for x in csv.DictReader(open(R5 / "cihaz_tablosu.csv", encoding="utf-8"))}
        for r in rows:
            if r["sinif"] == "gercek":
                c = canon(r.get("exif_marka", ""), r.get("exif_model", ""))
                r["cihaz"] = c
                r["cihaz_v5"] = {"train": "eğitimde görülmüş", "cal": "yalnızca kalibrasyonda"}.get(ct.get(c), "görülmemiş")
    for r in rows:  # kişi/telefon grubu: klasör + cihaz (+ seri özeti varsa)
        r["kisi_telefon"] = " | ".join(x for x in (r["grup"], r.get("cihaz") or r.get("exif_model") or "EXIF yok",
                                                    r.get("seri_ozet", "")) if x)
    cols = ["dosya", "sinif", "grup", "kisi_telefon", "dahil", "dislama", "cihaz", "cihaz_v5", "seri_ozet", "uid_onek",
            "lens_model", "iso", "sha256", "bicim", "genislik", "yukseklik",
            "mp", "bayt", "jpeg_kalite", "exif_marka", "exif_model", "exif_yazilim", "tarih", "c2pa_var", "inputTo_var",
            "trainedAlgorithmicMedia", "google_izi", "gemini_buyutme", "wa_adi", "ekran_adi", "istek_no", "istek_uretici", "istek_oran", "oran_gercek", "oran_uyumu",
            "istek_sorunu", "uyari", "c2pa_ham", "inputTo_ham", "ingredient_ham", "parentOf_ham", "trained_ham", "openai_izi", "google_izi_ham", "c2pa_eylem_ham", "en_yakin_gercek", "sha_kopya_ilki",
            "algisal_kopya_ilki", "en_yakin_onceki", "onceki_cakisma", "raw_sha_cakisma", "okuma_hatasi"]
    with open(R5 / "kilitli4_envanter.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    sebep = Counter(x.split(" (")[0] for r in rows for x in r["dislama"].split("; ") if x)
    oz = {"dosya": len(rows), "dahil_gercek": sum(r["dahil"] and r["sinif"] == "gercek" for r in rows),
          "dahil_yapay": sum(r["dahil"] and r["sinif"] == "yapay" for r in rows), "dislama_nedenleri": dict(sebep),
          "cihaz_dahil": dict(Counter(r.get("cihaz", "") for r in rows if r["dahil"] and r["sinif"] == "gercek")),
          "cihaz_v5_dahil": dict(Counter(r.get("cihaz_v5", "") for r in rows if r["dahil"] and r["sinif"] == "gercek")),
          "grup_dahil": dict(Counter(f"{r['sinif']} | {r['grup']}" for r in rows if r["dahil"])),
          "kisi_telefon_hepsi": dict(Counter(r.get("kisi_telefon", "") for r in rows if r["sinif"] == "gercek")),
          "kisi_telefon_dahil": dict(Counter(r.get("kisi_telefon", "") for r in rows if r["dahil"] and r["sinif"] == "gercek")),
          "karsilastirilan_ozet": len(ad),
          "yapay_uretici_dahil": dict(Counter(r["grup"] for r in rows if r["dahil"] and r["sinif"] == "yapay")),
          "yapay_eksik_istek_no": [n for n in eksik_istek if any(r["sinif"] == "yapay" for r in rows)],
          "yapay_oran_uyumsuz": sum(1 for r in rows if r["sinif"] == "yapay" and r.get("oran_uyumu") is False),
          "yapay_c2pa_yok": sum(1 for r in rows if r["sinif"] == "yapay" and "C2PA yok" in r.get("uyari", ""))}
    json.dump(oz, open(R5 / "kilitli4_envanter.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = ["# Kilitli test 4 envanteri (model çalıştırılmadı)", "", f"- Tarih: {datetime.now():%Y-%m-%d %H:%M}"] + \
        [f"- {k}: {v}" for k, v in oz.items()] + ["", "## Dışlananlar", ""] + \
        [f"- `{r['dosya']}`: {r['dislama']}" for r in rows if not r["dahil"]] +         ["", "## Yapay: uyarılar (dışlama değil)", ""] +         [f"- `{r['dosya']}`: {r['uyari']}" for r in rows if r["sinif"] == "yapay" and r.get("uyari")]
    (R5 / "kilitli4_envanter.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps(oz, ensure_ascii=False, indent=1))


def onizleme(od):
    from PIL import ImageDraw
    fs = dosyalar()
    od = Path(od); od.mkdir(parents=True, exist_ok=True)
    T, C = 200, 6
    for s in range(0, len(fs), 24):
        part = fs[s:s + 24]
        sh = Image.new("RGB", (C * T, ((len(part) + C - 1) // C) * (T + 16)), "white")
        dr = ImageDraw.Draw(sh)
        for k, (p, rel, sinif, grup) in enumerate(part):
            try:
                with Image.open(p) as im:
                    im.draft("RGB", (T * 2, T * 2))
                    im = ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((T - 4, T - 4))
                sh.paste(im, ((k % C) * T, (k // C) * (T + 16)))
            except Exception:  # noqa: BLE001
                pass
            dr.text(((k % C) * T + 2, (k // C) * (T + 16) + T - 2), f"{s + k} {sinif[0]}", fill="black")
        sh.save(od / f"sayfa_{s // 24 + 1:02d}.jpg", quality=80)
    with open(od / "indeks.txt", "w", encoding="utf-8") as f:
        for i, (_, rel, sinif, grup) in enumerate(fs):
            f.write(f"{i}\t{sinif}\t{grup}\t{rel}\n")
    print(len(fs), "dosya,", (len(fs) + 23) // 24, "sayfa ->", od)


def sabitle():
    out_p = R5 / "kilitli4_sabitleme.json"
    rows = list(csv.DictReader(open(R5 / "kilitli4_envanter.csv", encoding="utf-8")))
    if out_p.exists():
        j = json.load(open(out_p, encoding="utf-8"))
        tum = j["dosyalar"] + [d for e in j.get("ekler", []) for d in e["dosyalar"]]
        bad = [d["dosya"] for d in tum if sha256(SET / d["dosya"]) != d["sha256"]]
        print("sabitleme var; uyuşmayan:", bad or "yok")
        if bad or "--ek" not in sys.argv:
            sys.exit(1 if bad else 0)
        # yeni Drive linkleri: önceki kayıtlara DOKUNMADAN yalnızca yeni dahil dosyalar ayrı bir parti olarak eklenir
        eski = {d["dosya"] for d in tum}
        yeni = []
        for r in rows:
            if r["dahil"] == "True" and r["dosya"] not in eski:
                assert sha256(SET / r["dosya"]) == r["sha256"], r["dosya"]
                yeni.append({k: r.get(k, "") for k in ("dosya", "sha256", "sinif", "grup", "cihaz", "cihaz_v5", "exif_marka",
                                                       "exif_model", "genislik", "yukseklik", "bicim", "kisi_telefon", "istek_no")})
        if yeni:
            j.setdefault("ekler", []).append({"tarih": datetime.now().isoformat(timespec="seconds"),
                                              "envanter_csv_sha256": sha256(R5 / "kilitli4_envanter.csv"),
                                              "dosya_sayisi": len(yeni), "dosyalar": yeni})
            j["toplam_dosya"] = len(tum) + len(yeni)
            json.dump(j, open(out_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("ek parti:", len(yeni), "dosya"); sys.exit(0)
    out = []
    for r in rows:  # yeni linkler gelince: envanter yeniden çıkarılır, sabitleme v2 dosyasına yazılır (bkz. sabitle --ek)
        if r["dahil"] != "True":
            continue
        h = sha256(SET / r["dosya"])
        assert h == r["sha256"], r["dosya"]
        out.append({k: r[k] for k in ("dosya", "sha256", "sinif", "grup", "cihaz", "cihaz_v5", "exif_marka", "exif_model",
                                      "genislik", "yukseklik", "bicim", "kisi_telefon", "istek_no")})
    ep = R5 / "kilitli4_elle_kararlar.csv"
    j = {"tarih": datetime.now().isoformat(timespec="seconds"),
         "aciklama": "Kilitli test 4. Model bu sette hiç çalıştırılmadı.", "klasor": "data/raw/kilitli4",
         "dosya_sayisi": len(out), "sinif_sayilari": dict(Counter(d["sinif"] for d in out)),
         "envanter_csv_sha256": sha256(R5 / "kilitli4_envanter.csv"),
         "elle_kararlar_sha256": sha256(ep) if ep.exists() else "", "dosyalar": out}
    json.dump(j, open(out_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(out), "dosya sabitlendi", j["sinif_sayilari"])


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "envanter"
    if c == "envanter":
        envanter()
    elif c == "onizleme":
        onizleme(sys.argv[2])
    else:
        sabitle()
