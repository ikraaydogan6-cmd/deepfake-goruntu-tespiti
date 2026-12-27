"""Kilitli test 3 (arkadaş seti): protokol_v4 §8 + protokol_v4_ek1. TEK SEFERLİK.

  python -m src.v4_kilitli3_test --kuru      -> rastgele puanlarla rapor kodunu dener (kilitli görsel açmaz, işaret yazmaz)
  python -m src.v4_kilitli3_test --tutarlilik -> ön işlem tutarlılık kontrolü (yalnızca kalibrasyon görselleri)
  python -m src.v4_kilitli3_test --calistir   -> testi bir kez çalıştırır (kilitli3_BASLADI.json varsa reddeder)
"""
import argparse
import csv
import datetime
import hashlib
import json
import random
import sys
from collections import Counter

import numpy as np
from scipy.stats import binomtest

from src.config import DATA_RAW, MODELS, RESULTS, ROOT

R4 = RESULTS / "v4"
K3 = DATA_RAW / "arkadas_seti"
ISARET = R4 / "kilitli3_BASLADI.json"
B, TOHUM = 2000, 0
TEL = {"iPhone 17": "iPhone 17", "2312DRA50G": "Redmi Note 13 Pro 5G (2312DRA50G)", "Redmi Note 8": "Redmi Note 8"}
_kA = json.load(open(R4 / "v4_kural.json", encoding="utf-8"))
_kB = json.load(open(R4 / "deneme_v4_l14_l4_tel2.json", encoding="utf-8"))["kalibrasyon"]
# kural adı -> (model anahtarı, tek eşik, bant alt, bant üst)
KURALLAR = {
    "A (v4_l14_l4)": ("v4_l14_l4", _kA["esik"], _kA["bant_alt"], _kA["bant_ust"]),
    "mevcut, eşik 0,202": ("mevcut", 0.20197141662240028, None, None),
    "mevcut, ek4 (0,455; 0,33/0,56)": ("mevcut", 0.455, 0.33, 0.56),
    "B (v4_l14_l4_tel2; betimleyici)": ("v4_l14_l4_tel2", _kB["esik"], _kB["bantlar"]["alt"], _kB["bantlar"]["ust"]),
}
MODELLER = ["v4_l14_l4", "mevcut", "v4_l14_l4_tel2"]
KARSILASTIRMA = [("A (v4_l14_l4)", "mevcut, eşik 0,202"), ("A (v4_l14_l4)", "mevcut, ek4 (0,455; 0,33/0,56)"),
                 ("A (v4_l14_l4)", "B (v4_l14_l4_tel2; betimleyici)")]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def wilson(k, n, z=1.959964):
    if n == 0:
        return [float("nan")] * 2
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]


def protokol_dogrula():
    for ad in ("protokol_v4", "protokol_v4_ek1"):
        h = (R4 / f"{ad}.sha256").read_text(encoding="utf-8").split()[0]
        if sha256(R4 / f"{ad}.md") != h:
            sys.exit(f"{ad}.md özeti uyuşmuyor")


def satirlar():
    sab = json.load(open(R4 / "kilitli3_sabitleme.json", encoding="utf-8"))
    rows = []
    for d in sab["dosyalar"]:
        tel = next(v for k, v in TEL.items() if k in d["model"])
        mp = d["genislik"] * d["yukseklik"] / 1e6
        rows.append({**d, "telefon": tel, "yol": K3 / d["dosya"],
                     "mp_grup": "<10" if mp < 10 else ("10-20" if mp < 20 else ">=20")})
    return sab, rows


def dosya_dogrula(rows):
    bad = [r["dosya"] for r in rows if not r["yol"].exists() or sha256(r["yol"]) != r["sha256"]]
    if bad:
        sys.exit(f"{len(bad)} dosyanın SHA-256 özeti uyuşmuyor: {bad[:5]}")


def bant(s, alt, ust):
    return "gercek" if s < alt else ("belirsiz" if s < ust else "yapay")


def ozet(rows, kural):
    m, t, alt, ust = KURALLAR[kural]
    s = np.array([r[m] for r in rows])
    k = int((s < t).sum())
    o = {"n": len(rows), "dogru": k, "oran": k / len(rows), "wilson": wilson(k, len(rows)),
         "ortanca_puan": float(np.median(s))}
    if alt is not None:
        c = Counter(bant(x, alt, ust) for x in s)
        o["bant"] = {b: {"n": c[b], "oran": c[b] / len(rows), "wilson": wilson(c[b], len(rows))}
                     for b in ("gercek", "belirsiz", "yapay")}
    return o


