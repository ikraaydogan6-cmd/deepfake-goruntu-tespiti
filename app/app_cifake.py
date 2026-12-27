"""Deepfake Görüntü Tespiti – ESKİ CIFAKE demosu (güncel demo: app/app.py).

Çalıştırma (proje kök klasöründe, sanal ortam açıkken):
    python app/app_cifake.py                           # varsayılan: renk artırmalı ResNet-18
    python app/app_cifake.py --run resnet18.a1_in1k    # renk artırmasız eski ResNet-18
Sonra tarayıcıda: http://127.0.0.1:7860
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # "src" paketini bulabilmek için

import gradio as gr
import matplotlib
import numpy as np
import torch
from PIL import Image, ImageOps

from src.config import MODELS
from src.models import get_model
from src.train import preprocess

LABEL_FAKE, LABEL_REAL = "Yapay zekâ üretimi", "Gerçek fotoğraf"
UNSURE_BAND = (0.35, 0.65)  # bu aralıktaki olasılıklarda "kararsız" uyarısı


# ---------------------------------------------------------------- model
def load_model(run: str):
    """Kaydedilmiş ağırlıkları yükler. run adı model adı + isteğe bağlı etiket (_color)."""
    arch = run.removesuffix("_color")
    model, cfg = get_model(arch, pretrained=False)  # ağırlıklar diskteki checkpoint'ten gelecek
    ckpt = MODELS / f"{run}_best.pt"
    if not ckpt.exists():
        sys.exit(f"Model dosyası bulunamadı: {ckpt}\nÖnce eğitin: python -m src.train --model {arch}")
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model.load_state_dict(torch.load(ckpt, map_location=dev, weights_only=True))
    model.to(dev).eval()
    cfg["mean_t"] = torch.tensor(cfg["mean"], device=dev).view(1, 3, 1, 1)
    cfg["std_t"] = torch.tensor(cfg["std"], device=dev).view(1, 3, 1, 1)
    return model, cfg, dev


class GradCAM:
    """Grad-CAM: seçilen katmanın aktivasyonlarını, karara olan gradyanlarıyla ağırlıklandırır.
    Sonuç, modelin kararı verirken görüntünün hangi bölgelerine dayandığını kabaca gösterir."""

    def __init__(self, layer):
        self.acts = self.grads = None
        layer.register_forward_hook(self._hook)

    def _hook(self, module, inp, out):
        self.acts = out
        out.register_hook(lambda g: setattr(self, "grads", g))

    def heatmap(self):
        w = self.grads.mean((2, 3), keepdim=True)            # kanal önem ağırlıkları
        cam = torch.relu((w * self.acts).sum(1))[0]          # (h, w)
        cam = cam / (cam.max() + 1e-8)
        return cam.detach().float().cpu().numpy()


# ---------------------------------------------------------------- tahmin
def to_model_input(img: Image.Image) -> Image.Image:
    """Model 32x32 CIFAKE görüntüleriyle eğitildi: görüntüyü kare kırpıp 32x32'ye küçült."""
    img = ImageOps.exif_transpose(img).convert("RGB")
    return ImageOps.fit(img, (32, 32), method=Image.LANCZOS, centering=(0.5, 0.5))


def overlay(small: Image.Image, cam: np.ndarray, size=320, alpha=0.45) -> Image.Image:
    base = np.asarray(small.resize((size, size), Image.BICUBIC), dtype=np.float32) / 255
    cam_big = np.asarray(Image.fromarray(np.uint8(cam * 255)).resize((size, size), Image.BICUBIC),
                         dtype=np.float32) / 255
    heat = matplotlib.colormaps["jet"](cam_big)[..., :3]
    return Image.fromarray(np.uint8(((1 - alpha) * base + alpha * heat) * 255))


