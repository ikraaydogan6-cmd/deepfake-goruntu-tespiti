"""v4 A (`v4_l14_l4`) ve mevcut 3. aşama modelinin v5 kalibrasyon setinde ölçümü (yalnızca referans; seçime girmez).

  python -m src.v5_referans -> results/v5/deneme_v4A_referans.json, cal_v4A_referans.npy (+ mevcut)
Not: v5 kalibrasyonundaki kilitli 3 Xiaomi fotoğrafları v4 A ile kilitli test 3'te zaten puanlanmıştı.
"""
import json

import numpy as np
import timm
import torch
from torch.utils.data import DataLoader

from src.config import MODELS, RESULTS
from src.v3_data import EvalPatchDS
from src.v3_train import predict_patches
from src.v5_data import read_manifest
from src.v5_eval import rapor

R5 = RESULTS / "v5"


def main():
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    dl = DataLoader(EvalPatchDS(cal), batch_size=16, num_workers=3)
    for ad, f, v4t in (("v4A_referans", "v4_v4_l14_l4_best.pt", 0.0813845), ("mevcut_referans", "v3_clipft_l14_l4_best.pt", 0.202)):
        m = timm.create_model("vit_large_patch14_clip_224.openai", pretrained=False, num_classes=1)
        m.load_state_dict(torch.load(MODELS / f, map_location="cpu", weights_only=True))
        m = m.cuda().eval()
        p = predict_patches(m, dl, m.pretrained_cfg["mean"], m.pretrained_cfg["std"])
        np.save(R5 / f"cal_{ad}.npy", p)
        rep = rapor(cal, p.mean(1))
        s = p.mean(1)
        mod = np.array([r["modern"] == 1 for r in cal])
        rep["kendi_esiginde"] = {"esik": v4t, "gunumuz_gercek_dosya": float((s[mod] < v4t).mean())}
        json.dump({"ad": ad, "kalibrasyon": rep}, open(R5 / f"deneme_{ad}.json", "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print(ad, json.dumps({k: rep[k] for k in ("ana", "esik", "hedef_marji", "modern_gercek", "guncel_yakalama")}))
        del m; torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
