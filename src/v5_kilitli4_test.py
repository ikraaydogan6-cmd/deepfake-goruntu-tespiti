"""Kilitli test 4: protokol_v5 §9 + ek1 + ek2 + ek3 (ek3 testten önce yazılır). TEK SEFERLİK. Gerçek ve yapay birlikte.

  python -m src.v5_kilitli4_test --kuru        -> rastgele puanlarla rapor kodunu dener (kilitli görsel açmaz)
  python -m src.v5_kilitli4_test --tutarlilik  -> ön işlem tutarlılık kontrolü (yalnızca kalibrasyon görselleri)
  python -m src.v5_kilitli4_test --calistir    -> testi bir kez çalıştırır (kilitli4_BASLADI.json varsa reddeder)

Modeller: v5 (results/v5/v5_kural.json; birincil) ve v4 A (results/v4/v4_kural.json), yan yana.
"""
import argparse
import csv
import datetime
import json
import random
import re
import sys
from collections import Counter

import numpy as np
from scipy.stats import binomtest
from sklearn.metrics import roc_auc_score

from src.config import DATA_RAW, MODELS, RESULTS, ROOT
from src.v4_kilitli3_test import sha256, wilson

R5 = RESULTS / "v5"
K4 = DATA_RAW / "kilitli4"
ISARET = R5 / "kilitli4_BASLADI.json"
B, TOHUM = 2000, 0
H1, H2 = 0.90, 0.85


def kurallar():
    k5 = json.load(open(R5 / "v5_kural.json", encoding="utf-8"))
    k4 = json.load(open(RESULTS / "v4" / "v4_kural.json", encoding="utf-8"))
    return {"v5": {"ad": f"v5 ({k5['model']}; birincil)", "esik": k5["esik"], "alt": k5["bant_alt"], "ust": k5["bant_ust"],
                   "dosyalar": k5["dosyalar"], "model": k5["model"]},
            "v4A": {"ad": "v4 A (v4_l14_l4)", "esik": k4["esik"], "alt": k4["bant_alt"], "ust": k4["bant_ust"],
                    "dosyalar": [k4["dosya"]], "model": "v4_l14_l4"}}


def protokol_dogrula():
    for ad in ("protokol_v5", "protokol_v5_ek1", "protokol_v5_ek2", "protokol_v5_ek3"):
        h = (R5 / f"{ad}.sha256").read_text(encoding="utf-8").split()[0]
        if sha256(R5 / f"{ad}.md") != h:
            sys.exit(f"{ad}.md özeti uyuşmuyor")


def uretici(d):
    s = (d.get("grup", "") + " " + d["dosya"]).lower()
    if re.search(r"gemini|nano|banana|google", s):
        return "Gemini"
    if re.search(r"chatgpt|gpt|openai|dall", s):
        return "ChatGPT"
    return d.get("grup") or "belirtilmemiş"


def oran(d):
    """protokol_v5_ek3: görsel oranı dosyanın piksel boyutlarından (en yakın 3:4 / 9:16 / 4:3 / 16:9 / diğer)."""
    try:
        a = int(d["genislik"]) / int(d["yukseklik"])
    except (KeyError, ValueError, ZeroDivisionError):
        return "(bilinmiyor)"
    ad, v = min((("dikey 3:4", 3 / 4), ("dikey 9:16", 9 / 16), ("yatay 4:3", 4 / 3), ("yatay 16:9", 16 / 9)), key=lambda x: abs(x[1] - a))
    return ad if abs(v - a) <= 0.03 else "diğer"


def satirlar():
    sab = json.load(open(R5 / "kilitli4_sabitleme.json", encoding="utf-8"))
    rows = []
    for d in sab["dosyalar"] + [x for e in sab.get("ekler", []) for x in e["dosyalar"]]:
        r = {**d, "yol": K4 / d["dosya"], "y": int(d["sinif"] == "yapay")}
        r["kisi"] = d.get("kisi_telefon") or d.get("grup") or "(belirtilmemiş)"
        r["telefon"] = d.get("cihaz") or "(yok)" if not r["y"] else uretici(d)
        r["gorulme"] = d.get("cihaz_v5") or "" if not r["y"] else "yapay"
        r["oran"] = oran(d)
        rows.append(r)
    return sab, rows


def dosya_dogrula(rows):
    bad = [r["dosya"] for r in rows if not r["yol"].exists() or sha256(r["yol"]) != r["sha256"]]
    if bad:
        sys.exit(f"{len(bad)} dosyanın SHA-256 özeti uyuşmuyor: {bad[:5]}")


