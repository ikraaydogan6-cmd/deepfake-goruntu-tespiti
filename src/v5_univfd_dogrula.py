"""UnivFD doğrulaması (kullanıcı talimatı, 8 Aralık): AUC 0,242 şüpheli mi?

Üç kontrol:
  1) resmî ön işlem: yeniden boyutlandırma yok, CenterCrop(224), CLIP normalleştirme (UnivFD validate.py gibi)
     + ikinci biçim: Resize(224) + CenterCrop(224)
  2) bilinen GAN örneği: GenImage BigGAN (ImageNet gerçekleri "Nature" ile); yayımlanmış çalışmalarda UnivFD
     BigGAN'da yüksek, difüzyon modellerinde düşük çıkar
  3) çıktı işareti: sigmoid(logit) > 0,5 = yapay; sınıf başına ortalama logit ve AUC yönü
Ayrıca v4 kalibrasyon setinden (kilitli değil) sabit tohumla 400 gerçek + 400 yapay, resmî ön işlemle.
  python -m src.v5_univfd_dogrula -> results/v5/univfd_dogrulama.json
"""
import json
import random
from pathlib import Path

import numpy as np
import pillow_heif
import torch
from PIL import Image, ImageOps
from sklearn.metrics import roc_auc_score
from torchvision import transforms as T

from src.config import RESULTS, ROOT
from src.v4_data import read_manifest
from src.v5_univfd import UnivFD

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = None
GI = ROOT / "data/raw/genimage_unbiased"
MEAN, STD = (0.48145466, 0.4578275, 0.40821073), (0.26862954, 0.26130258, 0.27577711)
ON = {"resmi_centercrop224": T.Compose([T.CenterCrop(224), T.ToTensor(), T.Normalize(MEAN, STD)]),
      "resize224_centercrop": T.Compose([T.Resize(224), T.CenterCrop(224), T.ToTensor(), T.Normalize(MEAN, STD)])}


def ornek(d, n, tohum):
    fs = sorted(p for p in (GI / d).iterdir() if p.is_file())
    return random.Random(tohum).sample(fs, n)


@torch.no_grad()
def logitler(m, yollar, tf):
    out, buf = [], []
    for i, p in enumerate(yollar):
        with Image.open(p) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
        buf.append(tf(im))
        if len(buf) == 32 or i == len(yollar) - 1:
            x = torch.stack(buf).cuda()
            with torch.autocast("cuda", dtype=torch.bfloat16):
                out.append(m(x).squeeze(1).float().cpu())
            buf = []
    return torch.cat(out).numpy()


def main():
    m = UnivFD().cuda().eval()
    gi = {d: ornek(d, 300, "univfd-" + d) for d in ("Nature", "BigGAN", "ADM", "stable_diffusion_v_1_5", "Midjourney")}
    cal = [r for r in read_manifest(with_cache=False) if r["split"] == "cal"]
    rr = random.Random("univfd-cal")
    g = rr.sample([r for r in cal if r["label"] == 0], 400)
    y = rr.sample([r for r in cal if r["label"] == 1], 400)
    res = {"not": "UnivFD resmî fc_weights; logit > 0 (sigmoid > 0,5) = yapay. GenImage: 300'er, sabit tohum."}
    for ad, tf in ON.items():
        L = {d: logitler(m, ps, tf) for d, ps in gi.items()}
        r = {"genimage": {}}
        for d in ("BigGAN", "ADM", "stable_diffusion_v_1_5", "Midjourney"):
            s = np.r_[L["Nature"], L[d]]; lab = np.r_[np.zeros(300), np.ones(300)]
            r["genimage"][d] = {"auc": float(roc_auc_score(lab, s)),
                                "dengeli_0.5": float(0.5 * ((L["Nature"] < 0).mean() + (L[d] >= 0).mean())),
                                "yakalama_0.5": float((L[d] >= 0).mean()), "ort_logit": float(L[d].mean())}
        r["genimage_Nature"] = {"gercek_dogru_0.5": float((L["Nature"] < 0).mean()), "ort_logit": float(L["Nature"].mean())}
        lg = logitler(m, [ROOT / x["src"] for x in g], tf)
        ly = logitler(m, [ROOT / x["src"] for x in y], tf)
        r["v4_kal_400_400"] = {"auc": float(roc_auc_score(np.r_[np.zeros(400), np.ones(400)], np.r_[lg, ly])),
                               "gercek_dogru_0.5": float((lg < 0).mean()), "yakalama_0.5": float((ly >= 0).mean()),
                               "ort_logit_gercek": float(lg.mean()), "ort_logit_yapay": float(ly.mean())}
        res[ad] = r
        print(ad, json.dumps(r, ensure_ascii=False), flush=True)
    json.dump(res, open(RESULTS / "v5" / "univfd_dogrulama.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
