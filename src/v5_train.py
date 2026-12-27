"""v5 eğitimi: v4 A tarifi + seçenekler (daha çok blok, katman bazlı lr düşüşü, EMA, ağırlıklandırma, düşük çözünürlük
artırımı, tohum). Protokol: results/v5/protokol_v5.md.

  python -m src.v5_train --name v5_base
Çıktılar: results/models/v5_<name>_best.pt, results/v5/deneme_<name>.json, results/v5/cal_<name>.npy
Kontrol noktası: results/models/v5_<name>_last.pt (her --ck_steps adımda ve her epoch sonunda; EMA dahil).
Kesintiden sonra aynı komut kaldığı yerden sürer.
Sıcaklık: arka planda nvidia-smi ile results/v5/sicaklik.csv'ye yazılır; GPU >= --t_dur derece olunca eğitim
--t_devam derecenin altına inene kadar bekler (results/v5/DURAKLAT dosyası varsa da bekler).
Kilitli setler (kilitli 1, kilitli 4 ve kilitli 2'nin yapayları) manifestte yoktur.
"""
import argparse
import csv
import io
import json
import os
import random
import subprocess
import threading
import time
from datetime import datetime

import numpy as np
import timm
import torch
import torch.nn.functional as F
from PIL import Image
from torch.utils.data import DataLoader

from src.config import MODELS, RESULTS, SEED
from src.v3_data import CACHE, CROP, PRE_JPEG_P, PRE_JPEG_Q, TRAIN_Q, TRAIN_S, EvalPatchDS, jpeg, resize_short
from src.v3_train import predict_patches

R5 = RESULTS / "v5"
INTERP = [Image.BICUBIC, Image.BILINEAR, Image.LANCZOS, Image.BOX]


# ---------------------------------------------------------------- sıcaklık
class Termal(threading.Thread):
    def __init__(self, ad, t_dur, t_devam, aralik=15):
        super().__init__(daemon=True)
        self.ad, self.t_dur, self.t_devam, self.aralik = ad, t_dur, t_devam, aralik
        self.sicak = False
        self.son = None
        self.log = R5 / "sicaklik.csv"

    def olc(self):
        q = "temperature.gpu,power.draw,utilization.gpu,clocks.sm,memory.used,clocks_throttle_reasons.active"
        try:
            out = subprocess.run(["nvidia-smi", f"--query-gpu={q}", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=20).stdout.strip().split(", ")
            return out
        except Exception:  # noqa: BLE001
            return None

    def run(self):
        new = not self.log.exists()
        while True:
            v = self.olc()
            if v and v[0].strip().isdigit():
                t = int(v[0])
                self.son = t
                if t >= self.t_dur:
                    self.sicak = True
                elif t <= self.t_devam:
                    self.sicak = False
                with open(self.log, "a", encoding="utf-8") as f:
                    if new:
                        f.write("zaman,deneme,gpu_c,guc_w,kullanim,sm_mhz,bellek_mb,kisma,duraklat\n"); new = False
                    f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S},{self.ad},{','.join(x.strip() for x in v)},"
                            f"{int(self.sicak)}\n")
            time.sleep(self.aralik)

    def bekle(self):
        n = 0
        while self.sicak or (R5 / "DURAKLAT").exists():
            if n % 10 == 0:
                print(f"  [sıcaklık {self.son} C / DURAKLAT] bekleniyor", flush=True)
            time.sleep(6); n += 1
        return n * 6


