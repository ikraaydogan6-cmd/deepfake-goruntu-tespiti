"""v4 eğitimi: v3 tarifi (CLIP ViT-L/14 son K blok ince ayar, sınıftan bağımsız ölçek + JPEG) v4 verisiyle.

  python -m src.v4_train --name v4_l14_l4 --train_last 4 --epochs 4
Çıktılar: results/models/v4_<name>_best.pt, results/v4/deneme_<name>.json, results/v4/cal_<name>.npy
Kontrol noktası: results/models/v4_<name>_last.pt (her epoch sonunda ve her --ck_steps adımda).
Kesintiden sonra aynı komut kaldığı yerden sürer (epoch ortasında kesildiyse o epoch'un kalan adımları yeni karıştırmayla).
Kilitli 1, kilitli 2 ve arkadaş seti (kilitli 3) manifestte yoktur; bu betik onlara dokunmaz.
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
from src.v3_data import EvalPatchDS, TrainDS, train_rows
from src.v3_train import predict_patches
from src.v4_data import read_manifest
from src.v4_eval import calib_report_v4

R4 = RESULTS / "v4"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--arch", default="vit_large_patch14_clip_224.openai")
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--bs", type=int, default=48)
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--wd", type=float, default=0.05)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--train_last", type=int, default=4)
    ap.add_argument("--head_lr_mult", type=float, default=20.0)
    ap.add_argument("--oversample", default="", help="grup:kat, ör. vision:2,wiki_phone:2")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--ck_steps", type=int, default=300)
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    torch.manual_seed(a.seed); np.random.seed(a.seed); random.seed(a.seed)

    rows = read_manifest()
    tr = train_rows(rows, None, {g: int(k) for g, k in (x.split(":") for x in a.oversample.split(",") if x)})
    cal = [r for r in rows if r["split"] == "cal"]
    print(f"eğitim {len(tr)} (gerçek {sum(r['label'] == 0 for r in tr)}), kalibrasyon {len(cal)}", flush=True)

    model = timm.create_model(a.arch, pretrained=True, num_classes=1).cuda()
    cfg = model.pretrained_cfg
    mean, std = cfg["mean"], cfg["std"]
    M = torch.tensor(mean).view(1, 3, 1, 1).cuda(); Sd = torch.tensor(std).view(1, 3, 1, 1).cuda()
    dl = DataLoader(TrainDS(tr), batch_size=a.bs, shuffle=True, num_workers=a.workers, drop_last=True,
                    persistent_workers=a.workers > 0, pin_memory=True)
    cdl = DataLoader(EvalPatchDS(cal), batch_size=16, num_workers=a.workers)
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
    steps = a.epochs * len(dl)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[a.lr, a.lr * a.head_lr_mult], total_steps=steps,
                                                pct_start=0.1)
    ck = MODELS / f"v4_{a.name}_last.pt"
    hist, best, ep0, step0 = [], None, 1, 0

    def save(ep, step):
        tmp = ck.with_suffix(".part")
        torch.save({"model": {k: v for k, v in model.state_dict().items()}, "opt": opt.state_dict(),
                    "sched": sched.state_dict(), "hist": hist, "best": best, "epoch": ep, "step": step,
                    "py_rng": random.getstate(), "torch_rng": torch.get_rng_state(), "args": vars(a)}, tmp)
        os.replace(tmp, ck)

    if ck.exists():
        st = torch.load(ck, map_location="cpu", weights_only=False)
        model.load_state_dict(st["model"]); opt.load_state_dict(st["opt"]); sched.load_state_dict(st["sched"])
        hist, best = st["hist"], st["best"]
        random.setstate(st["py_rng"]); torch.set_rng_state(st["torch_rng"])
        ep0, step0 = (st["epoch"] + 1, 0) if st["step"] == 0 else (st["epoch"], st["step"])
        print(f"devam: epoch {ep0}, adım {step0}", flush=True)
        del st
    for ep in range(ep0, a.epochs + 1):
        model.train(); t0 = time.time(); tl, n = 0.0, 0
        start = step0 if ep == ep0 else 0
        for k, (x, y) in enumerate(dl, start + 1):
            if k > len(dl):
                break
            x = (x.cuda(non_blocking=True).float() / 255 - M) / Sd
            with torch.autocast("cuda", dtype=torch.bfloat16):
                loss = F.binary_cross_entropy_with_logits(model(x).squeeze(1).float(), y.cuda())
            opt.zero_grad(set_to_none=True); loss.backward(); opt.step(); sched.step()
            tl += loss.item(); n += 1
            if k % 100 == 0:
                print(f"  ep{ep} {k}/{len(dl)} loss {tl / n:.4f} ({(time.time() - t0) / 60:.1f} dk)", flush=True)
            if k % a.ck_steps == 0 and k < len(dl):
                save(ep, k)
        p = predict_patches(model, cdl, mean, std)
        rep = calib_report_v4(cal, p.mean(1))
        h = {"epoch": ep, "loss": tl / max(n, 1), "ana": rep["ana"], "esik": rep["esik"],
             "gercek": rep["gercek_kaynak_dogru"], "yapay": rep["yapay_grup_yakalama"], "auc": rep["auc_gercek_vs_yapay"],
             "bantlar": rep["bantlar"], "ayri": rep["ayri_gruplar"], "sure_dk": (time.time() - t0) / 60}
        hist.append(h)
        print(json.dumps(h, ensure_ascii=False), flush=True)
        if best is None or rep["ana"] > best[0]:
            best = (rep["ana"], ep, rep)
            torch.save(model.state_dict(), MODELS / f"v4_{a.name}_best.pt")
            np.save(R4 / f"cal_{a.name}.npy", p)
        save(ep, 0)
    info = {"ad": a.name, "not": a.note, "args": vars(a), "egitim_n": len(tr),
            "egitim_gruplari": sorted({r["group"] for r in tr}), "en_iyi_epoch": best[1], "kalibrasyon": best[2],
            "gecmis": hist}
    json.dump(info, open(R4 / f"deneme_{a.name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("EN İYİ epoch", best[1], "ana", round(best[0], 4), flush=True)
    ck.unlink()


if __name__ == "__main__":
    main()
