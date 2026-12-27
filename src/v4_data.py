"""v4 verisi: v3 manifest + VISION + Wikimedia + Community Forensics (ticari) + MLLM 2026. Bölmeler protokol_v4.md'dedir.

  python -m src.v4_data manifest   -> data/processed/v4/manifest.csv (+ results/v4/bolme_ozeti.json)
  python -m src.v4_data cache      -> v3 ile aynı önbellek (data/processed/v3/c768, kısa kenar <= 768, JPEG 97),
                                      v4 meta: data/processed/v4/cache_meta.csv
  python -m src.v4_data boyut      -> results/v4/boyut_dagilimi.{json,md} (gerçek/yapay boyut karşılaştırması)

Kilitli 1, kilitli 2 ve arkadaş seti (kilitli test 3) HİÇBİR bölmede yoktur; arkadaş setindeki telefon modelleri
(results/v4/haric_cihazlar.json) eğitimden ve kalibrasyondan çıkarılır.
"""
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

from src.config import DATA_PROCESSED, DATA_RAW, RESULTS, ROOT
from src.v3_data import CACHE, LOCKED, _cache_one, device_split

V3 = DATA_PROCESSED / "v3"
V4 = DATA_PROCESSED / "v4"
R4 = RESULTS / "v4"
KILITLI3 = DATA_RAW / "arkadas_seti"
ALL_LOCKED = LOCKED + [KILITLI3]
COLS = ["id", "src", "label", "split", "group", "device", "kaynak", "uretici"]

# MLLM 2026 (arXiv:2608.01258): eğitim/kalibrasyon planı v4_mllm.py ile aynı
# v3'te kalibrasyonda olan ama v4'te eğitimde ailesi bulunan üretici: gpt-image-2 (MLLM GPT Image 2 eğitimde)
GORULMUS_AILE_V4 = {"hf_gpt-image-2", "hf_nano-banana-pro"}


def norm_model(s):
    """Cihaz modeli karşılaştırması için: küçük harf, yalnız harf/rakam."""
    return re.sub(r"[^a-z0-9]", "", s.lower())


def haric():
    p = R4 / "haric_cihazlar.json"
    if not p.exists():
        sys.exit("results/v4/haric_cihazlar.json yok: önce arkadaş seti envanteri çıkarılmalı")
    j = json.load(open(p, encoding="utf-8"))
    return {norm_model(x) for x in j["modeller"]}


def vision_split(model):
    """VISION: cihaz MODELİNE göre sabit ayrım (aynı modelin farklı örnekleri aynı tarafta). ~%37 kalibrasyon."""
    return "cal" if hashlib.sha256(("vision-" + model.lower()).encode()).digest()[0] < 96 else "train"


