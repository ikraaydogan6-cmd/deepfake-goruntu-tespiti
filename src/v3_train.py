"""3. aşama: timm CNN'i sınıftan bağımsız ön işlemle eğitir; epoch seçimi yalnızca kalibrasyon ölçütüyle.

  python -m src.v3_train --name r18_base --arch resnet18.a1_in1k --epochs 8
Çıktılar: results/models/v3_<name>_best.pt, results/v3/deneme_<name>.json, results/v3/cal_<name>.npy
"""
import argparse
import json
import os
import random
import time

import numpy as np
import timm
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

from src.config import MODELS, RESULTS, SEED
from src.v3_data import EvalPatchDS, TrainDS, read_manifest, train_rows
from src.v3_eval import calib_report, log_trial, size_only_auc


@torch.no_grad()
def predict_patches(model, loader, mean, std, dev="cuda"):
    if hasattr(model, "eval"):
        model.eval()
    m = torch.tensor(mean, device=dev).view(1, 3, 1, 1)
    s = torch.tensor(std, device=dev).view(1, 3, 1, 1)
    out = []
    for x, _ in loader:
        n, p = x.shape[:2]
        x = (x.flatten(0, 1).to(dev).float() / 255 - m) / s
        with torch.autocast("cuda", dtype=torch.bfloat16):
            lg = model(x.contiguous(memory_format=torch.channels_last)).squeeze(1)
        out.append(torch.sigmoid(lg.float()).view(n, p).cpu())
    return torch.cat(out).numpy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--arch", default="resnet18.a1_in1k")
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--bs", type=int, default=64)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--wd", type=float, default=0.05)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--groups", default="", help="virgülle eğitim grupları (boş = hepsi)")
    ap.add_argument("--init", default="", help="başlangıç ağırlığı (.pt, state_dict)")
    ap.add_argument("--note", default="")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--train_last", type=int, default=0, help="ViT: yalnızca son K blok + norm + baş eğitilir")
    ap.add_argument("--head_lr_mult", type=float, default=1.0)
    ap.add_argument("--oversample", default="", help="grup:kat, ör. hdrplus:3 (sınıf dengesi korunur)")
    a = ap.parse_args()
    torch.manual_seed(a.seed); np.random.seed(a.seed)
    random.seed(a.seed)

    rows = read_manifest()
    tr = train_rows(rows, set(a.groups.split(",")) if a.groups else None,
                    {g: int(k) for g, k in (x.split(":") for x in a.oversample.split(",") if x)})
    cal = [r for r in rows if r["split"] == "cal"]
    print(f"eğitim {len(tr)} (gerçek {sum(r['label'] == 0 for r in tr)}), kalibrasyon {len(cal)}", flush=True)

    model = timm.create_model(a.arch, pretrained=True, num_classes=1)
    if a.init:
        model.load_state_dict(torch.load(a.init, map_location="cpu"))
    model = model.cuda().to(memory_format=torch.channels_last)
    cfg = model.pretrained_cfg
    mean, std = cfg["mean"], cfg["std"]
    M = torch.tensor(mean).view(1, 3, 1, 1).cuda()
    Sd = torch.tensor(std).view(1, 3, 1, 1).cuda()
    dl = DataLoader(TrainDS(tr), batch_size=a.bs, shuffle=True, num_workers=a.workers, drop_last=True,
                    persistent_workers=a.workers > 0, pin_memory=True)
    cdl = DataLoader(EvalPatchDS(cal), batch_size=16, num_workers=a.workers)
    if a.train_last:
        for q in model.parameters():
            q.requires_grad = False
        for mod in [*model.blocks[-a.train_last:], model.norm, getattr(model, "fc_norm", None), model.head]:
            if mod is not None:
                for q in mod.parameters():
                    q.requires_grad = True
    head = {id(q) for q in model.get_classifier().parameters()}
    body = [q for q in model.parameters() if q.requires_grad and id(q) not in head]
    opt = torch.optim.AdamW([{"params": body, "lr": a.lr},
                             {"params": list(model.get_classifier().parameters()), "lr": a.lr * a.head_lr_mult}],
                            lr=a.lr, weight_decay=a.wd)
    print("eğitilen parametre", sum(q.numel() for q in model.parameters() if q.requires_grad), flush=True)
    steps = a.epochs * len(dl)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[a.lr, a.lr * a.head_lr_mult], total_steps=steps, pct_start=0.1)
    ck = MODELS / f"v3_{a.name}_last.pt"
    hist, best, ep0 = [], None, 1
    if ck.exists():  # kesintiden devam: her epoch sonunda kaydedilen durum
        st = torch.load(ck, map_location="cpu", weights_only=False)
        model.load_state_dict(st["model"]); opt.load_state_dict(st["opt"]); sched.load_state_dict(st["sched"])
        hist, best, ep0 = st["hist"], st["best"], st["epoch"] + 1
        random.setstate(st["py_rng"]); torch.set_rng_state(st["torch_rng"])
        print("devam: epoch", ep0, flush=True)
    for ep in range(ep0, a.epochs + 1):
        model.train(); t0 = time.time(); tl = 0.0
        for k, (x, y) in enumerate(dl, 1):
            x = ((x.cuda(non_blocking=True).float() / 255 - M) / Sd).contiguous(memory_format=torch.channels_last)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                loss = F.binary_cross_entropy_with_logits(model(x).squeeze(1).float(), y.cuda())
            opt.zero_grad(set_to_none=True); loss.backward(); opt.step(); sched.step()
            tl += loss.item()
            if k % 100 == 0:
                print(f"  ep{ep} {k}/{len(dl)} loss {tl / k:.4f}", flush=True)
        p = predict_patches(model, cdl, mean, std)
        s = p.mean(1)
        rep = calib_report(cal, s)
        d = rep["dengeli"]
        h = {"epoch": ep, "loss": tl / len(dl), "ana": rep["ana"], "dengeli": d["dengeli_dogruluk"],
             "gercek_dogru": d["gercek_dogru_cihaz_esit"], "ort_yakalama": d["ort_yakalama"],
             "cihaz_gercek_dogru": d["cihaz_gercek_dogru"], "yakalama": d["yakalama"],
             "auc_telefon_vs_yapay": rep["auc_telefon_vs_yapay"], "eski_birincil": rep["birincil"],
             "sure_dk": (time.time() - t0) / 60}
        hist.append(h)
        print(json.dumps(h, ensure_ascii=False), flush=True)
        if best is None or rep["ana"] > best[0]:
            best = (rep["ana"], ep, rep)
            torch.save(model.state_dict(), MODELS / f"v3_{a.name}_best.pt")
            np.save(RESULTS / "v3" / f"cal_{a.name}.npy", p)
        tmp = ck.with_suffix(".part")
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "sched": sched.state_dict(), "hist": hist,
                    "best": best, "epoch": ep, "py_rng": random.getstate(), "torch_rng": torch.get_rng_state()}, tmp)
        os.replace(tmp, ck)
    info = {"ad": a.name, "not": a.note, "arch": a.arch, "args": vars(a), "egitim_n": len(tr),
            "egitim_gruplari": sorted({r["group"] for r in tr}), "en_iyi_epoch": best[1],
            "kalibrasyon": best[2], "gecmis": hist, "boyut_sadece_auc_egitim": size_only_auc(tr)}
    log_trial(a.name, info)
    print("EN İYİ epoch", best[1], "ana (dengeli, çapraz)", round(best[0], 4))
    ck.unlink()


if __name__ == "__main__":
    main()
