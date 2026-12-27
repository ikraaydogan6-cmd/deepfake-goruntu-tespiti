r"""Deepfake Görüntü Tespiti – GenAI: Gradio demosu (5. aşama modeli `v5_b8_ema_w_r336`).

Hazırlayanlar: İkra Aydoğan, Zeynep Aksu, Zafer Büyükyavuz.

Çalıştırma (proje kök klasöründe): demo_baslat.bat  ya da  .venv\Scripts\python.exe app\app.py --tarayici
    -> http://127.0.0.1:7860
    python app\app.py --kuru <görsel>   -> arayüz açmadan tek görseli puanlar (deneme)

Karar kuralı (results/v5/v5_kural.json; kilitli test 4'ten ÖNCE, yalnızca kalibrasyonla sabitlendi):
    puan >= 0,18 -> yapay, altı -> gerçek   (puan = 9 parçanın ortalaması)
Gösterimde 0,18 çevresinde dar bir "belirsiz" şeridi vardır (0,16–0,20). Bu şerit yalnızca gösterim içindir;
kilitli test rakamları resmi tek eşikle (0,18) hesaplanmıştır. Önceki arayüz app/app_v5_eski.py dosyasında
(bantları 0,24/0,285 idi); daha eski demolar: app/app_v4A.py, app/app_v3_clipft_l14_l4.py, app/app_v2_patchscale.py.

Sağlamlık: internet gerekmez (HF_HUB_OFFLINE), arayüz hemen açılır ve model arka planda yüklenir; bozuk, çok
büyük ya da desteklenmeyen dosyalarda çökmeden Türkçe hata verir.
"""
import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")          # model önbellekten okunur, internet gerekmez
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import argparse
import json
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

MAKS_MP = 120                           # bundan büyük görseller reddedilir (Gradio PIL sınırını kapatıyor)
Image.MAX_IMAGE_PIXELS = MAKS_MP * 1_000_000
MAKS_MB = 60                            # bundan büyük dosyalar okunmadan reddedilir
ORNEK_KLASORU = Path(__file__).parent / "examples_v5"

KURAL = None
ESIK = 0.18             # v5_kural.json'dan okunur
SERIT = 0.02            # gösterimdeki belirsiz şeridin yarı genişliği (0,16–0,20)
DET = None
DURUM = {"hazir": False, "hata": "", "baslangic": time.time(), "sure": 0.0, "cihaz": ""}
KILIT = threading.Lock()


def kural_yukle(yol):
    global KURAL, ESIK
    KURAL = json.load(open(yol, encoding="utf-8"))
    ESIK = float(KURAL["esik"])
    return KURAL


def alt():
    return ESIK - SERIT


def ust():
    return ESIK + SERIT


# ----------------------------------------------------------------------------- model
class Detector:
    def __init__(self, kural, cihaz=None):
        import torch
        from src.v3_kontrol import norm
        from src.v5_coz import AYAR, v5_model
        self.torch = torch
        self.dev = cihaz or ("cuda" if torch.cuda.is_available() else "cpu")
        self.A = AYAR[int(kural.get("cozunurluk", 224))]
        self.models = []
        for f in kural["dosyalar"]:
            p = ROOT / f
            if not p.exists():
                raise FileNotFoundError(f"Model dosyası bulunamadı: {p}")
            self.models.append(v5_model(p, self.A["arch"]).to(self.dev).eval())
        M, S = norm(self.models[0].pretrained_cfg)
        self.mean, self.std = M.to(self.dev), S.to(self.dev)

    def prep(self, path):
        from src.v3_data import EVAL_Q, jpeg, resize_short
        from src.v3_kontrol import to_cache
        with Image.open(path) as im:
            im.load()
            im = ImageOps.exif_transpose(im).convert("RGB")
        return jpeg(resize_short(to_cache(im), self.A["eval_s"]), EVAL_Q)

    def __call__(self, path):
        from src.v3_data import grid_boxes
        torch = self.torch
        e = self.prep(path)
        C = self.A["crop"]
        k = min(C, *e.size)
        boxes = grid_boxes(*e.size, size=k)
        crops = [e.crop(b) for b in boxes]
        x = np.stack([np.asarray(c if c.size == (C, C) else c.resize((C, C), Image.BICUBIC)) for c in crops])
        with torch.no_grad():
            x = ((torch.from_numpy(x).permute(0, 3, 1, 2).to(self.dev).float() / 255) - self.mean) / self.std
            with torch.autocast(self.dev, dtype=torch.bfloat16):
                p = np.mean([torch.sigmoid(m(x).float().squeeze(1)).float().cpu().numpy() for m in self.models], 0)
        return e, boxes, p


