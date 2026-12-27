"""Mevcut modeli (3. aşama clipft_l14_l4) v4 kalibrasyon setinde ölçer: yeni modellerle aynı ölçüt ve aynı veri.

  python -m src.v4_mevcut_kal  -> results/v4/cal_mevcut_clipft_l14_l4.npy, results/v4/deneme_mevcut_clipft_l14_l4.json
Not: kalibrasyonun bir kısmı (Galaxy A17, HDR+ Nexus 5/5X, HF kalibrasyon üreticileri, OpenFake val, Gemini/ChatGPT)
bu modelin 3. aşamadaki seçiminde ve eşiğinde kullanıldı; bu gruplarda mevcut model için sonuç iyimserdir.
"""
import json

import numpy as np
import timm
import torch
from torch.utils.data import DataLoader

from src.config import MODELS, RESULTS
from src.v3_data import EvalPatchDS
from src.v3_train import predict_patches
from src.v4_data import read_manifest
from src.v4_eval import ba_at, calib_report_v4, yapilar

ARCH = "vit_large_patch14_clip_224.openai"


def main():
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    m = timm.create_model(ARCH, pretrained=False, num_classes=1)
    m.load_state_dict(torch.load(MODELS / "v3_clipft_l14_l4_best.pt", map_location="cpu", weights_only=True))
    m = m.cuda().eval()
    c = m.pretrained_cfg
    p = predict_patches(m, DataLoader(EvalPatchDS(cal), batch_size=16, num_workers=3), c["mean"], c["std"])
    np.save(RESULTS / "v4" / "cal_mevcut_clipft_l14_l4.npy", p)
    s = p.mean(1)
    rep = calib_report_v4(cal, s)
    real, fake = yapilar(cal)
    rep["sabit_esiklerde"] = {str(t): dict(zip(("dengeli", "gercek", "yapay"), ba_at(s, real, fake, t)))
                              for t in (0.20197141662240028, 0.455)}
    json.dump({"ad": "mevcut_clipft_l14_l4", "kalibrasyon": rep}, open(RESULTS / "v4" / "deneme_mevcut_clipft_l14_l4.json",
              "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    print(json.dumps({k: rep[k] for k in ("ana", "esik", "gercek_kaynak_dogru", "yapay_grup_yakalama", "bantlar")},
                     ensure_ascii=False, default=float))


if __name__ == "__main__":
    main()
