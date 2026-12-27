"""3. aşama: Wikimedia Commons'tan orijinal, EXIF'li telefon fotoğrafları (gerçek sınıf) indirir.

  python -m src.v3_wikimedia list      -> results/v3/wikimedia_aday.csv (indirme yok)
  python -m src.v3_wikimedia download  -> data/raw/wikimedia/<cihaz>/..., results/v3/wikimedia_lisans.csv

Seçim kuralları (model çıktısına bakılmadan, yalnızca dosya bilgileriyle):
- "Taken with <telefon>" kategorileri (Samsung, Google Pixel, Xiaomi, Huawei, OnePlus, Oppo, Motorola, Nokia,
  Sony, Realme, Vivo, Honor, Apple/iPhone); kategori adında " in " olan (ay/yıl alt kategorisi) alınmaz.
- JPEG; EXIF Make, Model, DateTimeOriginal (>= 2018) var; en az 5 MP; EXIF piksel boyutu dosya boyutuyla aynı
  (kırpılmamış / yeniden boyutlandırılmamış); Software alanında düzenleme programı yok; en/boy oranı <= 2,2 (panorama değil).
- Lisans: CC0, kamu malı, CC BY, CC BY-SA.
- HARİÇ: kilitli test 2 telefonları (Xiaomi 2303CRA44A, 23117RA68G ve olası adları Redmi Note 12S,
  Redmi Note 13 Pro) ve kalibrasyonda kullanılan Samsung Galaxy A17.
- Piksel boyutu, o cihazda en az 2 farklı yükleyicide görülen bir boyut olmalı (kırpılmamış sensör çıktısı).
- Kategorilerden sabit tohumla 400'ü, her birinden ilk 50 dosya aday. Cihaz (EXIF Model) başına en çok 12,
  aynı yükleyiciden cihaz başına en çok 6 dosya; sabit tohumla rastgele.
- İndirilen dosyanın SHA-1'i Commons'taki değerle doğrulanır.
"""
import csv
import hashlib
import html
import json
import os
import random
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote

import requests

from src.config import DATA_RAW, RESULTS, SEED

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "deepfake-tespit-egitim/0.3 (academic student project; python-requests)"}
OUT = RESULTS / "v3"
DST = DATA_RAW / "wikimedia"
PREFIXES = ["Taken with Samsung Galaxy", "Taken with Google Pixel", "Taken with Xiaomi", "Taken with Redmi",
            "Taken with Poco", "Taken with Huawei", "Taken with OnePlus", "Taken with Oppo", "Taken with OPPO",
            "Taken with Motorola", "Taken with Nokia", "Taken with Sony Xperia", "Taken with Realme",
            "Taken with Vivo", "Taken with Honor", "Taken with Apple iPhone", "Taken with iPhone", "Taken with Nothing"]
EXCL = re.compile(r"(2303CRA44A|2303ERA42L|23117RA68G|Redmi Note 12S|Redmi Note 13 Pro|Galaxy A17|SM-A17)", re.I)
EDIT = re.compile(r"(photoshop|lightroom|snapseed|gimp|picsart|canva|vsco|facetune|meitu|darktable|rawtherapee|"
                  r"affinity|paint|pixelmator|luminar|capture one|dxo|polarr|photos? editor|instagram|hugin|ptgui|"
                  r"windows photo|picasa|acdsee|irfanview|xnview|digikam|shotwell|photoscape|faststone)", re.I)
LICENSE_OK = re.compile(r"^(cc0|public domain|pd|cc by(-sa)? \d(\.\d)?.*)$", re.I)
PER_MODEL, PER_USER, MIN_MP, MAX_RATIO = 12, 6, 5.0, 2.2
DELAY = 30  # orijinal dosyalar arasında bekleme (sn); Wikimedia orijinallere sıkı hız sınırı uyguluyor
N_CATS = 400  # kategoriler sabit tohumla rastgele örneklenir (hepsini taramak saatler sürer)
S = requests.Session()
S.headers.update(UA)


def api(**p):
    p.update(format="json", formatversion=2)
    for k in range(5):
        r = S.get(API, params=p, timeout=60)
        if r.status_code == 200:
            return r.json()
        time.sleep(5 * (k + 1))
    r.raise_for_status()


def categories():
    cats = {}
    for pre in PREFIXES:
        cont = {}
        while True:
            d = api(action="query", list="allcategories", acprefix=pre, aclimit=500, acprop="size", acmin=100, **cont)
            for c in d["query"]["allcategories"]:
                name = c["category"]
                if " in " not in name and not EXCL.search(name):
                    cats[name] = c["files"]
            if "continue" not in d:
                break
            cont = d["continue"]
    return cats


