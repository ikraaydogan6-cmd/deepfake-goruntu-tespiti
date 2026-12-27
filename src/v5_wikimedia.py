"""5. aşama: Wikimedia Commons'tan GÜNÜMÜZ telefonlarıyla (2022+) çekilmiş özgün, EXIF'li fotoğraflar (gerçek sınıf).

  python -m src.v5_wikimedia list      -> results/v5/wikimedia_v5_aday.jsonl (yalnızca API; indirme yok)
  python -m src.v5_wikimedia download  -> data/raw/wikimedia_v5/<cihaz>/..., results/v5/wikimedia_v5_lisans.csv

Seçim kuralları (model çıktısına ve görüntü içeriğine bakılmadan, yalnızca dosya bilgileriyle):
- v3 kuralları aynen (src/v3_wikimedia.reason): JPEG, EXIF Make/Model/Tarih, >= 5 MP, kırpılmamış (EXIF boyutu =
  dosya boyutu), düzenleme yazılımı yok, panorama değil, CC0/PD/CC BY/CC BY-SA lisansı.
- Ek: çekim tarihi >= 2022 ve cihaz "günümüz telefonu" listesinde (ONCELIK = kullanıcının saydığı aileler: iPhone 13-17,
  Galaxy S22+ ve A53+, Pixel 6+, yeni Xiaomi/Redmi/POCO/OPPO/vivo; DIGER = 2022+ çekimli diğer telefonlar).
- Piksel boyutu o cihazda en az 2 farklı yükleyicide görülmeli (v3 kuralı).
- Cihaz başına en çok 24 (öncelikli) / 10 (diğer), aynı yükleyiciden cihaz başına en çok 6.
- İNDİRME SIRASI cihazlar arasında döngüseldir (her turda her cihazdan 1 dosya; cihaz sırası sabit tohumla karışık).
  Böylece veri dondurma anında ne inmişse cihazlara dengeli dağılmış olur.
- 429 gelirse Retry-After kadar beklenir; her dosyadan sonra kayıt atomik yazılır; tekrar çalıştırınca kaldığı yerden sürer.
- Önceden indirilmiş Wikimedia dosyaları (v3/v4, results/v3/wikimedia_lisans.csv) yeniden indirilmez.
"""
import csv
import hashlib
import json
import os
import random
import re
import sys
import time

from src.config import DATA_RAW, RESULTS, SEED
import src.v3_wikimedia as v3w
from src.v3_wikimedia import PREFIXES, S, candidates, reason, slug

OUT = RESULTS / "v5"
DST = DATA_RAW / "wikimedia_v5"
EXTRA_PREFIXES = ["Taken with POCO", "Taken with vivo", "Taken with Samsung SM-", "Taken with Apple iPhone 1",
                  "Taken with Google Pixel", "Taken with Xiaomi 1", "Taken with Xiaomi Redmi", "Taken with OPPO Find",
                  "Taken with OPPO Reno", "Taken with Vivo X", "Taken with vivo X", "Taken with Vivo V"]

# Kullanıcının saydığı aileler (2022 ve sonrası çıkan modeller). EXIF model adı ya da kategori adı üzerinde aranır.
ONCELIK = re.compile(
    r"(iphone\s*1[3-7]|"                                   # iPhone 13-17 (13 Eylül 2021, 2022'de yaygın)
    r"galaxy\s*s2[2-9]|sm-s9[0-3]\d|"                       # Galaxy S22-S25 (SM-S90x/S91x/S92x/S93x)
    r"galaxy\s*a5[3-9]|sm-a5[3-7]\d|"                       # Galaxy A53-A57
    r"pixel\s*([6-9]|10)|"                                  # Pixel 6+
    r"xiaomi\s*1[2-7]|redmi\s*note\s*1[1-5]|redmi\s*1[2-5]|poco\s*[fxm][4-7]|"
    r"\b2[2-6][01]\d{2,}[a-z0-9]*\b|"                       # Xiaomi YYMM model kodları (22xx-26xx)
    r"oppo\s*(find\s*x[5-9]|reno\s*?([89]|1[0-4])|a[5-9]\d)|cph2[3-9]\d\d|"
    r"vivo\s*(x[89]\d|x1\d\d|v2[5-9]|v[34]\d|y[0-9]{2,3})|\bv2[2-5]\d\d)", re.I)
