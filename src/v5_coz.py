"""Giriş çözünürlüğü ayarları (protokol_v5_ek1 §1: aday 336 giriş).

224 (v3/v4/v5 varsayılanı): CLIP ViT-L/14 224; eğitim kısa kenar U(336, 512) -> 224 kırpma;
    değerlendirme kısa kenar 448 + JPEG 90 -> 3x3 224 parça.
336: CLIP ViT-L/14 336; bütün uzunluklar 1,5 kat: eğitim kısa kenar U(504, 768) -> 336 kırpma;
    değerlendirme kısa kenar 672 + JPEG 90 -> 3x3 336 parça. Görselin parça başına görülen oranı 224 ile aynıdır;
    yalnızca piksel ayrıntısı artar. Önbellek (kısa kenar <= 768) değişmez.
"""
import numpy as np
import torch
from PIL import Image

from src.v3_data import CACHE, EVAL_Q, EvalPatchDS, grid_boxes, jpeg, resize_short

AYAR = {224: {"arch": "vit_large_patch14_clip_224.openai", "crop": 224, "train_s": (336, 512), "eval_s": 448},
        336: {"arch": "vit_large_patch14_clip_336.openai", "crop": 336, "train_s": (504, 768), "eval_s": 672}}


class EvalPatchDSR(EvalPatchDS):
    """EvalPatchDS'nin çözünürlüğe göre genellenmiş hâli (224'te birebir aynı çıktıyı verir)."""

    def __init__(self, rows, res=224, root=CACHE):
        super().__init__(rows, root)
        self.crop, self.eval_s = AYAR[res]["crop"], AYAR[res]["eval_s"]

    def __getitem__(self, i):
        r = self.rows[i]
        with Image.open(self.path(r)) as im:
            im = im.convert("RGB")
        a = np.asarray(jpeg(resize_short(im, self.eval_s), EVAL_Q))
        h, w = a.shape[:2]
        C = self.crop
        if min(h, w) < C:
            ph, pw = max(0, C - h), max(0, C - w)
            a = np.pad(a, ((ph // 2, ph - ph // 2), (pw // 2, pw - pw // 2), (0, 0)), mode="symmetric")
            h, w = a.shape[:2]
        x = np.stack([a[y0:y1, x0:x1] for x0, y0, x1, y1 in grid_boxes(w, h, size=C)])
        return torch.from_numpy(x).permute(0, 3, 1, 2).contiguous(), torch.tensor(r["label"], dtype=torch.float32)


# ---- disk tasarrufu (8 Aralık): en iyi ağırlıklar yalnızca EĞİTİLEN parametrelerle kaydedilir ("v5_fark").
# Donmuş parametreler timm'in önceden eğitilmiş ağırlıklarıyla birebir aynıdır; yüklerken onların üstüne yazılır.
def fark_kaydet(model, sd, arch, yol):
    import torch
    egit = {k for k, q in model.named_parameters() if q.requires_grad}
    torch.save({"bicim": "v5_fark", "arch": arch, "fark": {k: v for k, v in sd.items() if k in egit}}, yol)


def v5_model(yol, arch):
    """Tam state_dict ya da v5_fark biçimindeki ağırlıktan model kurar (CPU'da; çağıran .cuda() yapar)."""
    import timm
    import torch
    st = torch.load(yol, map_location="cpu", weights_only=True)
    if isinstance(st, dict) and st.get("bicim") == "v5_fark":
        m = timm.create_model(st["arch"], pretrained=True, num_classes=1)
        eksik = set(st["fark"]) - set(m.state_dict())
        assert not eksik, eksik
        m.load_state_dict(st["fark"], strict=False)
    else:
        m = timm.create_model(arch, pretrained=False, num_classes=1)
        m.load_state_dict(st)
    return m
