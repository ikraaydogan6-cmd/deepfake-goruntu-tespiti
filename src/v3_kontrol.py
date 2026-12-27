"""Protokol eki 1 ek kontrolü: Galaxy A17 orijinalleri ile aynı fotoğrafların küçültülmüş / yeniden sıkıştırılmış
kopyaları arasındaki skor farkı (boyut/sıkıştırma kısayolu var mı?). Yalnızca kalibrasyon verisi.

  python -m src.v3_kontrol --model clip_l14                         (CLIP probu)
  python -m src.v3_kontrol --model ens_clip_l14_aile_v2ref_v2onislem (birleşim: parçalar deneme json'undan)
Desteklenen parçalar: CLIP probları (results/models/v3_<ad>.npz), v2ref_v2onislem (2. aşama modeli, kendi ön işlemi),
v3 CNN'leri (--cnn_arch ile, v3_<ad>_best.pt).
"""
import argparse
import io
import json

import numpy as np
import timm
import torch
from PIL import Image, ImageOps

from src.config import MODELS, RESULTS, ROOT
from src.v3_data import CACHE_Q, CACHE_SHORT, EVAL_Q, EVAL_S, grid_boxes, jpeg, read_manifest, resize_short
from src.v3_ensemble import load, logit

Image.MAX_IMAGE_PIXELS = None
DEV = "cuda"


def to_cache(im):
    w, h = im.size
    if min(w, h) > CACHE_SHORT:
        k = CACHE_SHORT / min(w, h)
        im = im.resize((round(w * k), round(h * k)), Image.LANCZOS, reducing_gap=3.0)
    return jpeg(im, CACHE_Q)


def down(im, s):
    w, h = im.size
    k = s / min(w, h)
    return im.resize((round(w * k), round(h * k)), Image.LANCZOS) if k < 1 else im


def png_rt(im):
    b = io.BytesIO(); im.save(b, format="PNG"); b.seek(0)
    return Image.open(b).convert("RGB")


VARIANTS = {
    "orijinal": lambda im: im,
    "jpeg75": lambda im: jpeg(im, 75),
    "kisa1536_jpeg90": lambda im: jpeg(down(im, 1536), 90),
    "kisa1024_png": lambda im: png_rt(down(im, 1024)),
    "kisa1024_jpeg90": lambda im: jpeg(down(im, 1024), 90),
    "kisa768_jpeg85": lambda im: jpeg(down(im, 768), 85),
}


def norm(cfg):
    return (torch.tensor(cfg["mean"]).view(1, 3, 1, 1).to(DEV), torch.tensor(cfg["std"]).view(1, 3, 1, 1).to(DEV))


def patches9(im, crop, out=224):
    k = min(crop, *im.size)
    cs = [im.crop(b) for b in grid_boxes(*im.size, size=k)]
    return np.stack([np.asarray(c if c.size == (out, out) else c.resize((out, out), Image.BICUBIC)) for c in cs])


