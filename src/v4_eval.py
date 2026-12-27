"""v4 kalibrasyon ölçütü (protokol_v4.md §5). Model çıktısı dışında hiçbir şeye bakmaz.

Gerçek kaynakları (her biri eşit ağırlık; kaynak içinde her cihaz eşit ağırlık):
    vision_cal, wiki_phone_cal, galaxy_a17, hdrplus_cal
Yapay grupları (her biri eşit ağırlık; grup içinde her üretici eşit ağırlık):
    gorulmemis : eğitimde görülmemiş üreticiler (v3 HF kalibrasyon üreticileri - görülmüş aile; MLLM Qwen 2.1, FLUX.2)
    guncel_aile: Gemini/ChatGPT telefon görselleri, HF gpt-image-2 ve nano-banana-pro, MLLM NB2 ve GPT2 Hybrid
    openfake   : OpenFake doğrulama yapayları
Ayrı raporlanır (seçime girmez): vision_cal_wa, vision_cal_fb, dalle3 (küçültülmüş kopyalar).
"""
import hashlib

import numpy as np
from sklearn.metrics import roc_auc_score

REAL_SOURCES = {"vision": {"vision_cal"}, "wikimedia": {"wiki_phone_cal"}, "galaxy_a17": {"galaxy_a17"},
                "hdrplus_cal": {"hdrplus_cal"}}
GORULMUS_AILE = {"hf_gpt-image-2", "hf_nano-banana-pro"}
AYRI = {"vision_cal_wa", "vision_cal_fb", "dalle3"}
FPR_UST, MISS_ALT = 0.05, 0.10


def uretici_ve_grup(r):
    """Kalibrasyon yapay satırı -> (yapay grubu, üretici adı) ya da None."""
    g = r["group"]
    if r["label"] != 1 or g in AYRI:
        return None
    if g == "openfake_val_fake":
        return "openfake", "openfake"
    if g in ("gemini", "chatgpt"):
        return "guncel_aile", "telefon_gemini_chatgpt"
    if g in GORULMUS_AILE:
        return "guncel_aile", g
    if g.startswith("mllm_"):
        u = r["uretici"]
        return ("guncel_aile" if u in ("Nano_Banana_2", "GPT_Image_2") else "gorulmemis"), "mllm_" + u
    if g.startswith("hf_"):
        return "gorulmemis", g
    return None


def yapilar(rows):
    real = {}
    for k, gs in REAL_SOURCES.items():
        for i, r in enumerate(rows):
            if r["group"] in gs:
                real.setdefault(k, {}).setdefault(r["device"] or k, []).append(i)
    fake = {}
    for i, r in enumerate(rows):
        x = uretici_ve_grup(r)
        if x:
            fake.setdefault(x[0], {}).setdefault(x[1], []).append(i)
    return real, fake


def _rates(s, idx_sets, t, fake):
    """idx_sets: {kaynak/grup: {cihaz/üretici: [i]}} -> kaynak başına ortalama oran (cihaz/üretici eşit)."""
    out = {}
    for k, d in idx_sets.items():
        v = [((s[i] > t).mean() if fake else (s[i] <= t).mean()) for i in (np.array(x) for x in d.values()) if len(i)]
        if v:
            out[k] = float(np.mean(v))
    return out


def ba_at(s, real, fake, t):
    tn, tp = _rates(s, real, t, False), _rates(s, fake, t, True)
    return (np.mean(list(tn.values())) + np.mean(list(tp.values()))) / 2, tn, tp


def _grid(s):
    return np.unique(np.r_[np.quantile(s, np.linspace(0, 1, 801)), np.arange(0.005, 1, 0.005)])


def _subset(d, keep):
    return {k: {kk: [i for i in v if keep[i]] for kk, v in dd.items()} for k, dd in d.items()}


def best_threshold(s, real, fake):
    g = _grid(s)
    ba = np.array([ba_at(s, real, fake, t)[0] for t in g])
    return float(g[int(np.argmax(ba))]), float(ba.max())


def bands(s, real, fake):
    g = _grid(s)
    ust = [t for t in g if all(1 - v <= FPR_UST for v in _rates(s, real, t, False).values())]
    alt = [t for t in g if 1 - np.mean(list(_rates(s, fake, t, True).values())) <= MISS_ALT]
    u = float(min(ust)) if ust else float("nan")
    a = float(max(alt)) if alt else float("nan")
    return {"alt": a, "ust": u, "bant_yok": bool(a >= u)}


def calib_report_v4(rows, s):
    s = np.asarray(s, float)
    real, fake = yapilar(rows)
    t, ba = best_threshold(s, real, fake)
    _, tn, tp = ba_at(s, real, fake, t)
    # çapraz: gerçeklerde cihaz yarıları, yapaylarda dosya yarıları
    hd = np.array([hashlib.sha256((r["device"] or r["group"]).encode()).digest()[2] % 2 for r in rows])
    hf = np.array([hashlib.sha1(r["id"].encode()).digest()[0] % 2 for r in rows])
    fold = np.where(np.array([r["label"] for r in rows]) == 0, hd, hf) == 1
    cf = []
    for f in (fold, ~fold):
        tt, _ = best_threshold(s, _subset(real, f), _subset(fake, f))
        cf.append(ba_at(s, _subset(real, ~f), _subset(fake, ~f), tt)[0])
    groups = np.array([r["group"] for r in rows])
    ri = sorted({i for d in real.values() for v in d.values() for i in v})
    fi = sorted({i for d in fake.values() for v in d.values() for i in v})
    rep = {"ana": float(np.mean(cf)), "dengeli_caprazsiz": ba, "esik": t, "gercek_kaynak_dogru": tn,
           "yapay_grup_yakalama": tp, "bantlar": bands(s, real, fake),
           "auc_gercek_vs_yapay": float(roc_auc_score(np.r_[np.zeros(len(ri)), np.ones(len(fi))], np.r_[s[ri], s[fi]])),
           "cihaz_gercek_dogru": {f"{k} | {d}": float((s[np.array(v)] <= t).mean()) for k, dd in real.items()
                                  for d, v in dd.items()},
           "uretici_yakalama": {f"{k} | {u}": float((s[np.array(v)] > t).mean()) for k, dd in fake.items()
                                for u, v in dd.items()},
           "ayri_gruplar": {g: {"n": int((groups == g).sum()), "gercek_dogru" if g != "dalle3" else "yakalama":
                                float((s[groups == g] <= t).mean()) if g != "dalle3" else float((s[groups == g] > t).mean())}
                            for g in sorted(AYRI) if (groups == g).any()}}
    # WA/FB: aynı sahnenin özgün sürümüyle karşılaştırma (eşleşmiş)
    return rep
