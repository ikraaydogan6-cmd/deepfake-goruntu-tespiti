"""protokol_v5_ek1 §2: kilitli test 2'nin 52 Gemini görseli (kullanılmış test) YALNIZCA kalibrasyona eklenir.

  python -m src.v5_kal_ek ekle           -> SHA-256 doğrulanır, önbelleğe alınır, manifestin SONUNA cal satırı olarak
                                            eklenir (grup kilitli2_gemini; v5_eval'de GC birimi
                                            "kilitli2_telefon_gemini"). Eğitime GİRMEZ (split=cal). Tekrar çalıştırılırsa
                                            bir şey eklemez.
  python -m src.v5_kal_ek puanla <ad>    -> aday (ya da v4A_referans / mevcut_referans) için kalibrasyon puan dizisi
                                            eksikse eklenen satırlar aynı ön işlemle puanlanıp sona eklenir; ölçüt
                                            bütün kalibrasyonda yeniden hesaplanır ve deneme_<ad>.json güncellenir
                                            (eski sonuç "kalibrasyon_k2gemini_oncesi" anahtarında saklanır).
En iyi epoch seçimi eğitim sırasında 52 görsel olmadan yapılmış olabilir (v5_base); bu ek1'de yazılıdır.
"""
import csv
import json
import shutil
import sys
from pathlib import Path

import numpy as np

from src.config import DATA_PROCESSED, DATA_RAW, MODELS, RESULTS, ROOT
from src.v3_kilitli2_kontrol import sha256

R5 = RESULTS / "v5"
V5 = DATA_PROCESSED / "v5"
GRUP = "kilitli2_gemini"
REF = {"v4A_referans": ("v4_v4_l14_l4_best.pt", 224), "mevcut_referans": ("v3_clipft_l14_l4_best.pt", 224)}


def ekle():
    from src.v5_data import _cache_safe
    rows = list(csv.DictReader(open(V5 / "manifest.csv", encoding="utf-8")))
    if any(r["group"] == GRUP for r in rows):
        print("zaten ekli:", sum(r["group"] == GRUP for r in rows)); return
    cols = list(rows[0].keys())
    sab = json.load(open(RESULTS / "v3" / "kilitli2_yapay_sabitleme.json", encoding="utf-8"))
    yeni = []
    for d in sab["dosyalar"]:
        p = DATA_RAW / "kilitli2" / "yapay" / d["dosya"]
        h = sha256(p)
        assert h == d["sha256"], d["dosya"]
        yeni.append({"id": "k2g_" + h[:16], "src": p.relative_to(ROOT).as_posix(), "label": "1", "split": "cal",
                     "group": GRUP, "device": "", "kaynak": "kilitli2", "uretici": "Gemini (telefon/bilgisayar kaydı)",
                     "modern": "0", "etiket": "guncel_yapay"})
    assert len(yeni) == 52
    meta = []
    for r in yeni:
        m = _cache_safe(r)
        assert m, r["src"]
        meta.append(m)
    with open(V5 / "cache_meta.csv", "a", encoding="utf-8") as f:
        for m in meta:
            f.write(",".join(map(str, m)) + "\n")
    shutil.copy(V5 / "manifest.csv", R5 / "manifest_yedek_ek1_oncesi.csv")
    with open(V5 / "manifest.csv", "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols)
        w.writerows({k: r[k] for k in cols} for r in yeni)
    print("eklendi:", len(yeni))


def _uyeler_res(ad):
    j = json.load(open(R5 / f"deneme_{ad}.json", encoding="utf-8"))
    return j.get("uyeler", [ad])


def _puan_ek(u, ek_rows):
    """u: tek model adı -> ek satırların 9 parça puanları (n, 9)."""
    import timm
    import torch
    from torch.utils.data import DataLoader
    from src.v3_train import predict_patches
    from src.v5_coz import AYAR, EvalPatchDSR
    if u in REF:
        f, res = REF[u]
    else:
        f = f"v5_{u}_best.pt"
        res = json.load(open(R5 / f"deneme_{u}.json", encoding="utf-8")).get("args", {}).get("res", 224)
    from src.v5_coz import v5_model
    m = v5_model(MODELS / f, AYAR[res]["arch"]).cuda().eval()
    p = predict_patches(m, DataLoader(EvalPatchDSR(ek_rows, res), batch_size=8, num_workers=2),
                        m.pretrained_cfg["mean"], m.pretrained_cfg["std"])
    del m
    torch.cuda.empty_cache()
    return p


def puanla(ad):
    from src.v5_data import read_manifest
    from src.v5_eval import rapor
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    n_ek = sum(r["group"] == GRUP for r in cal)
    assert n_ek == 52 and all(r["group"] == GRUP for r in cal[-n_ek:]), "ek satırlar kalibrasyonun sonunda değil"
    for u in _uyeler_res(ad):
        p = R5 / f"cal_{u}.npy"
        a = np.load(p)
        if len(a) == len(cal):
            if u not in REF:  # ağırlık dosyası doğru yükleniyor mu: eğitimdeki puanlarla karşılaştır
                d = float(np.abs(_puan_ek(u, cal[-n_ek:]).mean(1) - a[-n_ek:].mean(1)).max())
                print(u, "yükleme kontrolü: en büyük fark", round(d, 5), flush=True)
                assert d <= 0.02, d
            continue
        assert len(a) == len(cal) - n_ek, (u, len(a), len(cal))
        shutil.copy(p, R5 / f"cal_{u}_k2oncesi.npy")
        np.save(p, np.concatenate([a, _puan_ek(u, cal[-n_ek:])]))
        print(u, "52 görsel puanlandı", flush=True)
    s = np.mean([np.load(R5 / f"cal_{u}.npy").mean(1) for u in _uyeler_res(ad)], 0)
    jp = R5 / f"deneme_{ad}.json"
    j = json.load(open(jp, encoding="utf-8"))
    rep = rapor(cal, s)
    if ad in REF:
        mod = np.array([r["modern"] == 1 for r in cal])
        rep["kendi_esiginde"] = j["kalibrasyon"].get("kendi_esiginde")
    if "kalibrasyon_k2gemini_oncesi" not in j:
        j["kalibrasyon_k2gemini_oncesi"] = j["kalibrasyon"]
    j["kalibrasyon"] = rep
    j["k2gemini_not"] = ("protokol_v5_ek1 §2: kilitli 2'nin 52 Gemini görseli kalibrasyona eklendi; ölçüt bütün "
                         "kalibrasyonda yeniden hesaplandı. Epoch seçimi eğitim sırasındaki kalibrasyonla yapıldı.")
    json.dump(j, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(ad, json.dumps({"ana": rep["ana"], "esik": rep["esik"], "hedef_marji": rep["hedef_marji"],
                          "kilitli2_52": rep["telefon_kaydi_yakalama"]["kilitli2_52"],
                          "once_ana": j["kalibrasyon_k2gemini_oncesi"]["ana"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "ekle":
        ekle()
    else:
        puanla(sys.argv[2])