def build_manifest():
    H = haric()
    rows, dis = [], Counter()

    def ekle(r):
        if r["device"] and any(h and h in norm_model(r["device"]) for h in H):
            dis[r["device"]] += 1
            return
        rows.append(r)

    # 1) v3 manifest (kilitliler zaten yok). Wikimedia v3'te inmemişti.
    for r in csv.DictReader(open(V3 / "manifest.csv", encoding="utf-8")):
        if r["split"] not in ("train", "cal"):
            continue
        k = ("hf" if r["group"].startswith("hf_") else "openfake" if r["group"].startswith("openfake") else
             "hdrplus" if r["group"].startswith("hdrplus") else "telefon")
        ekle(dict(src=r["src"], label=int(r["label"]), split=r["split"], group=r["group"], device=r["device"],
                  kaynak=k, uretici=r["group"][3:] if k == "hf" else ""))
    # 2) VISION: yalnızca özgün 'nat' eğitime/kalibrasyona; WA/FB yalnızca kalibrasyon cihazlarında, ayrı alt grup
    #    (eğitime sosyal sürüm konmaz: yapaylarda karşılığı yok, sınıfla ilişkili bir iz olurdu)
    for r in csv.DictReader(open(R4 / "vision_secim.csv", encoding="utf-8")):
        if r["durum"] not in ("ok", "var"):
            continue
        model = r["cihaz"].split("_", 1)[1].replace("_", " ")
        sp = vision_split(model)
        p = (DATA_RAW / "vision" / r["cihaz"] / r["tur"] / r["url"].rsplit("/", 1)[1]).relative_to(ROOT).as_posix()
        if r["tur"] == "nat":
            g = "vision" if sp == "train" else "vision_cal"
        elif sp == "cal":
            g = {"natWA": "vision_cal_wa", "natFBH": "vision_cal_fb"}[r["tur"]]
        else:
            continue
        ekle(dict(src=p, label=0, split=sp, group=g, device="VISION " + model, kaynak="vision", uretici=""))
    # 3) Wikimedia (v3 seçim kuralları + v3 cihaz ayrımı)
    wl = RESULTS / "v3" / "wikimedia_lisans.csv"  # v3_wikimedia download (v4 hariç cihazlarıyla)
    if wl.exists():
        for r in csv.DictReader(open(wl, encoding="utf-8")):
            dev = f"{r['make'].split()[0]} {r['model']}".strip()
            sp = device_split(dev)
            ekle(dict(src=(DATA_RAW / r["dosya"]).relative_to(ROOT).as_posix(), label=0, split=sp,
                      group="wiki_phone" if sp == "train" else "wiki_phone_cal", device=dev, kaynak="wikimedia",
                      uretici=""))
    # 4) Community Forensics ticari: hepsi eğitim
    cf = R4 / "commfor_secim.csv"
    if cf.exists():
        for r in csv.DictReader(open(cf, encoding="utf-8")):
            ekle(dict(src=r["dosya"], label=1, split="train", group="cf_" + r["uretici"], device="",
                      kaynak="commfor", uretici=r["uretici"]))
    # 5) MLLM 2026
    ml = R4 / "mllm_secim.csv"
    if ml.exists():
        for r in csv.DictReader(open(ml, encoding="utf-8")):
            if not r["dosya"]:
                continue
            u = r["uretici"].replace(" ", "_")
            ekle(dict(src=r["dosya"], label=1, split=r["plan_bolme"], group=f"mllm_{u}_{r['kategori']}", device="",
                      kaynak="mllm2026", uretici=u))
    ch = R4 / "cakisma_haric.txt"  # v4_cakisma: kopya/çakışma nedeniyle çıkarılan dosyalar
    if ch.exists():
        cx = {x.strip() for x in ch.read_text(encoding="utf-8").splitlines() if x.strip()}
        n0 = len(rows)
        rows = [r for r in rows if r["src"] not in cx]
        dis["(kopya/çakışma)"] = n0 - len(rows)
    for r in rows:
        assert not any((ROOT / r["src"]).resolve().is_relative_to(L.resolve()) for L in ALL_LOCKED), r["src"]
        r["id"] = hashlib.sha1(r["src"].encode()).hexdigest()[:16]  # v3 ile aynı kimlik: önbellek paylaşılır
    assert len({r["id"] for r in rows}) == len(rows)
    V4.mkdir(parents=True, exist_ok=True)
    with open(V4 / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows({c: r[c] for c in COLS} for r in rows)
    oz = {"toplam": len(rows), "haric_cihaz_satir": dict(dis),
          "bolme_grup": {f"{k[0]} | {k[1]}": v for k, v in sorted(Counter((r["split"], r["group"]) for r in rows).items())},
          "cihazlar": {sp: sorted({r["device"] for r in rows if r["split"] == sp and r["device"]}) for sp in ("train", "cal")}}
    oz["cihaz_kesisim"] = sorted(set(oz["cihazlar"]["train"]) & set(oz["cihazlar"]["cal"]))
    json.dump(oz, open(R4 / "bolme_ozeti.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: oz[k] for k in ("toplam", "haric_cihaz_satir", "cihaz_kesisim")}, ensure_ascii=False))
    return rows


def build_cache(workers=2):
    """v3 önbelleğini paylaşır; v3 meta'da olanlar yeniden işlenmez. Kesintiye dayanıklı."""
    CACHE.mkdir(parents=True, exist_ok=True)
    for q in CACHE.glob("*.part"):
        q.unlink()
    rows = read_manifest(with_cache=False)
    meta = V4 / "cache_meta.csv"
    have = {}
    for mp in (V3 / "cache_meta.csv", meta):
        if mp.exists():
            have.update({r["id"]: r for r in csv.DictReader(open(mp, encoding="utf-8")) if r.get("oh")})
    new = not meta.exists()
    with open(meta, "a", encoding="utf-8") as f:
        if new:
            f.write("id,cw,ch,ow,oh\n")
            for r in rows:  # v3'ten gelenleri v4 meta'ya kopyala
                if r["id"] in have:
                    m = have[r["id"]]; f.write(f"{r['id']},{m['cw']},{m['ch']},{m['ow']},{m['oh']}\n")
    done = {r["id"] for r in csv.DictReader(open(meta, encoding="utf-8")) if r.get("oh")}
    todo = [r for r in rows if r["id"] not in done]
    print(len(rows), "satır,", len(todo), "önbelleğe alınacak", flush=True)
    with Pool(workers, maxtasksperchild=200) as pool, open(meta, "a", encoding="utf-8") as f:
        for k, res in enumerate(pool.imap_unordered(_cache_one, todo, chunksize=4), 1):
            f.write(",".join(map(str, res)) + "\n")
            if k % 100 == 0:
                f.flush(); os.fsync(f.fileno()); print(k, flush=True)


def read_manifest(with_cache=True):
    rows = list(csv.DictReader(open(V4 / "manifest.csv", encoding="utf-8")))
    for r in rows:
        r["label"] = int(r["label"])
    if with_cache:
        meta = {r["id"]: r for r in csv.DictReader(open(V4 / "cache_meta.csv", encoding="utf-8")) if r.get("oh")}
        rows = [r for r in rows if r["id"] in meta]
        for r in rows:
            m = meta[r["id"]]
            r.update(cw=int(m["cw"]), ch=int(m["ch"]), ow=int(m["ow"]), oh=int(m["oh"]))
    return rows


def boyut():
    """Gerçek ve yapay boyut dağılımları (özgün boyut, kısa kenar, MP, biçim), bölme ve kaynak bazında."""
    import numpy as np
    rows = read_manifest()
    out = {}
    for sp in ("train", "cal"):
        for lab, ad in ((0, "gercek"), (1, "yapay")):
            rr = [r for r in rows if r["split"] == sp and r["label"] == lab]
            if not rr:
                continue
            ks = np.array([min(r["ow"], r["oh"]) for r in rr], float)
            mp = np.array([r["ow"] * r["oh"] / 1e6 for r in rr])
            ext = Counter(Path(r["src"]).suffix.lower().replace(".jpeg", ".jpg") for r in rr)
            out[f"{sp}_{ad}"] = {"n": len(rr), "kisa_kenar_yuzdelik_5_25_50_75_95": np.percentile(ks, [5, 25, 50, 75, 95]).round().tolist(),
                                 "mp_ortanca": round(float(np.median(mp)), 2),
                                 "kisa_kenar_ge_768_orani": round(float((ks >= 768).mean()), 3),
                                 "kisa_kenar_lt_512_orani": round(float((ks < 512).mean()), 3),
                                 "uzanti": dict(ext)}
    kay = defaultdict(list)
    for r in rows:
        kay[(r["split"], r["label"], r["kaynak"])].append(min(r["ow"], r["oh"]))
    out["kaynak_kisa_kenar_ortanca"] = {f"{k[0]} | {'yapay' if k[1] else 'gerçek'} | {k[2]}": [len(v), int(np.median(v))]
                                        for k, v in sorted(kay.items())}
    json.dump(out, open(R4 / "boyut_dagilimi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "manifest"
    {"manifest": build_manifest, "cache": build_cache, "boyut": boyut}[cmd]()
