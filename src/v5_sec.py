"""v5 seçim (protokol_v5.md §7), topluluk ve boyut/biçim kontrolü. Kilitli setlerde model ÇALIŞTIRMAZ.

  python -m src.v5_sec topluluk <tarif>   -> deneme_E3_<tarif>.json (tarif, _s1, _s2 kalibrasyon puanlarının ortalaması)
  python -m src.v5_sec boyut <ad> <esik>  -> kontrol_boyut_v5_<ad>.json
  python -m src.v5_sec sec                -> secim_v5.{json,md}, v5_kural.json
"""
import json
import random
import sys
from datetime import datetime

import numpy as np
import timm
import torch
from PIL import Image, ImageOps

from src.config import MODELS, RESULTS, ROOT
from src.v3_data import EVAL_Q, EVAL_S, jpeg, resize_short
from src.v3_kontrol import VARIANTS, norm, patches9, to_cache
from src.v5_data import read_manifest
from src.v5_eval import rapor

R5 = RESULTS / "v5"
ARCH = "vit_large_patch14_clip_224.openai"
Image.MAX_IMAGE_PIXELS = None
VAR = dict(VARIANTS)
VAR["buyut2x_jpeg87"] = lambda im: jpeg(im.resize((im.width * 2, im.height * 2), Image.LANCZOS), 87)


def uyeler(ad):
    j = json.load(open(R5 / f"deneme_{ad}.json", encoding="utf-8"))
    return j.get("uyeler", [ad])


def cal_puan(ad):
    return np.mean([np.load(R5 / f"cal_{u}.npy").mean(1) for u in uyeler(ad)], 0)


