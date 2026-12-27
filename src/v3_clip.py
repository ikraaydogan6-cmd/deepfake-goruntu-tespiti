"""3. aşama: CLIP özelliği + lojistik regresyon. C yalnızca kalibrasyon birincil ölçütüyle seçilir.

  python -m src.v3_clip --name clip_l14 --backbone l14
Özellikler: data/processed/v3/feat_<backbone>.npy (manifest sırasıyla; ön işlem: kısa kenar 448 + JPEG 90 -> 224 kare).
"""
import argparse

import numpy as np
import timm
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader

from src.clip_probe import BACKBONES
from src.config import MODELS, RESULTS, SEED
from src.v3_data import V3, EvalPatchDS, EvalWholeDS, read_manifest, train_rows
from src.v3_eval import calib_report, log_trial, size_only_auc


@torch.no_grad()
def features(tag, rows, workers=2, bs=32, mode="whole"):
    """mode 'whole': bütün görsel 224; 'p9': 448 + JPEG 90 sonrası 3x3 parça (224), parça özelliklerinin ortalaması;
    'both': ikisinin yan yana birleşimi."""
    if mode == "both":
        return np.concatenate([features(tag, rows, workers, bs, "whole"), features(tag, rows, workers, bs, "p9")], 1)
    path = V3 / (f"feat_{tag}.npz" if mode == "whole" else f"feat_{tag}_{mode}.npz")
    have = {}
    if path.exists():
        z = np.load(path)
        have = dict(zip(z["ids"], z["f"]))
    todo = [r for r in rows if r["id"] not in have]
    if todo:
        kw = {"img_size": 336} if "dinov2" in BACKBONES[tag] else {}  # DINOv2 varsayılanı 518; 448 ön işlemden büyütmemek için 336
        m = timm.create_model(BACKBONES[tag], pretrained=True, num_classes=0, **kw).half().cuda().eval()
        cfg = m.pretrained_cfg
        M = torch.tensor(cfg["mean"]).view(1, 3, 1, 1).cuda().half()
        S = torch.tensor(cfg["std"]).view(1, 3, 1, 1).cuda().half()
        if mode == "whole":
            dl = DataLoader(EvalWholeDS(todo, size=kw.get("img_size", cfg["input_size"][-1])), batch_size=bs, num_workers=workers)
        else:
            dl = DataLoader(EvalPatchDS(todo), batch_size=max(1, bs // 9), num_workers=workers)
        out = []
        for k, (x, _) in enumerate(dl, 1):
            if x.ndim == 5:
                n = x.shape[0]
                x = (x.flatten(0, 1).cuda().half() / 255 - M) / S
                out.append(m(x).float().view(n, 9, -1).mean(1).cpu().numpy())
            else:
                x = (x.cuda().half() / 255 - M) / S
                out.append(m(x).float().cpu().numpy())
            if k % 50 == 0:
                print(f"  {k}/{len(dl)}", flush=True)
        f = np.concatenate(out)
        for r, v in zip(todo, f):
            have[r["id"]] = v
        ids = np.array(sorted(have))
        np.savez(path, ids=ids, f=np.stack([have[i] for i in ids]))
    return np.stack([have[r["id"]] for r in rows])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--backbone", choices=list(BACKBONES), default="l14")
    ap.add_argument("--groups", default="")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--note", default="")
    ap.add_argument("--mode", default="whole", choices=["whole", "p9", "both"])
    ap.add_argument("--sw", default="", help="'aile': her sınıfta kaynak ailelerine eşit toplam ağırlık; "
                    "'aile:hdrplus=K': ayrıca HDR+ ailesine K kat")
    a = ap.parse_args()
    rows = read_manifest()
    tr = train_rows(rows, set(a.groups.split(",")) if a.groups else None)
    cal = [r for r in rows if r["split"] == "cal"]
    Xtr, Xc = features(a.backbone, tr, a.workers, mode=a.mode), features(a.backbone, cal, a.workers, mode=a.mode)
    ytr = np.array([r["label"] for r in tr])
    sw = None
    if a.sw:
        fam = np.array([("hdrplus" if r["group"] == "hdrplus" else "hf_real" if r["group"] in ("hf_pexels", "hf_docci")
                         else "hf_fake" if r["group"].startswith("hf_") else "openfake") for r in tr])
        extra = dict(x.split("=") for x in a.sw.split(":")[1:]) if ":" in a.sw else {}
        sw = np.zeros(len(tr))
        for k in (0, 1):
            fs = sorted(set(fam[ytr == k]))
            for f in fs:
                m = (ytr == k) & (fam == f)
                sw[m] = float(extra.get(f, 1)) / m.sum()
            sw[ytr == k] /= sw[ytr == k].sum()
        sw *= len(tr) / sw.sum()
    sc = StandardScaler().fit(Xtr)
    Xtr, Xc = sc.transform(Xtr), sc.transform(Xc)
    res = {}
    for C in [0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03, 0.1]:
        clf = LogisticRegression(C=C, max_iter=3000, random_state=SEED).fit(Xtr, ytr, sample_weight=sw)
        s = clf.predict_proba(Xc)[:, 1]
        rep = calib_report(cal, s)
        res[C] = (rep["ana"], rep, clf, s)
        print(f"C={C}: ana {rep['ana']:.4f} birincil {rep['birincil']:.4f} yakalama {rep['yakalama']} AUC {rep['auc_telefon_vs_yapay']:.3f}",
              flush=True)
    C = max(res, key=lambda c: res[c][0])
    _, rep, clf, s = res[C]
    w = clf.coef_[0] / sc.scale_
    b = clf.intercept_[0] - (clf.coef_[0] * sc.mean_ / sc.scale_).sum()
    np.savez(MODELS / f"v3_{a.name}.npz", w=w.astype(np.float32), b=np.float32(b), backbone=BACKBONES[a.backbone],
             esik=np.float32(rep["esik"]))
    np.save(RESULTS / "v3" / f"cal_{a.name}.npy", s)
    log_trial(a.name, {"ad": a.name, "not": a.note, "backbone": BACKBONES[a.backbone], "mod": a.mode, "agirlik": a.sw, "C": C, "egitim_n": len(tr),
                       "egitim_gruplari": sorted({r["group"] for r in tr}), "kalibrasyon": rep,
                       "C_ana": {str(c): v[0] for c, v in res.items()}, "boyut_sadece_auc_egitim": size_only_auc(tr)})
    print("seçilen C", C, "ana", round(rep["ana"], 4))


if __name__ == "__main__":
    main()
