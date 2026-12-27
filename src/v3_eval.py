"""3. aşama kalibrasyon ölçütleri (results/v3/protokol.md) ve boyut analizi."""
import hashlib
import json

import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

from src.config import RESULTS

PHONE_REAL = {"wiki_phone_cal", "galaxy_a17", "hdrplus_cal"}
FAKE_GROUPS = {"gemini_chatgpt": {"gemini", "chatgpt"}, "openfake_val_fake": {"openfake_val_fake"}}
TARGET_FPR = 0.10


def fake_groups(rows):
    g = dict(FAKE_GROUPS)
    hf = {r["group"] for r in rows if r["split"] == "cal" and r["group"].startswith("hf_") and r["label"] == 1}
    if hf:
        g["hf_cal_fake"] = hf
    return g


def threshold(scores, devices=None):
    """Telefon gerçeklerinde yanlış 'yapay' oranı TARGET_FPR olacak eşik. devices verilirse her cihaza eşit toplam ağırlık
    (protokol eki 1)."""
    scores = np.asarray(scores, dtype=float)
    if devices is None:
        return float(np.quantile(scores, 1 - TARGET_FPR))
    devices = np.asarray(devices)
    u, inv, cnt = np.unique(devices, return_inverse=True, return_counts=True)
    w = 1.0 / (cnt[inv] * len(u))
    o = np.argsort(scores)
    cw = np.cumsum(w[o])
    return float(scores[o][np.searchsorted(cw, 1 - TARGET_FPR)])


def crossfit_fpr(rows, s):
    """Cihazları özetle iki yarıya ayırır; bir yarıdan eşik, öbüründe yanlış 'yapay' oranı."""
    idx = [i for i, r in enumerate(rows) if r["group"] in PHONE_REAL]
    half = np.array([hashlib.sha256(rows[i]["device"].encode()).digest()[1] % 2 for i in idx])
    sc = s[idx]
    dv = np.array([rows[i]["device"] for i in idx])
    out = []
    for k in (0, 1):
        if (half == k).sum() and (half != k).sum():
            t = threshold(sc[half == k], dv[half == k])
            out.append(float((sc[half != k] > t).mean()))
    return float(np.mean(out)) if out else float("nan")


def calib_report(rows, s, thr=None):
    """rows: kalibrasyon satırları (split == 'cal'), s: FAKE olasılıkları (aynı sıra)."""
    s = np.asarray(s, dtype=float)
    groups = np.array([r["group"] for r in rows])
    lab = np.array([r["label"] for r in rows])
    phone = np.isin(groups, list(PHONE_REAL))
    dev = np.array([r["device"] for r in rows])
    t = threshold(s[phone], dev[phone]) if thr is None else thr
    rep = {"esik": t, "esik_kaynagi": "kalibrasyon telefon gerçekleri, cihaz ağırlıklı %90 yüzdelik" if thr is None else "verilen",
           "gruplar": {}}
    for g in sorted(set(groups)):
        m = groups == g
        rep["gruplar"][g] = {"n": int(m.sum()), "etiket": int(lab[m][0]),
                             "yapay_dedi": float((s[m] > t).mean()), "yapay_dedi_0.5": float((s[m] > 0.5).mean())}
    fg = fake_groups(rows)
    rec = {k: float((s[np.isin(groups, list(v))] > t).mean()) for k, v in fg.items()}
    rep["yakalama"] = rec
    rep["birincil"] = float(np.mean(list(rec.values())))
    fakes = np.isin(groups, sorted(set().union(*fg.values())))
    rep["telefon_yanlis_yapay"] = float((s[phone] > t).mean())
    rep["telefon_yanlis_yapay_caprazli"] = crossfit_fpr(rows, s)
    rep["auc_telefon_vs_yapay"] = float(roc_auc_score(np.r_[np.zeros(phone.sum()), np.ones(fakes.sum())],
                                                     np.r_[s[phone], s[fakes]]))
    rep["auc_tum_cal"] = float(roc_auc_score(lab, s))
    rep["cihaz_yanlis_yapay"] = {d: float((s[phone & (dev == d)] > t).mean()) for d in sorted(set(dev[phone]))}
    # yalnızca Galaxy A17 ile eşik (ek bilgi; seçimi değiştirmez)
    ga = groups == "galaxy_a17"
    if ga.any() and thr is None:
        tg = threshold(s[ga])
        rep["yalniz_galaxy"] = {"esik": tg, "yakalama": {k: float((s[np.isin(groups, list(v))] > tg).mean())
                                                         for k, v in fg.items()}}
    rep["boyut"] = size_analysis(rows, s, t)
    tnr_t = np.mean([(s[phone & (dev == d)] <= t).mean() for d in sorted(set(dev[phone]))])
    rep["dengeli_bu_esikte"] = {"gercek_dogru_cihaz_esit": float(tnr_t), "ort_yakalama": rep["birincil"],
                                "dengeli_dogruluk": float((tnr_t + rep["birincil"]) / 2)}
    if thr is None:
        rep["dengeli"] = balanced(rows, s)
        rep["ana"] = rep["dengeli"]["dengeli_dogruluk_caprazli"]
        rep["dengeli"]["boyut"] = size_analysis(rows, s, rep["dengeli"]["esik"])
    return rep


