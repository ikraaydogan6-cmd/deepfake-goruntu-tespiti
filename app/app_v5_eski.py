r"""Deepfake Görüntü Tespiti – Gradio demosu (5. aşama, `v5_b8_ema_w_r336`). Model ve kural results/v5/v5_kural.json'dan okunur.

Çalıştırma (proje kök klasöründe): demo_baslat.bat  ya da  .venv\Scripts\python.exe app/app.py --tarayici
    -> http://127.0.0.1:7860
    python app/app.py --kuru <görsel>   -> arayüz açmadan tek görseli puanlar (deneme)

Kural dosyası seçimden sonra yazılır (protokol_v5 §7 + ek1) ve sonra değiştirilmez. Desteklenenler:
- 224 ya da 336 giriş (kuralın "cozunurluk" alanı; yoksa 224),
- tek model ya da topluluk (puan ortalaması),
- tam ya da yalnızca eğitilen parametreleri içeren ("v5_fark") ağırlık dosyaları.
Ön işleme kalibrasyon ve kilitli testlerdekiyle aynıdır (src.v5_sec.scorer ile aynı adımlar):
yön düzeltme -> kısa kenar 768 + JPEG 97 -> kısa kenar 448/672 + JPEG 90 -> 3×3 parça (224/336).
Önceki demolar: app/app_v4A.py (4. aşama, v4 A), app/app_v3_clipft_l14_l4.py, app/app_v2_patchscale.py, app/app_cifake.py.
"""
import argparse
import json
import sys
from pathlib import Path
from threading import Lock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import pillow_heif
import torch
from PIL import Image, ImageDraw, ImageOps

from src.v3_data import EVAL_Q, grid_boxes, jpeg, resize_short
from src.v3_kontrol import norm, to_cache
from src.v5_coz import AYAR, v5_model

pillow_heif.register_heif_opener()
LOCK = Lock()
Image.MAX_IMAGE_PIXELS = 300_000_000
KURAL, T_GERCEK, T_YAPAY = None, None, None


def kural_yukle(yol):
    global KURAL, T_GERCEK, T_YAPAY
    KURAL = json.load(open(yol, encoding="utf-8"))
    T_GERCEK, T_YAPAY = KURAL["bant_alt"], KURAL["bant_ust"]
    return KURAL


class Detector:
    def __init__(self, kural, cihaz=None):
        self.dev = cihaz or ("cuda" if torch.cuda.is_available() else "cpu")
        self.A = AYAR[int(kural.get("cozunurluk", 224))]
        self.models = []
        for f in kural["dosyalar"]:
            p = ROOT / f
            if not p.exists():
                sys.exit(f"Model dosyası bulunamadı: {p}")
            self.models.append(v5_model(p, self.A["arch"]).to(self.dev).eval())
        M, S = norm(self.models[0].pretrained_cfg)
        self.mean, self.std = M.to(self.dev), S.to(self.dev)

    def prep(self, path):
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
        return jpeg(resize_short(to_cache(im), self.A["eval_s"]), EVAL_Q)

    @torch.no_grad()
    def __call__(self, path):
        e = self.prep(path)
        C = self.A["crop"]
        k = min(C, *e.size)
        boxes = grid_boxes(*e.size, size=k)
        crops = [e.crop(b) for b in boxes]
        x = np.stack([np.asarray(c if c.size == (C, C) else c.resize((C, C), Image.BICUBIC)) for c in crops])
        x = ((torch.from_numpy(x).permute(0, 3, 1, 2).to(self.dev).float() / 255) - self.mean) / self.std
        with torch.autocast(self.dev, dtype=torch.bfloat16):
            p = np.mean([torch.sigmoid(m(x).float().squeeze(1)).float().cpu().numpy() for m in self.models], 0)
        return e, boxes, p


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
    import gradio as gr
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
    md = (f"### {baslik}\n\n" + f"**Yapay puanı: {score * 100:.1f} / 100**".replace(".", ",")
          + f" (9 parçanın ortalaması; parçalar {p.min() * 100:.0f}–{p.max() * 100:.0f})\n\n"
          + f"Bantlar: 0–{a:.1f} gerçek · {a:.1f}–{u:.1f} belirsiz · {u:.1f}–100 yapay".replace(".", ",")
          + ". **Puan bir olasılık ya da kesinlik oranı değildir.**")
    if k == "gerçek":
        md += ("\n\n⚠️ “Gerçek” sonucu, görselin yapay olmadığını kanıtlamaz. Kilitli test 4'te kullanıcının ürettiği "
               "76 Gemini/ChatGPT görselinin 50'si (üçte ikisi) bu bantta kaldı.")
    elif k == "belirsiz":
        md += "\n\nℹ️ Bu dar aralıkta model güvenilir bir ayrım yapamıyor."
    else:
        md += ("\n\n⚠️ “Yapay” sonucu da kanıt değildir. Kilitli test 4'te 117 gerçek telefon fotoğrafının 4'ü bu banda "
               "düştü; internetten alınmış küçük gerçek görsellerde yanlış “yapay” çok daha sık görülür.")
    return md, box_view(e, boxes, p)


