"""Kilitli test 3 (arkadaş seti) dahil dosyalarını SHA-256 ile sabitler. MODEL ÇALIŞTIRMAZ.

  python -m src.v4_kilitli3_sabitle -> results/v4/kilitli3_sabitleme.json
Dosyalar yeniden okunup özetler envanterdekiyle karşılaştırılır; envanter ve elle karar dosyalarının özetleri de yazılır.
Sabitleme dosyası zaten varsa ÜZERİNE YAZMAZ (yalnızca doğrular).
"""
import csv
import json
import sys
from datetime import datetime

from src.config import DATA_RAW, RESULTS
from src.v3_kilitli2_kontrol import sha256

R4 = RESULTS / "v4"
SET = DATA_RAW / "arkadas_seti"
OUT = R4 / "kilitli3_sabitleme.json"


def main():
    rows = list(csv.DictReader(open(R4 / "kilitli3_envanter.csv", encoding="utf-8")))
    dahil = [r for r in rows if r["dahil"] == "True"]
    if OUT.exists():
        j = json.load(open(OUT, encoding="utf-8"))
        bad = [d["dosya"] for d in j["dosyalar"] if sha256(SET / d["dosya"]) != d["sha256"]]
        print("sabitleme var; uyuşmayan:", bad or "yok")
        sys.exit(1 if bad else 0)
    out = []
    for r in dahil:
        h = sha256(SET / r["dosya"])
        assert h == r["sha256"], r["dosya"]
        out.append({"dosya": r["dosya"], "sha256": h, "sinif": r["sinif"], "marka": r["exif_marka"],
                    "model": r["exif_model"], "genislik": int(r["genislik"]), "yukseklik": int(r["yukseklik"]),
                    "bicim": r["bicim"], "ust_klasor": r["ust_klasor"]})
    j = {"tarih": datetime.now().isoformat(timespec="seconds"), "aciklama":
         "Kilitli test 3 (arkadaş seti). Model bu sette hiç çalıştırılmadı. Yeni model bitene kadar kapalı.",
         "klasor": "data/raw/arkadas_seti", "dosya_sayisi": len(out),
         "sinif_sayilari": {k: sum(d["sinif"] == k for d in out) for k in ("gercek", "yapay")},
         "envanter_csv_sha256": sha256(R4 / "kilitli3_envanter.csv"),
         "elle_kararlar_sha256": sha256(R4 / "kilitli3_elle_kararlar.csv"),
         "dosyalar": out}
    json.dump(j, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(out), "dosya sabitlendi", j["sinif_sayilari"])


if __name__ == "__main__":
    main()