def meta(ii):
    cm = {m["name"]: m["value"] for m in ii.get("commonmetadata", []) if not isinstance(m["value"], (list, dict))}
    em = {k: v.get("value", "") for k, v in (ii.get("extmetadata") or {}).items()}
    strip = lambda s: html.unescape(re.sub(r"<[^>]+>", "", str(s))).strip()
    return {"make": str(cm.get("Make", "")).strip(), "model": str(cm.get("Model", "")).strip(),
            "software": str(cm.get("Software", "")).strip(), "tarih": str(cm.get("DateTimeOriginal", "")),
            "exif_w": cm.get("PixelXDimension", cm.get("ImageWidth", "")),
            "exif_h": cm.get("PixelYDimension", cm.get("ImageLength", "")),
            "lisans": strip(em.get("LicenseShortName", "")), "lisans_url": strip(em.get("LicenseUrl", "")),
            "yazar": strip(em.get("Artist", ""))[:200]}


def candidates(cat, limit=50):
    out, cont = [], {}
    while len(out) < limit:
        d = api(action="query", generator="categorymembers", gcmtitle=cat, gcmtype="file", gcmlimit=50,
                prop="imageinfo", iiprop="url|size|mime|sha1|user|extmetadata|commonmetadata", **cont)
        for pg in (d.get("query") or {}).get("pages", []):
            if "imageinfo" not in pg:
                continue
            ii = pg["imageinfo"][0]
            r = {"kategori": cat, "baslik": pg["title"], "url": ii["url"], "sayfa": ii.get("descriptionurl", ""),
                 "w": ii["width"], "h": ii["height"], "bayt": ii["size"], "mime": ii["mime"], "sha1": ii["sha1"],
                 "yukleyen": ii.get("user", "")}
            r.update(meta(ii))
            out.append(r)
        if "continue" not in d:
            break
        cont = d["continue"]
        time.sleep(0.5)
    return out


def reason(r):
    if r["mime"] != "image/jpeg":
        return "JPEG değil"
    if not r["make"] or not r["model"] or not r["tarih"]:
        return "EXIF eksik"
    if EXCL.search(r["model"]) or EXCL.search(r["make"] + " " + r["model"]):
        return "hariç tutulan cihaz"
    m = re.match(r"(\d{4})", r["tarih"])
    if not m or int(m.group(1)) < 2018:
        return "2018 öncesi"
    if r["w"] * r["h"] < MIN_MP * 1e6:
        return "5 MP altı"
    if max(r["w"], r["h"]) / min(r["w"], r["h"]) > MAX_RATIO:
        return "panorama"
    try:
        if {int(r["exif_w"]), int(r["exif_h"])} != {r["w"], r["h"]}:
            return "EXIF boyutu farklı"
    except (TypeError, ValueError):
        pass
    if EDIT.search(r["software"]):
        return "düzenleme yazılımı"
    if not LICENSE_OK.match(r["lisans"]):
        return "lisans"
    return ""


