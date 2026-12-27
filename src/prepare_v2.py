"""2. aşama veri hazırlığı: yüksek çözünürlüklü görüntüleri 256x256 JPEG önbelleğine çevirir.

- Her görüntü tek tek açılır, küçültülür ve diske yazılır (RAM'de toplu tutulmaz).
- Kısa kenar 256'ya küçültülür, ortadan 256x256 kırpılır, JPEG q=95 kaydedilir.
  Böylece gerçek/yapay sınıfları aynı format ve boyuta getirilir (format/boyut kısayolu azalır).
- Orijinal boyut ve format manifest'e yazılır (yanlılık analizi için).

Bölmeler (split):
  train / val      : OpenFake train (90/10, sınıf oranı korunarak)
  test_openfake    : OpenFake test  (kaynak içi test)
  test_genimage    : Unbiased Tiny GenImage (kaynak dışı test, 7 üretici)
  test_phone       : data/raw/telefon/{gercek,yapay}/ (varsa; kullanıcının kendi görüntüleri)

Kullanım:  python -m src.prepare_v2 [--only phone]
"""
import argparse
import csv
import random
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

from PIL import Image, ImageOps

from src.config import GENIMAGE_DIR, OPENFAKE_DIR, PHONE_DIR, SEED, V2_CACHE_SIZE, V2_DIR

EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic"}
REAL_HINTS = ("nature", "real", "imagenet")  # GenImage'de gerçek görüntü klasörü adları
FIELDS = ["path", "label", "split", "source", "generator", "orig_w", "orig_h", "orig_format"]
Image.MAX_IMAGE_PIXELS = 200_000_000


def images_in(d):
    return sorted(p for p in d.rglob("*") if p.is_file() and p.suffix.lower() in EXTS)


def phone_generator(p):
    """Telefon setindeki yapay görselin üreticisi, dosya adının önekinden bulunur."""
    for prefix in ("gemini", "dalle3", "chatgpt"):
        if p.name.lower().startswith(prefix):
            return prefix
    raise ValueError(f"Üreticisi bilinmeyen dosya: {p.name} (gemini_/dalle3_/chatgpt_ öneki verin)")


def collect(only=None):
    """(kaynak yol, etiket, split, kaynak, üretici) listesi."""
    items = []
    if only in (None, "openfake"):
        root = next(OPENFAKE_DIR.rglob("train")).parent  # .../openfake_dataset
        tr = [(p, int(c == "fake")) for c in ("real", "fake") for p in images_in(root / "train" / c)]
        random.Random(SEED).shuffle(tr)
        n_val = {0: 0, 1: 0}
        target = {lab: round(sum(1 for _, l in tr if l == lab) * 0.10) for lab in (0, 1)}
        for p, lab in tr:
            split = "val" if n_val[lab] < target[lab] else "train"
            n_val[lab] += split == "val"
            items.append((p, lab, split, "openfake", "openfake_" + ("fake" if lab else "real")))
        for c in ("real", "fake"):
            for p in images_in(root / "test" / c):
                items.append((p, int(c == "fake"), "test_openfake", "openfake", "openfake_" + c))
    if only in (None, "genimage"):
        for d in sorted(x for x in GENIMAGE_DIR.rglob("*") if x.is_dir()):
            files = [p for p in d.iterdir() if p.is_file() and p.suffix.lower() in EXTS]
            if not files:
                continue
            is_real = any(h in d.name.lower() for h in REAL_HINTS)
            gen = "gercek" if is_real else d.name
            items += [(p, 0 if is_real else 1, "test_genimage", "genimage", gen) for p in sorted(files)]
    if only in (None, "phone") and PHONE_DIR.exists():
        for sub, lab in (("gercek", 0), ("yapay", 1)):
            if (PHONE_DIR / sub).exists():
                items += [(p, lab, "test_phone", "phone", phone_generator(p) if lab else "gercek")
                          for p in images_in(PHONE_DIR / sub)]
    return items