def _ba_parts(s, phone, dev, fake_masks, fold=None):
    """Dengeli doğruluk bileşenleri (protokol eki 2) için eşik adayları üzerinde vektörel hesap."""
    m_all = np.ones(len(s), bool) if fold is None else fold
    ph = phone & m_all
    devs = sorted(set(dev[ph]))
    cand = np.unique(np.quantile(s[ph | np.any(fake_masks, 0) & m_all], np.linspace(0, 1, 801)))
    tnr = np.mean([(s[ph & (dev == d)][None, :] <= cand[:, None]).mean(1) for d in devs], 0)
    rec = np.mean([(s[fm & m_all][None, :] > cand[:, None]).mean(1) for fm in fake_masks], 0)
    return cand, tnr, rec


def balanced(rows, s):
    """Ana ölçüt (protokol eki 2): ½·cihaz-eşit gerçek-doğru + ½·ortalama yakalama; en iyi eşik + çapraz katlı değer."""
    s = np.asarray(s, dtype=float)
    groups = np.array([r["group"] for r in rows])
    phone = np.isin(groups, list(PHONE_REAL))
    dev = np.array([r["device"] for r in rows])
    fg = fake_groups(rows)
    fm = np.array([np.isin(groups, list(v)) for v in fg.values()])
    cand, tnr, rec = _ba_parts(s, phone, dev, fm)
    ba = (tnr + rec) / 2
    k = int(np.argmax(ba))
    t = float(cand[k])
    fold = np.array([hashlib.sha1(r["id"].encode()).digest()[0] % 2 for r in rows]) == 1
    cf = []
    for f in (fold, ~fold):
        c2, tn2, rc2 = _ba_parts(s, phone, dev, fm, f)
        t2 = c2[int(np.argmax((tn2 + rc2) / 2))]
        g = ~f
        tn = np.mean([(s[phone & g & (dev == d)] <= t2).mean() for d in sorted(set(dev[phone & g]))])
        rc = np.mean([(s[m & g] > t2).mean() for m in fm])
        cf.append((tn + rc) / 2)
    return {"esik": t, "dengeli_dogruluk": float(ba[k]), "dengeli_dogruluk_caprazli": float(np.mean(cf)),
            "gercek_dogru_cihaz_esit": float(tnr[k]), "ort_yakalama": float(rec[k]),
            "cihaz_gercek_dogru": {d: float((s[phone & (dev == d)] <= t).mean()) for d in sorted(set(dev[phone]))},
            "yakalama": {g: float((s[m] > t).mean()) for g, m in zip(fg, fm)},
            "yapay_dedi_grup": {g: float((s[groups == g] > t).mean()) for g in sorted(set(groups))}}


def size_analysis(rows, s, t):
    short = np.array([min(r["ow"], r["oh"]) for r in rows], dtype=float)
    mp = np.array([r["ow"] * r["oh"] / 1e6 for r in rows])
    lab = np.array([r["label"] for r in rows])
    out = {}
    for k, name in ((0, "gercek"), (1, "yapay")):
        m = lab == k
        out[f"spearman_skor_kisa_kenar_{name}"] = float(spearmanr(s[m], short[m]).statistic) if m.sum() > 2 else None
    groups = np.array([r["group"] for r in rows])
    phone = np.isin(groups, list(PHONE_REAL))
    bins = [(0, 8), (8, 13), (13, 60), (60, 1e9)]
    out["telefon_mp_dilimleri"] = {f"{a}-{b if b < 1e9 else 'ust'}MP": {
        "n": int(((mp >= a) & (mp < b) & phone).sum()),
        "yanlis_yapay": float((s[(mp >= a) & (mp < b) & phone] > t).mean()) if ((mp >= a) & (mp < b) & phone).any() else None}
        for a, b in bins}
    return out


def size_only_auc(rows):
    """Görüntüye bakmadan yalnızca özgün genişlik/yükseklik/ölçek ile sınıflandırma (5 katlı, gradient boosting)."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.model_selection import cross_val_predict
    X = np.array([[r["ow"], r["oh"], min(r["ow"], r["oh"]), r["ow"] * r["oh"]] for r in rows], dtype=float)
    y = np.array([r["label"] for r in rows])
    p = cross_val_predict(HistGradientBoostingClassifier(max_iter=200), X, y, cv=5, method="predict_proba")[:, 1]
    return float(roc_auc_score(y, p))


def log_trial(name, info):
    d = RESULTS / "v3"
    json.dump(info, open(d / f"deneme_{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
