"""Kilitli test 2 — protokol_ek3.md'ye göre TEK SEFERLİK değerlendirme.

  python -m src.v3_kilitli2_test --kuru   -> rastgele puanlarla rapor kodunu dener (kilitli görsel açmaz, işaret yazmaz)
  python -m src.v3_kilitli2_test --calistir -> testi bir kez çalıştırır (kilitli2_BASLADI.json varsa reddeder)
Çıktılar: results/v3/kilitli2_sonuc.{json,md}, kilitli2_puanlar.csv
"""
import argparse
import csv
import datetime
import hashlib
import json
import sys
from collections import Counter

import numpy as np
from sklearn.metrics import roc_auc_score

from src.config import DATA_RAW, MODELS, RESULTS, ROOT

V3 = RESULTS / "v3"
K2 = DATA_RAW / "kilitli2"
MODEL = "clipft_l14_l4"
ARCH = "vit_large_patch14_clip_224.openai"
ESIK = 0.20197141662240028
ISARET = V3 / "kilitli2_BASLADI.json"
B, TOHUM = 2000, 0


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def wilson(k, n, z=1.959964):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def metrics(y, s, t=ESIK):
    pred = (s >= t).astype(int)
    tnr = float(np.mean(pred[y == 0] == 0))
    tpr = float(np.mean(pred[y == 1] == 1))
    return {"dengeli": (tnr + tpr) / 2, "gercek_dogru": tnr, "yakalama": tpr,
            "auc": float(roc_auc_score(y, s)) if len(set(y)) == 2 else float("nan")}