def process(args):
    src, dst = args
    try:
        with Image.open(src) as im:
            fmt, (w, h) = im.format, im.size
            if fmt == "JPEG":  # büyük JPEG'leri çözerken RAM/zaman tasarrufu (2'nin katlarıyla küçültür)
                im.draft("RGB", (V2_CACHE_SIZE * 2, V2_CACHE_SIZE * 2))
            im = ImageOps.exif_transpose(im).convert("RGB")
            im = ImageOps.fit(im, (V2_CACHE_SIZE, V2_CACHE_SIZE), method=Image.BICUBIC)
            dst.parent.mkdir(parents=True, exist_ok=True)
            im.save(dst, "JPEG", quality=95)
        return w, h, fmt
    except Exception as e:  # bozuk dosya
        return None, None, f"HATA:{type(e).__name__}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["openfake", "genimage", "phone"], default=None)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    items = collect(args.only)
    print(f"{len(items)} görüntü işlenecek", flush=True)
    jobs, rows = [], []
    for i, (src, lab, split, source, gen) in enumerate(items):
        dst = V2_DIR / split / f"{source}_{i:06d}.jpg"
        jobs.append((src, dst))
        rows.append({"path": str(dst.relative_to(V2_DIR)).replace("\\", "/"), "label": lab, "split": split,
                     "source": source, "generator": gen})

    with ProcessPoolExecutor(args.workers) as ex:
        for k, (r, (w, h, fmt)) in enumerate(zip(rows, ex.map(process, jobs, chunksize=64))):
            r.update(orig_w=w, orig_h=h, orig_format=fmt)
            if (k + 1) % 5000 == 0:
                print(f"  {k + 1}/{len(rows)}", flush=True)

    bad = [r for r in rows if str(r["orig_format"]).startswith("HATA")]
    rows = [r for r in rows if r not in bad]
    man = V2_DIR / "manifest.csv"
    old = []
    if args.only and man.exists():  # kısmi çalıştırmada diğer kaynakların satırlarını koru
        old = [r for r in csv.DictReader(open(man, encoding="utf-8")) if r["source"] != args.only]
    with open(man, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, FIELDS); wr.writeheader(); wr.writerows(old + rows)

    # ---- özet ----
    print(f"\nBozuk/okunamayan: {len(bad)}")
    cnt = Counter((r["split"], r["label"]) for r in rows)
    print("\n== Bölmeler ==")
    for s in ["train", "val", "test_openfake", "test_genimage", "test_phone"]:
        if cnt[(s, 0)] + cnt[(s, 1)]:
            print(f"  {s:14s} gerçek={cnt[(s, 0)]:6d}  yapay={cnt[(s, 1)]:6d}")
    gens = Counter(r["generator"] for r in rows if r["source"] == "genimage")
    if gens:
        print("\n== GenImage klasörleri ==\n  " + ", ".join(f"{g}: {n}" for g, n in sorted(gens.items())))

    phone = Counter(r["generator"] for r in rows if r["source"] == "phone")
    if phone:
        print("\n== Telefon seti ==\n  " + ", ".join(f"{g}: {n}" for g, n in sorted(phone.items())))

    print("\n== Orijinal boyut / format (yanlılık kontrolü) ==")
    grp = defaultdict(list)
    for r in rows:
        grp[(r["source"], r["label"])].append(r)
    for (src, lab), rs in sorted(grp.items()):
        px = sorted(int(r["orig_w"]) * int(r["orig_h"]) / 1e6 for r in rs)
        sizes = Counter(f"{r['orig_w']}x{r['orig_h']}" for r in rs).most_common(3)
        fmts = Counter(r["orig_format"] for r in rs).most_common(3)
        print(f"  {src:9s} {'yapay' if lab else 'gerçek':6s}: medyan {px[len(px) // 2]:.2f} MP | "
              f"en sık boyutlar {sizes} | format {fmts}")
    print(f"\nKaydedildi: {man}")


if __name__ == "__main__":
    main()