# Rakamlar results/v5/kilitli4_sonuc.json (kilitli test 4, 13 Aralık 2026, tek seferlik) ve
# results/v5/deneme_v5_b8_ema_w_r336.json (kalibrasyon) dosyalarından alındı.
WARNING_MD = """
> ## ⚠️ Bu demo eğitim amaçlıdır; sonucu kanıt olarak kullanmayın
> **Kilitli test 4 (bu model, bu kural; tek seferlik, önceden kaydedilmiş):** 4 telefonla (Galaxy A15, Galaxy S23 Ultra,
> Galaxy S24+, iPhone 13) çekilmiş **117 gerçek fotoğrafın 101'ine (%86,3; %95 aralık %79–91)** “gerçek” dedi, ama
> kullanıcının ürettiği **76 yapay görselin (70 Gemini, 6 ChatGPT) yalnızca 39'unu (%51,3; %95 aralık %40–62)** yakaladı
> (tek eşik 0,18). Dengeli doğruluk %68,8, AUC 0,78. Önceki model (v4 A) aynı testte %69,8 dengeli doğruluk verdi;
> iki model arasında anlamlı fark yok. Önceden konan hedefler (gerçek ≥ %90, yakalama ≥ %85) sağlanmadı.
>
> - **Üç bantla:** gerçeklerin 110'u “gerçek”, 3'ü “belirsiz”, 4'ü “yapay”; yapayların 23'ü “yapay”, 3'ü “belirsiz”,
>   **50'si “gerçek”** bandında. Telefon bazında gerçek doğruluğu: S24+ %94, A15 %87, S23 Ultra %82, iPhone 13 %71 (7 fotoğraf).
> - **Kalibrasyon** (model ve eşik bu veriyle seçildi; bağımsız test değildir): günümüz telefon gerçeklerinin %90,9'u
>   “gerçek”, güncel üreticilerin (Gemini, ChatGPT, Nano Banana, GPT Image) %86,4'ü “yapay”, AUC 0,99. **Bu değerler
>   kilitli testte tutmadı;** özellikle yeni yapay görsellerde yakalama çok düştü.
> - Kalibrasyonda internetten alınmış küçük gerçek görsellerin (OpenFake web fotoğrafları) yaklaşık yarısına “yapay” dedi.
> - **Gösterilen puan bir olasılık değildir.** Kısmi düzenlemeleri bulmak için eğitilmedi.
"""


def build_ui():
    import gradio as gr
    examples = sorted(str(p) for p in (Path(__file__).parent / "examples_v2").iterdir())
    C, S = DET.A["crop"], DET.A["eval_s"]
    with gr.Blocks(title="Deepfake Görüntü Tespiti") as demo:
        bant_txt = f"{T_GERCEK:.3f} / {T_YAPAY:.3f}".replace(".", ",")
        gr.Markdown("# 🔍 Deepfake Görüntü Tespiti – GenAI (5. aşama)\n"
                    "Bir görsel yükleyin; model **gerçek fotoğraf**, **belirsiz** veya **yapay zekâ üretimi** desin.  \n"
                    f"*Model: CLIP ViT-L/14 (336 giriş), son 8 blok ince ayarlı, internet verisiyle yeniden eğitildi "
                    f"(`{KURAL['model']}`; {KURAL.get('birlestirme', 'tek model')}, {C}×{C} parça); "
                    f"bantlar {bant_txt} (kilitli test 4'ten önce, yalnızca kalibrasyonla seçildi)*")
        gr.Markdown(WARNING_MD)
        with gr.Row():
            with gr.Column(scale=1):
                inp = gr.Image(type="filepath", image_mode=None, label="Görsel yükleyin (orijinal dosya)",
                               sources=["upload"], height=320)
                btn = gr.Button("Analiz et", variant="primary")
                gr.Examples(examples=examples, inputs=inp, label="Örnekler (GenImage; kilitli setlerden değil)")
            with gr.Column(scale=1):
                verdict = gr.Markdown()
        boxes = gr.Image(label="Modelin baktığı 9 parça ve parça puanları", height=420, interactive=False, format="png")
        gr.Markdown(f"**Görsel nasıl okunur?** Görsel önce testtekiyle aynı biçimde küçültülür (kısa kenar {S}). "
                    "Model 3×3 = 9 parçaya ayrı ayrı puan verir; görsel puanı bunların ortalamasıdır. Çerçeve rengi "
                    "parçanın bandını gösterir: yeşil gerçek, sarı belirsiz, kırmızı yapay.")
        btn.click(analyze, inp, [verdict, boxes])
        inp.change(analyze, inp, [verdict, boxes], api_name=False)
    return demo


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--tarayici", action="store_true")
    ap.add_argument("--kural", default=str(ROOT / "results" / "v5" / "v5_kural.json"))
    ap.add_argument("--cihaz", default=None)
    ap.add_argument("--kuru", default="", help="arayüz açmadan bu görseli puanla")
    args = ap.parse_args()
    if not Path(args.kural).exists():
        sys.exit(f"Kural dosyası yok: {args.kural} (seçim henüz yapılmadı)")
    kural_yukle(args.kural)
    DET = Detector(KURAL, args.cihaz)
    print(f"Model yüklendi: {KURAL['model']} ({len(DET.models)} dosya, {DET.A['crop']} giriş, {DET.dev})")
    if args.kuru:
        e, b, p = DET(args.kuru)
        print("puan", round(float(p.mean()), 4), "parçalar", np.round(p, 3).tolist(), "karar", karar(float(p.mean()))[0])
    else:
        build_ui().launch(server_name="127.0.0.1", server_port=args.port, inbrowser=args.tarayici)