TARIH_MIN = 2022
PER_MODEL = {"oncelik": 24, "diger": 10}
PER_USER = 6
DELAY = 20


def api(**p):
    """v3 api() + 429'da Retry-After kadar bekleme (Commons API de hız sınırı uyguluyor)."""
    p.update(format="json", formatversion=2)
    for k in range(30):
        try:
            r = S.get(v3w.API, params=p, timeout=60)
        except Exception:  # noqa: BLE001
            time.sleep(30); continue
        if r.status_code == 200:
            time.sleep(1.0)
            return r.json()
        wait = int(r.headers.get("retry-after", 60) or 60) if r.status_code == 429 else 10 * (k + 1)
        print(f"API {r.status_code}, {wait} sn bekleniyor", flush=True)
        time.sleep(wait + 2)
    r.raise_for_status()


v3w.api = api  # candidates() da bu sürümü kullansın


def tier(r):
    s = f"{r['make']} {r['model']} {r.get('kategori', '')}"
    return "oncelik" if ONCELIK.search(s) else "diger"


def list_cmd():
    """Öncelikli kategorileri bul, her birinden en çok 250 dosya bilgisini al (yalnız API). Kesintiye dayanıklı."""
    OUT.mkdir(parents=True, exist_ok=True)
    part = OUT / "wikimedia_v5_aday.jsonl"
    done = set()
    if part.exists():
        for line in open(part, encoding="utf-8"):
            try:
                done.add(json.loads(line)["kategori"])
            except json.JSONDecodeError:
                pass
    cats = {}
    for pre in PREFIXES + EXTRA_PREFIXES:
        cont = {}
        while True:
            d = api(action="query", list="allcategories", acprefix=pre, aclimit=500, acprop="size", acmin=30, **cont)
            for c in d["query"]["allcategories"]:
                n = c["category"]
                if " in " not in n and ONCELIK.search(n):
                    cats[n] = c["files"]
            if "continue" not in d:
                break
            cont = d["continue"]
    cats = sorted(cats)
    print(len(cats), "öncelikli kategori", flush=True)
    for i, cat in enumerate(cats, 1):
        if cat in done:
            continue
        try:
            c = candidates("Category:" + cat, limit=250)
        except Exception as e:  # noqa: BLE001
            print("HATA", cat, e, flush=True)
            continue
        for r in c:
            r["red"] = reason(r)
        with open(part, "a", encoding="utf-8") as f:
            f.write(json.dumps({"kategori": cat, "satirlar": c}, ensure_ascii=False) + "\n")
            f.flush(); os.fsync(f.fileno())
        print(f"{i}/{len(cats)} {cat}: {len(c)} aday, {sum(not r['red'] for r in c)} uygun", flush=True)
    print("liste bitti")


def all_candidates():
    rows = []
    p = OUT / "wikimedia_v5_aday.jsonl"
    if p.exists():
        for line in open(p, encoding="utf-8"):
            try:
                rows += json.loads(line)["satirlar"]
            except json.JSONDecodeError:
                pass
    # v3 aday listesi (400 kategori x 50 dosya): öncelikli olmayan 2022+ cihazlar buradan gelir
    for r in csv.DictReader(open(RESULTS / "v3" / "wikimedia_aday.csv", encoding="utf-8")):
        r["w"], r["h"] = int(r["w"]), int(r["h"])
        rows.append(r)
    seen, uniq = set(), []
    for r in rows:
        if r["sha1"] not in seen:
            seen.add(r["sha1"]); uniq.append(r)
    return uniq


