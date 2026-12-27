"""v4 internet verileri için kopya/çakışma kontrolü. MODEL ÇALIŞTIRMAZ.

  python -m src.v4_cakisma -> results/v4/cakisma_kontrolu.{json,md}

1) SHA-256: yeni her dosya, data/raw altındaki bütün diğer dosyalarla (önce bayt boyutu, eşleşirse SHA-256).
2) Algısal (dHash + pHash, eşik <= 6 bit): yeni her dosya; kilitli 1, kilitli 2 ve arkadaş seti (kilitli 3) ile,
   ayrıca yeni setlerin kendi içinde.
Çakışan dosyalar manifestten çıkarılmak üzere results/v4/cakisma_haric.txt dosyasına yazılır.
"""
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pillow_heif
from PIL import Image, ImageOps

from src.config import DATA_RAW, RESULTS, ROOT

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = None
R4 = RESULTS / "v4"
YENI = [DATA_RAW / "vision", DATA_RAW / "commfor_commercial", DATA_RAW / "mllm2026", DATA_RAW / "wikimedia"]
KILITLI = [DATA_RAW / "kilitli", DATA_RAW / "kilitli_yedek", DATA_RAW / "kilitli2", DATA_RAW / "arkadas_seti"]
IMG = {".jpg", ".jpeg", ".png", ".heic", ".webp"}
N = 32
K = np.arange(N)
D = np.cos(np.pi * (2 * K[None, :] + 1) * K[:, None] / (2 * N))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def hashes(p):
    with Image.open(p) as im:
        im.draft("L", (256, 256))  # JPEG'de hızlı küçük kod çözme
        im = ImageOps.exif_transpose(im).convert("L")
        a = np.asarray(im.resize((9, 8), Image.LANCZOS), float)
        b = np.asarray(im.resize((N, N), Image.LANCZOS), float)
    dh = (a[:, 1:] > a[:, :-1]).flatten()
    c = (D @ b @ D.T)[:8, :8].flatten()
    ph = c > np.median(c[1:])
    return np.packbits(dh), np.packbits(ph)


def files(roots):
    return [p for r in roots if r.exists() for p in sorted(r.rglob("*")) if p.is_file() and p.suffix.lower() in IMG]


def hamming(a, B):
    return np.unpackbits(a[None, :] ^ B, axis=1).sum(1)


def main():
    yeni = files(YENI)
    kil = files(KILITLI)
    print(len(yeni), "yeni dosya;", len(kil), "kilitli dosya", flush=True)
    # 1) SHA-256
    boy = defaultdict(list)
    for p in yeni:
        boy[p.stat().st_size].append(p)
    yeni_set = set(yeni)
    sha_yeni = {}
    sha_eslesme = []
    diger = defaultdict(list)
    for p in DATA_RAW.rglob("*"):
        if p.is_file() and p not in yeni_set and p.stat().st_size in boy:
            diger[sha(p)].append(p)
    for p in yeni:
        h = sha(p)
        if h in sha_yeni:
            sha_eslesme.append((str(p.relative_to(ROOT)), str(sha_yeni[h].relative_to(ROOT)), "yeni içi"))
        sha_yeni.setdefault(h, p)
        for q in diger.get(h, []):
            sha_eslesme.append((str(p.relative_to(ROOT)), str(q.relative_to(ROOT)), "data/raw"))
    print("SHA eşleşme:", len(sha_eslesme), flush=True)
    # 2) algısal
    def hs(lst):
        out, ok = [], []
        for i, p in enumerate(lst):
            try:
                out.append(hashes(p)); ok.append(p)
            except Exception as e:  # noqa: BLE001
                print("okunamadı", p, repr(e)[:80], flush=True)
            if i % 1000 == 0:
                print(i, "/", len(lst), flush=True)
        return ok, np.array([o[0] for o in out]), np.array([o[1] for o in out])
    ky, kd, kp = hs(kil)
    yy, yd, yp = hs(yeni)
    kilitli_cakisma, ic_cakisma = [], []
    for i, p in enumerate(yy):
        dd, pp = hamming(yd[i], kd), hamming(yp[i], kp)
        j = int(np.argmin(dd + pp))
        if dd[j] <= 6 or pp[j] <= 6:
            kilitli_cakisma.append((str(p.relative_to(ROOT)), str(ky[j].relative_to(ROOT)), int(dd[j]), int(pp[j])))
        if i + 1 < len(yy):
            d2, p2 = hamming(yd[i], yd[i + 1:]), hamming(yp[i], yp[i + 1:])
            for j in np.where((d2 <= 6) & (p2 <= 10) | (p2 <= 6) & (d2 <= 10))[0]:
                ic_cakisma.append((str(p.relative_to(ROOT)), str(yy[i + 1 + j].relative_to(ROOT)), int(d2[j]), int(p2[j])))
    # aynı setteki aynı sahnenin sosyal sürümleri (VISION natWA/natFBH) beklenen eşleşmedir: ayrı say
    def vision_ayni(a, b):
        f = lambda s: Path(s).name.replace("natWA", "nat").replace("natFBH", "nat")
        return "vision" in a and "vision" in b and f(a) == f(b)
    beklenen = [x for x in ic_cakisma if vision_ayni(x[0], x[1])]
    ic_cakisma = [x for x in ic_cakisma if not vision_ayni(x[0], x[1])]
    haric = sorted({x[0] for x in sha_eslesme} | {x[0] for x in kilitli_cakisma} | {x[1] for x in ic_cakisma})
    rep = {"yeni_dosya": len(yeni), "kilitli_dosya": len(kil), "sha_eslesme": sha_eslesme,
           "kilitli_algisal_cakisma": kilitli_cakisma, "yeni_ici_algisal_cift": ic_cakisma,
           "vision_ayni_sahne_sosyal_surum_cifti": len(beklenen), "haric_tutulan": haric}
    json.dump(rep, open(R4 / "cakisma_kontrolu.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    (R4 / "cakisma_haric.txt").write_text("\n".join(x.replace("\\", "/") for x in haric) + "\n", encoding="utf-8")
    L = ["# v4 kopya/çakışma kontrolü", "", "Model çalıştırılmadı. Betik: `python -m src.v4_cakisma`.", "",
         f"- Yeni dosya: {len(yeni)}; karşılaştırılan kilitli dosya (kilitli 1, kilitli 2, arkadaş seti): {len(kil)}",
         f"- SHA-256 eşleşmesi (data/raw tamamı ve yeni setlerin kendi içi): {len(sha_eslesme)}",
         f"- Kilitli setlerle algısal çakışma (dHash/pHash ≤ 6): {len(kilitli_cakisma)}",
         f"- Yeni setlerin kendi içinde algısal kopya çifti: {len(ic_cakisma)}"
         f" (VISION aynı sahnenin WA/FB sürüm çiftleri ayrıca: {len(beklenen)}, beklenen)",
         f"- Manifestten çıkarılan dosya: {len(haric)} (`cakisma_haric.txt`)", ""]
    for ad, lst in (("SHA-256", sha_eslesme), ("Kilitli algısal", kilitli_cakisma), ("Yeni içi algısal", ic_cakisma)):
        L += [f"## {ad}", ""] + ([f"- {' | '.join(map(str, x))}" for x in lst[:200]] or ["- yok"]) + [""]
    (R4 / "cakisma_kontrolu.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L[:9]))


if __name__ == "__main__":
    main()