def eslesik(rows, k1, k2):
    m1, t1, *_ = KURALLAR[k1]
    m2, t2, *_ = KURALLAR[k2]
    a = np.array([r[m1] < t1 for r in rows]); b = np.array([r[m2] < t2 for r in rows])
    n10, n01 = int((a & ~b).sum()), int((~a & b).sum())
    p = binomtest(n10, n10 + n01, 0.5).pvalue if n10 + n01 else 1.0
    tel = np.array([r["telefon"] for r in rows])
    rng = np.random.default_rng(TOHUM)
    gruplar = [np.where(tel == g)[0] for g in sorted(set(tel))]
    fark = []
    for _ in range(B):
        idx = np.concatenate([rng.choice(g, len(g)) for g in gruplar])
        fark.append(a[idx].mean() - b[idx].mean())
    return {"ilk_dogru_ikinci_yanlis": n10, "ilk_yanlis_ikinci_dogru": n01, "mcnemar_kesin_p": float(p),
            "fark": float(a.mean() - b.mean()),
            "fark_bootstrap_95": [float(np.percentile(fark, 2.5)), float(np.percentile(fark, 97.5))]}


def rapor(rows, meta):
    res = {"meta": meta, "kurallar": {k: {"model": v[0], "esik": v[1], "bant_alt": v[2], "bant_ust": v[3]}
                                      for k, v in KURALLAR.items()}}
    res["genel"] = {k: ozet(rows, k) for k in KURALLAR}
    for ad, alan in (("telefon", "telefon"), ("klasor", "ust_klasor"), ("bicim", "bicim"), ("mp", "mp_grup")):
        res[ad] = {g: {k: ozet([r for r in rows if r[alan] == g], k) for k in KURALLAR}
                   for g in sorted({r[alan] for r in rows})}
    res["eslesik"] = {f"{a} vs {b}": eslesik(rows, a, b) for a, b in KARSILASTIRMA}
    return res


def f2(x):
    return f"{x:.3f}".replace(".", ",")


def ci(w):
    return f"[{f2(w[0])}, {f2(w[1])}]"


def md(res):
    m = res["meta"]
    L = ["# Kilitli test 3 (arkadaş seti): sonuç", "",
         f"- Zaman: {m['zaman']}{' — KURU ÇALIŞTIRMA (rastgele puanlar)' if m.get('KURU') else ''}",
         "- Protokol: `protokol_v4.md` §8 + `protokol_v4_ek1.md`. Tek seferlik çalıştırma.",
         f"- Set: {res['genel']['A (v4_l14_l4)']['n']} gerçek fotoğraf, 0 yapay. 3 telefon modeli, 2–3 kişi.",
         "- Yalnızca gerçek fotoğraf olduğu için AUC ve dengeli doğruluk yok. Ölçüt: gerçek doğruluğu, yani 'gerçek' denen fotoğrafların oranı.", "",
         "## 1. Genel", "",
         "| kural | eşik | gerçek doğruluğu | %95 Wilson | ortanca puan | bant: gerçek / belirsiz / yapay |",
         "|---|---|---|---|---|---|"]
    for k, o in res["genel"].items():
        t = res["kurallar"][k]
        b = " / ".join(f"{o['bant'][x]['n']} ({f2(o['bant'][x]['oran'])})" for x in ("gercek", "belirsiz", "yapay")) \
            if "bant" in o else "–"
        L.append(f"| {k} | {f2(t['esik'])} | {o['dogru']}/{o['n']} = **{f2(o['oran'])}** | {ci(o['wilson'])} | "
                 f"{o['ortanca_puan']:.4f} | {b} |")
    for ad, bas in (("telefon", "Telefon"), ("klasor", "Klasör"), ("bicim", "Biçim"), ("mp", "Megapiksel")):
        L += ["", f"## {bas} bazında", "", "| grup | n | " + " | ".join(KURALLAR) + " |",
              "|---|---|" + "---|" * len(KURALLAR)]
        for g, d in res[ad].items():
            n = next(iter(d.values()))["n"]
            L.append(f"| {g} | {n} | " + " | ".join(f"{f2(o['oran'])} {ci(o['wilson'])}" for o in d.values()) + " |")
        if ad == "telefon":
            L += ["", "Bant dağılımı (gerçek / belirsiz / yapay) ve ortanca puan:", "",
                  "| telefon | " + " | ".join(k for k in KURALLAR if KURALLAR[k][2] is not None) + " |",
                  "|---|" + "---|" * sum(KURALLAR[k][2] is not None for k in KURALLAR)]
            for g, d in res[ad].items():
                L.append(f"| {g} | " + " | ".join(
                    "/".join(str(o['bant'][x]['n']) for x in ("gercek", "belirsiz", "yapay")) + f" (ort. {o['ortanca_puan']:.3f})"
                    for k, o in d.items() if "bant" in o) + " |")
    L += ["", "## Eşli karşılaştırmalar (aynı fotoğraflar)", "",
          "| karşılaştırma | ilk doğru, ikinci yanlış | ilk yanlış, ikinci doğru | McNemar kesin p | doğruluk farkı | %95 bootstrap (telefon içi) |",
          "|---|---|---|---|---|---|"]
    for k, e in res["eslesik"].items():
        L.append(f"| {k} | {e['ilk_dogru_ikinci_yanlis']} | {e['ilk_yanlis_ikinci_dogru']} | {e['mcnemar_kesin_p']:.3g} | "
                 f"{f2(e['fark'])} | {ci(e['fark_bootstrap_95'])} |")
    L += ["", "B karşılaştırması yalnızca betimleyicidir; model seçimi yapılmaz (ek1 §3).",
          "Test sonucu görüldükten sonra hiçbir eşik, bant veya model değiştirilmez (ek1 §6).", "",
          "![puan dağılımı](kilitli3_puan_dagilimi.png)", ""]
    return "\n".join(L)


