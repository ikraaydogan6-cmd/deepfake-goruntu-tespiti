"""Deneylerde kullanılan tüm görsellerin kısa kenarını 512 yapıp diske yazar (en-boy oranı korunur).

- Eğitim, doğrulama ve tüm test setlerine AYNI işlem uygulanır: BICUBIC, JPEG kalite 95.
- Kısa kenarı 512'den küçük görseller BÜYÜTÜLÜR. OpenFake'te bu, gerçeklerin ~%44'ünü ama yapayların
  yalnızca ~%4'ünü etkiler; yani yeni bir kısayol riski vardır (bkz. results/v2/boyut_yanlilik.md).
- Görseller tek tek işlenir (RAM'e toplu yüklenmez). Kesilirse aynı komut kaldığı yerden sürer.

Kullanım:  python -m src.build_cache512 [--threads 4]     (önce: python -m src.build_sources)
Çıktılar:  data/processed/v2/s512/<split>/*.jpg ve s512/DONE.json (yalnızca hepsi tamamlanınca)
"""
import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageOps

from src.config import ROOT, V2_DIR
from src.data_v2 import read_manifest
from src.patches import CACHE512, SHORT512, attach_sources

SPLITS = ["train", "val", "test_openfake", "test_genimage", "test_phone"]


def convert(r):
    dst = CACHE512 / r["path"]
    try:
        if not dst.exists():
            with Image.open(ROOT / r["src"]) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
            f = SHORT512 / min(im.size)
            im = im.resize([max(SHORT512, round(v * f)) for v in im.size], Image.BICUBIC)
            dst.parent.mkdir(parents=True, exist_ok=True)
            tmp = dst.with_suffix(".tmp")  # kesilirse yarım dosya 'tamamlandı' sanılmasın
            im.save(tmp, "JPEG", quality=95)
            os.replace(tmp, dst)
        with Image.open(dst) as im:
            return None if min(im.size) == SHORT512 else f"{r['path']}: boyut {im.size}"
    except Exception as e:
        return f"{r['path']}: {type(e).__name__}: {e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()
    done = CACHE512 / "DONE.json"
    rows = [r for s in SPLITS for r in attach_sources(read_manifest({s}))]
    if done.exists() and done.stat().st_mtime > (V2_DIR / "sources.csv").stat().st_mtime:
        if json.loads(done.read_text(encoding="utf-8"))["count"] == len(rows):
            print("512 önbelleği zaten hazır."); return
    done.unlink(missing_ok=True)
    print(f"{len(rows)} görsel -> {CACHE512}", flush=True)
    errors, t0 = [], time.time()
    with ThreadPoolExecutor(args.threads) as ex:
        for k, err in enumerate(ex.map(convert, rows), 1):
            if err:
                errors.append(err)
            if k % 2000 == 0 or k == len(rows):
                print(f"  {k}/{len(rows)} | {time.time() - t0:.0f}s | hata {len(errors)}", flush=True)
    if errors:
        raise SystemExit("Önbellek TAMAMLANMADI. Hatalar:\n" + "\n".join(errors[:20]))
    size = sum((CACHE512 / r["path"]).stat().st_size for r in rows)
    done.write_text(json.dumps({"count": len(rows), "short_side": SHORT512, "gb": round(size / 1e9, 2)}),
                    encoding="utf-8")
    print(f"TAMAM: {len(rows)} görsel, {size / 1e9:.2f} GB, hata 0")


if __name__ == "__main__":
    main()
