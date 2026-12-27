"""Deepfake Görüntü Tespiti – Gradio demosu (seçilen model: ResNet-18 + rastgele küçültme, 9 parça, eşik 0,5).

Çalıştırma (proje kök klasöründe, sanal ortam açıkken):
    python app/app.py
Sonra tarayıcıda: http://127.0.0.1:7860
Eski CIFAKE demosu: python app/app_cifake.py

Ön işleme, testlerde kullanılan kodun aynısıdır (src/patches.py). Yüklenen dosya yeniden kaydedilmeden okunur.
"""
import argparse
import sys
from pathlib import Path
from threading import Lock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # "src" paketini bulabilmek için

import gradio as gr
import matplotlib
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageOps

from src.config import MODELS
from src.models import TimmBinary
from src.patches import EVAL_CROP, PatchEvalDataset, grid_boxes, open_original

CKPT = MODELS / "v2_resnet18.a1_in1k_patchscale_best.pt"
THR = 0.5  # sabit; hiçbir test setine göre ayarlanmadı
LABEL_FAKE, LABEL_REAL = "Yapay zekâ üretimi", "Gerçek fotoğraf"
LOCK = Lock()  # Grad-CAM kancaları ortak olduğundan aynı anda tek analiz


# ---------------------------------------------------------------- model
class Detector:
    def __init__(self):
        if not CKPT.exists():
            sys.exit(f"Model dosyası bulunamadı: {CKPT}")
        self.dev = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = TimmBinary("resnet18.a1_in1k", pretrained=False)
        self.model.load_state_dict(torch.load(CKPT, map_location="cpu", weights_only=True))
        self.model = self.model.to(self.dev).to(memory_format=torch.channels_last).eval()
        c = self.model.net.pretrained_cfg
        self.mean, self.std = (torch.tensor(c[k], device=self.dev).view(1, 3, 1, 1) for k in ("mean", "std"))
        self.acts = self.grads = None
        self.model.net.layer4.register_forward_hook(self._hook)

    def _hook(self, module, inp, out):
        self.acts = out
        if out.requires_grad:
            out.register_hook(lambda g: setattr(self, "grads", g))

    def __call__(self, path):
        """(9 parça uint8, 9 parça puanı, 9 Grad-CAM haritası). Görsel puanı, parça puanlarının ortalamasıdır."""
        patches, _ = PatchEvalDataset([{"src": str(path), "label": 0}], EVAL_CROP)[0]  # testtekiyle aynı kesim
        x = ((patches.to(self.dev).float() / 255 - self.mean) / self.std).contiguous(memory_format=torch.channels_last)
        self.model.zero_grad(set_to_none=True)
        with torch.enable_grad():
            with torch.autocast(self.dev, dtype=torch.bfloat16, enabled=self.dev == "cuda"):
                logit = self.model(x)
            logit = logit.float()
            p = torch.sigmoid(logit)
            # Haritalar, görselin genel kararı lehine olan bölgeleri gösterir
            (logit if p.mean().item() >= THR else -logit).sum().backward()
        w = self.grads.float().mean((2, 3), keepdim=True)
        cam = torch.relu((w * self.acts.float()).sum(1))
        cam = cam / (cam.amax((1, 2), keepdim=True) + 1e-8)  # her parça kendi içinde ölçeklenir
        return patches.permute(0, 2, 3, 1).numpy(), p.detach().cpu().numpy(), cam.detach().cpu().numpy()


