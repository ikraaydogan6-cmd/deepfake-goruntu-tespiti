"""Kilitli test 4: Drive klasörlerinden indirme (MODEL ÇALIŞTIRMAZ).

  python -m src.v5_kilitli4_indir            -> results/v5/kilitli4_kaynaklar.json içindeki bütün klasörleri indirir

Yeni bir Drive linki gelince kilitli4_kaynaklar.json'a {"id", "hedef"} satırı eklenir ve komut yeniden çalıştırılır;
var olan (boyutu tutan) dosyalar yeniden indirilmez.
gdown'ın klasör indirmesi 50 dosyada kesildiği için liste Drive'ın "embeddedfolderview" sayfasından alınır
(alt klasörler özyinelemeli izlenir, yapı korunur); her dosya gdown ile kimliğinden indirilir.
Liste ve indirme sonucu results/v5/kilitli4_indirme_listesi.json'a yazılır (Drive listesiyle sayı doğrulaması).
"""
import html
import json
import re
import sys
import time
from pathlib import Path

import gdown
import requests

from src.config import DATA_RAW, RESULTS

R5 = RESULTS / "v5"
KAYNAK = R5 / "kilitli4_kaynaklar.json"
LISTE = R5 / "kilitli4_indirme_listesi.json"
GIRIS = re.compile(r'<div class="flip-entry" id="entry-([A-Za-z0-9_-]+)".*?<div class="flip-entry-title">(.*?)</div>', re.S)


def klasor_listesi(fid, yol=""):
    r = requests.get(f"https://drive.google.com/embeddedfolderview?id={fid}", timeout=60)
    r.raise_for_status()
    out = []
    for m in GIRIS.finditer(r.text):
        eid, ad = m.group(1), html.unescape(m.group(2)).strip()
        blok = r.text[m.start():m.end() + 400]
        if f"drive/folders/{eid}" in blok:
            out += klasor_listesi(eid, f"{yol}{ad}/")
        else:
            out.append({"id": eid, "ad": ad, "alt": yol})
    return out


def guvenli(ad):
    return re.sub(r'[<>:"\\|?*\x00-\x1f]', "_", ad).strip(" .") or "adsiz"


def main():
    kaynak = json.load(open(KAYNAK, encoding="utf-8"))
    sonuc = json.load(open(LISTE, encoding="utf-8")) if LISTE.exists() else {}
    for k in kaynak:
        hedef = DATA_RAW / k["hedef"]
        hedef.mkdir(parents=True, exist_ok=True)
        liste = klasor_listesi(k["id"])
        print(k["hedef"], "Drive listesi:", len(liste), "dosya", flush=True)
        kayit = []
        for i, f in enumerate(liste):
            p = hedef / f["alt"] / guvenli(f["ad"])
            p.parent.mkdir(parents=True, exist_ok=True)
            if not (p.exists() and p.stat().st_size > 0):
                for dene in range(4):
                    try:
                        gdown.download(id=f["id"], output=str(p), quiet=True)
                        if p.exists() and p.stat().st_size > 0:
                            break
                    except Exception as e:  # noqa: BLE001
                        print("  yeniden deneniyor", f["ad"], repr(e)[:100], flush=True)
                    time.sleep(5 * (dene + 1))
            ok = p.exists() and p.stat().st_size > 0
            kayit.append({**f, "yerel": p.relative_to(DATA_RAW).as_posix(), "indi": ok,
                          "bayt": p.stat().st_size if ok else 0})
            print(f"  {i + 1}/{len(liste)} {'ok' if ok else 'HATA'} {f['alt']}{f['ad']}", flush=True)
        yerel = sum(1 for q in hedef.rglob("*") if q.is_file())
        sonuc[k["id"]] = {"hedef": k["hedef"], "drive_sayisi": len(liste), "indirilen": sum(x["indi"] for x in kayit),
                          "yerel_dosya_sayisi": yerel, "tarih": time.strftime("%Y-%m-%d %H:%M"), "dosyalar": kayit}
        print(k["hedef"], "Drive", len(liste), "| indirilen", sonuc[k["id"]]["indirilen"], "| yerel", yerel, flush=True)
        json.dump(sonuc, open(LISTE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    eksik = {v["hedef"]: v["drive_sayisi"] - v["indirilen"] for v in sonuc.values() if v["drive_sayisi"] != v["indirilen"]}
    print("EKSİK:" if eksik else "hepsi tamam", eksik or "")
    sys.exit(1 if eksik else 0)


if __name__ == "__main__":
    main()
