"""Yayımlanmış bir dedektörle karşılaştırma (sunum için; seçime girmez): UnivFD (Ojha ve ark., CVPR 2023).

UnivFD = donmuş CLIP ViT-L/14 görüntü gömmesi + ProGAN verisiyle eğitilmiş doğrusal katman
(resmî ağırlık: github.com/Yuheng-Li/UniversalFakeDetect, pretrained_weights/fc_weights.pth).
Aynı v4 kalibrasyon görsellerinde, bizim ön işlemimizle (448 + JPEG 90, 9 parça ortalaması) ve UnivFD'nin varsayılan
0,5 eşiğiyle ölçülür; ayrıca AUC (eşikten bağımsız). Kilitli setlerde ÇALIŞTIRILMAZ.
  python -m src.v5_univfd -> results/v5/univfd_karsilastirma.json
"""
import json

import numpy as np
import timm
import torch
from sklearn.metrics import roc_auc_score
from torch.utils.data import DataLoader

from src.config import MODELS, RESULTS
from src.v3_data import EvalPatchDS
from src.v3_train import predict_patches
from src.v4_data import read_manifest
from src.v4_eval import calib_report_v4, yapilar


class UnivFD(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.clip = timm.create_model("vit_large_patch14_clip_224.openai", pretrained=True)  # baş = CLIP izdüşümü (768)
        self.fc = torch.nn.Linear(768, 1)
        self.fc.load_state_dict(torch.load(MODELS / "univfd" / "fc_weights.pth", map_location="cpu"))
        self.pretrained_cfg = self.clip.pretrained_cfg

    def forward(self, x):
        return self.fc(self.clip(x))


def ozet(rows, s, t):
    real, fake = yapilar(rows)
    g = lambda d, fk: {k: float(np.mean([((s[np.array(v)] >= t) if fk else (s[np.array(v)] < t)).mean() for v in dd.values()]))
                       for k, dd in d.items()}
    tn, tp = g(real, False), g(fake, True)
    ri = sorted({i for d in real.values() for v in d.values() for i in v})
    fi = sorted({i for d in fake.values() for v in d.values() for i in v})
    auc = roc_auc_score(np.r_[np.zeros(len(ri)), np.ones(len(fi))], np.r_[s[ri], s[fi]])
    return {"esik": t, "gercek_kaynak": tn, "yakalama_grup": tp,
            "dengeli": (np.mean(list(tn.values())) + np.mean(list(tp.values()))) / 2, "auc": float(auc)}


def main():
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    m = UnivFD().cuda().eval()
    p = predict_patches(m, DataLoader(EvalPatchDS(cal), batch_size=16, num_workers=3), m.pretrained_cfg["mean"],
                        m.pretrained_cfg["std"])
    np.save(RESULTS / "v5" / "cal_univfd_v4kal.npy", p)
    s = p.mean(1)
    a = np.load(RESULTS / "v4" / "cal_v4_l14_l4.npy").mean(1)
    out = {"not": "v4 kalibrasyon seti; UnivFD varsayılan eşik 0,5; v4 A kendi eşiği 0,0814. Ayrıca UnivFD'ye bu sette "
                  "en iyi eşik verilirse (iyimser, örneklem içi) sonuç.",
           "univfd_0.5": ozet(cal, s, 0.5), "v4A_0.0814": ozet(cal, a, 0.0813845)}
    rep = calib_report_v4(cal, s)
    out["univfd_kendi_en_iyi_esik"] = ozet(cal, s, rep["esik"])
    json.dump(out, open(RESULTS / "v5" / "univfd_karsilastirma.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