def bootstrap(y, s):
    rng = np.random.default_rng(TOHUM)
    i0, i1 = np.where(y == 0)[0], np.where(y == 1)[0]
    ba, auc = [], []
    for _ in range(B):
        idx = np.concatenate([rng.choice(i0, len(i0)), rng.choice(i1, len(i1))])
        m = metrics(y[idx], s[idx])
        ba.append(m["dengeli"]); auc.append(m["auc"])
    q = lambda a: [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
    return {"dengeli": q(ba), "auc": q(auc)}


def verify():
    """Protokol hash'leri ve iki klasörün sabitlemesi; bir uyuşmazlıkta durur."""
    for line in open(V3 / "protokol.sha256", encoding="utf-8"):
        h, p = line.strip().split(" *")
        if sha256(ROOT / p) != h:
            sys.exit(f"protokol hash uyuşmuyor: {p}")
    ger = json.load(open(V3 / "kilitli2_gercek_sabitleme.json", encoding="utf-8"))["dosyalar"]
    yap = json.load(open(V3 / "kilitli2_yapay_sabitleme.json", encoding="utf-8"))
    if sha256(V3 / "kilitli2_eslesme.csv") != yap["eslesme_csv_sha256"]:
        sys.exit("eşleşme CSV'si sabitlemeden sonra değişmiş")
    for sub, lst in (("gercek", ger), ("yapay", yap["dosyalar"])):
        disk = sorted(p.name for p in (K2 / sub).iterdir() if p.is_file())
        if disk != sorted(d["dosya"] for d in lst):
            sys.exit(f"{sub}: klasör içeriği sabitlemeyle uyuşmuyor")
        for d in lst:
            if sha256(K2 / sub / d["dosya"]) != d["sha256"]:
                sys.exit(f"{sub}/{d['dosya']}: SHA-256 uyuşmuyor")
    return ger, yap["dosyalar"]


def mp_grp(w, h):
    return "~1 MP" if w * h < 2e6 else "~4 MP"


def report(rows, meta):
    y = np.array([r["etiket"] for r in rows]); s = np.array([r["puan"] for r in rows])
    m = metrics(y, s)
    n0, n1 = int((y == 0).sum()), int((y == 1).sum())
    k0, k1 = int(((s < ESIK) & (y == 0)).sum()), int(((s >= ESIK) & (y == 1)).sum())
    res = {**meta, "esik": ESIK, "n_gercek": n0, "n_yapay": n1, "genel": m,
           "wilson": {"gercek_dogru": wilson(k0, n0), "yakalama": wilson(k1, n1)},
           "bootstrap_95": bootstrap(y, s),
           "karisiklik": {"gercek->gercek": k0, "gercek->yapay": n0 - k0, "yapay->yapay": k1, "yapay->gercek": n1 - k1}}
    real_s = s[y == 0]

    def sub(sel):
        ss = s[sel]; yy = y[sel]
        k = int((ss >= ESIK).sum()) if yy[0] == 1 else int((ss < ESIK).sum())
        o = {"n": int(sel.sum()), "dogru": k, "oran": k / sel.sum(), "wilson": wilson(k, int(sel.sum())),
             "ortanca_puan": float(np.median(ss))}
        if yy[0] == 1:
            o["auc_tum_gerceklere_karsi"] = float(roc_auc_score(np.r_[np.zeros(len(real_s)), np.ones(len(ss))],
                                                                np.r_[real_s, ss]))
        return o

    alt = {"kayit_yolu": {}, "cozunurluk": {}, "kayit_yolu_x_cozunurluk": {}, "gercek_boyut": {}, "gercek_model": {}}
    for key, f in (("kayit_yolu", lambda r: r["kayit_yolu"]), ("cozunurluk", lambda r: r["mp_grup"]),
                   ("kayit_yolu_x_cozunurluk", lambda r: f"{r['kayit_yolu']} / {r['mp_grup']}")):
        for g in sorted({f(r) for r in rows if r["etiket"] == 1}):
            alt[key][g] = sub(np.array([r["etiket"] == 1 and f(r) == g for r in rows]))
    for key, f in (("gercek_boyut", lambda r: r["boyut_grup"]), ("gercek_model", lambda r: r["telefon"])):
        for g in sorted({f(r) for r in rows if r["etiket"] == 0}):
            alt[key][g] = sub(np.array([r["etiket"] == 0 and f(r) == g for r in rows]))
    res["alt_gruplar"] = alt
    byno = {}
    for r in rows:
        byno.setdefault(r["istek_no"], {})[r["etiket"]] = r["puan"]
    pairs = [v[1] > v[0] for v in byno.values() if len(v) == 2]
    res["eslesmis_cift_yapay_buyuk"] = {"n": len(pairs), "oran": float(np.mean(pairs))}
    res["yanlis"] = [{k: r[k] for k in ("dosya", "sinif", "istek_no", "puan", "boyut", "kayit_yolu", "mp_grup")}
                     for r in sorted(rows, key=lambda r: r["puan"])
                     if (r["puan"] >= ESIK) != bool(r["etiket"])]
    return res


def md(res):
    g, w, bs = res["genel"], res["wilson"], res["bootstrap_95"]
    f = lambda x: f"{x:.3f}"
    ci = lambda a: f"[{a[0]:.3f}, {a[1]:.3f}]"
    L = ["# Kilitli test 2 — sonuç (tek seferlik, protokol_ek3.md)", "",
         f"- **Çalıştırma:** {res['zaman']}. Model `{MODEL}`, model SHA-256 `{res['model_sha256'][:16]}…`, eşik {ESIK:.3f} (≥ eşik → yapay). Test bir kez çalıştırıldı; model ve eşik değiştirilmedi.",
         f"- **Veri:** {res['n_gercek']} gerçek (2 Xiaomi telefon, tek etkinlik) ve {res['n_yapay']} Gemini görseli.", "",
         "## Birincil sonuç", "",
         "| ölçüt | değer | %95 aralık |", "|---|---|---|",
         f"| Dengeli doğruluk | **{f(g['dengeli'])}** | {ci(bs['dengeli'])} (bootstrap) |",
         f"| Gerçek-doğru oranı | {f(g['gercek_dogru'])} | {ci(w['gercek_dogru'])} (Wilson) |",
         f"| Yapay yakalama oranı | {f(g['yakalama'])} | {ci(w['yakalama'])} (Wilson) |",
         f"| AUC | {f(g['auc'])} | {ci(bs['auc'])} (bootstrap) |", "",
         "## Karışıklık matrisi", "", "| gerçek \\ tahmin | gerçek | yapay |", "|---|---|---|",
         f"| gerçek | {res['karisiklik']['gercek->gercek']} | {res['karisiklik']['gercek->yapay']} |",
         f"| yapay | {res['karisiklik']['yapay->gercek']} | {res['karisiklik']['yapay->yapay']} |", "",
         "## Alt gruplar (betimleyici)", "",
         "Yapaylarda \"doğru\" = yakalanan, gerçeklerde \"doğru\" = gerçek dendi. AUC, alt gruptaki yapayların bütün gerçeklere karşı AUC'sidir.", "",
         "| alt grup | n | doğru | oran | Wilson %95 | ortanca puan | AUC |", "|---|---|---|---|---|---|---|"]
    names = {"kayit_yolu": "Yapay, kayıt yolu", "cozunurluk": "Yapay, çözünürlük",
             "kayit_yolu_x_cozunurluk": "Yapay, kayıt yolu × çözünürlük", "gercek_boyut": "Gerçek, boyut",
             "gercek_model": "Gerçek, telefon"}
    for k, v in res["alt_gruplar"].items():
        for gname, o in v.items():
            L.append(f"| {names[k]}: {gname} | {o['n']} | {o['dogru']} | {f(o['oran'])} | {ci(o['wilson'])} | "
                     f"{o['ortanca_puan']:.3f} | {f(o['auc_tum_gerceklere_karsi']) if 'auc_tum_gerceklere_karsi' in o else '—'} |")
    e = res["eslesmis_cift_yapay_buyuk"]
    L += ["", f"Eşleşmiş çiftler: {e['n']} çiftin {e['oran']:.1%} kadarında yapayın puanı gerçek eşininkinden yüksek.", "",
          "## Yanlış sınıflanan dosyalar", "", "| dosya | sınıf | # | puan | boyut | kayıt yolu | çözünürlük |",
          "|---|---|---|---|---|---|---|"]
    for r in res["yanlis"]:
        L.append(f"| `{r['dosya']}` | {r['sinif']} | {r['istek_no']} | {r['puan']:.3f} | {r['boyut']} | "
                 f"{r['kayit_yolu'] or '—'} | {r['mp_grup'] or '—'} |")
    if not res["yanlis"]:
        L.append("| — | | | | | | |")
    L += ["", "## Sınırlamalar", "",
          "Bkz. protokol_ek3.md §4: tek etkinlik ve iki telefon (etkin örnek < 52, aralıklar iyimser), tek üretici, "
          "küçük ve birbirine bağlı alt gruplar, 19/20 eşleşme belirsizliği, boyut kısayolu riski "
          "(bütün gerçekler ≥ 8 MP, bütün yapaylar ≤ 4 MP).", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--kuru", action="store_true")
    g.add_argument("--calistir", action="store_true")
    a = ap.parse_args()
    ger, yap = verify()
    rows = []
    for d in ger:
        w, h = d["genislik"], d["yukseklik"]
        rows.append({"dosya": d["dosya"], "sinif": "gercek", "etiket": 0, "yol": K2 / "gercek" / d["dosya"],
                     "boyut": f"{w}x{h}", "boyut_grup": f"{max(w, h)}x{min(w, h)} (yön birleşik)",
                     "telefon": d["model"], "kayit_yolu": "", "mp_grup": ""})
    gno = {}
    for d in yap:
        gno[d["gercek_dosya"]] = d["istek_no"]
        rows.append({"dosya": d["dosya"], "sinif": "yapay", "etiket": 1, "yol": K2 / "yapay" / d["dosya"],
                     "boyut": f"{d['genislik']}x{d['yukseklik']}", "istek_no": d["istek_no"],
                     "kayit_yolu": f"{d['kayit_yolu']} ({'EXIF' if d['exif'] else 'EXIF yok'})",
                     "mp_grup": mp_grp(d["genislik"], d["yukseklik"])})
    for r in rows:
        if r["etiket"] == 0:
            r["istek_no"] = gno[r["dosya"]]
    msha = sha256(MODELS / f"v3_{MODEL}_best.pt")
    meta = {"model": MODEL, "model_sha256": msha, "zaman": datetime.datetime.now().isoformat(timespec="seconds")}
    if a.kuru:
        rng = np.random.default_rng(1)
        for r in rows:
            r["puan"] = float(rng.beta(2, 5) if r["etiket"] == 0 else rng.beta(5, 2))
        res = report(rows, {**meta, "KURU": True})
        print(md(res)[:3000])
        return
    if ISARET.exists():
        sys.exit("kilitli2_BASLADI.json var: test daha önce başlatıldı, yeniden çalıştırılmaz.")
    json.dump({**meta, "not": "Kilitli test 2 başlatıldı (tek seferlik). Yeniden çalıştırma."},
              open(ISARET, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    import torch
    from PIL import Image, ImageOps
    from src.v3_kontrol import make_scorer
    Image.MAX_IMAGE_PIXELS = None
    f = make_scorer(MODEL, ARCH)
    with torch.no_grad():
        for i, r in enumerate(rows):
            with Image.open(r["yol"]) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
            r["puan"] = float(f(im))
            del im
            print(f"{i + 1}/{len(rows)}", flush=True)
    with open(V3 / "kilitli2_puanlar.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["dosya", "sinif", "istek_no", "puan", "tahmin", "boyut", "kayit_yolu", "mp_grup"])
        for r in rows:
            wr.writerow([r["dosya"], r["sinif"], r["istek_no"], f"{r['puan']:.6f}",
                         "yapay" if r["puan"] >= ESIK else "gercek", r["boyut"], r["kayit_yolu"], r["mp_grup"]])
    res = report(rows, meta)
    json.dump(res, open(V3 / "kilitli2_sonuc.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    (V3 / "kilitli2_sonuc.md").write_text(md(res), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("genel", "wilson", "bootstrap_95", "karisiklik")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
