"""v5 kalibrasyon ölçütü (protokol_v5.md §5). Model çıktısı dışında hiçbir şeye bakmaz.

Gerçek birimleri: cihaz modeli (n >= 4). M = günümüz telefonları; O = VISION / eski telefonlar / HDR+ (kaynak eşit).
Yapay birimleri: üretici. GC = Gemini/ChatGPT (telefon kaydı dahil); U = görülmemiş; OF = OpenFake doğrulama.
Eşik kuralı: t* = argmax_t min(R_M(t) - 0,90, C_GC(t) - 0,85).
Ana ölçüt: ½·[0,6·ort_M acc_d(t*_-d) + 0,4·R_O(t*)] + ½·[0,45·ort_GC yak_g(t*_-g) + 0,35·C_U(t*) + 0,2·C_OF(t*)].
"""
import numpy as np
from sklearn.metrics import roc_auc_score

H1, H2 = 0.90, 0.85
NMIN = 4
GC_HF = {"hf_gpt-image-2", "hf_nano-banana-pro", "hf_gpt-image-1.5"}
GC_GRUP = {"gemini": "telefon_gemini_chatgpt", "chatgpt": "telefon_gemini_chatgpt", "sim_tel_nb2": "sim_tel_nb2",
           "sim_tel_gpt2": "sim_tel_gpt2", "mllm_Nano_Banana_2_Hybrid": "mllm_NB2_Hybrid",
           "mllm_GPT_Image_2_Hybrid": "mllm_GPT2_Hybrid",
           "kilitli2_gemini": "kilitli2_telefon_gemini"}  # protokol_v5_ek1 §2: kilitli 2'nin 52 Gemini görseli
AYRI = {"vision_cal_wa", "vision_cal_fb", "dalle3", "sim_tel_gercek", "ek_bitmind_nano_banana", "ek_scamai_gpt_image_2",
        "openfake_val_real"}
GRID = np.unique(np.r_[np.arange(0.0025, 1, 0.0025), [0.0005, 0.001, 0.9975, 0.999, 0.9995]])


def birimler(rows):
    """-> real {'M': {cihaz: [i]}, 'O': {kaynak: {cihaz: [i]}}}, fake {'GC'|'U'|'OF': {üretici: [i]}}, ayri {grup: [i]}"""
    M, O, GC, U, OF, ayri = {}, {}, {}, {}, {}, {}
    for i, r in enumerate(rows):
        g = r["group"]
        if g in AYRI or g.startswith("mllm_Qwen"):
            ayri.setdefault(g if not g.startswith("mllm_Qwen") else "mllm_Qwen_kal_gorulmus", []).append(i)
            continue
        if r["label"] == 0:
            if not r["device"]:
                continue
            if r["modern"]:
                M.setdefault(r["device"], []).append(i)
            else:
                k = ("vision" if g == "vision_cal" else "hdrplus" if g == "hdrplus_cal" else "eski_telefon")
                O.setdefault(k, {}).setdefault(r["device"], []).append(i)
        else:
            if g in GC_GRUP:
                GC.setdefault(GC_GRUP[g], []).append(i)
            elif g in GC_HF:
                GC.setdefault(g, []).append(i)
            elif g == "openfake_val_fake":
                OF.setdefault("openfake", []).append(i)
            elif g.startswith("hf_") or g.startswith("mllm_FLUX.2"):
                U.setdefault("mllm_FLUX.2" if g.startswith("mllm_FLUX") else g, []).append(i)
    filt = lambda d: {k: v for k, v in d.items() if len(v) >= NMIN}
    return {"M": filt(M), "O": {k: filt(v) for k, v in O.items()}}, {"GC": GC, "U": U, "OF": OF}, ayri


def _acc(s, idx, real):
    """birim x eşik doğruluk matrisi: gerçek için puan < t, yapay için puan >= t."""
    x = np.sort(s[np.asarray(idx)])
    k = np.searchsorted(x, GRID, side="left")  # < t olan sayısı
    return k / len(x) if real else 1 - k / len(x)


def egriler(s, real, fake):
    aM = {d: _acc(s, v, True) for d, v in real["M"].items()}
    aO = {k: {d: _acc(s, v, True) for d, v in dd.items()} for k, dd in real["O"].items()}
    aF = {g: {u: _acc(s, v, False) for u, v in dd.items()} for g, dd in fake.items()}
    return aM, aO, aF


