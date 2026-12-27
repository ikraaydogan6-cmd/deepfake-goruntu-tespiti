"""Deepfake Görüntü Tespiti – Gradio demosu (4. aşama: CLIP ViT-L/14 ince ayar, `v4_l14_l4`, internet verisiyle yeniden eğitim).

Çalıştırma (proje kök klasöründe, sanal ortam açıkken):
    python app/app.py
Sonra tarayıcıda: http://127.0.0.1:7860
Önceki demolar: app/app_v3_clipft_l14_l4.py (3. aşama, ek4 kuralı), app/app_v2_patchscale.py (2. aşama ResNet-18),
app/app_cifake.py (CIFAKE).

Karar kuralı results/v4/v4_kural.json dosyasından okunur (kilitli test 3'ten ÖNCE, yalnızca kalibrasyonla seçildi):
puan < bant_alt gerçek, bant_alt–bant_ust belirsiz, ≥ bant_ust yapay.
Ön işleme kalibrasyon ve kilitli testlerdekiyle aynıdır (src.v3_kontrol.make_scorer ile aynı adımlar).
"""
import argparse
import json
import sys
from pathlib import Path
from threading import Lock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # "src" paketini bulabilmek için

import gradio as gr
import numpy as np
import timm
import torch
import pillow_heif
from PIL import Image, ImageDraw, ImageOps

from src.config import MODELS
from src.v3_data import EVAL_Q, EVAL_S, grid_boxes, jpeg, resize_short
from src.v3_kontrol import to_cache

KURAL = json.load(open(ROOT / "results" / "v4" / "v4_kural.json", encoding="utf-8"))
CKPT = ROOT / KURAL["dosya"]
ARCH = "vit_large_patch14_clip_224.openai"
T_GERCEK, T_YAPAY = KURAL["bant_alt"], KURAL["bant_ust"]  # v4_kural.json (kilitli test 3'ten önce sabitlendi)
pillow_heif.register_heif_opener()  # iPhone HEIC dosyaları
LOCK = Lock()
Image.MAX_IMAGE_PIXELS = 300_000_000  # 200 MP telefon fotoğrafları için


# ---------------------------------------------------------------- model
class Detector:
    def __init__(self):
        if not CKPT.exists():
            sys.exit(f"Model dosyası bulunamadı: {CKPT}")
        self.dev = "cuda" if torch.cuda.is_available() else "cpu"
        m = timm.create_model(ARCH, pretrained=False, num_classes=1)
        m.load_state_dict(torch.load(CKPT, map_location="cpu", weights_only=True))
        self.model = m.to(self.dev).eval()
        c = m.pretrained_cfg
        self.mean, self.std = (torch.tensor(c[k], device=self.dev).view(1, 3, 1, 1) for k in ("mean", "std"))

    def prep(self, path):
        """Kalibrasyon/kilitli testlerle aynı: yön düzeltme -> kısa kenar 768 + JPEG 97 -> kısa kenar 448 + JPEG 90."""
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
        return jpeg(resize_short(to_cache(im), EVAL_S), EVAL_Q)

    @torch.no_grad()
    def __call__(self, path):
        e = self.prep(path)
        k = min(224, *e.size)
        boxes = grid_boxes(*e.size, size=k)
        crops = [e.crop(b) for b in boxes]
        x = np.stack([np.asarray(c if c.size == (224, 224) else c.resize((224, 224), Image.BICUBIC)) for c in crops])
        x = ((torch.from_numpy(x).permute(0, 3, 1, 2).to(self.dev).float() / 255) - self.mean) / self.std
        with torch.autocast(self.dev, dtype=torch.bfloat16, enabled=self.dev == "cuda"):
            p = torch.sigmoid(self.model(x).float().squeeze(1)).float().cpu().numpy()
        return e, boxes, p