def list_cmd():
    """Kesintiye dayanıklı: her kategorinin sonucu hemen wikimedia_aday_parca.jsonl'e eklenir, tekrar çalışınca atlanır."""
    OUT.mkdir(parents=True, exist_ok=True)
    cats = categories()
    print(len(cats), "kategori bulundu;", end=" ")
    cats = dict(random.Random(SEED).sample(sorted(cats.items()), min(N_CATS, len(cats))))
    print(len(cats), "örneklendi", flush=True)
    part = OUT / "wikimedia_aday_parca.jsonl"
    done = {}
    if part.exists():
        for line in open(part, encoding="utf-8"):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue  # yarım kalmış son satır
            done[d["kategori"]] = d["satirlar"]
    for i, cat in enumerate(sorted(cats), 1):
        if cat in done:
            continue
        try:
            c = candidates("Category:" + cat)
        except Exception as e:  # noqa: BLE001
            print("HATA", cat, e, flush=True)
            continue
        for r in c:
            r["red"] = reason(r)
        with open(part, "a", encoding="utf-8") as f:
            f.write(json.dumps({"kategori": cat, "satirlar": c}, ensure_ascii=False) + "\n")
            f.flush(); os.fsync(f.fileno())
        done[cat] = c
        print(f"{i}/{len(cats)} {cat}: {len(c)} aday, {sum(not r['red'] for r in c)} uygun", flush=True)
    rows = [r for cat in sorted(cats) if cat in done for r in done[cat]]
    # aynı dosya birden çok kategoride olabilir
    seen, uniq = set(), []
    for r in rows:
        if r["sha1"] not in seen:
            seen.add(r["sha1"]); uniq.append(r)
    cols = list(uniq[0])
    with open(OUT / "wikimedia_aday.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(uniq)
    print(len(uniq), "tekil aday;", sum(not r["red"] for r in uniq), "uygun;",
          sum(c in done for c in cats), "/", len(cats), "kategori tamam")


def slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")[:60]


def select(rows):
    rng = random.Random(SEED)
    ok = [r for r in rows if not r["red"]]
    # Kırpılmış/yeniden boyutlandırılmış kopyaları elemek için: yalnızca o cihazda en az 2 farklı yükleyicide
    # görülen piksel boyutları ("doğal" sensör çıktısı) kabul edilir.
    users = {}
    for r in ok:
        key = (r["make"].split()[0].lower(), r["model"].lower(), tuple(sorted((r["w"], r["h"]))))
        users.setdefault(key, set()).add(r["yukleyen"])
    ok = [r for r in ok if len(users[(r["make"].split()[0].lower(), r["model"].lower(),
                                      tuple(sorted((r["w"], r["h"]))))]) >= 2]
    rng.shuffle(ok)
    by_model, by_user, sel = {}, {}, []
    for r in ok:
        dev = (r["make"].split()[0].lower(), r["model"].lower())
        if by_model.get(dev, 0) >= PER_MODEL or by_user.get((dev, r["yukleyen"]), 0) >= PER_USER:
            continue
        by_model[dev] = by_model.get(dev, 0) + 1
        by_user[(dev, r["yukleyen"])] = by_user.get((dev, r["yukleyen"]), 0) + 1
        sel.append(r)
    # v4: arkadaş setinin (kilitli test 3) telefon modelleri seçim SONRASINDA çıkarılır (diğer seçimler değişmez)
    hp = RESULTS / "v4" / "haric_cihazlar.json"
    if hp.exists():
        H = {re.sub(r"[^a-z0-9]", "", x.lower()) for x in json.load(open(hp, encoding="utf-8"))["modeller"]}
        n0 = len(sel)
        sel = [r for r in sel if not any(h and h in re.sub(r"[^a-z0-9]", "", (r["make"] + r["model"]).lower()) for h in H)]
        print("v4 hariç cihazlar:", n0 - len(sel), "dosya çıkarıldı", flush=True)
    return sel


def download_cmd():
    rows = list(csv.DictReader(open(OUT / "wikimedia_aday.csv", encoding="utf-8")))
    for r in rows:
        r["w"], r["h"] = int(r["w"]), int(r["h"])
    sel = select(rows)
    print(len(sel), "seçildi;", len({(r['make'], r['model']) for r in sel}), "cihaz", flush=True)
    lic_path = OUT / "wikimedia_lisans.csv"
    done = {}
    if lic_path.exists():
        done = {r["sha1"]: r for r in csv.DictReader(open(lic_path, encoding="utf-8"))}
    # kesintiden sonra: yarım (.part) dosyaları sil, kayıtlı dosyaların SHA-1'ini yeniden doğrula
    for q in DST.rglob("*.part") if DST.exists() else []:
        q.unlink(); print("yarım dosya silindi:", q.name, flush=True)
    for k in list(done):
        q = DATA_RAW / done[k]["dosya"]
        if not q.exists() or hashlib.sha1(q.read_bytes()).hexdigest() != k:
            print("bozuk/eksik, yeniden indirilecek:", done[k]["dosya"], flush=True)
            q.unlink(missing_ok=True); del done[k]
    known = {DATA_RAW / r["dosya"] for r in done.values()}
    for q in DST.rglob("*.jpg") if DST.exists() else []:
        if q not in known:  # kayda geçmeden kesilmiş dosya
            q.unlink(); print("kayıtsız dosya silindi:", q.name, flush=True)
    cols = ["dosya", "baslik", "sayfa", "url", "yazar", "lisans", "lisans_url", "make", "model", "tarih", "w", "h",
            "yukleyen", "sha1", "kategori"]
    t0, nbytes = time.time(), 0
    for i, r in enumerate(sel, 1):
        if r["sha1"] in done:
            continue
        ext = ".jpg"
        name = f"{slug(r['make'].split()[0] + '_' + r['model'])}/{r['sha1'][:16]}{ext}"
        p = DST / name
        p.parent.mkdir(parents=True, exist_ok=True)
        b = None
        for k in range(8):
            try:
                resp = S.get(r["url"].split("?")[0], timeout=120)
                if resp.status_code == 429:  # Wikimedia hız sınırı: Retry-After süresine uy
                    wait = int(resp.headers.get("retry-after", 600) or 600)
                    print(f"429, {wait} sn bekleniyor ({i}/{len(sel)})", flush=True)
                    time.sleep(wait + 5); continue
                resp.raise_for_status()
                b = resp.content
                break
            except Exception as e:  # noqa: BLE001
                print("tekrar", r["baslik"], e, flush=True); time.sleep(10 * (k + 1))
        if b is None:
            continue
        if hashlib.sha1(b).hexdigest() != r["sha1"]:
            print("SHA-1 uyuşmadı, atlandı:", r["baslik"], flush=True)
            continue
        tmp = p.with_suffix(".part")
        with open(tmp, "wb") as f:
            f.write(b); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, p)
        nbytes += len(b)
        row = {c: r.get(c, "") for c in cols}
        row["dosya"] = p.relative_to(DATA_RAW).as_posix()
        done[r["sha1"]] = row
        tmpc = lic_path.with_suffix(".tmp")  # her dosyadan sonra kayıt (atomik)
        with open(tmpc, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(done.values())
        os.replace(tmpc, lic_path)
        if i % 10 == 0:
            print(f"{i}/{len(sel)}  {nbytes / 1e6 / (time.time() - t0):.1f} MB/s", flush=True)
        time.sleep(DELAY)
    with open(lic_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(done.values())
    print("bitti:", len(done), "dosya")


if __name__ == "__main__":
    {"list": list_cmd, "download": download_cmd}[sys.argv[1]]()
