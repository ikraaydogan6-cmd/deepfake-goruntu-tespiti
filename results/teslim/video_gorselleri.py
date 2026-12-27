"""Video için iki 1920×1080 görsel üretir (model çalıştırmaz; rakamlar sonuç dosyalarından):
  results/teslim/video_acilis.png        -> açılış ekranı: proje adı ve hazırlayanlar
  results/teslim/video_sonuc_tablosu.png -> kilitli test 4 tablosu ve yayımlanmış sonuçlarla kıyas
Çalıştırma: .venv\\Scripts\\python.exe results\\teslim\\video_gorselleri.py
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "teslim"
K4 = json.load(open(ROOT / "results/v5/kilitli4_sonuc.json", encoding="utf-8"))
FD = Path("C:/Windows/Fonts")


def F(ad, boy):
    for a in ad:
        p = FD / a
        if p.exists():
            return ImageFont.truetype(str(p), boy)
    return ImageFont.load_default(size=boy)


B = lambda s: F(["segoeuib.ttf", "arialbd.ttf"], s)
R = lambda s: F(["segoeui.ttf", "arial.ttf"], s)
LAC, ACIK, YESIL, KIRMIZI, GRI = (27, 36, 48), (238, 241, 245), (31, 122, 77), (180, 35, 24), (90, 100, 115)
v = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")


def orta(d, y, t, f, c):
    w = d.textlength(t, font=f)
    d.text(((1920 - w) / 2, y), t, font=f, fill=c)


# ---------------------------------------------------------------- açılış
im = Image.new("RGB", (1920, 1080), LAC)
d = ImageDraw.Draw(im)
orta(d, 300, "Deepfake Görüntü Tespiti – GenAI", B(92), (255, 255, 255))
orta(d, 430, "Yapay zekâ üretimi görselleri gerçek fotoğraflardan ayırmak", R(40), (203, 213, 224))
orta(d, 485, "ve sonucu ön kayıtlı kilitli testlerle dürüstçe ölçmek", R(40), (203, 213, 224))
orta(d, 640, "İkra Aydoğan  ·  Zeynep Aksu  ·  Zafer Büyükyavuz", B(50), (255, 255, 255))
for i, c in enumerate([YESIL, (214, 158, 46), KIRMIZI]):
    d.ellipse([900 + i * 50, 760, 930 + i * 50, 790], fill=c)
im.save(OUT / "video_acilis.png")

# ---------------------------------------------------------------- sonuç tablosu
g5, g4, tel = K4["genel"]["v5"], K4["genel"]["v4A"], K4["telefon_uretici"]
im = Image.new("RGB", (1920, 1080), (255, 255, 255))
d = ImageDraw.Draw(im)
d.text((90, 60), "Kilitli test 4: tek seferlik, önceden kaydedilmiş test", font=B(56), fill=LAC)
d.text((90, 140), "117 gerçek telefon fotoğrafı (4 telefon) · 76 yeni yapay görsel (70 Gemini, 6 ChatGPT) · eşik 0,18",
       font=R(32), fill=GRI)


def kutu(x, y, w, h, renk, buyuk, etiket, alt):
    d.rounded_rectangle([x, y, x + w, y + h], 24, fill=renk)
    d.text((x + 36, y + 24), buyuk, font=B(96), fill=(255, 255, 255))
    d.text((x + 36, y + 150), etiket, font=B(34), fill=(255, 255, 255))
    d.text((x + 36, y + 198), alt, font=R(28), fill=(255, 255, 255))


kutu(90, 220, 560, 270, YESIL, "%" + v(g5["gercek_dogru"]["oran"] * 100), "gerçek fotoğraf doğru",
     f"{g5['gercek_dogru']['k']}/117 · hedef ≥ %90")
kutu(680, 220, 560, 270, KIRMIZI, "%" + v(g5["yakalama"]["oran"] * 100), "yapay görsel yakalandı",
     f"{g5['yakalama']['k']}/76 · hedef ≥ %85")
kutu(1270, 220, 560, 270, GRI, "%" + v(g5["dengeli"] * 100), "dengeli doğruluk",
     f"önceki model %{v(g4['dengeli'] * 100)} · fark anlamlı değil")

d.text((90, 540), "Yayımlanmış bağımsız sonuçlar (en yeni üreticiler)", font=B(40), fill=LAC)
satir = [
    ("Ren ve ark. 2026 — 16 açık kaynak yöntem", "Flux Dev, Firefly v4, Midjourney v7", "ortalama %18–30"),
    ("Ren ve ark. 2026", "Nano-banana (Gemini)", "ortalama %44,6"),
    ("Zhang ve ark. 2026 — 4 güncel dedektör", "GPT Image 2 / Nano Banana 2", "%57–83 / %72–81"),
    ("Bu proje (v5)", "telefonda üretilmiş Gemini", "%" + v(tel["Gemini"]["v5"]["yakalama"]["oran"] * 100)),
]
y = 610
for i, (a, b, c) in enumerate(satir):
    if i == len(satir) - 1:
        d.rectangle([80, y - 8, 1840, y + 62], fill=ACIK)
    d.text((100, y), a, font=(B if i == len(satir) - 1 else R)(34), fill=LAC)
    d.text((900, y), b, font=R(34), fill=LAC)
    d.text((1500, y), c, font=B(34), fill=KIRMIZI if i < len(satir) - 1 else LAC)
    y += 82
d.text((90, 960), "Not: veri setleri ve ölçütler farklıdır; doğrudan sıralama değil, alanın bugünkü durumunu gösterir.",
       font=R(28), fill=GRI)
im.save(OUT / "video_sonuc_tablosu.png")
print("yazıldı:", OUT / "video_acilis.png", OUT / "video_sonuc_tablosu.png")
