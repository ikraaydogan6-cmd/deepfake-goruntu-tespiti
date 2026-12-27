"""Arkadaş setini (kilitli test 3) Drive'dan dosya dosya indirir. Model ÇALIŞTIRMAZ.

Liste: results/v4/arkadas_drive_listesi.json (gdown ile; embeddedfolderview ile çapraz doğrulandı: 451 dosya).
Aynı yolda iki dosya varsa ikincisine __<id> eki verilir. Var olan ve boyutu sıfır olmayan dosyalar atlanır (kaldığı yerden devam).
Çıktı: data/raw/arkadas_seti/<drive yolu>, results/v4/arkadas_indirme_manifest.json
"""
import json, time
from pathlib import Path
import gdown

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "arkadas_seti"
L = json.load(open(ROOT / "results/v4/arkadas_drive_listesi.json", encoding="utf-8"))
seen, man = set(), []
for x in L:
    rel = x["path"]
    if rel.lower() in seen:
        p = Path(rel); rel = str(p.with_name(f"{p.stem}__{x['id']}{p.suffix}")).replace("\\", "/")
    seen.add(rel.lower())
    dst = OUT / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    ok = dst.exists() and dst.stat().st_size > 0
    for k in range(4):
        if ok:
            break
        try:
            gdown.download(id=x["id"], output=str(dst), quiet=True)
            ok = dst.exists() and dst.stat().st_size > 0
        except Exception as e:
            print("HATA", rel, repr(e)[:200], flush=True)
            time.sleep(10 * (k + 1))
    man.append({"id": x["id"], "drive_yolu": x["path"], "yerel": rel, "bayt": dst.stat().st_size if ok else 0, "ok": ok})
    if len(man) % 25 == 0:
        print(len(man), "/", len(L), flush=True)
json.dump(man, open(ROOT / "results/v4/arkadas_indirme_manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("bitti", sum(m["ok"] for m in man), "/", len(L), "toplam bayt", sum(m["bayt"] for m in man))