def grafik(rows, res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(3, 1, figsize=(9, 8.5), sharex=True)
    lg = lambda p: np.log(np.clip(p, 1e-5, 1 - 1e-5) / (1 - np.clip(p, 1e-5, 1 - 1e-5)))
    renk = {"iPhone 17": "#4C72B0", "Redmi Note 13 Pro 5G (2312DRA50G)": "#DD8452", "Redmi Note 8": "#55A868"}
    bas = {"v4_l14_l4": "A v4_l14_l4 (birincil)", "mevcut": "mevcut clipft_l14_l4", "v4_l14_l4_tel2": "B v4_l14_l4_tel2 (betimleyici)"}
    bins = np.linspace(-12, 8, 61)
    for ax, m in zip(axs, MODELLER):
        ax.hist([lg(np.array([r[m] for r in rows if r["telefon"] == tel])) for tel in renk], bins=bins, stacked=True,
                color=list(renk.values()), label=[f"{tel} (n={sum(r['telefon'] == tel for r in rows)})" for tel in renk])
        for k, (mm, t, alt, ust) in KURALLAR.items():
            if mm != m:
                continue
            ek = "ek4 tek eşik" if (m == "mevcut" and alt is not None) else "tek eşik"
            ax.axvline(lg(t), color="k", lw=1.6, ls="--" if ek == "ek4 tek eşik" else "-", label=f"{ek} {t:.3f}")
            if alt is not None:
                ax.axvspan(lg(alt), lg(ust), color="grey", alpha=0.25, label=f"belirsiz bant {alt:.3f}–{ust:.3f}")
        ax.set_title(bas[m], fontsize=10, loc="left")
        ax.set_ylabel("fotoğraf sayısı")
        ax.legend(fontsize=7, loc="upper left")
        ax.spines[["top", "right"]].set_visible(False)
    ticks = [1e-4, 1e-3, 0.01, 0.05, 0.2, 0.5, 0.8, 0.95, 0.99]
    axs[-1].set_xticks(lg(np.array(ticks))); axs[-1].set_xticklabels([str(t) for t in ticks])
    axs[-1].set_xlabel("puan (yapay olasılığı; logit ekseni). Eşiğin solu = 'gerçek' (doğru karar)")
    fig.suptitle("Kilitli test 3: 354 gerçek fotoğrafın puan dağılımı", fontsize=11)
    fig.tight_layout()
    fig.savefig(R4 / "kilitli3_puan_dagilimi.png", dpi=130)


def tutarlilik():
    """Betiğin ön işlemi ile kalibrasyon puanları aynı mı? Yalnızca kalibrasyon görselleri (kilitli veri yok)."""
    from src.v4_boyut_kontrol import scorer
    from src.v4_data import read_manifest
    from PIL import Image, ImageOps
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    idx = random.Random(0).sample(range(len(cal)), 8)
    out = {}
    for m, npy in (("v4_l14_l4", "cal_v4_l14_l4.npy"), ("mevcut", "cal_mevcut_clipft_l14_l4.npy"),
                   ("v4_l14_l4_tel2", "cal_v4_l14_l4_tel2.npy")):
        ref = np.load(R4 / npy).mean(1)
        f = scorer(m)
        d = []
        for i in idx:
            with Image.open(ROOT / cal[i]["src"]) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
            d.append(abs(f(im) - float(ref[i])))
        out[m] = max(d)
        del f
        import torch; torch.cuda.empty_cache()
    print("en büyük mutlak fark:", out, flush=True)
    json.dump(out, open(R4 / "kilitli3_tutarlilik.json", "w", encoding="utf-8"), indent=1)
    return all(v <= 0.02 for v in out.values())


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--kuru", action="store_true")
    g.add_argument("--tutarlilik", action="store_true")
    g.add_argument("--calistir", action="store_true")
    a = ap.parse_args()
    protokol_dogrula()
    if a.tutarlilik:
        sys.exit(0 if tutarlilik() else 1)
    sab, rows = satirlar()
    meta = {"zaman": datetime.datetime.now().isoformat(timespec="seconds"),
            "model_sha256": {m: sha256(MODELS / ("v3_clipft_l14_l4_best.pt" if m == "mevcut" else f"v4_{m}_best.pt"))
                             for m in MODELLER}}
    if a.kuru:
        rng = np.random.default_rng(1)
        for r in rows:
            for m in MODELLER:
                r[m] = float(rng.beta(1, 6))
        res = rapor(rows, {**meta, "KURU": True})
        print(md(res))
        return
    if ISARET.exists():
        sys.exit("kilitli3_BASLADI.json var: test daha önce başlatıldı, yeniden çalıştırılmaz.")
    t = json.load(open(R4 / "kilitli3_tutarlilik.json", encoding="utf-8"))
    if not all(v <= 0.02 for v in t.values()):
        sys.exit("ön işlem tutarlılık kontrolü geçmedi")
    dosya_dogrula(rows)
    json.dump({**meta, "n": len(rows), "not": "Kilitli test 3 başlatıldı (tek seferlik). Yeniden çalıştırma."},
              open(ISARET, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    import pillow_heif
    import torch
    from PIL import Image, ImageOps
    from src.v4_boyut_kontrol import scorer
    pillow_heif.register_heif_opener()
    Image.MAX_IMAGE_PIXELS = None
    for m in MODELLER:
        f = scorer(m)
        for i, r in enumerate(rows):
            with Image.open(r["yol"]) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
            r[m] = float(f(im))
            if i % 50 == 0:
                print(m, i + 1, "/", len(rows), flush=True)
        del f
        torch.cuda.empty_cache()
    with open(R4 / "kilitli3_puanlar.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["dosya", "telefon", "ust_klasor", "bicim", "genislik", "yukseklik", "mp_grup",
                     "puan_A", "puan_mevcut", "puan_B"] + [f"karar: {k}" for k in KURALLAR])
        for r in rows:
            wr.writerow([r["dosya"], r["telefon"], r["ust_klasor"], r["bicim"], r["genislik"], r["yukseklik"], r["mp_grup"],
                         f"{r['v4_l14_l4']:.6f}", f"{r['mevcut']:.6f}", f"{r['v4_l14_l4_tel2']:.6f}"] +
                        [("yapay" if r[v[0]] >= v[1] else "gercek") + (f" / bant {bant(r[v[0]], v[2], v[3])}" if v[2] else "")
                         for v in KURALLAR.values()])
    res = rapor(rows, meta)
    json.dump(res, open(R4 / "kilitli3_sonuc.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    grafik(rows, res)
    (R4 / "kilitli3_sonuc.md").write_text(md(res), encoding="utf-8")
    print(json.dumps({k: (v["dogru"], v["n"], round(v["oran"], 3)) for k, v in res["genel"].items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