def select(rows):
    rng = random.Random(SEED + 5)
    old = {r["sha1"] for r in csv.DictReader(open(RESULTS / "v3" / "wikimedia_lisans.csv", encoding="utf-8"))}
    ok = [r for r in rows if not r["red"] and int(str(r["tarih"])[:4] or 0) >= TARIH_MIN and r["sha1"] not in old]
    users = {}
    dev = lambda r: (r["make"].split()[0].lower(), r["model"].lower())
    for r in ok:
        users.setdefault((*dev(r), tuple(sorted((r["w"], r["h"])))), set()).add(r["yukleyen"])
    ok = [r for r in ok if len(users[(*dev(r), tuple(sorted((r["w"], r["h"]))))]) >= 2]
    rng.shuffle(ok)
    by_model, by_user, per = {}, {}, {}
    for r in ok:
        d, t = dev(r), tier(r)
        if by_model.get(d, 0) >= PER_MODEL[t] or by_user.get((d, r["yukleyen"]), 0) >= PER_USER:
            continue
        by_model[d] = by_model.get(d, 0) + 1
        by_user[(d, r["yukleyen"])] = by_user.get((d, r["yukleyen"]), 0) + 1
        r["tier"] = t
        per.setdefault(d, []).append(r)
    # döngüsel sıra: her turda her cihazdan bir dosya (öncelikli cihazlar her turda, diğerleri ilk 10 turda)
    devs = sorted(per); rng.shuffle(devs)
    order = []
    for k in range(max(PER_MODEL.values())):
        for d in devs:
            if k < len(per[d]):
                order.append(per[d][k])
    return order


def download_cmd():
    OUT.mkdir(parents=True, exist_ok=True)
    sel = select(all_candidates())
    n_dev = len({(r["make"], r["model"]) for r in sel})
    print(len(sel), "seçildi;", n_dev, "cihaz;", sum(r["tier"] == "oncelik" for r in sel), "öncelikli", flush=True)
    with open(OUT / "wikimedia_v5_secim.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["sira", "sha1", "make", "model", "tier", "tarih", "yukleyen", "lisans"])
        for i, r in enumerate(sel):
            w.writerow([i, r["sha1"], r["make"], r["model"], r["tier"], r["tarih"], r["yukleyen"], r["lisans"]])
    lic = OUT / "wikimedia_v5_lisans.csv"
    cols = ["dosya", "baslik", "sayfa", "url", "yazar", "lisans", "lisans_url", "make", "model", "tarih", "w", "h",
            "yukleyen", "sha1", "kategori", "tier", "sira"]
    done = {r["sha1"]: r for r in csv.DictReader(open(lic, encoding="utf-8"))} if lic.exists() else {}
    for q in DST.rglob("*.part") if DST.exists() else []:
        q.unlink()
    for k in list(done):
        q = DATA_RAW / done[k]["dosya"]
        if not q.exists():
            del done[k]
    known = {(DATA_RAW / r["dosya"]).resolve() for r in done.values()}
    for q in DST.rglob("*.jpg") if DST.exists() else []:
        if q.resolve() not in known:
            q.unlink(); print("kayıtsız dosya silindi:", q.name, flush=True)
    for i, r in enumerate(sel):
        if r["sha1"] in done:
            continue
        p = DST / f"{slug(r['make'].split()[0] + '_' + r['model'])}/{r['sha1'][:16]}.jpg"
        p.parent.mkdir(parents=True, exist_ok=True)
        b = None
        for k in range(10):
            try:
                resp = S.get(r["url"].split("?")[0], timeout=120)
                if resp.status_code == 429:
                    wait = int(resp.headers.get("retry-after", 600) or 600)
                    print(f"429, {wait} sn bekleniyor ({len(done)} inmiş, sıra {i})", flush=True)
                    time.sleep(wait + 5); continue
                if resp.status_code == 404:
                    break
                resp.raise_for_status()
                b = resp.content
                break
            except Exception as e:  # noqa: BLE001
                print("tekrar", r["baslik"], str(e)[:100], flush=True); time.sleep(15 * (k + 1))
        if b is None or hashlib.sha1(b).hexdigest() != r["sha1"]:
            print("atlandı:", r["baslik"], flush=True)
            continue
        tmp = p.with_suffix(".part")
        with open(tmp, "wb") as f:
            f.write(b); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, p)
        row = {c: r.get(c, "") for c in cols}
        row["dosya"] = p.relative_to(DATA_RAW).as_posix(); row["sira"] = i
        done[r["sha1"]] = row
        tmpc = lic.with_suffix(".tmp")
        with open(tmpc, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(done.values())
        os.replace(tmpc, lic)
        if len(done) % 10 == 0:
            print(f"{len(done)} inmiş (sıra {i}/{len(sel)})", flush=True)
        if (OUT / "VERI_DONDURULDU").exists():
            print("veri donduruldu; indirme durdu"); return
        time.sleep(DELAY)
    print("bitti:", len(done))


if __name__ == "__main__":
    {"list": list_cmd, "download": download_cmd}[sys.argv[1]]()