# ---------------------------------------------------------------- görselleştirme
def box_view(e, boxes, p):
    view = e.copy()
    d = ImageDraw.Draw(view)
    for b, v in zip(boxes, p):
        col = "#2f855a" if v < T_GERCEK else ("#d69e2e" if v < T_YAPAY else "#c53030")
        d.rectangle(b, outline=col, width=3)
        d.rectangle([b[0] + 3, b[1] + 3, b[0] + 52, b[1] + 22], fill="black")
        d.text((b[0] + 7, b[1] + 6), f"{v * 100:.0f}", fill="white")
    return view


def karar(score):
    if score < T_GERCEK:
        return "gerçek", "🟢 **Gerçek fotoğraf gibi görünüyor**"
    if score < T_YAPAY:
        return "belirsiz", "🟡 **BELİRSİZ – model karar veremiyor**"
    return "yapay", "🔴 **Yapay zekâ üretimi gibi görünüyor**"


def analyze(path):
    if not path:
        return "", None
    try:
        with LOCK:
            e, boxes, p = DET(path)
    except (OSError, ValueError, Image.DecompressionBombError) as ex:
        raise gr.Error(f"Görsel okunamadı ({type(ex).__name__}). JPEG, PNG, WebP veya HEIC dosyası deneyin.")
    score = float(p.mean())
    k, baslik = karar(score)
    a, u = T_GERCEK * 100, T_YAPAY * 100
    bant_satiri = f"Bantlar: 0–{a:.1f} gerçek · {a:.1f}–{u:.1f} belirsiz · {u:.1f}–100 yapay".replace(".", ",")
    md = (f"### {baslik}\n\n"
          f"**Yapay puanı: {score * 100:.1f} / 100**".replace(".", ",")
          + f" (9 parçanın ortalaması; parçalar {p.min() * 100:.0f}–{p.max() * 100:.0f})\n\n"
          + bant_satiri + ". **Puan bir olasılık ya da kesinlik oranı değildir.**")
    if k == "gerçek":
        md += ("\n\n⚠️ “Gerçek” sonucu, görselin yapay olmadığını kanıtlamaz. Kalibrasyonda 24 Gemini/ChatGPT görselinin "
               "11'i ve Nano Banana / GPT Image görsellerinin yaklaşık üçte biri bu bantta kaldı.")
    elif k == "belirsiz":
        md += "\n\nℹ️ Bu dar aralıkta model güvenilir bir ayrım yapamıyor."
    else:
        md += ("\n\n⚠️ “Yapay” sonucu da kanıt değildir. Kilitli test 3'te yeni telefonlarla çekilmiş gerçek "
               "fotoğrafların %10,5'i bu banda düştü (iPhone 17'de daha sık). İnternetten alınmış küçük gerçek "
               "görsellerde yanlış “yapay” daha da sık görülür.")
    return md, box_view(e, boxes, p)


