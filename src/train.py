"""Modeli eğitir, en iyi doğrulama (val) skorlu ağırlıkları kaydeder, test setinde değerlendirir.

Kullanım:  python -m src.train --model simple_cnn --epochs 15
Çıktılar:  results/models/<model>_best.pt
           results/metrics_<model>.json
           results/figures/{egitim_egrileri,karisiklik_matrisi,roc}_<model>.png
"""
import argparse
import json
import time

import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score, roc_curve)

from src.config import CLASSES, DATA_PROCESSED, FIGURES, MODELS, RESULTS, SEED
from src.models import get_model

def load(split, device):
    """uint8 NHWC .npy -> GPU'da uint8 NCHW tensör (normalize her batch'te yapılır)."""
    x = torch.from_numpy(np.load(DATA_PROCESSED / f"{split}_x.npy")).permute(0, 3, 1, 2).contiguous()
    y = torch.from_numpy(np.load(DATA_PROCESSED / f"{split}_y.npy")).float()
    return x.to(device), y.to(device)


def to_gray(xb):
    """RGB -> 3 kanallı gri (ITU-R 601 ağırlıkları)."""
    return (0.299 * xb[:, 0] + 0.587 * xb[:, 1] + 0.114 * xb[:, 2]).unsqueeze(1).expand(-1, 3, -1, -1)


def color_augment(xb, p_gray=0.2, jitter=0.2, sat=0.4):
    """Renk kısayolunu zayıflatan artırma: rastgele parlaklık/kontrast/doygunluk + %20 gri.
    Her görüntüye ayrı rastgele katsayı uygulanır (GPU üzerinde)."""
    n, dev = xb.size(0), xb.device
    u = lambda a: (1 + (torch.rand(n, 1, 1, 1, device=dev) * 2 - 1) * a)  # [1-a, 1+a]
    xb = xb * u(jitter)                                                   # parlaklık
    m = xb.mean((1, 2, 3), keepdim=True)
    xb = (xb - m) * u(jitter) + m                                         # kontrast
    g = to_gray(xb)
    xb = g + (xb - g) * u(sat)                                            # doygunluk
    gray = torch.rand(n, device=dev) < p_gray
    xb = torch.where(gray.view(-1, 1, 1, 1), to_gray(xb), xb)
    return xb.clamp(0, 1)


def preprocess(xb, cfg, train=False, grayscale=False):
    """uint8 batch -> normalize edilmiş float (gerekirse büyütülmüş) batch."""
    xb = xb.float() / 255
    if grayscale:  # renk bilgisini sil: kısayol testi
        xb = to_gray(xb)
    if train:      # veri artırma: rastgele yatay çevirme (piksel izlerini bozmaz)
        flip = torch.rand(xb.size(0), device=xb.device) < 0.5
        xb = torch.where(flip.view(-1, 1, 1, 1), xb.flip(3), xb)
        if cfg.get("aug") == "color":
            xb = color_augment(xb)
    if cfg["img_size"] != xb.shape[-1]:  # önceden eğitilmiş modeller için 32 -> 128
        xb = F.interpolate(xb, size=cfg["img_size"], mode="bilinear", align_corners=False)
    xb = (xb - cfg["mean_t"]) / cfg["std_t"]
    return xb.contiguous(memory_format=torch.channels_last)


@torch.no_grad()
def predict(model, x, cfg, bs=512, grayscale=False):
    model.eval()
    out = []
    for i in range(0, len(x), bs):
        with torch.autocast("cuda", dtype=torch.bfloat16):
            out.append(model(preprocess(x[i:i + bs], cfg, grayscale=grayscale)).float())
    return torch.sigmoid(torch.cat(out))


