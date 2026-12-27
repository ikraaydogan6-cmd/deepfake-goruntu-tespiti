"""2. aşama: önceden eğitilmiş CNN'i (varsayılan ResNet-18) 224 px girdiyle, diskten okuyarak eğitir.

Kullanım:  python -m src.train_v2 --model resnet18.a1_in1k --epochs 10
           python -m src.train_v2 --patches --epochs 10   (küçültmeden, orijinalden 224 px parçalar)
           python -m src.train_v2 --patches --cache512    (kısa kenarı 512 yapılmış önbellekten parçalar)
           python -m src.train_v2 --patches --random-scale  (son deneme: sınıftan bağımsız rastgele küçültme)
           Parça modelinin dosya adlarına "_patch" / "_patch512" / "_patchscale" eklenir; önceki modelin üzerine yazılmaz.
Çıktılar:  results/models/v2_<model>_best.pt, results/v2/metrics_<model>.json,
           results/figures/v2_egitim_<model>.png
"""
import argparse
import json
import time

import matplotlib.pyplot as plt
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

from src.config import FIGURES, MODELS, RESULTS, SEED
from src.data_v2 import ImageDataset, build_transform, read_manifest
from src.models import TimmBinary
from src.patches import (EVAL_CROP, PatchEvalDataset, PatchTrainDataset, attach_sources,
                         build_patch_transform, filter_for_scaling, predict_patches, use_cache512)