# ---------------------------------------------------------------- görselleştirme
def cam_grid(patches, cams, alpha=0.45, gap=6):
    """3x3: parçalar ve üzerlerinde Grad-CAM."""
    s = patches.shape[1]
    grid = Image.new("RGB", (3 * s + 2 * gap, 3 * s + 2 * gap), "white")
    for i, (patch, cam) in enumerate(zip(patches, cams)):
        big = np.asarray(Image.fromarray(np.uint8(cam * 255)).resize((s, s), Image.BICUBIC), dtype=np.float32) / 255
        mix = (1 - alpha) * patch / 255 + alpha * matplotlib.colormaps["jet"](big)[..., :3]
        grid.paste(Image.fromarray(np.uint8(mix * 255)), (i % 3 * (s + gap), i // 3 * (s + gap)))
    return grid


def box_view(path, max_side=700):
    """Görselin tamamı ve modelin baktığı 9 parçanın yeri."""
    im = open_original(path)  # yön düzeltilmiş; 224 px'ten küçükse kenarları doldurulmuş
    boxes = grid_boxes(*im.size, size=min(EVAL_CROP, *im.size))
    f = min(1.0, max_side / max(im.size))
    view = im.resize([max(1, round(v * f)) for v in im.size], Image.LANCZOS)
    d = ImageDraw.Draw(view)
    for b in boxes:
        d.rectangle([min(round(v * f), lim - 1) for v, lim in zip(b, (*view.size, *view.size))],
                    outline="#ffd400", width=3)
    return view


def analyze(path):
    if not path:
        return "", None, None, None
    try:
        with LOCK:
            patches, p, cams = DET(path)
    except (OSError, ValueError, Image.DecompressionBombError) as e:
        raise gr.Error(f"Görsel okunamadı ({type(e).__name__}). JPEG, PNG veya WebP dosyası deneyin.")
    score = float(p.mean())
    verdict = LABEL_FAKE if score >= THR else LABEL_REAL
    md = (f"### Modelin tahmini: **{verdict}**\n\n"
          f"Yapay puanı: **{score * 100:.1f} / 100** (50 ve üzeri → “{LABEL_FAKE}”). Parça puanları: "
          f"{p.min() * 100:.0f}–{p.max() * 100:.0f}.\n\n"
          "**Bu puan kesinlik oranı değildir.** “Görselin yapay olma olasılığı” diye okunamaz.")
    if score >= THR:
        md += ("\n\n⚠️ Model gerçek telefon fotoğraflarına da çok sık “yapay” diyor (kilitli testte 42/51). "
               "Bu tahmin, fotoğrafın yapay olduğunu göstermez.")
    else:
        md += "\n\n⚠️ Bu tahmin de kanıt değildir: model bazı yapay görselleri kaçırır (ör. GenImage testinde yaklaşık dörtte biri)."
    return md, {LABEL_FAKE: score, LABEL_REAL: 1 - score}, box_view(path), cam_grid(patches, cams)


# ---------------------------------------------------------------- arayüz
WARNING_MD = """
> ## ⚠️ Bu demo eğitim amaçlıdır
> **Kilitli testte gerçek telefon fotoğraflarının 42/51'ine yanlışlıkla “yapay” dedi. Sonucu kanıt olarak kullanmayın.**
>
> - **Gösterilen yüzde/puan kesinlik oranı değildir.** Modelin ham puanıdır ve kalibre edilmemiştir.
> - Aynı testte 51 Gemini görselinin hepsini yakaladı, ama 102 görselin 93'üne “yapay” dediği için bu tek başına
>   başarı sayılmaz (dengeli doğruluk %58,8). Test küçüktü; en az 2 telefon modeli ve yalnızca Gemini vardı.
> - Bir bölgesi yapay zekâyla değiştirilmiş fotoğrafları (kısmi düzenleme) bulmak için eğitilmedi.
> - Ekran görüntüsü veya WhatsApp'tan geçmiş dosyalarda sonuç değişebilir; mümkünse orijinal dosyayı yükleyin.
"""

CAM_INFO = """
**Görseller nasıl okunur?** Model görseli tek seferde değerlendirmez. Sarı çerçeveli 9 parçaya ayrı ayrı puan verir ve
ortalamasını alır. Küçük görsellerde parçalar üst üste biner; büyük fotoğraflarda görselin küçük bir kısmını kaplar. Sağdaki ızgarada aynı 9 parça vardır (soldan sağa,
yukarıdan aşağıya). Kırmızı/sarı bölgeler genel tahmini en çok destekleyen yerlerdir (Grad-CAM). Her parça kendi içinde
renklendirilir, parçaların renkleri birbiriyle karşılaştırılamaz. Harita kabadır (7×7); düzenlenen yeri göstermez ve
modelin haklı olduğunu kanıtlamaz.
"""


def build_ui():
    examples = sorted(str(p) for p in (Path(__file__).parent / "examples_v2").iterdir())
    with gr.Blocks(title="Deepfake Görüntü Tespiti") as demo:
        gr.Markdown("# 🔍 Deepfake Görüntü Tespiti – GenAI\n"
                    "Bir görsel yükleyin; model **gerçek fotoğraf** mı yoksa **yapay zekâ üretimi** mi olduğunu tahmin etsin.  \n"
                    "*Model: ResNet-18 + rastgele küçültme (OpenFake ile eğitildi; 9 parçanın ortalaması, eşik 0,5)*")
        gr.Markdown(WARNING_MD)
        with gr.Row():
            with gr.Column(scale=1):
                # filepath + image_mode=None: Gradio dosyayı yeniden kaydetmez, model orijinal baytları okur
                inp = gr.Image(type="filepath", image_mode=None, label="Görsel yükleyin (orijinal dosya)",
                               sources=["upload"], height=320)
                btn = gr.Button("Analiz et", variant="primary")
                gr.Examples(examples=examples, inputs=inp,
                            label="Örnekler (GenImage; model sonucuna bakılmadan rastgele seçildi: gercek_* / yapay_*)")
            with gr.Column(scale=1):
                verdict = gr.Markdown()
                label = gr.Label(num_top_classes=2, label="Model puanı (kesinlik oranı DEĞİLDİR)")
        with gr.Row():
            boxes = gr.Image(label="Modelin baktığı 9 parça", height=360, interactive=False, format="png")
            cams = gr.Image(label="9 parça ve Grad-CAM", height=360, interactive=False, format="png")
        gr.Markdown(CAM_INFO)
        outs = [verdict, label, boxes, cams]
        btn.click(analyze, inp, outs)
        inp.change(analyze, inp, outs, api_name=False)
    return demo


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=7860)
    args = ap.parse_args()
    DET = Detector()
    print(f"Model yüklendi: {CKPT.name} ({DET.dev})")
    build_ui().launch(server_name="127.0.0.1", server_port=args.port)