def analyze(img):
    if img is None:
        return None, None, None, ""
    small = to_model_input(img)
    x = torch.from_numpy(np.asarray(small).copy()).permute(2, 0, 1)[None].to(DEV)

    MODEL.zero_grad(set_to_none=True)
    with torch.enable_grad():
        logit = MODEL(preprocess(x, CFG))
        p_fake = torch.sigmoid(logit).item()
        # Isı haritası tahmin edilen sınıfın lehine olan kanıtı göstersin
        (logit if p_fake >= 0.5 else -logit).sum().backward()
    cam = CAM.heatmap()

    is_fake = p_fake >= 0.5
    conf = p_fake if is_fake else 1 - p_fake
    verdict = LABEL_FAKE if is_fake else LABEL_REAL
    md = f"### Karar: **{verdict}**  (%{conf * 100:.1f})"
    if UNSURE_BAND[0] < p_fake < UNSURE_BAND[1]:
        md += "\n\n⚠️ **Model bu görüntüde kararsız**: iki sınıfın olasılıkları birbirine yakın."
    labels = {LABEL_FAKE: p_fake, LABEL_REAL: 1 - p_fake}
    return labels, overlay(small, cam), small.resize((160, 160), Image.NEAREST), md


# ---------------------------------------------------------------- arayüz
WARNING_MD = """
> ⚠️ **Bu sonuç kesin değildir.** Model bir okul projesi kapsamında yalnızca **CIFAKE** veri setiyle
> (32×32 piksel CIFAR-10 fotoğrafları ve Stable Diffusion v1.4 görselleri) eğitilmiştir.
> Test setinde ~%98 doğruluk alsa da yanlış tahminlerde bile **%100'e yakın emin görünebilir**;
> gösterilen yüzde gerçek bir güvenilirlik ölçüsü değildir. Yüklediğiniz görüntü 32×32'ye küçültülür,
> bu yüzden yüksek çözünürlüklü fotoğraflarda ve başka üretici modellerin (Midjourney, DALL·E vb.)
> görsellerinde sonuçlar güvenilmezdir. Önemli kararlar için tek başına kullanmayın.
"""

CAM_INFO = """
**Isı haritası (Grad-CAM) nasıl okunur?** Kırmızı/sarı bölgeler, modelin verdiği karara en çok katkı
yapan alanlardır; mavi bölgeler etkisizdir. Harita kaba bir açıklamadır (8×8 çözünürlükte hesaplanır)
ve modelin *neden* yanıldığını ya da haklı olduğunu kesin olarak kanıtlamaz.
"""


def build_ui(run):
    examples = sorted(str(p) for p in (Path(__file__).parent / "examples").glob("*.jpg"))
    with gr.Blocks(title="Deepfake Görüntü Tespiti") as demo:
        gr.Markdown("# 🔍 Deepfake Görüntü Tespiti – GenAI\n"
                    "Bir görüntü yükleyin; model **gerçek fotoğraf** mı yoksa **yapay zekâ ile üretilmiş** "
                    f"mi olduğunu tahmin etsin.  \n*Model: `{run}`*")
        gr.Markdown(WARNING_MD)
        with gr.Row():
            with gr.Column(scale=1):
                inp = gr.Image(type="pil", label="Görüntü yükleyin", sources=["upload", "clipboard"],
                               height=320)
                btn = gr.Button("Analiz et", variant="primary")
                if examples:
                    gr.Examples(examples=examples, inputs=inp,
                                label="Örnek görüntüler (CIFAKE test seti: gercek_* / yapay_*)")
            with gr.Column(scale=1):
                verdict = gr.Markdown()
                label = gr.Label(num_top_classes=2, label="Olasılıklar")
                with gr.Row():
                    cam_img = gr.Image(label="Grad-CAM ısı haritası", height=260, interactive=False)
                    seen = gr.Image(label="Modelin gördüğü (32×32)", height=260, interactive=False)
                gr.Markdown(CAM_INFO)
        outs = [label, cam_img, seen, verdict]
        btn.click(analyze, inp, outs)
        inp.change(analyze, inp, outs)
    return demo


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="resnet18.a1_in1k_color",
                    help="results/models/<run>_best.pt (renk artırmasız eski model: resnet18.a1_in1k)")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--share", action="store_true", help="geçici herkese açık bağlantı oluştur")
    args = ap.parse_args()

    MODEL, CFG, DEV = load_model(args.run)
    CAM = GradCAM(MODEL.net.layer3)  # 128px girdide 8x8 harita (layer4 sadece 4x4 olurdu)
    print(f"Model yüklendi: {args.run} ({DEV})")
    build_ui(args.run).launch(server_name="127.0.0.1", server_port=args.port, share=args.share)
