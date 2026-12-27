"""Kilitli test 4: yapay görseller gerçeklerden türetilmiş mi? (protokol_v5_ek3 §sızıntı). MODEL ÇALIŞTIRMAZ.

Yalnızca dosya baytları ve klasik görüntü özetleri (dHash/pHash, kırpma/ayna dayanıklı, 32x32 korelasyon) kullanılır.

  python -m src.v5_kilitli4_sizinti   -> results/v5/kilitli4_sizinti.{json,md}
"""
import io
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pillow_heif
from PIL import Image, ImageOps

from src.config import DATA_RAW, RESULTS

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = None
SET = DATA_RAW / "kilitli4"
R5 = RESULTS / "v5"
IMG = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp"}


def c2pa_zincir(p):
    b = Path(p).read_bytes()
    lo = b.lower()
    gen = sorted({x.decode("latin1") for x in re.findall(rb"claim_generator_info.{1,12}?name.{1,3}?([A-Za-z][\x20-\x7e]{2,60}?)(?:[^\x20-\x7e]|gversion|cicon)", b)})
    dst = sorted({x.decode() for x in re.findall(rb"digitalsourcetype/([a-z]+)", lo)})
    ing = re.findall(rb"(self#jumbf=[\x21-\x7e]{0,120}|https?://[\x21-\x7e]{0,80})", b)
    ic = [x.decode("latin1") for x in ing if b"ingredient" in x.lower()]
    return {"claim_uretici": gen, "kaynak_turleri": dst,
            "manifest_sayisi": lo.count(b"c2pa.claim"),
            "ingredient_baglantilari": len(ic), "ingredient_dis_baglanti": sum(not x.startswith("self#jumbf=") for x in ic),
            "inputTo": b"inputto" in lo, "parentOf": b"parentof" in lo, "componentOf": b"componentof" in lo,
            "digitalCapture": b"digitalcapture" in lo, "composite": b"composite" in lo,
            "c2pa_thumbnail": b"c2pa.thumbnail" in lo,
            "gomulu_jpeg_ofsetleri": [m.start() for m in re.finditer(rb"\xff\xd8\xff", b) if m.start() > 0][:8]}


def gomulu_jpegler(p):
    b = Path(p).read_bytes()
    out = []
    for o in [m.start() for m in re.finditer(rb"\xff\xd8\xff", b) if m.start() > 0][:8]:
        e = b.find(b"\xff\xd9", o)
        if e < 0:
            continue
        try:
            im = Image.open(io.BytesIO(b[o:e + 2])); im.load()
            if min(im.size) >= 16:
                out.append(im.convert("RGB"))
        except Exception:  # noqa: BLE001
            pass
    return out


def gri(im, n):
    return np.asarray(im.convert("L").resize((n, n), Image.BILINEAR), dtype=np.float32)


def dh(im):
    a = np.asarray(im.convert("L").resize((9, 8), Image.BILINEAR), dtype=np.float32)
    return (a[:, 1:] > a[:, :-1]).ravel()


def ph(im):
    from scipy.fft import dctn
    a = gri(im, 32)
    d = dctn(a, norm="ortho")[:8, :8].ravel()
    return d > np.median(d[1:])


def kirpimlar(im):
    """Kırpma/ölçek/ayna dayanıklılık için: tam, merkez %80, %60, dört köşe %70, yatay ayna."""
    w, h = im.size
    out = [im]
    for f in (0.8, 0.6):
        cw, ch = int(w * f), int(h * f)
        out.append(im.crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)))
    cw, ch = int(w * 0.7), int(h * 0.7)
    for x, y in ((0, 0), (w - cw, 0), (0, h - ch), (w - cw, h - ch)):
        out.append(im.crop((x, y, x + cw, y + ch)))
    out += [ImageOps.mirror(x) for x in out[:3]]
    return out


def ozellik(im):
    im = im.copy(); im.thumbnail((512, 512))
    ks = kirpimlar(im)
    return {"dh": np.array([dh(k) for k in ks]), "ph": np.array([ph(k) for k in ks]),
            "kor": np.array([(lambda a: (a - a.mean()) / (a.std() + 1e-6))(gri(k, 32)).ravel() for k in ks])}


def ac(p):
    with Image.open(p) as im:
        im.draft("RGB", (1024, 1024))
        return ImageOps.exif_transpose(im).convert("RGB")