# ---------------------------------------------------------------- veri
class TrainDS5(torch.utils.data.Dataset):
    """v4 artırması (sınıfa bakmaz) + isteğe bağlı 'düşük çözünürlük zinciri' (sınıfa bakmaz):
    p olasılıkla görsel f ~ U(0,4, 0,8) oranında küçültülür, JPEG U(75, 95) ile kaydedilir ve rastgele bir
    enterpolasyonla eski boyutuna büyütülür (telefona kaydedilmiş, büyütülmüş Gemini/ChatGPT görsellerini taklit)."""

    def __init__(self, rows, p_lowres=0.0, out=CROP, crop=CROP, train_s=TRAIN_S):
        self.rows, self.p_lowres, self.out, self.crop, self.train_s = rows, p_lowres, out, crop, train_s

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        with Image.open(CACHE / f"{r['id']}.jpg") as im:
            im = im.convert("RGB")
        if random.random() < self.p_lowres:
            w, h = im.size
            f = random.uniform(0.4, 0.8)
            im = im.resize((max(1, round(w * f)), max(1, round(h * f))), random.choice(INTERP))
            im = jpeg(im, random.randint(75, 95))
            im = im.resize((w, h), random.choice(INTERP[:3]))
        if random.random() < PRE_JPEG_P:
            im = jpeg(im, random.randint(*PRE_JPEG_Q))
        im = resize_short(im, random.randint(*self.train_s))
        im = jpeg(im, random.randint(*TRAIN_Q))
        w, h = im.size
        C = self.crop
        x, y = random.randint(0, w - C), random.randint(0, h - C)
        im = im.crop((x, y, x + C, y + C))
        if random.random() < 0.5:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        if self.out != C:
            im = im.resize((self.out, self.out), Image.BICUBIC)
        return torch.from_numpy(np.asarray(im).copy()).permute(2, 0, 1), torch.tensor(r["label"], dtype=torch.float32)


def egitim_satirlari(rows, agirlik, seed):
    """Kısa kenar >= 512 olan eğitim satırları; agirlik {etiket: k} satırları k kez tekrarlar (dengelemeden önce);
    sınıflar sabit tohumla dengelenir (fazla sınıf alt örneklenir). Etiketler v5_data.agirlik_etiketi'nden."""
    tr = [r for r in rows if r["split"] == "train" and min(r["cw"], r["ch"]) >= 512]
    tr = [r for r in tr for _ in range(agirlik.get(r["etiket"], 1))]
    by = [[r for r in tr if r["label"] == k] for k in (0, 1)]
    n = min(map(len, by))
    rng = random.Random(seed)
    return [r for b in by for r in (rng.sample(b, n) if len(b) > n else b)]


