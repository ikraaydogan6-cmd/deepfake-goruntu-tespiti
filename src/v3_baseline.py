"""Referans: 2. aşamada seçilen model (ResNet-18 + rastgele küçültme) 3. aşama kalibrasyon setinde.

  python -m src.v3_baseline   -> results/v3/deneme_v2_patchscale_referans.json
Hem 3. aşama ön işlemiyle (448 + JPEG 90, 9 parça) hem 2. aşamanın kendi ön işlemiyle (299->224, 9 parça) ölçer.
"""
import numpy as np
import torch
from torch.utils.data import DataLoader

from src.config import MODELS, RESULTS, ROOT
from src.models import TimmBinary
from src.patches import EVAL_CROP, PatchEvalDataset
from src.v3_data import EvalPatchDS, read_manifest
from src.v3_eval import calib_report, log_trial
from src.v3_train import predict_patches


def main():
    rows = read_manifest()
    cal = [r for r in rows if r["split"] == "cal"]
    m = TimmBinary("resnet18.a1_in1k", pretrained=False)
    m.load_state_dict(torch.load(MODELS / "v2_resnet18.a1_in1k_patchscale_best.pt", map_location="cpu", weights_only=True))
    m = m.cuda().eval().to(memory_format=torch.channels_last)
    net = lambda x: m(x).unsqueeze(1)
    cfg = m.net.pretrained_cfg
    out = {}
    p = predict_patches(net, DataLoader(EvalPatchDS(cal), batch_size=16, num_workers=2), cfg["mean"], cfg["std"])
    s = p.mean(1)
    out["v3_onislem"] = calib_report(cal, s)
    np.save(RESULTS / "v3" / "cal_v2ref_v3onislem.npy", p)
    out["v3_onislem_esik_0.5"] = calib_report(cal, s, thr=0.5)
    # 2. aşamanın kendi ön işlemi: orijinal dosya, 299 px parçalar -> 224
    rows2 = [dict(r, src=r["src"]) for r in cal]
    p2 = predict_patches(net, DataLoader(PatchEvalDataset(rows2, crop=EVAL_CROP), batch_size=8, num_workers=2),
                         cfg["mean"], cfg["std"])
    np.save(RESULTS / "v3" / "cal_v2ref_v2onislem.npy", p2)
    out["v2_onislem_esik_0.5"] = calib_report(cal, p2.mean(1), thr=0.5)
    out["v2_onislem_yalniz_esik_ayari"] = calib_report(cal, p2.mean(1))
    log_trial("v2_patchscale_referans", {"ad": "v2_patchscale_referans",
                                          "not": "2. aşama modeli, yeniden eğitim yok; yalnızca referans", **out})
    for k, v in out.items():
        print(k, "telefon yanlış yapay", round(v["telefon_yanlis_yapay"], 3), "yakalama", v["yakalama"],
              "birincil", round(v["birincil"], 3), "AUC", round(v["auc_telefon_vs_yapay"], 3),
              "dengeli@esik", round(v["dengeli_bu_esikte"]["dengeli_dogruluk"], 3), "ana", v.get("ana"))


if __name__ == "__main__":
    main()
