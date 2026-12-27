"""v4 boyut/sıkıştırma kontrolü (protokol_v4 §6): aynı gerçek fotoğrafların küçültülmüş / yeniden sıkıştırılmış
kopyalarında puan ne kadar değişiyor? Yalnızca kalibrasyon gerçekleri: Galaxy A17 (54) + VISION kalibrasyon özgünleri.

  python -m src.v4_boyut_kontrol --model v4_l14_l4 --esik 0.4
  python -m src.v4_boyut_kontrol --model mevcut --esik 0.455
"""
import argparse
import json
import random

import numpy as np
import timm
import torch
from PIL import Image, ImageOps

from src.config import MODELS, RESULTS, ROOT
from src.v3_data import EVAL_Q, EVAL_S, jpeg, resize_short
from src.v3_kontrol import VARIANTS, norm, patches9, to_cache
from src.v4_data import read_manifest

ARCH = "vit_large_patch14_clip_224.openai"
Image.MAX_IMAGE_PIXELS = None


def scorer(model):
    p = MODELS / ("v3_clipft_l14_l4_best.pt" if model == "mevcut" else f"v4_{model}_best.pt")
    m = timm.create_model(ARCH, pretrained=False, num_classes=1)
    m.load_state_dict(torch.load(p, map_location="cpu", weights_only=True))
    m = m.cuda().eval()
    M, S = norm(m.pretrained_cfg)

    @torch.no_grad()
    def f(im):
        e = jpeg(resize_short(to_cache(im), EVAL_S), EVAL_Q)
        x = torch.from_numpy(patches9(e, 224)).permute(0, 3, 1, 2).cuda().float() / 255
        with torch.autocast("cuda", dtype=torch.bfloat16):
            return torch.sigmoid(m((x - M) / S).float()).mean().item()
    return f


def run(model, t):
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    ga = [r for r in cal if r["group"] == "galaxy_a17"]
    vi = [r for r in cal if r["group"] == "vision_cal"]
    vi = random.Random(0).sample(vi, min(60, len(vi)))
    f = scorer(model)
    out = {"model": model, "esik": t}
    for ad, rows in (("galaxy_a17", ga), ("vision_cal", vi)):
        res = {k: [] for k in VARIANTS}
        for r in rows:
            with Image.open(ROOT / r["src"]) as im0:
                im0 = ImageOps.exif_transpose(im0).convert("RGB")
            for k, fn in VARIANTS.items():
                res[k].append(f(fn(im0)))
        o = np.array(res["orijinal"])
        out[ad] = {"n": len(rows), "varyantlar": {k: {
            "yapay_dedi": float((np.array(v) > t).mean()),
            "yapay_dedi_artis": float((np.array(v) > t).mean() - (o > t).mean()),
            "ort_mutlak_fark": float(np.mean(np.abs(np.array(v) - o)))} for k, v in res.items()}}
    v = [x for ad in ("galaxy_a17", "vision_cal") for x in out[ad]["varyantlar"].values()]
    out["gecti"] = bool(all(x["ort_mutlak_fark"] <= 0.05 and x["yapay_dedi_artis"] <= 0.10 for x in v))
    json.dump(out, open(RESULTS / "v4" / f"kontrol_boyut_{model}.json", "w", encoding="utf-8"), ensure_ascii=False,
              indent=1)
    print(json.dumps({"model": model, "gecti": out["gecti"]}, ensure_ascii=False), flush=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--esik", type=float, required=True)
    a = ap.parse_args()
    run(a.model, a.esik)