# ---------------------------------------------------------------- ana
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--arch", default="vit_large_patch14_clip_224.openai")
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--bs", type=int, default=48)
    ap.add_argument("--accum", type=int, default=1, help="gradyan biriktirme (etkin yığın = bs x accum)")
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--layer_decay", type=float, default=1.0, help="katman bazlı lr düşüşü (1 = yok)")
    ap.add_argument("--wd", type=float, default=0.05)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--train_last", type=int, default=4)
    ap.add_argument("--head_lr_mult", type=float, default=20.0)
    ap.add_argument("--ema", type=float, default=0.0, help="EMA katsayısı (0 = yok); değerlendirme EMA ağırlıklarıyla")
    ap.add_argument("--p_lowres", type=float, default=0.0)
    ap.add_argument("--agirlik", default="", help="etiket:k, ör. modern_gercek:3,guncel_yapay:2")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--ck_steps", type=int, default=200)
    ap.add_argument("--t_dur", type=int, default=86)
    ap.add_argument("--t_devam", type=int, default=76)
    ap.add_argument("--max_steps", type=int, default=0, help="yalnızca hız/bellek denemesi için")
    ap.add_argument("--manifest", default="v5")
    ap.add_argument("--note", default="")
    ap.add_argument("--res", type=int, default=224, choices=[224, 336], help="giriş çözünürlüğü (protokol_v5_ek1)")
    ap.add_argument("--grad_ckpt", action="store_true", help="bellek için gradyan kontrol noktası")
    a = ap.parse_args()
    torch.manual_seed(a.seed); np.random.seed(a.seed); random.seed(a.seed)
    R5.mkdir(parents=True, exist_ok=True)
    term = Termal(a.name, a.t_dur, a.t_devam); term.start()

    if a.manifest == "v4":  # yalnızca hız/bellek denemesi
        from src.v4_data import read_manifest
        rows = read_manifest()
        for r in rows:
            r["etiket"] = ""
    else:
        from src.v5_data import read_manifest
        rows = read_manifest()
    agirlik = {g: int(k) for g, k in (x.split(":") for x in a.agirlik.split(",") if x)}
    tr = egitim_satirlari(rows, agirlik, a.seed)
    cal = [r for r in rows if r["split"] == "cal"]
    print(f"eğitim {len(tr)} (gerçek {sum(r['label'] == 0 for r in tr)}), kalibrasyon {len(cal)}", flush=True)

    from src.v5_coz import AYAR, EvalPatchDSR
    if a.res != 224:
        a.arch = AYAR[a.res]["arch"]
    model = timm.create_model(a.arch, pretrained=True, num_classes=1).cuda()
    if a.grad_ckpt:
        model.set_grad_checkpointing(True)
    cfg = model.pretrained_cfg
    mean, std = cfg["mean"], cfg["std"]
    M = torch.tensor(mean).view(1, 3, 1, 1).cuda(); Sd = torch.tensor(std).view(1, 3, 1, 1).cuda()
    g = torch.Generator(); g.manual_seed(a.seed)
    C = AYAR[a.res]
    dl = DataLoader(TrainDS5(tr, a.p_lowres, out=C["crop"], crop=C["crop"], train_s=C["train_s"]), batch_size=a.bs, shuffle=True, num_workers=a.workers, drop_last=True,
                    persistent_workers=a.workers > 0, pin_memory=True, generator=g)
    cdl = DataLoader(EvalPatchDSR(cal, a.res), batch_size=16 if a.res == 224 else 8, num_workers=a.workers)
    for q in model.parameters():
        q.requires_grad = False
    groups = []
    blocks = list(model.blocks)[-a.train_last:]
    for j, b in enumerate(reversed(blocks)):  # j = 0 en üst blok
        for q in b.parameters():
            q.requires_grad = True
        groups.append({"params": list(b.parameters()), "lr": a.lr * a.layer_decay ** j})
    top = [m for m in (model.norm, getattr(model, "fc_norm", None)) if m is not None and not isinstance(m, torch.nn.Identity)]
    tp = [q for m in top for q in m.parameters()]
    for q in tp:
        q.requires_grad = True
    if tp:
        groups.append({"params": tp, "lr": a.lr})
    hp = list(model.get_classifier().parameters())
    for q in hp:
        q.requires_grad = True
    groups.append({"params": hp, "lr": a.lr * a.head_lr_mult})
    opt = torch.optim.AdamW(groups, lr=a.lr, weight_decay=a.wd)
    upe = len(dl) // a.accum  # epoch başına güncelleme
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[x["lr"] for x in groups], total_steps=a.epochs * upe,
                                                pct_start=0.1)
    trainable = [q for x in groups for q in x["params"]]
    ema = [q.detach().float().clone() for q in trainable] if a.ema > 0 else None
    ck = MODELS / f"v5_{a.name}_last.pt"
    hist, best, ep0, step0 = [], None, 1, 0

    def save(ep, step):
        tmp = ck.with_suffix(".part")
        torch.save({"train": [q.detach().cpu() for q in trainable], "ema": [e.cpu() for e in ema] if ema else None,
                    "opt": opt.state_dict(), "sched": sched.state_dict(), "hist": hist, "best": best, "epoch": ep,
                    "step": step, "py_rng": random.getstate(), "torch_rng": torch.get_rng_state(), "args": vars(a)}, tmp)
        os.replace(tmp, ck)

    if ck.exists():
        st = torch.load(ck, map_location="cpu", weights_only=False)
        with torch.no_grad():
            for q, v in zip(trainable, st["train"]):
                q.copy_(v)
            if ema:
                for e, v in zip(ema, st["ema"]):
                    e.copy_(v)
        opt.load_state_dict(st["opt"]); sched.load_state_dict(st["sched"])
        hist, best = st["hist"], st["best"]
        random.setstate(st["py_rng"]); torch.set_rng_state(st["torch_rng"])
        ep0, step0 = (st["epoch"] + 1, 0) if st["step"] == 0 else (st["epoch"], st["step"])
        # Düzeltme (11 Aralık): veri yükleyicinin üreteci aynı tohumla yeniden kurulursa devam edilen epoch, 1. epoch'un
        # karıştırma sırasını ve (kalıcı işçilerin tohumu da buradan türediği için) aynı artırmaları birebir tekrarlar.
        # Devamda üreteç, epoch ve adıma bağlı yeni bir tohumla kurulur. Kesintisiz eğitimler bundan etkilenmez.
        g.manual_seed(a.seed * 1_000_003 + ep0 * 1009 + step0 + 17)
        print(f"devam: epoch {ep0}, adım {step0} (veri üreteci yeniden tohumlandı)", flush=True)
        del st

    def degerlendir():
        if ema:  # EMA ağırlıklarını geçici olarak yükle
            back = [q.detach().cpu().clone() for q in trainable]
            with torch.no_grad():
                for q, e in zip(trainable, ema):
                    q.copy_(e)
        p = predict_patches(model, cdl, mean, std)
        sd = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        if ema:
            with torch.no_grad():
                for q, b in zip(trainable, back):
                    q.copy_(b)
        return p, sd

    bekleme = 0
    for ep in range(ep0, a.epochs + 1):
        model.train(); t0 = time.time(); tl, n = 0.0, 0
        start = step0 if ep == ep0 else 0  # tamamlanmış mikro adım sayısı
        opt.zero_grad(set_to_none=True)
        for k, (x, y) in enumerate(dl, start + 1):
            if k > len(dl) - len(dl) % a.accum:
                break
            bekleme += term.bekle()
            x = (x.cuda(non_blocking=True).float() / 255 - M) / Sd
            with torch.autocast("cuda", dtype=torch.bfloat16):
                loss = F.binary_cross_entropy_with_logits(model(x).squeeze(1).float(), y.cuda())
            (loss / a.accum).backward()
            if k % a.accum == 0:
                opt.step(); sched.step(); opt.zero_grad(set_to_none=True)
                if ema:
                    with torch.no_grad():
                        torch._foreach_mul_(ema, a.ema)
                        torch._foreach_add_(ema, [q.detach().float() for q in trainable], alpha=1 - a.ema)
            tl += loss.item(); n += 1
            if k % 100 == 0:
                print(f"  ep{ep} {k}/{len(dl)} loss {tl / n:.4f} ({(time.time() - t0) / 60:.1f} dk, "
                      f"GPU {term.son} C, bellek {torch.cuda.max_memory_allocated() / 2**30:.1f} GB)", flush=True)
            if a.max_steps and k >= a.max_steps:
                print(f"HIZ: {k} adım {(time.time() - t0):.0f} sn, tepe bellek "
                      f"{torch.cuda.max_memory_allocated() / 2**30:.2f} GB, GPU {term.son} C", flush=True)
                return
            if k % a.ck_steps == 0 and k % a.accum == 0 and k < len(dl):
                save(ep, k)
        tt = time.time()
        p, sd = degerlendir()
        from src.v5_eval import rapor
        rep = rapor(cal, p.mean(1))
        h = {"epoch": ep, "loss": tl / max(n, 1), **{k: rep[k] for k in ("ana", "esik", "hedef_marji", "lopo_gercek",
             "lopo_yakalama", "modern_gercek", "telefon_kaydi_yakalama", "guncel_yakalama", "gorulmemis_yakalama",
             "auc", "bantlar", "ayri")}, "egitim_dk": (tt - t0) / 60, "deger_dk": (time.time() - tt) / 60,
             "sicaklik_bekleme_sn": bekleme}
        hist.append(h)
        print(json.dumps(h, ensure_ascii=False), flush=True)
        if best is None or rep["ana"] > best[0]:
            best = (rep["ana"], ep, rep)
            from src.v5_coz import fark_kaydet
            fark_kaydet(model, sd, a.arch, MODELS / f"v5_{a.name}_best.pt")  # yalnızca eğitilen parametreler
            np.save(R5 / f"cal_{a.name}.npy", p)
        save(ep, 0)
    info = {"ad": a.name, "not": a.note, "args": vars(a), "egitim_n": len(tr), "en_iyi_epoch": best[1],
            "kalibrasyon": best[2], "gecmis": hist}
    json.dump(info, open(R5 / f"deneme_{a.name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("EN İYİ epoch", best[1], "ana", round(best[0], 4), flush=True)
    ck.unlink()


if __name__ == "__main__":
    main()