def model_yukle(cihaz=None):
    global DET
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception:
        pass
    try:
        DET = Detector(KURAL, cihaz)
        DURUM.update(hazir=True, sure=time.time() - DURUM["baslangic"], cihaz=DET.dev)
        print(f"Model yüklendi: {KURAL['model']} ({DET.A['crop']} giriş, {DET.dev}); "
              f"{DURUM['sure']:.0f} sn. Demo hazır.", flush=True)
    except Exception as ex:  # arayüz açık kalır, hata gösterilir
        DURUM["hata"] = f"{type(ex).__name__}: {ex}"
        print("MODEL YÜKLENEMEDİ:", DURUM["hata"], flush=True)


# ----------------------------------------------------------------------------- sonuç
def karar(score):
    if score < alt():
        return "gercek"
    if score < ust():
        return "belirsiz"
    return "yapay"


KART = {
    "gercek": ("Gerçek fotoğraf", "Model bu görseli gerçek bir fotoğrafa benzetiyor.", "#1f7a4d", "#e8f6ee", "✓"),
    "belirsiz": ("Belirsiz", "Puan karar eşiğine çok yakın; model güvenilir bir ayrım yapamıyor.", "#5a6473", "#eef0f3", "?"),
    "yapay": ("Yapay zekâ üretimi", "Model bu görseli yapay zekâ üretimine benzetiyor.", "#b42318", "#fdecea", "!"),
}
NOT = {
    "gercek": "“Gerçek” sonucu kanıt değildir: kilitli test 4'te yeni Gemini/ChatGPT görsellerinin yaklaşık yarısı "
              "da bu sonucu aldı.",
    "belirsiz": "Bu şerit (0,16–0,20) yalnızca gösterim içindir; resmi kural tek eşiktir (0,18).",
    "yapay": "“Yapay” sonucu da kanıt değildir: kilitli test 4'te 117 gerçek telefon fotoğrafının 16'sı eşiğin "
             "üstünde kaldı.",
}


