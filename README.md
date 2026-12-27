# Deepfake Görüntü Tespiti – GenAI

Yapay zekâ ile üretilmiş görselleri gerçek fotoğraflardan ayırmaya çalışan bir sınıflandırıcı ve Gradio demosu.
Projenin asıl amacı yüksek bir sayı göstermek değil, modeli **önceden kaydedilmiş, tek seferlik kilitli testlerle
dürüstçe ölçmekti.**

**Hazırlayanlar:** [İkra Aydoğan](https://github.com/ikraaydogan6-cmd), [Zeynep Aksu](https://github.com/zeynep-aksuu), [Zafer Büyükyavuz](https://github.com/Zaff1)
Ders: Çoklu Ortam · Aralık 2026

---

## Dürüst sonuç

Son model (5. aşama, `v5_b8_ema_w_r336`) kalibrasyon verisinde hedefleri geçti. Önceden kaydedilen kilitli test 4'te
geçemedi:

| ölçüt | kalibrasyon (model seçimi) | kilitli test 4 (bir kez çalıştırıldı) | hedef |
|---|---|---|---|
| Yapay görsel yakalama | %86,4 | **%51,3** (39/76) | ≥ %85 |
| Gerçek fotoğraf doğruluğu (günümüz telefonları) | %90,9 | **%86,3** (101/117) | ≥ %90 |
| Dengeli doğruluk | – | %68,8 | – |
| AUC | 0,987 | 0,783 | – |

- Kilitli test 4: 4 farklı telefondan 117 gerçek fotoğraf ile 76 yeni yapay görsel (70 Gemini, 6 ChatGPT). Eşik 0,18.
- Önceki model (4. aşama) aynı sette %69,8 dengeli doğruluk aldı. İki model arasındaki fark anlamlı değil
  (McNemar p: gerçek 0,14, yapay 0,29).
- **Kalibrasyondaki başarı, yeni telefonda üretilmiş Gemini görsellerine taşınmadı.** Ana bulgumuz şu oldu:
  aynı kaynaktaki başarı, gerçek dünyadaki başarı demek değildir.
- Kaynaklar: `results/v5/secim_v5.md` (kalibrasyon) ve `results/v5/kilitli4_sonuc.md` (kilitli test 4).

### Bütün aşamalar

| aşama | model | kilitli test | sonuç (tek çalıştırma) |
|---|---|---|---|
| 1 | CIFAKE üzerinde CNN'ler | – | CIFAKE testinde %97,4–98,5; gerçek bir telefon fotoğrafına ~%99 "yapay" dedi |
| 2 | ResNet-18 + sınıftan bağımsız ölçek | 1 (51 gerçek + 51 Gemini) | gerçek 9/51, Gemini 51/51, dengeli %58,8, AUC 0,931 |
| 3 | CLIP ViT-L/14, son 4 blok ince ayarlı | 2 (52 gerçek + 52 Gemini) | gerçek 7/52, Gemini 52/52, dengeli %56,7, AUC 0,937 |
| 4 | aynı tarif, internet verisiyle | 3 (354 gerçek, yapay yok) | gerçek 258/354 = %72,9 |
| 5 | CLIP ViT-L/14 336 px, son 8 blok, EMA | 4 (117 gerçek + 76 yapay) | gerçek %86,3, yakalama %51,3, dengeli %68,8, AUC 0,783 |

## Metodoloji

- **Kilitli test:** Her aşamanın test seti, model eğitilmeden ve seçilmeden önce ayrıldı. Eğitim, eşik ayarı ve model
  seçiminde kullanılmadı. En sonda **bir kez** çalıştırıldı, sonuç ne olursa olsun raporlandı. Kilitli testten sonra
  model, eşik ve analiz planı değiştirilmedi. Kullanılan kilitli testler bir daha çalıştırılmaz.
- **Ön kayıt:** Hedefler, karar kuralı, eşik seçimi ve analiz planı, testten önce protokol dosyalarına yazıldı
  (`results/v5/protokol_v5.md` ve ekleri `ek1`–`ek3`). Testin başladığı an da kaydedildi
  (`results/v5/kilitli4_BASLADI.json`).
- **SHA-256 ile sabitleme:** Protokol dosyalarının özetleri (`*.sha256`) test öncesinde alındı. Kilitli setlerdeki her
  dosyanın özeti `*_sabitleme.json` dosyalarında, test edilen modelin özeti `kilitli4_BASLADI.json` dosyasında durur.
  Böylece testten sonra protokolün, görsel listesinin ya da modelin değişmediği doğrulanabilir.
- **Eşik:** Tek eşik (0,18) yalnızca kalibrasyon verisiyle seçildi ve testten önce donduruldu
  (`results/v5/v5_kural.json`). Demodaki 0,16–0,20 "belirsiz" şeridi yalnızca gösterim içindir.
- **Belirsizlik:** Oranlar Wilson, dengeli doğruluk bootstrap güven aralığıyla verildi. Model karşılaştırmasında McNemar
  testi kullanıldı.
- **Karar günlüğü:** Her deneme ve karar `results/v*/denemeler_v*.md` dosyalarına yazıldı. Test sonuçlarını gördükten
  sonra yapılan denemeler orada açıkça "keşif amaçlı" diye işaretlidir.

### Sınırlılıklar

- Kilitli setler küçüktür; birkaç kişi ve birkaç telefondan gelir. Sonuçlar genellenemez.
- Model tüm görsele tek karar verir. Kısmi yapay zekâ düzenlemelerini (inpainting, nesne silme, yüz değiştirme)
  yakalamak için tasarlanmadı.
- Gösterilen puan kalibre edilmiş bir olasılık değildir. Demo eğitim amaçlıdır; sonucu kanıt olarak kullanmayın.

## Kullanılan teknolojiler

- Python 3.12, PyTorch 2.14 (CUDA 13), [timm](https://github.com/huggingface/pytorch-image-models) 1.0
- Model: OpenAI CLIP ViT-L/14 336 px (`vit_large_patch14_clip_336.openai`), son 8 blok ince ayarlı, EMA, 3×3 parça ortalaması
- Arayüz: Gradio 6
- Diğer: scikit-learn, NumPy, Pillow, pillow-heif (iPhone HEIC), Matplotlib, pyarrow
- Rapor ve sunum betikleri: python-docx, docx-js ve pptxgenjs (Node.js)

## Veri setleri (depoda yok)

Eğitim ve kalibrasyon verisi açık kaynaklardan indirildi: CIFAKE, OpenFake, GenImage (tiny/unbiased),
CommunityForensics, Wikimedia Commons, HDR+ ve diğerleri. Ayrıntılar ve lisanslar:
`results/v4/veri_setleri.md` ve `results/v*/` altındaki `*_lisans.csv` dosyaları.

**Kişisel fotoğraflar depoya konmadı.** Kilitli test setleri ekibin ve gönüllülerin kendi çektiği fotoğraflardır;
gizlilik nedeniyle paylaşılmaz. Depoda yalnızca bu dosyaların sayıları, EXIF'ten çıkan telefon modelleri,
SHA-256 özetleri ve model puanları bulunur.

## Klasör yapısı

```
src/              eğitim, değerlendirme, kilitli test ve rapor betikleri (aşamalara göre v2_ … v5_)
app/app.py        Gradio demosu (5. aşama modeli)
app/examples_v5/  demodaki 8 örnek (kaynak ve lisansları ornekler.json içinde)
results/          protokoller, sonuçlar (*.md, *.json, *.csv), grafikler, rapor, sunum ve teslim dosyaları
results/models/   model ağırlıkları buraya konur (depoda yok)
data/             veri setleri buraya indirilir (depoda yok)
```

## Kurulum

Windows ve PowerShell için:

```powershell
git clone <depo-adresi> deepfake-tespit
cd deepfake-tespit
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu130   # NVIDIA GPU
# GPU yoksa: pip install torch torchvision
pip install -r requirements.txt
```

## Model ağırlıkları

Model ağırlıkları depo dosyalarının arasında değil, **GitHub Releases'te** durur (dosya yaklaşık 385 MB).

1. `v5_v5_b8_ema_w_r336_best.pt` dosyasını [v1.0 sürümünden](https://github.com/ikraaydogan6-cmd/deepfake-goruntu-tespiti/releases/tag/v1.0) indirip
   `results/models/` klasörüne koyun. PowerShell ile:

   ```powershell
   Invoke-WebRequest https://github.com/ikraaydogan6-cmd/deepfake-goruntu-tespiti/releases/download/v1.0/v5_v5_b8_ema_w_r336_best.pt -OutFile results\models\v5_v5_b8_ema_w_r336_best.pt
   ```

2. Doğru dosya olduğunu SHA-256 özetiyle doğrulayın:

   ```powershell
   Get-FileHash results\models\v5_v5_b8_ema_w_r336_best.pt -Algorithm SHA256
   # beklenen: CC5725DC1278778CBC3E10BF0B00F83B1D99687ABDBBFCC28E5112A7CEEC4C3B
   ```

Bu dosya yalnızca ince ayarlı katmanları içerir. Donmuş CLIP katmanları ilk çalıştırmada timm aracılığıyla Hugging Face'ten
otomatik indirilir (`timm/vit_large_patch14_clip_336.openai`, yaklaşık 1,1 GB). Bu yüzden ilk açılışta internet gerekir.

## Demoyu çalıştırma

**İlk çalıştırma** (CLIP katmanları indirilir):

```powershell
$env:HF_HUB_OFFLINE = "0"
.\.venv\Scripts\python.exe app\app.py --tarayici
```

**Sonraki çalıştırmalarda** `demo_baslat.bat` dosyasına çift tıklamak yeterlidir. Demo internetsiz çalışır.

- Demo `http://127.0.0.1:7860` adresinde açılır. Model arka planda yüklenir (GPU ile yaklaşık 1–2 dakika; CPU ile daha uzun).
- Bir görsel yükleyin ya da örneklerden birini seçin, sonra **"Analiz et"** düğmesine basın.
- iPhone HEIC fotoğrafları için "iPhone fotoğrafı (HEIC) yükle" düğmesini kullanın.
- Demo, 9 parçanın her biri için ayrı puanı da gösterir.

Ayrıntılı anlatım ve sorun giderme: [`Demo_Calistirma.md`](Demo_Calistirma.md).

## Lisans

Kod [MIT Lisansı](LICENSE) ile dağıtılır. Telif hakkı © 2026 İkra Aydoğan, Zeynep Aksu, Zafer Büyükyavuz.

`app/examples_v5/` içindeki örnek görseller kendi lisanslarıyla dağıtılır
(Wikimedia Commons CC BY / CC BY-SA, OpenFake CC BY-NC 4.0). Kaynakları `app/examples_v5/ornekler.json` dosyasındadır.
