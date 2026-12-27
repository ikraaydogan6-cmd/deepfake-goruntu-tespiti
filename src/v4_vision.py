"""VISION (Shullani ve ark., 2017; CC BY-SA 4.0) dengeli alt kümesini indirir. Model çalıştırmaz.

Seçim (içeriğe bakılmadan, sabit tohum 0):
- Her cihazdan 30 'nat' (doğal sahne) özgün fotoğraf. 'flat' (duvar/gökyüzü) alınmaz: doğal içerik değil.
- Sunucu bağlantı başına ~30 KB/s verdiği için ilk plan (60 + 20) 30 + 15'e indirildi; 8 paralel bağlantı denendi; sunucu 429 verince 3 bağlantıya inildi (429'da 120 sn bekleme).
- Bu 30 fotoğrafın ilk 15'inin WhatsApp (natWA) ve Facebook yüksek kalite (natFBH) sürümleri de alınır (aynı sahne).
Çıktı: data/raw/vision/<cihaz>/<tür>/<dosya>, results/v4/vision_secim.csv
"""
import csv, random, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/raw/vision"
N_NAT, N_SOS = 30, 15


def plan():
    urls = [u.strip() for u in open(OUT / "VISION_files.txt") if "/images/nat/" in u]
    by = {}
    for u in urls:
        by.setdefault(u.split("/")[5], []).append(u)
    rows = []
    for dev in sorted(by):
        rng = random.Random(f"vision-{dev}-0")
        sec = sorted(rng.sample(sorted(by[dev]), 60)[:N_NAT])  # 60lik ilk örneklemin ilk 30u (indirme hızı nedeniyle küçültüldü)
        for i, u in enumerate(sec):
            rows.append((dev, "nat", u))
            if i < N_SOS:
                for t in ("natWA", "natFBH"):
                    v = u.replace("/images/nat/", f"/images/{t}/").replace("_I_nat_", f"_I_{t}_")
                    rows.append((dev, t, v))
    return rows


def get(row):
    dev, t, u = row
    dst = OUT / dev / t / u.rsplit("/", 1)[1]
    if dst.exists() and dst.stat().st_size > 0:
        return row, dst.stat().st_size, "var"
    dst.parent.mkdir(parents=True, exist_ok=True)
    for k in range(12):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "vision-indir/1.0"}), timeout=120) as r:
                b = r.read()
            tmp = dst.with_suffix(".part"); tmp.write_bytes(b); tmp.replace(dst)
            return row, len(b), "ok"
        except urllib.error.HTTPError as e:  # 429: sunucu hız sınırı -> uzun bekle
            err = repr(e)[:120]; time.sleep(120 if e.code == 429 else 10 * (k + 1))
        except Exception as e:
            err = repr(e)[:120]; time.sleep(10 * (k + 1))
    return row, 0, "HATA " + err


if __name__ == "__main__":
    rows = plan()
    all_urls = set(u.strip() for u in open(OUT / "VISION_files.txt"))
    eksik = [r for r in rows if r[2] not in all_urls]
    print(len(rows), "dosya; listede olmayan sosyal sürüm:", len(eksik), flush=True)
    rows = [r for r in rows if r[2] in all_urls]
    res = []
    with ThreadPoolExecutor(3) as ex:
        for i, r in enumerate(ex.map(get, rows), 1):
            res.append(r)
            if i % 200 == 0:
                print(i, "/", len(rows), flush=True)
    with open(ROOT / "results/v4/vision_secim.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["cihaz", "tur", "url", "bayt", "durum"])
        for (d, t, u), b, s in res:
            w.writerow([d, t, u, b, s])
    print("bitti", sum(s in ("ok", "var") for _, _, s in res), "/", len(res), "GB", round(sum(b for _, b, _ in res) / 1e9, 2))