# ---------------------------------------------------------------- arayüz
WARNING_MD = """
> ## ⚠️ Bu demo eğitim amaçlıdır; sonucu kanıt olarak kullanmayın
> **Kilitli test 3 (bu model, bu kural; tek seferlik, önceden kaydedilmiş):** 3 telefonla (iPhone 17, Redmi Note 13 Pro,
> Redmi Note 8) çekilmiş **354 gerçek fotoğrafın 258'ine (%72,9; %95 aralık %68–77)** “gerçek” dedi (tek eşik 0,081).
> Üç bantla: %84,5 gerçek, %5,1 belirsiz, **%10,5 yapay**. iPhone 17 fotoğraflarında tek eşikle gerçek doğruluğu %69,5.
> Bu sette yapay görsel yoktu; yapay görselleri yakalama oranı bağımsız bir testte ölçülmedi.
>
> - **Kilitli test 2 (önceki model `clipft_l14_l4`, resmi sonuç):** 52 gerçek telefon fotoğrafından yalnızca **7'sine**
>   “gerçek” dedi, 52 Gemini görselinin hepsini yakaladı (dengeli doğruluk %56,7). Bu demodaki yeni model kilitli test
>   2'de çalıştırılmadı.
> - **Kalibrasyon** (eğitimde görülmemiş telefon ve üreticiler; model ve eşik bu veriyle seçildi, bağımsız test değildir):
>   telefon kaynaklarında gerçek fotoğrafların %90–99'u “gerçek”; görülmemiş üreticilerin %98'i, Gemini/ChatGPT/Nano Banana/
>   GPT Image görsellerinin %87'si “yapay” (tek eşik; kaynak ve üretici eşit ağırlıklı). Telefonla Gemini/ChatGPT setindeki 24 görselin 11'i “gerçek” bandında kaldı.
> - **Yeni telefonlarda eşik tam taşınmıyor:** kalibrasyonda telefon kaynaklarındaki gerçeklerin %1–10'una “yapay” derken kilitli test 3'te
>   %27'sine dedi.
> - İnternetten alınmış küçük gerçek görsellerde (kalibrasyondaki OpenFake web fotoğrafları) yarısına yakınına “yapay” dedi.
> - **Gösterilen puan bir olasılık değildir.** Kısmi düzenlemeleri bulmak için eğitilmedi.
"""

INFO = """
**Görsel nasıl okunur?** Görsel önce testtekiyle aynı biçimde küçültülür (kısa kenar 448). Model 3×3 = 9 parçaya ayrı
ayrı puan verir (çerçevelerdeki sayılar, 0–100), görsel puanı bunların ortalamasıdır. Çerçeve rengi parçanın bandını
gösterir: yeşil gerçek, sarı belirsiz, kırmızı yapay. Parça puanları modelin hangi bölgede emin olmadığını gösterir,
ama düzenlenen yeri göstermez. (Grad-CAM haritaları bu model ailesinde dağınık çıktığı için gösterilmiyor.)
"""


def build_ui():
    examples = sorted(str(p) for p in (Path(__file__).parent / "examples_v2").iterdir())
    with gr.Blocks(title="Deepfake Görüntü Tespiti") as demo:
        bant_txt = f"{T_GERCEK:.3f} / {T_YAPAY:.3f}".replace(".", ",")
        gr.Markdown("# 🔍 Deepfake Görüntü Tespiti – GenAI (4. aşama)\n"
                    "Bir görsel yükleyin; model **gerçek fotoğraf**, **belirsiz** veya **yapay zekâ üretimi** desin.  \n"
                    "*Model: CLIP ViT-L/14, son 4 blok ince ayarlı, internet verisiyle yeniden eğitildi (`v4_l14_l4`); "
                    f"9 parçanın ortalaması; bantlar {bant_txt} (kilitli test 3'ten önce, yalnızca kalibrasyonla seçildi)*")
        gr.Markdown(WARNING_MD)
        with gr.Row():
            with gr.Column(scale=1):
                inp = gr.Image(type="filepath", image_mode=None, label="Görsel yükleyin (orijinal dosya)",
                               sources=["upload"], height=320)
                btn = gr.Button("Analiz et", variant="primary")
                gr.Examples(examples=examples, inputs=inp,
                            label="Örnekler (GenImage; kilitli setlerden değil: gercek_* / yapay_*)")
            with gr.Column(scale=1):
                verdict = gr.Markdown()
        boxes = gr.Image(label="Modelin baktığı 9 parça ve parça puanları", height=420, interactive=False,
                         format="png")
        gr.Markdown(INFO)
        outs = [verdict, boxes]
        btn.click(analyze, inp, outs)
        inp.change(analyze, inp, outs, api_name=False)
    return demo


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--tarayici", action="store_true", help="sunucu hazır olunca tarayıcıyı aç")
    args = ap.parse_args()
    DET = Detector()
    print(f"Model yüklendi: {CKPT.name} ({DET.dev})")
    build_ui().launch(server_name="127.0.0.1", server_port=args.port, inbrowser=args.tarayici)