def make_scorer(name, cnn_arch=""):
    """Bir parça için: PIL (orijinal çözünürlük, varyant uygulanmış) -> FAKE olasılığı."""
    if name == "v2ref_v2onislem":
        from src.models import TimmBinary
        from src.patches import EVAL_CROP
        m = TimmBinary("resnet18.a1_in1k", pretrained=False)
        m.load_state_dict(torch.load(MODELS / "v2_resnet18.a1_in1k_patchscale_best.pt", map_location="cpu",
                                     weights_only=True))
        m = m.to(DEV).eval()
        M, S = norm(m.net.pretrained_cfg)
        return lambda im: torch.sigmoid(m(((torch.from_numpy(patches9(im, EVAL_CROP)).permute(0, 3, 1, 2).to(DEV)
                                            .float() / 255) - M) / S).float()).mean().item()
    npz = MODELS / f"v3_{name}.npz"
    if npz.exists():
        z = np.load(npz)
        m = timm.create_model(str(z["backbone"]), pretrained=True, num_classes=0).to(DEV).eval()
        M, S = norm(m.pretrained_cfg)
        w, b = torch.tensor(z["w"]).to(DEV), float(z["b"])
        mode = json.load(open(RESULTS / "v3" / f"deneme_{name}.json", encoding="utf-8")).get("mod", "whole")

        def f(im):
            e = jpeg(resize_short(to_cache(im), EVAL_S), EVAL_Q)
            feats = []
            if mode in ("whole", "both"):
                x = np.asarray(ImageOps.fit(e, (224, 224), Image.BICUBIC)).copy()[None]
                feats.append(m(((torch.from_numpy(x).permute(0, 3, 1, 2).to(DEV).float() / 255) - M) / S).float()[0])
            if mode in ("p9", "both"):
                x = patches9(e, 224)
                feats.append(m(((torch.from_numpy(x).permute(0, 3, 1, 2).to(DEV).float() / 255) - M) / S)
                             .float().mean(0))
            return torch.sigmoid(torch.cat(feats) @ w + b).item()
        return f
    m = timm.create_model(cnn_arch, pretrained=False, num_classes=1)
    m.load_state_dict(torch.load(MODELS / f"v3_{name}_best.pt", map_location="cpu"))
    m = m.to(DEV).eval()
    M, S = norm(m.pretrained_cfg)

    def g(im):
        e = jpeg(resize_short(to_cache(im), EVAL_S), EVAL_Q)
        x = patches9(e, 224)
        return torch.sigmoid(m(((torch.from_numpy(x).permute(0, 3, 1, 2).to(DEV).float() / 255) - M) / S)
                             .float()).mean().item()
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--cnn_arch", default="")
    a = ap.parse_args()
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    ga = [r for r in cal if r["group"] == "galaxy_a17"]
    info = json.load(open(RESULTS / "v3" / f"deneme_{a.model}.json", encoding="utf-8"))
    t = info["kalibrasyon"]["dengeli"]["esik"]
    parts = info.get("parcalar", [a.model])
    wts = info.get("agirlik", [1.0])
    scorers = [make_scorer(p, a.cnn_arch) for p in parts]
    stats = []
    for p in parts:  # birleşimdeki standartlaştırma (v3_ensemble ile aynı)
        x = logit(load(p))
        stats.append((np.median(x), np.std(x) + 1e-9))
    res = {k: [] for k in VARIANTS}
    with torch.no_grad():
        for r in ga:
            with Image.open(ROOT / r["src"]) as im0:
                im0 = ImageOps.exif_transpose(im0).convert("RGB")
            for k, fn in VARIANTS.items():
                im = fn(im0)
                ps = [sc(im) for sc in scorers]
                if len(parts) == 1:
                    s = ps[0]
                else:
                    z = sum(w * (logit(np.array(p)) - md) / sd for w, p, (md, sd) in zip(wts, ps, stats))
                    s = float(1 / (1 + np.exp(-z)))
                res[k].append(s)
    o = np.array(res["orijinal"])
    out = {"model": a.model, "parcalar": parts, "esik": t, "n": len(ga),
           "varyantlar": {k: {"ort_skor": float(np.mean(v)), "yapay_dedi": float((np.array(v) > t).mean()),
                               "orijinale_gore_ort_fark": float(np.mean(np.array(v) - o)),
                               "orijinale_gore_ort_mutlak_fark": float(np.mean(np.abs(np.array(v) - o)))}
                          for k, v in res.items()}}
    json.dump(out, open(RESULTS / "v3" / f"kontrol_boyut_{a.model}.json", "w", encoding="utf-8"), ensure_ascii=False,
              indent=1)
    for k, v in out["varyantlar"].items():
        print(k, {kk: round(vv, 3) for kk, vv in v.items()}, flush=True)


if __name__ == "__main__":
    main()