def karsilastir(A, Bs):
    """A'nın tam görüntüsü ile B'nin bütün kırpımları (ve tersi): en küçük dHash/pHash, en büyük korelasyon."""
    md, mp, mk = 99, 99, -1.0
    for B in Bs:
        for x, y in ((A, B), (B, A)):
            d = (x["dh"][0][None, :] != y["dh"]).sum(1).min()
            q = (x["ph"][0][None, :] != y["ph"]).sum(1).min()
            k = float((y["kor"] @ x["kor"][0]).max() / x["kor"].shape[1])
            md, mp, mk = min(md, int(d)), min(mp, int(q)), max(mk, k)
    return md, mp, mk


def main():
    fs = {s: sorted(p for p in (SET / s).rglob("*") if p.is_file() and p.suffix.lower() in IMG) for s in ("gercek", "yapay")}
    F = {p: ozellik(ac(p)) for s in fs for p in fs[s]}
    rel = lambda p: p.relative_to(SET).as_posix()
    zin, gom = {}, {}
    for p in fs["yapay"]:
        zin[rel(p)] = c2pa_zincir(p)
        gom[rel(p)] = [ozellik(x) for x in gomulu_jpegler(p)]
    out = {"yapay": len(fs["yapay"]), "gercek": len(fs["gercek"]), "esik": "dHash<=10 ya da pHash<=10 ya da 32x32 korelasyon>=0,90 (kırpım/ayna dahil)"}
    yg, yy, gm = [], [], []
    for p in fs["yapay"]:
        best = max(((karsilastir(F[p], [F[g]]), rel(g)) for g in fs["gercek"]), key=lambda t: (t[0][2], -t[0][0] - t[0][1]))
        yg.append({"yapay": rel(p), "en_yakin_gercek": best[1], "d": best[0][0], "p": best[0][1], "kor": round(best[0][2], 3)})
        for e in gom[rel(p)]:
            b2 = max(((karsilastir(e, [F[g]]), rel(g)) for g in fs["gercek"]), key=lambda t: (t[0][2], -t[0][0] - t[0][1]))
            gm.append({"yapay": rel(p), "en_yakin_gercek": b2[1], "d": b2[0][0], "p": b2[0][1], "kor": round(b2[0][2], 3)})
    Y = fs["yapay"]
    for i in range(len(Y)):
        for j in range(i + 1, len(Y)):
            d, q, k = karsilastir(F[Y[i]], [F[Y[j]]])
            yy.append({"a": rel(Y[i]), "b": rel(Y[j]), "d": d, "p": q, "kor": round(k, 3)})
    supheli = lambda r: r["d"] <= 10 or r["p"] <= 10 or r["kor"] >= 0.90
    out["yapay_gercek_eslesme"] = [r for r in yg if supheli(r)]
    out["yapay_yapay_eslesme"] = [r for r in yy if supheli(r)]
    out["gomulu_kucuk_resim_sayisi"] = sum(len(v) for v in gom.values())
    out["gomulu_gercek_eslesme"] = [r for r in gm if supheli(r)]
    out["yapay_gercek_en_yakin_5"] = sorted(yg, key=lambda r: -r["kor"])[:5]
    out["yapay_yapay_en_yakin_5"] = sorted(yy, key=lambda r: -r["kor"])[:5]
    out["yapay_gercek_dagilim"] = {"min_d": min(r["d"] for r in yg), "min_p": min(r["p"] for r in yg), "max_kor": max(r["kor"] for r in yg)}
    out["yapay_yapay_dagilim"] = {"min_d": min(r["d"] for r in yy), "min_p": min(r["p"] for r in yy), "max_kor": max(r["kor"] for r in yy)}
    c = list(zin.values())
    out["c2pa_ozet"] = {
        "claim_uretici": dict(Counter("; ".join(z["claim_uretici"]) for z in c)),
        "kaynak_turleri": dict(Counter(",".join(z["kaynak_turleri"]) for z in c)),
        "manifest_sayisi": dict(Counter(z["manifest_sayisi"] for z in c)),
        "inputTo": sum(z["inputTo"] for z in c), "parentOf": sum(z["parentOf"] for z in c),
        "componentOf": sum(z["componentOf"] for z in c), "digitalCapture": sum(z["digitalCapture"] for z in c),
        "composite": sum(z["composite"] for z in c), "c2pa_thumbnail": sum(z["c2pa_thumbnail"] for z in c),
        "ingredient_dis_baglanti": sum(z["ingredient_dis_baglanti"] for z in c)}
    out["c2pa_dosya"] = zin
    json.dump(out, open(R5 / "kilitli4_sizinti.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=int)
    print(json.dumps({k: v for k, v in out.items() if k != "c2pa_dosya"}, ensure_ascii=False, indent=1, default=int))


if __name__ == "__main__":
    main()
