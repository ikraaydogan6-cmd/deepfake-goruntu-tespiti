"""2. aşama: CLIP linear probe (Ojha ve ark., 2023 'UnivFD' yaklaşımı).

1) Donmuş CLIP görüntü kodlayıcısıyla her görüntünün özellik vektörü çıkarılır, diske yazılır.
2) Bu vektörler üzerinde lojistik regresyon eğitilir; C değeri YALNIZCA OpenFake val ile seçilir.
Girdi, yeni ResNet-18 ile aynı 256 px önbellektir (ortadan 224 px kırpılır).

Kullanım:  python -m src.clip_probe --backbone b16 --workers 0
           (kesilirse aynı komut: tamamlanan bölmeler atlanır, yarım kalan bölme baştan çıkarılır)
Çıktılar:  data/processed/v2/clip_<b16|l14>/<split>.npy, results/models/v2_clip_<..>.npz,
           results/v2/metrics_clip_<..>.json
"""
import argparse
import json
import time

import numpy as np
import timm
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader

from src.config import MODELS, RESULTS, V2_DIR
from src.data_v2 import ImageDataset, build_transform, read_manifest

BACKBONES = {"b16": "vit_base_patch16_clip_224.openai", "l14": "vit_large_patch14_clip_224.openai",
             "l14_336": "vit_large_patch14_clip_336.openai", "dinov2_l": "vit_large_patch14_dinov2.lvd142m"}
ALL_SPLITS = ["train", "val", "test_openfake", "test_genimage", "test_phone"]


def feat_path(tag, split):
    return V2_DIR / f"clip_{tag}" / f"{split}.npy"


def is_fresh(tag, split):
    """Özellik dosyası var mı ve manifest'ten yeni mi?"""
    f = feat_path(tag, split)
    return f.exists() and f.stat().st_mtime > (V2_DIR / "manifest.csv").stat().st_mtime


@torch.no_grad()
def extract(tag, splits, workers=0, bs=32, dev="cuda"):
    model = timm.create_model(BACKBONES[tag], pretrained=True, num_classes=0).half().to(dev).eval()
    cfg = model.pretrained_cfg
    tf = build_transform(False, tuple(cfg["mean"]), tuple(cfg["std"]))
    for s in splits:
        rows = read_manifest({s})
        out = feat_path(tag, s)
        out.parent.mkdir(parents=True, exist_ok=True)
        dl = DataLoader(ImageDataset(rows, tf), bs, num_workers=workers)
        feats, t0 = [], time.time()
        for k, (x, _) in enumerate(dl, 1):
            feats.append(model(x.to(dev).half()).cpu().numpy().astype(np.float16))
            if k % 50 == 0 or k == len(dl):
                print(f"  {s}: {min(k * bs, len(rows))}/{len(rows)} | {time.time() - t0:.0f}s", flush=True)
        feats = np.concatenate(feats)
        if not np.isfinite(feats).all():
            raise SystemExit(f"{s}: özelliklerde NaN/sonsuz değer var, kaydedilmedi")
        tmp = out.with_name(out.stem + ".tmp.npy")  # yarım dosya 'tamamlandı' sanılmasın
        np.save(tmp, feats)
        tmp.replace(out)
        print(f"  {s}: kaydedildi -> {out}", flush=True)


def load_feats(tag, split):
    x = np.load(feat_path(tag, split)).astype(np.float32)
    y = np.array([r["label"] for r in read_manifest({split})])
    if len(x) != len(y):
        raise SystemExit(f"{split}: {len(x)} özellik, {len(y)} manifest satırı; eski dosya: {feat_path(tag, split)}")
    return x, y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backbone", choices=list(BACKBONES), default="b16")
    ap.add_argument("--workers", type=int, default=0, help="0 = ek veri okuma süreci açma")
    ap.add_argument("--bs", type=int, default=32)
    args = ap.parse_args()
    tag = args.backbone

    missing = [s for s in ALL_SPLITS if read_manifest({s}) and not is_fresh(tag, s)]
    print(f"CLIP: {BACKBONES[tag]} | çıkarılacak bölmeler: {missing or 'yok (hepsi hazır)'}", flush=True)
    if missing:
        extract(tag, missing, args.workers, args.bs)
        torch.cuda.empty_cache()

    xtr, ytr = load_feats(tag, "train")
    xva, yva = load_feats(tag, "val")
    sc = StandardScaler().fit(xtr)
    xtr, xva = sc.transform(xtr), sc.transform(xva)
    best, scores = None, {}
    for C in (0.001, 0.01, 0.1, 1.0):
        clf = LogisticRegression(C=C, max_iter=3000).fit(xtr, ytr)
        acc = scores[str(C)] = float(clf.score(xva, yva))
        print(f"  C={C:<6} val acc {acc:.4f}", flush=True)
        if best is None or acc > best[0]:
            best = (acc, C, clf)
    acc, C, clf = best
    # Ölçekleyiciyi doğrusal katmana katla: logit = x @ w + b
    w = clf.coef_[0] / sc.scale_
    b = clf.intercept_[0] - np.sum(clf.coef_[0] * sc.mean_ / sc.scale_)
    MODELS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "v2").mkdir(parents=True, exist_ok=True)
    np.savez(MODELS / f"v2_clip_{tag}.npz", w=w.astype(np.float32), b=np.float32(b), backbone=BACKBONES[tag])
    with open(RESULTS / "v2" / f"metrics_clip_{tag}.json", "w", encoding="utf-8") as f:
        json.dump({"backbone": BACKBONES[tag], "C": C, "best_val_acc": acc, "val_acc_by_C": scores,
                   "train_n": len(ytr)}, f, indent=2)
    print(f"\nBİTTİ. Seçilen C={C}, val acc {acc:.4f} | kaydedildi: {MODELS / f'v2_clip_{tag}.npz'}")


if __name__ == "__main__":
    main()
