"""v5 yeni verileri için kopya/çakışma kontrolü (protokol_v5 §3.4). MODEL ÇALIŞTIRMAZ.

  python -m src.v5_cakisma -> results/v5/cakisma_kontrolu_v5.{json,md}, results/v5/cakisma_haric_v5.txt

1) SHA-256: yeni her dosya, data/raw altındaki bütün diğer dosyalarla (kilitli 1-4 dahil).
2) Algısal (dHash/pHash <= 6): yeni her dosya; kilitli 1, kilitli 2, kilitli 3 ve kilitli 4 (klasörde ne varsa) ile;
   ayrıca yeni setlerin ve telefon gerçeklerinin (Wikimedia v5, kilitli 2/3 gerçekleri, v4 Wikimedia) kendi içinde.
   Kilitli 2/3 gerçekleri artık veri olduğu için kendi aralarındaki eşleşmeler de aynı sahnenin bölünmesini
   önlemek amacıyla çıkarılır (ikinci dosya).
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
R4 = RESULTS / "v5"
import csv as _csv
V4_YENI = {r["dosya"] for f in ("commfor_secim.csv", "mllm_secim.csv") for r in _csv.DictReader(open(RESULTS / "v4" / f, encoding="utf-8"))}
YENI_DOSYA = sorted({ROOT / r["dosya"] for f in ("commfor_v5_secim.csv", "mllm_v5_secim.csv")
                     if (RESULTS / "v5" / f).exists() for r in _csv.DictReader(open(RESULTS / "v5" / f, encoding="utf-8"))}
                    | {ROOT / r["dosya"] for r in (_csv.DictReader(open(RESULTS / "v5" / "ek_degerlendirme_secim.csv", encoding="utf-8"))
                                                    if (RESULTS / "v5" / "ek_degerlendirme_secim.csv").exists() else [])})
YENI = [DATA_RAW / "wikimedia_v5", DATA_RAW / "wikimedia", DATA_RAW / "kilitli2" / "gercek"]
KILITLI3 = DATA_RAW / "arkadas_seti"
KILITLI = [DATA_RAW / "kilitli", DATA_RAW / "kilitli_yedek", DATA_RAW / "kilitli2" / "yapay", DATA_RAW / "kilitli4"]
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
    import json as _j
    k3 = [KILITLI3 / f["dosya"] for f in _j.load(open(RESULTS / "v4" / "kilitli3_sabitleme.json", encoding="utf-8"))["dosyalar"]
          if f["sinif"] == "gercek"]
    yeni = files(YENI) + [p for p in YENI_DOSYA if p.exists()] + k3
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
        if p.is_file() and p not in yeni_set and p.stat().st_size in boy and "_tmp" not in str(p):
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
    # kilitli 3 dosyası data/raw'da başka yerde de varsa (ör. Drive kopyası) kilitli 3 satırı kalır, ötekisi çıkar
    haric = sorted({x[0] for x in sha_eslesme if "arkadas_seti" not in x[0]} | {x[1] for x in sha_eslesme if "arkadas_seti" in x[0] and "arkadas_seti" not in x[1]}
                   | {x[0] for x in kilitli_cakisma} | {x[1] for x in ic_cakisma})
    haric = [h for h in haric if h]
    rep = {"yeni_dosya": len(yeni), "kilitli_dosya": len(kil), "sha_eslesme": sha_eslesme,
           "kilitli_algisal_cakisma": kilitli_cakisma, "yeni_ici_algisal_cift": ic_cakisma,
           "vision_ayni_sahne_sosyal_surum_cifti": len(beklenen), "haric_tutulan": haric}
    json.dump(rep, open(R4 / "cakisma_kontrolu_v5.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    (R4 / "cakisma_haric_v5.txt").write_text("\n".join(x.replace("\\", "/") for x in haric) + "\n", encoding="utf-8")
    L = ["# v5 kopya/çakışma kontrolü", "", "Model çalıştırılmadı. Betik: `python -m src.v5_cakisma`.", "",
         f"- Yeni dosya: {len(yeni)}; karşılaştırılan kilitli dosya (kilitli 1, kilitli 2 yapay, kilitli 4): {len(kil)}",
         f"- SHA-256 eşleşmesi (data/raw tamamı ve yeni setlerin kendi içi): {len(sha_eslesme)}",
         f"- Kilitli setlerle algısal çakışma (dHash/pHash ≤ 6): {len(kilitli_cakisma)}",
         f"- Yeni setlerin kendi içinde algısal kopya çifti: {len(ic_cakisma)}"
         f" (VISION aynı sahnenin WA/FB sürüm çiftleri ayrıca: {len(beklenen)}, beklenen)",
         f"- Manifestten çıkarılan dosya: {len(haric)} (`cakisma_haric_v5.txt`)", ""]
    for ad, lst in (("SHA-256", sha_eslesme), ("Kilitli algısal", kilitli_cakisma), ("Yeni içi algısal", ic_cakisma)):
        L += [f"## {ad}", ""] + ([f"- {' | '.join(map(str, x))}" for x in lst[:200]] or ["- yok"]) + [""]
    (R4 / "cakisma_kontrolu_v5.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L[:9]))


if __name__ == "__main__":
    main()