def topluluk(tarif):
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    u = [tarif, f"{tarif}_s1", f"{tarif}_s2"]
    s = np.mean([np.load(R5 / f"cal_{x}.npy").mean(1) for x in u], 0)
    rep = rapor(cal, s)
    ad = f"E3_{tarif}"
    json.dump({"ad": ad, "uyeler": u, "not": "aday 5: üç tohumun puan ortalaması", "kalibrasyon": rep},
              open(R5 / f"deneme_{ad}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(ad, "ana", round(rep["ana"], 4))


def cozunurluk(u):
    p = R5 / f"deneme_{u}.json"
    return json.load(open(p, encoding="utf-8")).get("args", {}).get("res", 224) if p.exists() else 224


def scorer(ad, cihaz="cuda"):
    """Seçim, boyut kontrolü, kilitli test 4 ve demo için ortak puanlayıcı. Çözünürlük adayın kaydından okunur (224/336)."""
    from src.v5_coz import AYAR
    ms = []
    res = {cozunurluk(u) for u in uyeler(ad)}
    assert len(res) == 1, res
    A = AYAR[res.pop()]
    for u in uyeler(ad):
        from src.v5_coz import v5_model
        m = v5_model(MODELS / f"v5_{u}_best.pt", A["arch"])
        ms.append(m.to(cihaz).eval())
    M, S = (t.to(cihaz) for t in norm(ms[0].pretrained_cfg))

    @torch.no_grad()
    def f(im):
        e = jpeg(resize_short(to_cache(im), A["eval_s"]), EVAL_Q)
        x = (torch.from_numpy(patches9(e, A["crop"], out=A["crop"])).permute(0, 3, 1, 2).to(cihaz).float() / 255 - M) / S
        with torch.autocast(cihaz, dtype=torch.bfloat16):
            return float(np.mean([torch.sigmoid(m(x).float()).mean().item() for m in ms]))
    return f


def boyut(ad, t):
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    ga = [r for r in cal if r["group"] == "galaxy_a17"]
    vi = random.Random(0).sample(sorted([r for r in cal if r["group"] == "vision_cal"], key=lambda r: r["id"]), 60)
    mo = sorted([r for r in cal if r["modern"] and r["kaynak"] not in ("sim_tel",) and r["group"] != "galaxy_a17"],
                key=lambda r: r["id"])
    mo = random.Random(0).sample(mo, min(60, len(mo)))
    f = scorer(ad)
    out = {"model": ad, "esik": t}
    for kad, rows in (("galaxy_a17", ga), ("vision_cal", vi), ("gunumuz_cal", mo)):
        res = {k: [] for k in VAR}
        for r in rows:
            with Image.open(ROOT / r["src"]) as im0:
                im0 = ImageOps.exif_transpose(im0).convert("RGB")
            for k, fn in VAR.items():
                res[k].append(f(fn(im0)))
        o = np.array(res["orijinal"])
        out[kad] = {"n": len(rows), "varyantlar": {k: {
            "yapay_dedi": float((np.array(v) >= t).mean()),
            "yapay_dedi_artis": float((np.array(v) >= t).mean() - (o >= t).mean()),
            "ort_mutlak_fark": float(np.mean(np.abs(np.array(v) - o)))} for k, v in res.items()}}
    v = [x for kad in ("galaxy_a17", "vision_cal", "gunumuz_cal") for x in out[kad]["varyantlar"].values()]
    out["gecti"] = bool(all(x["ort_mutlak_fark"] <= 0.05 and x["yapay_dedi_artis"] <= 0.10 for x in v))
    json.dump(out, open(R5 / f"kontrol_boyut_v5_{ad}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"model": ad, "gecti": out["gecti"]}, ensure_ascii=False), flush=True)
    return out


def sec():
    ad_list = sorted(p.stem[len("deneme_"):] for p in R5.glob("deneme_*.json") if not p.stem.endswith("referans"))
    ad_list = [a for a in ad_list if not a.startswith("v4")]
    D = {a: json.load(open(R5 / f"deneme_{a}.json", encoding="utf-8")) for a in ad_list}
    K = {a: d["kalibrasyon"] for a, d in D.items()}
    bloklar = lambda a: 8 if "b8" in a else 4

    def anahtar(a):
        return K[a]["ana"]
    sira = sorted(ad_list, key=anahtar, reverse=True)
    en = sira[0]
    yakin = [a for a in sira if K[en]["ana"] - K[a]["ana"] < 0.005]
    yakin.sort(key=lambda a: (-round(K[a]["hedef_marji"], 6), a.startswith("E3_"), bloklar(a)))
    sira = yakin + [a for a in sira if a not in yakin]
    secilen, kontroller = None, {}
    for a in sira:
        kb = boyut(a, K[a]["esik"])
        kontroller[a] = kb["gecti"]
        if kb["gecti"]:
            secilen = a
            break
    uyari = ""
    if secilen is None:
        secilen = sira[0]; uyari = "hiçbir aday boyut kontrolünden geçmedi; en yüksek ana ölçütlü aday seçildi"
    k = K[secilen]
    from src.v5_coz import AYAR
    res = cozunurluk(uyeler(secilen)[0])
    kural = {"model": secilen, "dosyalar": [f"results/models/v5_{u}_best.pt" for u in uyeler(secilen)],
             "cozunurluk": res, "arch": AYAR[res]["arch"], "parca": AYAR[res]["crop"], "deger_kisa_kenar": AYAR[res]["eval_s"],
             "agirlik_bicimi": "v5_fark ya da tam state_dict (src.v5_coz.v5_model ikisini de okur)",
             "birlestirme": "puan ortalaması" if len(uyeler(secilen)) > 1 else "tek model",
             "esik": k["esik"], "bant_alt": k["bantlar"]["alt"], "bant_ust": k["bantlar"]["ust"],
             "bant_yok": k["bantlar"]["bant_yok"], "kural": "puan >= esik -> yapay (9 parça ortalaması)",
             "sabitlenme": datetime.now().isoformat(timespec="seconds"),
             "not": "protokol_v5 §7 + ek1: bütün adaylar bitip seçim yapıldıktan sonra donduruldu; sonra değiştirilmez"}
    json.dump(kural, open(R5 / "v5_kural.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tab = {a: {x: K[a][x] for x in ("ana", "esik", "hedef_marji", "modern_gercek", "guncel_yakalama",
                                     "gorulmemis_yakalama", "auc")} | {"lopo_M": K[a]["lopo_gercek"]["M_ort"],
                                                                       "lopo_GC": K[a]["lopo_yakalama"]["GC_ort"]}
           for a in ad_list}
    json.dump({"secilen": secilen, "sira": sira, "boyut_kontrolleri": kontroller, "uyari": uyari, "tablo": tab},
              open(R5 / "secim_v5.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = ["# v5 seçim", "", f"- Seçilen: **{secilen}**; eşik {k['esik']:.4f}; bantlar {k['bantlar']['alt']:.4f} / "
         f"{k['bantlar']['ust']:.4f}", f"- Boyut kontrolleri: {kontroller}", f"- Uyarı: {uyari or 'yok'}", "",
         "| aday | ana | eşik | hedef marjı | günümüz gerçek (t*) | LOPO günümüz | GC yakalama (t*) | LOGO GC | görülmemiş | AUC |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for a in sorted(ad_list, key=lambda a: -K[a]["ana"]):
        x = tab[a]
        L.append(f"| {a} | {x['ana']:.4f} | {x['esik']:.4f} | {x['hedef_marji']:+.3f} | {x['modern_gercek']:.3f} | "
                 f"{x['lopo_M']:.3f} | {x['guncel_yakalama']:.3f} | {x['lopo_GC']:.3f} | {x['gorulmemis_yakalama']:.3f} | {x['auc']:.3f} |")
    if k["hedef_marji"] < 0:
        L += ["", "**Ödünleşim:** kalibrasyonda iki hedef birlikte sağlanamadı. Seçilen modelin eğrisi (eşik: [R_M, C_GC]):",
              "", "```", json.dumps(k["odunlesim_egrisi_RM_CGC"], ensure_ascii=False), "```"]
    (R5 / "secim_v5.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "topluluk":
        topluluk(sys.argv[2])
    elif c == "boyut":
        boyut(sys.argv[2], float(sys.argv[3]))
    else:
        sec()