def bant(s, alt, ust):
    if not (alt < ust):
        return None
    return "gercek" if s < alt else ("belirsiz" if s < ust else "yapay")


def _ba(y, s, t, grp=None):
    y, s = np.asarray(y), np.asarray(s)
    if grp is None:
        return 0.5 * ((s[y == 0] < t).mean() + (s[y == 1] >= t).mean())
    grp = np.asarray(grp)
    r = np.mean([(s[(y == 0) & (grp == g)] < t).mean() for g in np.unique(grp[y == 0])])
    f = np.mean([(s[(y == 1) & (grp == g)] >= t).mean() for g in np.unique(grp[y == 1])])
    return 0.5 * (r + f)


def ozet(rows, m, K):
    t, alt, ust = K[m]["esik"], K[m]["alt"], K[m]["ust"]
    y = np.array([r["y"] for r in rows]); s = np.array([r[m] for r in rows])
    grp = np.array([r["telefon"] for r in rows])
    o = {"n_gercek": int((y == 0).sum()), "n_yapay": int((y == 1).sum())}
    if (y == 0).any():
        k = int((s[y == 0] < t).sum()); o["gercek_dogru"] = {"k": k, "oran": k / (y == 0).sum(), "wilson": wilson(k, (y == 0).sum())}
    if (y == 1).any():
        k = int((s[y == 1] >= t).sum()); o["yakalama"] = {"k": k, "oran": k / (y == 1).sum(), "wilson": wilson(k, (y == 1).sum())}
    if (y == 0).any() and (y == 1).any():
        o["dengeli"] = float(_ba(y, s, t)); o["dengeli_telefon_uretici_esit"] = float(_ba(y, s, t, grp))
        o["auc"] = float(roc_auc_score(y, s))
        rng = np.random.default_rng(TOHUM)
        gl = [np.where(grp == g)[0] for g in np.unique(grp)]
        bb, aa = [], []
        for _ in range(B):
            idx = np.concatenate([rng.choice(g, len(g)) for g in gl])
            bb.append(_ba(y[idx], s[idx], t)); aa.append(roc_auc_score(y[idx], s[idx]))
        o["dengeli_bootstrap_95"] = [float(np.percentile(bb, 2.5)), float(np.percentile(bb, 97.5))]
        o["auc_bootstrap_95"] = [float(np.percentile(aa, 2.5)), float(np.percentile(aa, 97.5))]
    if alt < ust:
        o["bant"] = {c: dict(Counter(bant(x, alt, ust) for x in s[y == k])) for c, k in (("gercek", 0), ("yapay", 1)) if (y == k).any()}
    o["ortanca_puan"] = {c: float(np.median(s[y == k])) for c, k in (("gercek", 0), ("yapay", 1)) if (y == k).any()}
    return o


def eslesik(rows, K):
    out = {}
    for sinif, k in (("gercek", 0), ("yapay", 1)):
        rr = [r for r in rows if r["y"] == k]
        if not rr:
            continue
        dog = lambda m: np.array([(r[m] < K[m]["esik"]) if k == 0 else (r[m] >= K[m]["esik"]) for r in rr])
        a, b = dog("v5"), dog("v4A")
        n10, n01 = int((a & ~b).sum()), int((~a & b).sum())
        out[sinif] = {"v5_dogru_v4A_yanlis": n10, "v5_yanlis_v4A_dogru": n01,
                      "mcnemar_kesin_p": float(binomtest(n10, n10 + n01, 0.5).pvalue) if n10 + n01 else 1.0,
                      "fark": float(a.mean() - b.mean())}
    y = np.array([r["y"] for r in rows])
    if (y == 0).any() and (y == 1).any():
        grp = np.array([r["telefon"] for r in rows])
        s5, s4 = np.array([r["v5"] for r in rows]), np.array([r["v4A"] for r in rows])
        rng = np.random.default_rng(TOHUM)
        gl = [np.where(grp == g)[0] for g in np.unique(grp)]
        d = []
        for _ in range(B):
            idx = np.concatenate([rng.choice(g, len(g)) for g in gl])
            d.append(_ba(y[idx], s5[idx], K["v5"]["esik"]) - _ba(y[idx], s4[idx], K["v4A"]["esik"]))
        out["dengeli_fark"] = {"fark": float(_ba(y, s5, K["v5"]["esik"]) - _ba(y, s4, K["v4A"]["esik"])),
                               "bootstrap_95": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]}
    return out