@torch.no_grad()
def predict_loader(model, loader, dev="cuda"):
    model.eval()
    probs = []
    for x, _ in loader:
        with torch.autocast("cuda", dtype=torch.bfloat16):
            probs.append(torch.sigmoid(model(x.to(dev, non_blocking=True)
                                             .contiguous(memory_format=torch.channels_last)).float()).cpu())
    return torch.cat(probs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="resnet18.a1_in1k")
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--bs", type=int, default=64)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--wd", type=float, default=0.05)
    ap.add_argument("--workers", type=int, default=2, help="RAM azsa düşürün (her işçi ayrı süreçtir)")
    ap.add_argument("--resume", action="store_true", help="kesilen eğitimi son tamamlanan epoch'tan sürdür")
    ap.add_argument("--patches", action="store_true", help="orijinal çözünürlükten rastgele 224 px parçalarla eğit")
    ap.add_argument("--cache512", action="store_true", help="--patches ile: parçaları 512 önbelleğinden kes")
    ap.add_argument("--random-scale", action="store_true",
                    help="--patches ile: oran ~ U(0,5; 1) rastgele küçültme (results/v2/protokol_son_deneme.md)")
    args = ap.parse_args()
    if args.random_scale and (not args.patches or args.cache512):
        ap.error("--random-scale yalnızca --patches ile ve --cache512 olmadan kullanılır")
    if args.cache512 and not args.patches:
        ap.error("--cache512 yalnızca --patches ile kullanılır")
    suffix = "_patchscale" if args.random_scale else "_patch512" if args.cache512 else "_patch"
    run = args.model + (suffix if args.patches else "")
    source = (lambda rows: use_cache512(rows)) if args.cache512 else (lambda rows: attach_sources(rows))

    torch.manual_seed(SEED)
    torch.backends.cudnn.benchmark = True
    dev = "cuda"
    out_dir = RESULTS / "v2"
    for d in (MODELS, FIGURES, out_dir):
        d.mkdir(parents=True, exist_ok=True)

    model = TimmBinary(args.model, pretrained=True).to(dev).to(memory_format=torch.channels_last)
    cfg = model.net.pretrained_cfg
    mean, std = tuple(cfg["mean"]), tuple(cfg["std"])

    tr_rows, va_rows = read_manifest({"train"}), read_manifest({"val"})
    if args.random_scale:
        tr_rows = filter_for_scaling(tr_rows)
    dl_kw = dict(num_workers=args.workers, persistent_workers=args.workers > 0, pin_memory=True)
    # Doğrulama her iki modda da ana süreçte çalışır (ek süreç açmaz)
    if args.patches:
        tr_ds = PatchTrainDataset(source(tr_rows), build_patch_transform(mean, std, random_scale=args.random_scale))
        va_ds = PatchEvalDataset(source(va_rows), EVAL_CROP) if args.random_scale else PatchEvalDataset(source(va_rows))
        va = DataLoader(va_ds, 8, num_workers=0)  # 8 görüntü x 9 parça
    else:
        tr_ds = ImageDataset(tr_rows, build_transform(True, mean, std))
        va = DataLoader(ImageDataset(va_rows, build_transform(False, mean, std)), 64, num_workers=0)
    tr = DataLoader(tr_ds, args.bs, shuffle=True, drop_last=True, **dl_kw)
    yva = torch.tensor([r["label"] for r in va_rows], dtype=torch.float32)
    print(f"train={len(tr_rows)} val={len(va_rows)} | model {run} | 224px | lr {args.lr}", flush=True)

    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.wd)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=args.epochs * len(tr),
                                                pct_start=0.15)
    hist = {k: [] for k in ("train_loss", "train_acc", "val_loss", "val_acc")}
    best, ckpt = 0.0, MODELS / f"v2_{run}_best.pt"
    last, start, elapsed = MODELS / f"v2_{run}_last.pt", 1, 0.0
    if args.resume and last.exists():
        st = torch.load(last, map_location="cpu", weights_only=True)
        if st["epochs"] != args.epochs or st["bs"] != args.bs:
            raise SystemExit("--resume için --epochs ve --bs ilk çalıştırmayla aynı olmalı")
        model.load_state_dict(st["model"]); opt.load_state_dict(st["opt"]); sched.load_state_dict(st["sched"])
        hist, best, start, elapsed = st["hist"], st["best"], st["epoch"] + 1, st["elapsed"]
        del st
        print(f"Epoch {start}'den sürdürülüyor (en iyi val acc {best:.4f})", flush=True)
    t0 = time.time() - elapsed
    for ep in range(start, args.epochs + 1):
        model.train()
        tl, tc, n = 0.0, 0, 0
        for x, y in tr:
            x = x.to(dev, non_blocking=True).contiguous(memory_format=torch.channels_last)
            y = y.to(dev, non_blocking=True)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                logit = model(x).float()
            loss = F.binary_cross_entropy_with_logits(logit, y)
            opt.zero_grad(set_to_none=True); loss.backward(); opt.step(); sched.step()
            tl += loss.item() * len(y); tc += ((logit > 0) == (y > 0.5)).sum().item(); n += len(y)
        # Parça modelinde val skoru testteki kuralla aynıdır: 9 parçanın olasılık ortalaması
        p = predict_patches(model, va, mean, std).mean(1) if args.patches else predict_loader(model, va)
        vl = F.binary_cross_entropy(p.clamp(1e-6, 1 - 1e-6), yva).item()
        vacc = ((p >= 0.5) == (yva > 0.5)).float().mean().item()
        for k, v in zip(hist, (tl / n, tc / n, vl, vacc)):
            hist[k].append(v)
        mark = ""
        if vacc > best:
            best = vacc; torch.save(model.state_dict(), ckpt); mark = "  * en iyi, kaydedildi"
        print(f"Epoch {ep:2d}/{args.epochs} | train loss {tl / n:.4f} acc {tc / n:.4f} | "
              f"val loss {vl:.4f} acc {vacc:.4f} | {time.time() - t0:5.0f}s{mark}", flush=True)
        tmp = last.with_suffix(".tmp")  # önce geçici dosyaya: kayıt sırasında kesilirse eskisi bozulmaz
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "sched": sched.state_dict(),
                    "hist": hist, "best": best, "epoch": ep, "epochs": args.epochs, "bs": args.bs,
                    "elapsed": time.time() - t0}, tmp)
        tmp.replace(last)

    json.dump({"model": run, "args": vars(args), "best_val_acc": best,
               "train_time_s": round(time.time() - t0), "history": hist},
              open(out_dir / f"metrics_{run}.json", "w", encoding="utf-8"), indent=2)
    e = range(1, args.epochs + 1)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].plot(e, hist["train_loss"], label="train"); ax[0].plot(e, hist["val_loss"], label="val")
    ax[1].plot(e, hist["train_acc"], label="train"); ax[1].plot(e, hist["val_acc"], label="val")
    ax[0].set_title("Kayıp"); ax[1].set_title("Doğruluk")
    for a in ax:
        a.set_xlabel("epoch"); a.legend()
    fig.suptitle(f"2. aşama eğitim – {run} (OpenFake)")
    fig.tight_layout(); fig.savefig(FIGURES / f"v2_egitim_{run}.png", dpi=120); plt.close(fig)
    print(f"\nEn iyi val acc {best:.4f} | model: {ckpt}")


if __name__ == "__main__":
    main()