def virgul(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def kart_html(score, p):
    k = karar(score)
    bas, alt_y, renk, zemin, simge = KART[k]
    yuzde = max(0.0, min(100.0, score * 100))
    return f"""
<div class="sonuc-kart" style="border-color:{renk};background:{zemin}">
  <div class="sonuc-ust"><span class="simge" style="background:{renk}">{simge}</span>
    <span class="sonuc-baslik" style="color:{renk}">{bas}</span></div>
  <div class="puan" style="color:{renk}">{virgul(score * 100)}<span class="puan-bolu"> / 100</span></div>
  <div class="puan-etiket">yapay puanı · 9 parçanın ortalaması (parçalar {p.min() * 100:.0f}–{p.max() * 100:.0f})</div>
  <div class="olcek"><div class="olcek-dolgu" style="width:{yuzde:.1f}%;background:{renk}"></div>
    <div class="olcek-esik" style="left:{ESIK * 100:.1f}%"></div></div>
  <div class="olcek-yazi"><span>0</span><span style="left:{ESIK * 100:.1f}%">eşik {virgul(ESIK * 100, 0)}</span><span>100</span></div>
  <p class="sonuc-aciklama">{alt_y}</p>
  <p class="sonuc-not">{NOT[k]} Puan bir olasılık değildir.</p>
</div>"""


def bilgi_html(baslik, metin, renk="#5a6473", zemin="#f4f5f7"):
    return (f'<div class="sonuc-kart" style="border-color:{renk};background:{zemin}">'
            f'<div class="sonuc-baslik" style="color:{renk};font-size:1.35rem">{baslik}</div>'
            f'<p class="sonuc-aciklama">{metin}</p></div>')


BOS = bilgi_html("Sonuç burada görünecek", "Bir görsel yükleyin ya da aşağıdaki örneklerden birini seçin, sonra “Analiz et” düğmesine basın.")
HAZIR = bilgi_html("Görsel yüklendi", "Sonucu görmek için “Analiz et” düğmesine basın.")


def temizle(deger):
    """Yeni görsel gelince eski sonucu ve 9 parça görselini siler; analiz çalıştırmaz."""
    return (HAZIR if yol_al(deger) else BOS), None


def box_view(e, boxes, p):
    """9 parça görseli: her kararda (gerçek / belirsiz / yapay) aynı şekilde çizilir.
    Parçalar örtüştüğü için (dikey ve kare görsellerde çok) puan etiketi köşeye değil parçanın ORTASINA
    yazılır; parça merkezleri birbirinden ayrık olduğundan etiketler çakışmaz."""
    view = e.convert("RGB").copy()
    d = ImageDraw.Draw(view)
    k = boxes[0][2] - boxes[0][0]
    kisa = min(view.size)
    try:
        font = ImageFont.load_default(size=max(18, kisa // 13))
    except TypeError:
        font = ImageFont.load_default()
    renk = {"gercek": "#1f7a4d", "belirsiz": "#5a6473", "yapay": "#b42318"}
    cizgi = max(2, k // 110)
    for b, v in zip(boxes, p):  # önce bütün çerçeveler, sonra etiketler (etiket çizgilerin altında kalmasın)
        d.rectangle(b, outline=renk[karar(float(v))], width=cizgi)
    for b, v in zip(boxes, p):
        c = renk[karar(float(v))]
        t = f"{v * 100:.0f}"
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        x0, y0, x1, y1 = d.textbbox((cx, cy), t, font=font, anchor="mm")
        pad = max(6, kisa // 90)
        d.rounded_rectangle([x0 - pad, y0 - pad, x1 + pad, y1 + pad], radius=pad, fill=c, outline="white",
                            width=max(2, cizgi))
        d.text((cx, cy), t, fill="white", font=font, anchor="mm")
    return view


def heic_cevir(dosya):
    """Tarayıcıdaki görsel alanı HEIC'i kabul etmiyor (Windows'ta dosya türü boş geliyor, Gradio sessizce reddediyor).
    Ayrı düğmeyle gelen HEIC, yönü düzeltilip KAYIPSIZ PNG'ye çevrilir ve görsel alanına konur: pikseller aynı
    kaldığı için puan HEIC'in doğrudan okunmasıyla aynıdır (--kuru ile denetlendi)."""
    import gradio as gr
    import tempfile
    yol = getattr(dosya, "name", None) or yol_al(dosya)
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
        with Image.open(yol) as im:
            im.load()
            im = ImageOps.exif_transpose(im).convert("RGB")
        hedef = Path(tempfile.mkdtemp(prefix="heic_")) / (Path(yol).stem + ".png")
        im.save(hedef, compress_level=1)
        return str(hedef), HAZIR, gr.Button(interactive=True)
    except Exception as ex:
        return gr.skip(), bilgi_html("HEIC dosyası açılamadı", f"Dosya bozuk olabilir. <small>({type(ex).__name__})</small>",
                                     "#b45309", "#fff7ed"), gr.Button(interactive=True)


def yol_al(deger):
    """preprocess=False ile gelen ham değer: yol (str) ya da {"path": ...} sözlüğü."""
    if not deger:
        return None
    if isinstance(deger, dict):
        return deger.get("path")
    return str(deger)


def analyze(deger):
    path = yol_al(deger)
    if not path:
        return BOS, None
    if DURUM["hata"]:
        return bilgi_html("Model yüklenemedi", DURUM["hata"], "#b42318", "#fdecea"), None
    if not DURUM["hazir"]:
        return bilgi_html("Model yükleniyor…", "Birkaç saniye sonra yeniden “Analiz et” düğmesine basın."), None
    try:
        boyut = Path(path).stat().st_size / 1e6
        if boyut > MAKS_MB:
            return bilgi_html("Dosya çok büyük", f"Dosya {virgul(boyut, 0)} MB; en fazla {MAKS_MB} MB kabul edilir.",
                              "#b45309", "#fff7ed"), None
        with Image.open(path) as im:        # yalnızca başlık okunur; piksel sayısı sınırı
            mp = im.size[0] * im.size[1] / 1e6
        if mp > MAKS_MP:
            raise Image.DecompressionBombError(f"{mp:.0f} MP")
        with KILIT:
            e, boxes, p = DET(path)
    except Image.DecompressionBombError:
        return bilgi_html("Görsel çok büyük", "Görsel 120 megapikselden büyük; daha küçük bir görsel deneyin.",
                          "#b45309", "#fff7ed"), None
    except (OSError, ValueError, SyntaxError) as ex:
        return bilgi_html("Görsel okunamadı", "Dosya bozuk ya da desteklenmeyen biçimde olabilir. JPEG, PNG, WebP "
                          f"veya HEIC deneyin. <small>({type(ex).__name__})</small>", "#b45309", "#fff7ed"), None
    except Exception as ex:  # GPU belleği vb.; arayüz çökmez
        import traceback
        traceback.print_exc()
        return bilgi_html("Analiz yapılamadı", f"Beklenmeyen hata: {type(ex).__name__}. Lütfen yeniden deneyin.",
                          "#b42318", "#fdecea"), None
    return kart_html(float(p.mean()), p), box_view(e, boxes, p)


def durum_html():
    if DURUM["hata"]:
        return '<div class="durum durum-hata">● Model yüklenemedi — ayrıntı sonuç alanında</div>'
    if DURUM["hazir"]:
        cihaz = "GPU" if DURUM["cihaz"] == "cuda" else "CPU"
        return f'<div class="durum durum-hazir">● Hazır — model yüklendi ({cihaz}, {DURUM["sure"]:.0f} sn)</div>'
    return f'<div class="durum durum-bekle">● Model yükleniyor… {time.time() - DURUM["baslangic"]:.0f} sn</div>'


# ----------------------------------------------------------------------------- arayüz


CSS = """
.gradio-container {max-width: 1180px !important; margin: auto;}
#baslik {text-align:center; padding: 18px 0 4px 0;}
#baslik h1 {font-size: 2.1rem; margin: 0; letter-spacing: -0.5px;}
#baslik .alt {color:#5a6473; font-size: 1.02rem; margin-top: 6px;}
#baslik .isimler {font-weight: 600; color:#2d3748; margin-top: 4px;}
.durum {display:inline-block; padding:5px 14px; border-radius:999px; font-size:0.92rem; font-weight:600;}
.durum-hazir {background:#e8f6ee; color:#1f7a4d;} .durum-bekle {background:#fff7ed; color:#b45309;}
.durum-hata {background:#fdecea; color:#b42318;}
#durum-satir {text-align:center;}
.sonuc-kart {border:2px solid; border-radius:16px; padding:22px 24px; min-height:300px;}
.sonuc-ust {display:flex; align-items:center; gap:12px;}
.simge {color:white; width:40px; height:40px; border-radius:50%; display:flex; align-items:center;
        justify-content:center; font-weight:800; font-size:1.35rem;}
.sonuc-baslik {font-size:1.85rem; font-weight:800;}
.puan {font-size:3.6rem; font-weight:800; line-height:1.1; margin-top:14px;}
.puan-bolu {font-size:1.3rem; color:#5a6473; font-weight:600;}
.puan-etiket {color:#5a6473; font-size:0.92rem;}
.olcek {position:relative; height:12px; background:#e2e8f0; border-radius:6px; margin-top:16px; overflow:visible;}
.olcek-dolgu {height:12px; border-radius:6px;}
.olcek-esik {position:absolute; top:-5px; width:3px; height:22px; background:#1a202c;}
.olcek-yazi {position:relative; display:flex; justify-content:space-between; font-size:0.8rem; color:#5a6473;
             margin-top:6px; height:16px;}
.olcek-yazi span:nth-child(2) {position:absolute; transform:translateX(-50%); font-weight:700; color:#1a202c;}
.sonuc-aciklama {font-size:1.05rem; margin:16px 0 6px 0; color:#1a202c;}
.sonuc-not {font-size:0.9rem; color:#4a5568; margin:0;}
.aciklama-alt {color:#5a6473; font-size:0.9rem;}
footer {display:none !important;}
"""

# Sistem karanlık temadaysa da açık tema kullanılır (renkler açık zemine göre seçildi).
HEAD = """<script>
(function(){const u=new URL(window.location.href);
 if(u.searchParams.get('__theme')!=='light'){u.searchParams.set('__theme','light');window.location.replace(u.toString());}})();
// Gradio görselleri loading="lazy" ile ekler: 9 parça görseli ekranın altında kalınca (küçük ekran) hiç
// yüklenmiyordu. Bütün görselleri hemen yüklenecek şekilde işaretle.
(function(){function hemen(){document.querySelectorAll('img[loading="lazy"]').forEach(function(i){
  i.loading='eager'; if(i.src && !i.complete){var s=i.src; i.src=''; i.src=s;}});}
 new MutationObserver(hemen).observe(document.documentElement,{subtree:true,childList:true,attributes:true,attributeFilter:['src','loading']});
 document.addEventListener('DOMContentLoaded',hemen);})();
</script>"""


def build_ui():
    import gradio as gr
    kayit = json.load(open(ORNEK_KLASORU / "ornekler.json", encoding="utf-8"))
    ornekler = [[str(ORNEK_KLASORU / r["dosya"])] for r in kayit]
    etiketler = [r["etiket"] for r in kayit]
    with gr.Blocks(title="Deepfake Görüntü Tespiti – GenAI") as demo:
        gr.HTML("""<div id="baslik"><h1>Deepfake Görüntü Tespiti – GenAI</h1>
          <div class="alt">Bir görsel yükleyin: model, görselin gerçek bir fotoğraf mı yoksa yapay zekâ üretimi mi
          olduğunu tahmin etsin.</div>
          <div class="isimler">İkra Aydoğan · Zeynep Aksu · Zafer Büyükyavuz</div></div>""")
        durum = gr.HTML(durum_html(), elem_id="durum-satir")
        with gr.Row(equal_height=True):
            with gr.Column(scale=5):
                inp = gr.Image(type="filepath", label="Görsel yükleyin (JPEG, PNG, WebP, HEIC)",
                               sources=["upload", "clipboard"], height=330)
                heic = gr.UploadButton("iPhone fotoğrafı (HEIC) yükle", file_types=[".heic", ".heif"],
                                       size="sm", variant="secondary")
                btn = gr.Button("Analiz et", variant="primary", size="lg")
            with gr.Column(scale=6):
                sonuc = gr.HTML(BOS)
        gr.Examples(examples=ornekler, inputs=inp, example_labels=etiketler, examples_per_page=8,
                    label="Örnek görseller (kilitli test setlerinden değil)")
        parcalar = gr.Image(label="Modelin baktığı 9 parça ve parça puanları", height=460, interactive=False,
                            format="png")
        gr.HTML(f"""<p class="aciklama-alt"><b>Nasıl çalışır?</b> Görsel, testlerdeki gibi küçültülür ve 3×3 = 9
          parçaya bölünür. Her parçaya CLIP ViT-L/14 tabanlı model ayrı bir yapay puanı verir; görsel puanı bunların
          ortalamasıdır. Puan {virgul(ESIK * 100, 0)} ve üstündeyse “yapay”, altındaysa “gerçek” denir
          ({virgul(alt() * 100, 0)}–{virgul(ust() * 100, 0)} arası “belirsiz” gösterilir). Çerçeve rengi parçanın
          sonucunu gösterir: yeşil gerçek, gri belirsiz, kırmızı yapay; parçalar kısmen örtüşebilir.</p>""")
        # preprocess=False: bozuk dosyada Gradio'nun İngilizce hatası yerine bizim Türkçe mesajımız görünür
        btn.click(analyze, inp, [sonuc, parcalar], preprocess=False)
        # Görsel değişince (yükleme ya da örnek seçimi) analiz YAPILMAZ; önceki sonuç ve 9 parça temizlenir
        # HEIC çevrilirken "Analiz et" kapalı: çeviri bitmeden basılırsa eski görsel analiz edilirdi.
        # Düğme, görselle AYNI güncellemede yeniden açılır (ayrı bir adımda açılınca görsel göründüğü
        # anda basılan tıklama, düğme hâlâ kapalı olduğu için yok sayılıyordu).
        heic.upload(lambda: gr.Button(interactive=False), None, btn, api_name=False, show_progress="hidden").then(
            heic_cevir, heic, [inp, sonuc, btn], api_name=False)
        inp.change(temizle, inp, [sonuc, parcalar], api_name=False, preprocess=False, show_progress="hidden")
        zaman = gr.Timer(1.0)

        def tik():
            return durum_html(), gr.Timer(active=not (DURUM["hazir"] or DURUM["hata"]))
        zaman.tick(tik, None, [durum, zaman], show_progress="hidden")
    return demo


def tema():
    import gradio as gr
    return gr.themes.Soft(primary_hue=gr.themes.colors.indigo, neutral_hue=gr.themes.colors.slate,
                          font=["Segoe UI", "Arial", "sans-serif"],  # yerel yazı tipleri: internet gerekmez
                          font_mono=["Consolas", "Courier New", "monospace"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--tarayici", action="store_true")
    ap.add_argument("--kural", default=str(ROOT / "results" / "v5" / "v5_kural.json"))
    ap.add_argument("--cihaz", default=None)
    ap.add_argument("--kuru", default="", help="arayüz açmadan bu görseli puanla")
    args = ap.parse_args()
    if not Path(args.kural).exists():
        sys.exit(f"Kural dosyası yok: {args.kural}")
    kural_yukle(args.kural)
    if args.kuru:
        model_yukle(args.cihaz)
        if DURUM["hata"]:
            sys.exit(1)
        e, b, p = DET(args.kuru)
        print("puan", round(float(p.mean()), 4), "parçalar", np.round(p, 3).tolist(), "karar", karar(float(p.mean())))
    else:
        threading.Thread(target=model_yukle, args=(args.cihaz,), daemon=True).start()
        print("Arayüz açılıyor; model arka planda yükleniyor.", flush=True)
        build_ui().launch(server_name="127.0.0.1", server_port=args.port, inbrowser=args.tarayici,
                          theme=tema(), css=CSS, head=HEAD, show_error=True)