def rapor(rows, meta, K):
    res = {"meta": meta, "kurallar": K, "genel": {m: ozet(rows, m, K) for m in K}}
    mod = [r for r in rows if r["y"] == 1 or r.get("gunumuz", True)]
    res["hedefler"] = {}
    for m in K:
        g = res["genel"][m]
        res["hedefler"][m] = {"H1_gercek_dogru_gunumuz": g.get("gercek_dogru", {}).get("oran"),
                              "H1_saglandi": (g.get("gercek_dogru", {}).get("oran", 0) >= H1),
                              "H2_yakalama": g.get("yakalama", {}).get("oran"),
                              "H2_saglandi": (g.get("yakalama", {}).get("oran", 0) >= H2)}
    for ad, alan in (("telefon_uretici", "telefon"), ("kisi", "kisi"), ("gorulme", "gorulme"), ("oran", "oran")):
        res[ad] = {g: {m: ozet([r for r in rows if r[alan] == g], m, K) for m in K} for g in sorted({r[alan] for r in rows})}
    res["eslesik"] = eslesik(rows, K)
    del mod
    return res


def f2(x):
    return "–" if x is None else f"{x:.3f}".replace(".", ",")


def ci(w):
    return f"[{f2(w[0])}, {f2(w[1])}]"


def md(res):
    K, m = res["kurallar"], res["meta"]
    L = ["# Kilitli test 4: sonuç", "", f"- Zaman: {m['zaman']}{' — KURU ÇALIŞTIRMA (rastgele puanlar)' if m.get('KURU') else ''}",
         "- Protokol: `protokol_v5.md` §9 + `protokol_v5_ek1.md` + `protokol_v5_ek2.md` + `protokol_v5_ek3.md`. Tek seferlik çalıştırma.",
         f"- Set: {res['genel']['v5']['n_gercek']} gerçek, {res['genel']['v5']['n_yapay']} yapay.", "",
         "## 1. Genel", "", "| model | eşik | dengeli doğruluk [%95 bootstrap] | gerçek doğruluğu [Wilson] | yakalama [Wilson] | AUC [%95] | dengeli (telefon/üretici eşit) |",
         "|---|---|---|---|---|---|---|"]
    for k, o in res["genel"].items():
        g, y = o.get("gercek_dogru"), o.get("yakalama")
        L.append(f"| {K[k]['ad']} | {f2(K[k]['esik'])} | **{f2(o.get('dengeli'))}** {ci(o['dengeli_bootstrap_95']) if 'dengeli_bootstrap_95' in o else ''} | "
                 f"{g['k'] if g else '–'}/{o['n_gercek']} = {f2(g['oran'] if g else None)} {ci(g['wilson']) if g else ''} | "
                 f"{y['k'] if y else '–'}/{o['n_yapay']} = {f2(y['oran'] if y else None)} {ci(y['wilson']) if y else ''} | "
                 f"{f2(o.get('auc'))} {ci(o['auc_bootstrap_95']) if 'auc_bootstrap_95' in o else ''} | {f2(o.get('dengeli_telefon_uretici_esit'))} |")
    L += ["", "## 2. Hedefler (önceden yazıldı)", "", "| model | H1: gerçek doğruluğu ≥ 0,90 | H2: yakalama ≥ 0,85 |", "|---|---|---|"]
    for k, h in res["hedefler"].items():
        L.append(f"| {K[k]['ad']} | {f2(h['H1_gercek_dogru_gunumuz'])} ({'sağlandı' if h['H1_saglandi'] else 'sağlanmadı'}) | "
                 f"{f2(h['H2_yakalama'])} ({'sağlandı' if h['H2_saglandi'] else 'sağlanmadı'}) |")
    L += ["", "## 3. Bant dağılımı", ""]
    for k, o in res["genel"].items():
        if "bant" in o:
            L.append(f"- {K[k]['ad']}: " + "; ".join(f"{c}: " + ", ".join(f"{b} {o['bant'][c].get(b, 0)}" for b in ("gercek", "belirsiz", "yapay"))
                                                   for c in o["bant"]))
    for ad, bas in (("telefon_uretici", "Telefon / üretici"), ("kisi", "Kişi / grup"), ("gorulme", "Telefon modeli eğitimde görüldü mü"),
                    ("oran", "Görsel oranı (dosya boyutlarından)")):
        L += ["", f"## {bas} bazında", "", "| grup | n | " + " | ".join(K[k]["ad"] for k in K) + " |", "|---|---|" + "---|" * len(K)]
        for g, d in res[ad].items():
            o0 = next(iter(d.values()))
            n = o0["n_gercek"] + o0["n_yapay"]
            cell = lambda o: (f"gerçek {f2(o['gercek_dogru']['oran'])} {ci(o['gercek_dogru']['wilson'])}" if "gercek_dogru" in o else "") + \
                             (f" yakalama {f2(o['yakalama']['oran'])} {ci(o['yakalama']['wilson'])}" if "yakalama" in o else "")
            L.append(f"| {g} | {n} | " + " | ".join(cell(o) for o in d.values()) + " |")
    e = res["eslesik"]
    L += ["", "## Eşli karşılaştırma: v5 ile v4 A (aynı dosyalar)", ""]
    for s in ("gercek", "yapay"):
        if s in e:
            L.append(f"- {s}: v5 doğru / v4 A yanlış {e[s]['v5_dogru_v4A_yanlis']}, tersi {e[s]['v5_yanlis_v4A_dogru']}; "
                     f"McNemar kesin p = {e[s]['mcnemar_kesin_p']:.3g}; fark {f2(e[s]['fark'])}")
    if "dengeli_fark" in e:
        L.append(f"- Dengeli doğruluk farkı (v5 − v4 A): {f2(e['dengeli_fark']['fark'])} {ci(e['dengeli_fark']['bootstrap_95'])} (telefon/üretici içinde bootstrap)")
    L += ["", "Test sonucu görüldükten sonra model, eşik ve bantlar değiştirilmez (protokol_v5 §9.2).", "",
          "![puan dağılımı](kilitli4_puan_dagilimi.png)", ""]
    return "\n".join(L)