def metrics(y_true, prob):
    y_true, prob = y_true.cpu().numpy(), prob.cpu().numpy()
    pred = (prob >= 0.5).astype(int)
    return {
        "accuracy": accuracy_score(y_true, pred),
        "precision": precision_score(y_true, pred),
        "recall": recall_score(y_true, pred),
        "f1": f1_score(y_true, pred),
        "roc_auc": roc_auc_score(y_true, prob),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="simple_cnn")
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--bs", type=int, default=256)
    ap.add_argument("--lr", type=float, default=None,
                    help="varsayılan: simple_cnn 2e-3, önceden eğitilmiş modeller 5e-4")
    ap.add_argument("--wd", type=float, default=5e-4)
    ap.add_argument("--img-size", type=int, default=None, help="varsayılan: modele göre (32 / 128)")
    ap.add_argument("--aug", choices=["basic", "color"], default="basic",
                    help="basic: sadece yatay çevirme | color: + renk oynatma ve %%20 gri tonlama")
    ap.add_argument("--tag", default="", help="çıktı adlarına eklenecek etiket (ör. color)")
    args = ap.parse_args()
    run = args.model + (f"_{args.tag}" if args.tag else "")
    if args.lr is None:
        args.lr = 2e-3 if args.model == "simple_cnn" else 5e-4

    torch.manual_seed(SEED)
    dev = "cuda"
    torch.backends.cudnn.benchmark = True
    for d in (MODELS, FIGURES):
        d.mkdir(parents=True, exist_ok=True)

    xtr, ytr = load("train", dev)
    xva, yva = load("val", dev)
    print(f"train={len(xtr)}  val={len(xva)}  cihaz={torch.cuda.get_device_name(0)}")

    model, cfg = get_model(args.model)
    model = model.to(dev).to(memory_format=torch.channels_last)
    if args.img_size:
        cfg["img_size"] = args.img_size
    args.img_size = cfg["img_size"]
    cfg["aug"] = args.aug
    cfg["mean_t"] = torch.tensor(cfg["mean"], device=dev).view(1, 3, 1, 1)
    cfg["std_t"] = torch.tensor(cfg["std"], device=dev).view(1, 3, 1, 1)
    n_params = sum(p.numel() for p in model.parameters())
    print(f"Çalıştırma: {run} | model {args.model} ({n_params / 1e6:.2f} M parametre) | "
          f"girdi {cfg['img_size']}px | lr {args.lr} | artırma {args.aug}")

    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.wd)
    steps = args.epochs * ((len(xtr) + args.bs - 1) // args.bs)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=steps, pct_start=0.2)

    hist = {k: [] for k in ("train_loss", "train_acc", "val_loss", "val_acc")}
    best_acc, ckpt = 0.0, MODELS / f"{run}_best.pt"
    t0 = time.time()

    for ep in range(1, args.epochs + 1):
        model.train()
        perm = torch.randperm(len(xtr), device=dev)
        tot_loss, correct = 0.0, 0
        for i in range(0, len(xtr), args.bs):
            idx = perm[i:i + args.bs]
            xb, yb = preprocess(xtr[idx], cfg, train=True), ytr[idx]
            with torch.autocast("cuda", dtype=torch.bfloat16):
                logits = model(xb).float()
            loss = F.binary_cross_entropy_with_logits(logits, yb)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step(); sched.step()
            tot_loss += loss.item() * len(idx)
            correct += ((logits > 0) == (yb > 0.5)).sum().item()

        pva = predict(model, xva, cfg)
        val_loss = F.binary_cross_entropy(pva.clamp(1e-6, 1 - 1e-6), yva).item()
        val_acc = ((pva >= 0.5) == (yva > 0.5)).float().mean().item()
        hist["train_loss"].append(tot_loss / len(xtr)); hist["train_acc"].append(correct / len(xtr))
        hist["val_loss"].append(val_loss); hist["val_acc"].append(val_acc)

        mark = ""
        if val_acc > best_acc:
            best_acc = val_acc
            torch.save(model.state_dict(), ckpt)
            mark = "  * en iyi, kaydedildi"
        print(f"Epoch {ep:2d}/{args.epochs} | train loss {hist['train_loss'][-1]:.4f} "
              f"acc {hist['train_acc'][-1]:.4f} | val loss {val_loss:.4f} acc {val_acc:.4f} "
              f"| {time.time() - t0:5.0f}s{mark}", flush=True)

    # ---- Test değerlendirmesi (en iyi ağırlıklarla) ----
    del xtr, ytr
    model.load_state_dict(torch.load(ckpt, weights_only=True))
    xte, yte = load("test", dev)
    pte = predict(model, xte, cfg)
    m = metrics(yte, pte)
    m_gray = metrics(yte, predict(model, xte, cfg, grayscale=True))
    np.save(RESULTS / f"test_probs_{run}.npy", pte.cpu().numpy())  # hata analizi için

    y_np, p_np = yte.cpu().numpy().astype(int), pte.cpu().numpy()
    cm = confusion_matrix(y_np, (p_np >= 0.5).astype(int))
    print("\n== TEST sonuçları ==")
    for k, v in m.items():
        print(f"  {k:9s}: {v:.4f}")
    print(classification_report(y_np, (p_np >= 0.5).astype(int), target_names=CLASSES, digits=4))
    print(f"Karışıklık matrisi (satır=gerçek, sütun=tahmin, sıra REAL/FAKE):\n{cm}")
    print(f"\nGri tonlama testi (renk bilgisi silinmiş): accuracy {m_gray['accuracy']:.4f}  "
          f"roc_auc {m_gray['roc_auc']:.4f}")

    json.dump({"model": args.model, "run": run, "aug": args.aug, "params": n_params, "args": vars(args),
               "best_val_acc": best_acc, "train_time_s": round(time.time() - t0),
               "test": m, "test_grayscale": m_gray, "confusion_matrix": cm.tolist(),
               "history": hist},
              open(RESULTS / f"metrics_{run}.json", "w", encoding="utf-8"), indent=2)

    # ---- Grafikler ----
    ep = range(1, args.epochs + 1)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].plot(ep, hist["train_loss"], label="train"); ax[0].plot(ep, hist["val_loss"], label="val")
    ax[0].set_title("Kayıp (loss)"); ax[0].set_xlabel("epoch"); ax[0].legend()
    ax[1].plot(ep, hist["train_acc"], label="train"); ax[1].plot(ep, hist["val_acc"], label="val")
    ax[1].set_title("Doğruluk (accuracy)"); ax[1].set_xlabel("epoch"); ax[1].legend()
    fig.tight_layout(); fig.savefig(FIGURES / f"egitim_egrileri_{run}.png", dpi=120); plt.close(fig)

    fig, ax = plt.subplots(figsize=(4.5, 4))
    ax.imshow(cm, cmap="Blues")
    for (i, j), v in np.ndenumerate(cm):
        ax.text(j, i, f"{v}", ha="center", va="center", color="white" if v > cm.max() / 2 else "black")
    ax.set_xticks([0, 1], CLASSES); ax.set_yticks([0, 1], CLASSES)
    ax.set_xlabel("Tahmin"); ax.set_ylabel("Gerçek"); ax.set_title(f"Karışıklık matrisi – {run}")
    fig.tight_layout(); fig.savefig(FIGURES / f"karisiklik_matrisi_{run}.png", dpi=120); plt.close(fig)

    fpr, tpr, _ = roc_curve(y_np, p_np)
    fig, ax = plt.subplots(figsize=(4.5, 4))
    ax.plot(fpr, tpr, label=f"AUC = {m['roc_auc']:.4f}"); ax.plot([0, 1], [0, 1], "k--", lw=0.8)
    ax.set_xlabel("Yanlış pozitif oranı"); ax.set_ylabel("Doğru pozitif oranı")
    ax.set_title(f"ROC – {run}"); ax.legend(loc="lower right")
    fig.tight_layout(); fig.savefig(FIGURES / f"roc_{run}.png", dpi=120); plt.close(fig)

    print(f"\nModel: {ckpt}\nMetrikler: {RESULTS / f'metrics_{run}.json'}\nGrafikler: {FIGURES}")


if __name__ == "__main__":
    main()
