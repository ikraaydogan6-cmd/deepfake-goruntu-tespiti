"""3. aşama: Google HDR+ Burst Photography Dataset'ten (CC BY-SA; Hasinoff ve ark., 2016) telefon çıktıları.

  python -m src.v3_hdrplus   -> data/raw/hdrplus/<cihaz>/<burst>.jpg, results/v3/hdrplus_lisans.csv

Her çekimin 2017-10-23 sonucu final.jpg (Nexus 5/6/5X/6P, Pixel, Pixel XL; ~12 MP, JPEG kalite 95) kullanılır.
Çekimler sabit tohumla rastgele seçilir (N=1600); GCS'teki MD5 ile doğrulanır; kesintiye dayanıklı (.part + anında kayıt).
Not: sonuçlar Google'ın HDR+ hattıyla masaüstünde yeniden işlenmiştir (telefondaki uygulama ile aynı hat).
"""
import base64
import csv
import hashlib
import os
import random
from concurrent.futures import ThreadPoolExecutor

import requests
from PIL import Image

from src.config import DATA_RAW, RESULTS, ROOT, SEED

B = "hdrplusdata"
PREFIX = "20171106/results_20171023/"
DST = DATA_RAW / "hdrplus"
LIC = RESULTS / "v3" / "hdrplus_lisans.csv"
N = 1600
CODENAMES = {"hammerhead": "Nexus 5", "shamu": "Nexus 6", "bullhead": "Nexus 5X", "angler": "Nexus 6P",
             "sailfish": "Pixel", "marlin": "Pixel XL"}


def list_finals():
    out, tok = [], None
    while True:
        p = {"prefix": PREFIX, "fields": "items(name,size,md5Hash),nextPageToken", "maxResults": 1000}
        if tok:
            p["pageToken"] = tok
        d = requests.get(f"https://storage.googleapis.com/storage/v1/b/{B}/o", params=p, timeout=60).json()
        out += [i for i in d.get("items", []) if i["name"].endswith("/final.jpg")]
        tok = d.get("nextPageToken")
        if not tok:
            return out


def fetch(it):
    burst = it["name"].split("/")[-2]
    tmp = DST / "_tmp" / f"{burst}.part"
    for _ in range(4):
        try:
            r = requests.get(f"https://storage.googleapis.com/{B}/{it['name']}", timeout=180)
            r.raise_for_status()
            b = r.content
            if base64.b64encode(hashlib.md5(b).digest()).decode() == it["md5Hash"]:
                break
        except Exception:  # noqa: BLE001
            pass
    else:
        return None
    with open(tmp, "wb") as f:
        f.write(b); f.flush(); os.fsync(f.fileno())
    with Image.open(tmp) as im:
        model = str(im.getexif().get(272, "")).strip()
        w, h = im.size
    dev = CODENAMES.get(model, model or "bilinmiyor")
    p = DST / dev.replace(" ", "_") / f"{burst}.jpg"
    p.parent.mkdir(parents=True, exist_ok=True)
    os.replace(tmp, p)
    return {"dosya": p.relative_to(ROOT).as_posix(), "burst": burst, "cihaz": dev, "kod_adi": model, "w": w, "h": h,
            "md5": it["md5Hash"], "kaynak": f"gs://{B}/{it['name']}", "lisans": "CC BY-SA 4.0",
            "atif": "Hasinoff et al., Burst photography for HDR and low-light imaging on mobile cameras, SIGGRAPH Asia 2016"}


def main():
    (DST / "_tmp").mkdir(parents=True, exist_ok=True)
    for q in (DST / "_tmp").glob("*.part"):
        q.unlink()
    items = sorted(list_finals(), key=lambda i: i["name"])
    print(len(items), "final.jpg bulundu", flush=True)
    sel = random.Random(SEED).sample(items, min(N, len(items)))
    done = {}
    if LIC.exists():
        done = {r["burst"]: r for r in csv.DictReader(open(LIC, encoding="utf-8")) if (ROOT / r["dosya"]).exists()}
    todo = [i for i in sel if i["name"].split("/")[-2] not in done]
    print(len(todo), "indirilecek", flush=True)
    cols = ["dosya", "burst", "cihaz", "kod_adi", "w", "h", "md5", "kaynak", "lisans", "atif"]
    with ThreadPoolExecutor(4) as ex:
        for k, res in enumerate(ex.map(fetch, todo), 1):
            if res:
                done[res["burst"]] = res
            if k % 10 == 0 or k == len(todo):
                tmp = LIC.with_suffix(".tmp")
                with open(tmp, "w", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(done.values())
                os.replace(tmp, LIC)
            if k % 50 == 0:
                print(k, "/", len(todo), flush=True)
    print("bitti", len(done))


if __name__ == "__main__":
    main()