def grafik(rows, K):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    lg = lambda p: np.log(np.clip(p, 1e-5, 1 - 1e-5) / (1 - np.clip(p, 1e-5, 1 - 1e-5)))
    fig, axs = plt.subplots(2, 1, figsize=(9, 6.5), sharex=True)
    bins = np.linspace(-12, 10, 67)
    for ax, m in zip(axs, ("v5", "v4A")):
        for k, c, ad in ((0, "#2f855a", "gerçek"), (1, "#c53030", "yapay")):
            ax.hist(lg(np.array([r[m] for r in rows if r["y"] == k])), bins=bins, alpha=0.6, color=c, label=f"{ad} (n={sum(r['y'] == k for r in rows)})")
        ax.axvline(lg(K[m]["esik"]), color="k", lw=1.6, label=f"eşik {K[m]['esik']:.3f}")
        if K[m]["alt"] < K[m]["ust"]:
            ax.axvspan(lg(K[m]["alt"]), lg(K[m]["ust"]), color="grey", alpha=0.25, label="belirsiz bant")
        ax.set_title(K[m]["ad"], fontsize=10, loc="left"); ax.set_ylabel("dosya sayısı"); ax.legend(fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    ticks = [1e-4, 1e-3, 0.01, 0.05, 0.2, 0.5, 0.8, 0.95, 0.99, 0.999]
    axs[-1].set_xticks(lg(np.array(ticks))); axs[-1].set_xticklabels([str(t) for t in ticks])
    axs[-1].set_xlabel("puan (logit ekseni)")
    fig.suptitle("Kilitli test 4: puan dağılımı", fontsize=11); fig.tight_layout()
    fig.savefig(R5 / "kilitli4_puan_dagilimi.png", dpi=130)


def skorlayicilar(K):
    from src.v4_boyut_kontrol import scorer as s4
    from src.v5_sec import scorer as s5
    return {"v5": lambda: s5(K["v5"]["model"]), "v4A": lambda: s4("v4_l14_l4")}


def tutarlilik():
    from PIL import Image, ImageOps
    from src.v4_data import read_manifest as rm4
    from src.v5_data import read_manifest as rm5
    from src.v5_sec import cal_puan
    K = kurallar()
    out = {}
    for m, rows, ref in (("v5", [r for r in rm5() if r["split"] == "cal"], lambda: cal_puan(K["v5"]["model"])),
                         ("v4A", [r for r in rm4() if r["split"] == "cal"], lambda: np.load(RESULTS / "v4" / "cal_v4_l14_l4.npy").mean(1))):
        idx = random.Random(0).sample(range(len(rows)), 8)
        rv, f = ref(), skorlayicilar(K)[m]()
        d = []
        for i in idx:
            with Image.open(ROOT / rows[i]["src"]) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
            d.append(abs(f(im) - float(rv[i])))
        out[m] = max(d)
        del f
        import torch; torch.cuda.empty_cache()
    print("en büyük mutlak fark:", out, flush=True)
    json.dump(out, open(R5 / "kilitli4_tutarlilik.json", "w", encoding="utf-8"), indent=1)
    return all(v <= 0.02 for v in out.values())


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--kuru", action="store_true"); g.add_argument("--tutarlilik", action="store_true")
    g.add_argument("--calistir", action="store_true")
    a = ap.parse_args()
    if a.kuru:  # kuru çalıştırma: sahte satırlar, kilitli dosya açılmaz, protokol/kural dosyası gerekmez
        K = {"v5": {"ad": "v5 (kuru)", "esik": 0.3, "alt": 0.2, "ust": 0.5, "model": "x"},
             "v4A": {"ad": "v4 A (kuru)", "esik": 0.0814, "alt": 0.126, "ust": 0.164, "model": "v4_l14_l4"}}
        rng = np.random.default_rng(1)
        rows = []
        for i in range(140):
            y = int(i >= 70)
            rows.append({"dosya": f"x{i}", "y": y, "telefon": ["Apple iPhone 16", "Samsung Galaxy S24", "Gemini", "ChatGPT"][2 * y + i % 2],
                         "kisi": f"k{i % 3}", "gorulme": "yapay" if y else ["görülmemiş", "eğitimde görülmüş"][i % 2],
                         "oran": ["dikey 3:4", "dikey 9:16", "yatay 4:3"][i % 3],
                         "v5": float(rng.beta(1 + 4 * y, 5 - 3 * y)), "v4A": float(rng.beta(1 + 3 * y, 5 - 3 * y))})
        res = rapor(rows, {"zaman": datetime.datetime.now().isoformat(timespec="seconds"), "KURU": True}, K)
        print(md(res)); grafik(rows, K)
        (R5 / "kilitli4_puan_dagilimi.png").unlink()
        return
    protokol_dogrula()
    if a.tutarlilik:
        sys.exit(0 if tutarlilik() else 1)
    K = kurallar()
    sab, rows = satirlar()
    meta = {"zaman": datetime.datetime.now().isoformat(timespec="seconds"),
            "model_sha256": {m: [sha256(ROOT / f) for f in K[m]["dosyalar"]] for m in K}}
    if ISARET.exists():
        sys.exit("kilitli4_BASLADI.json var: test daha önce başlatıldı, yeniden çalıştırılmaz.")
    t = json.load(open(R5 / "kilitli4_tutarlilik.json", encoding="utf-8"))
    if not all(v <= 0.02 for v in t.values()):
        sys.exit("ön işlem tutarlılık kontrolü geçmedi")
    dosya_dogrula(rows)
    json.dump({**meta, "n": len(rows), "not": "Kilitli test 4 başlatıldı (tek seferlik). Yeniden çalıştırma."},
              open(ISARET, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    import pillow_heif
    import torch
    from PIL import Image, ImageOps
    pillow_heif.register_heif_opener(); Image.MAX_IMAGE_PIXELS = None
    for m, mk in skorlayicilar(K).items():
        f = mk()
        for i, r in enumerate(rows):
            with Image.open(r["yol"]) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
            r[m] = float(f(im))
            if i % 50 == 0:
                print(m, i + 1, "/", len(rows), flush=True)
        del f; torch.cuda.empty_cache()
    with open(R5 / "kilitli4_puanlar.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["dosya", "sinif", "kisi", "telefon_uretici", "gorulme", "puan_v5", "puan_v4A", "karar_v5", "karar_v4A", "bant_v5", "bant_v4A"])
        for r in rows:
            wr.writerow([r["dosya"], "yapay" if r["y"] else "gercek", r["kisi"], r["telefon"], r["gorulme"], f"{r['v5']:.6f}", f"{r['v4A']:.6f}"] +
                        ["yapay" if r[m] >= K[m]["esik"] else "gercek" for m in ("v5", "v4A")] +
                        [bant(r[m], K[m]["alt"], K[m]["ust"]) for m in ("v5", "v4A")])
    res = rapor(rows, meta, K)
    json.dump(res, open(R5 / "kilitli4_sonuc.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    grafik(rows, K)
    (R5 / "kilitli4_sonuc.md").write_text(md(res), encoding="utf-8")
    print(md(res))


if __name__ == "__main__":
    main()