def t_kural(RM, CGC):
    m = np.minimum(RM - H1, CGC - H2)
    best = np.flatnonzero(m >= m.max() - 1e-12)
    j = int(best[len(best) // 2])
    return j, float(m[j])


def rapor(rows, s):
    s = np.asarray(s, float)
    real, fake, ayri = birimler(rows)
    aM, aO, aF = egriler(s, real, fake)
    mM = np.array(list(aM.values()))  # (nM, T)
    mGC = np.array(list(aF["GC"].values()))
    RM, CGC = mM.mean(0), mGC.mean(0)
    j, marj = t_kural(RM, CGC)
    t = float(GRID[j])
    # dışarıda bırakma
    lo_M = {}
    for i, d in enumerate(aM):
        jj, _ = t_kural(np.delete(mM, i, 0).mean(0), CGC)
        lo_M[d] = float(mM[i, jj])
    lo_GC = {}
    for i, g in enumerate(aF["GC"]):
        jj, _ = t_kural(RM, np.delete(mGC, i, 0).mean(0))
        lo_GC[g] = float(mGC[i, jj])
    RO_kay = {k: float(np.mean([v[j] for v in dd.values()])) for k, dd in aO.items() if dd}
    RO = float(np.mean(list(RO_kay.values())))
    CU = float(np.mean([v[j] for v in aF["U"].values()]))
    COF = float(np.mean([v[j] for v in aF["OF"].values()]))
    R_lo = 0.6 * float(np.mean(list(lo_M.values()))) + 0.4 * RO
    C_lo = 0.45 * float(np.mean(list(lo_GC.values()))) + 0.35 * CU + 0.20 * COF
    ana = 0.5 * R_lo + 0.5 * C_lo
    # bantlar
    fpr_ok = (1 - RM <= 0.05) & np.all([1 - np.mean(list(dd.values()), 0) <= 0.05 for dd in aO.values() if dd], 0)
    Cw = 0.45 * CGC + 0.35 * np.mean(list(aF["U"].values()), 0) + 0.20 * np.mean(list(aF["OF"].values()), 0)
    miss_ok = (1 - Cw) <= 0.10
    ust = float(GRID[np.argmax(fpr_ok)]) if fpr_ok.any() else float("nan")
    alt = float(GRID[np.flatnonzero(miss_ok)[-1]]) if miss_ok.any() else float("nan")
    ri = sorted({i for v in real["M"].values() for i in v} | {i for dd in real["O"].values() for v in dd.values() for i in v})
    fi = sorted({i for dd in fake.values() for v in dd.values() for i in v})
    auc = float(roc_auc_score(np.r_[np.zeros(len(ri)), np.ones(len(fi))], np.r_[s[ri], s[fi]]))
    groups = np.array([r["group"] for r in rows])
    ay = {}
    for g, idx in ayri.items():
        lab = rows[idx[0]]["label"]
        v = s[np.array(idx)]
        ay[g] = {"n": len(idx), ("yakalama" if lab else "gercek_dogru"): float((v >= t).mean() if lab else (v < t).mean())}
    tel = aF["GC"].get("telefon_gemini_chatgpt")
    egri = {f"{GRID[k]:.4f}": [round(float(RM[k]), 3), round(float(CGC[k]), 3)]
            for k in range(0, len(GRID), 8)}
    return {
        "ana": ana, "esik": t, "hedef_marji": marj, "R_lo": R_lo, "C_lo": C_lo,
        "lopo_gercek": {"M_ort": float(np.mean(list(lo_M.values()))), "cihaz": lo_M},
        "lopo_yakalama": {"GC_ort": float(np.mean(list(lo_GC.values()))), "uretici": lo_GC},
        "modern_gercek": float(RM[j]), "guncel_yakalama": float(CGC[j]),
        "telefon_kaydi_yakalama": {"gercek_24": float(tel[j]) if tel is not None else None,
                                   "sim_nb2": float(aF["GC"]["sim_tel_nb2"][j]) if "sim_tel_nb2" in aF["GC"] else None,
                                   "sim_gpt2": float(aF["GC"]["sim_tel_gpt2"][j]) if "sim_tel_gpt2" in aF["GC"] else None,
                                   "kilitli2_52": float(aF["GC"]["kilitli2_telefon_gemini"][j])
                                   if "kilitli2_telefon_gemini" in aF["GC"] else None},
        "gorulmemis_yakalama": CU, "openfake_yakalama": COF, "eski_gercek": RO_kay,
        "auc": auc, "bantlar": {"alt": alt, "ust": ust, "bant_yok": bool(not (alt < ust))},
        "ayri": ay,
        "cihaz_gercek": {d: float(v[j]) for d, v in aM.items()} | {f"{k} | {d}": float(v[j]) for k, dd in aO.items() for d, v in dd.items()},
        "uretici_yakalama": {f"{g} | {u}": float(v[j]) for g, dd in aF.items() for u, v in dd.items()},
        "birim_sayisi": {"M": len(aM), "O": {k: len(v) for k, v in aO.items()}, "GC": len(aF["GC"]), "U": len(aF["U"])},
        "odunlesim_egrisi_RM_CGC": egri,
    }
