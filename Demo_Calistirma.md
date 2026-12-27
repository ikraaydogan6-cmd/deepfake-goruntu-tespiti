# Demoyu çalıştırma

Demo, yüklenen bir görsele "gerçek", "belirsiz" ya da "yapay zekâ üretimi" der. Görselin 3×3 = 9 parçasına verilen puanları da gösterir.

## En kolay yol (Windows)

1. Proje klasöründe **`demo_baslat.bat`** dosyasına çift tıklayın.
2. Tarayıcı birkaç saniye içinde açılır. Model arka planda yüklenir (yaklaşık 1 dakika). Sayfanın üstündeki yeşil "Hazır" yazısını bekleyin.
3. Tarayıcı kendiliğinden açılır: <http://127.0.0.1:7860>. Açılmazsa bu adresi elle yazın.
4. Görseli sürükleyip bırakın ya da "Görsel yükleyin" alanına tıklayın.
   - Desteklenen biçimler: JPEG, PNG ve WebP.
   - iPhone HEIC fotoğrafları görsel alanına sürüklenince tarayıcı onları kabul etmez. Bunun için görsel alanının altındaki **"iPhone fotoğrafı (HEIC) yükle"** düğmesini kullanın. Dosya kayıpsız PNG'ye çevrilip görsel alanına konur; puan değişmez.
   - Görsel yüklemek ya da örnek seçmek analiz başlatmaz. Sonuç için **"Analiz et"** düğmesine basın.
   - Yeni bir görsel yüklenince önceki sonuç ve 9 parça görseli silinir; "Analiz et"e basılana kadar boş kalır.
5. Kapatmak için siyah pencereyi kapatın.

## Komut satırından

```powershell
cd C:\Projeler\deepfake-tespit
$env:HF_HUB_OFFLINE = "1"
.\.venv\Scripts\python.exe app\app.py --tarayici
# başka bir port için: .\.venv\Scripts\python.exe app\app.py --port 7861
```

## Gereksinimler

- Proje klasöründe `.venv` sanal ortamı kurulu olmalı (kurulum için `README.md`).
- Demo 5. aşama modelini kullanır: `v5_b8_ema_w_r336` (CLIP ViT-L/14, 336 giriş, son 8 blok ince ayar).
  - Kural dosyası: `results/v5/v5_kural.json`. Model dosyası bu dosyanın `dosyalar` alanında yazılıdır; şu an `results/models/v5_v5_b8_ema_w_r336_best.pt`.
  - Bu dosya yalnızca ince ayarlı katmanları içerir. Donmuş katmanlar timm'in Hugging Face önbelleğinden okunur (`vit_large_patch14_clip_336.openai`).
  - `demo_baslat.bat`, `HF_HUB_OFFLINE=1` ayarlar; böylece önbellek kullanılır ve internet gerekmez.
  - Komut satırından çalıştırırken de aynı ayarı yapın: `$env:HF_HUB_OFFLINE = "1"`.
- NVIDIA GPU varsa kullanılır, yoksa CPU'da çalışır. CPU'da bir görsel birkaç saniye sürer.
- Önbellek doluysa internet bağlantısı gerekmez. Önbellek silinmişse ilk açılışta bir kez internet gerekir.
- **Eğitim sürerken demoyu açmayın.** İkisi aynı GPU belleğini paylaşır.

## Sonuç nasıl okunur?

- **Görsel puanı (0–100):** 9 parçanın ortalamasıdır. Bir olasılık ya da kesinlik oranı **değildir**.
- **Karar:** Resmi eşik `v5_kural.json` dosyasından okunur ve 18'dir. 18 ve üstü "yapay", altı "gerçek" sayılır.
  - Eşik, kilitli test 4'ten önce yalnızca kalibrasyon verisiyle seçildi.
  - 16–20 arası ekranda "belirsiz" diye gösterilir. Bu şerit yalnızca gösterim içindir; kilitli test rakamları tek eşikle hesaplandı.
  - Eski arayüzdeki 24/28,5 bantları 15 Aralık'ta kaldırıldı. Eski arayüz `app/app_v5_eski.py` dosyasında.
- **Çerçeve renkleri:** parçanın sonucunu gösterir (yeşil gerçek, gri belirsiz, kırmızı yapay). Düzenlenmiş bölgeyi göstermez.
- **Kilitli test 4'ün gerçek rakamları:** 16 Aralık'ta sayfadaki uyarı kutusu kaldırıldı. Rakamları sunumda `results/teslim/video_sonuc_tablosu.png` ile gösterin. Sonuç kartındaki kısa not hâlâ kilitli testi anar.
  - Gerçek fotoğraflar: 117'den 101'i doğru (%86,3).
  - Yapay görseller: 76'dan 39'u yakalandı (%51,3).
  - Yapayların 50'si "gerçek" bandında kaldı. Bu yüzden **"gerçek" sonucu kanıt değildir.**

## Sunumda canlı gösterim önerisi

1. Sayfadaki örnek düğmeleriyle başlayın (`app/examples_v5/`). Bunlar kilitli setlerde yoktur; kaynak ve lisansları `app/examples_v5/ornekler.json` dosyasında.
   - Örneklerin hepsi kalibrasyon verisindendir. Model ve eşik bu veriyle seçildiği için sonuçları iyimserdir.
   - Her örneği seçtikten sonra "Analiz et" düğmesine basın.
   - Önce bir gerçek fotoğraf gösterin, örneğin Google Pixel 9 Pro: "gerçek" bekleniyor.
   - Sonra Midjourney 7, GPT Image 1.5, Sora 2 ya da DALL·E 3 gösterin: "yapay" bekleniyor.
   - Son olarak "Gemini (model kaçırıyor)" örneğini gösterin: model bunu "gerçek" sanıyor. Bu, kilitli test 4'teki sınırın canlı örneği.
2. Ardından kendi telefonunuzla o an bir fotoğraf çekip yükleyin.
   - Çoğu zaman "gerçek" çıkar: kilitli test 4'te gerçeklerin %86'sı doğruydu.
   - Yine de \"yapay\" çıkabilir: kilitli test 4'te 117 gerçek fotoğrafın 16'sı eşiğin üstünde kaldı.
3. **Kilitli test setlerindeki dosyaları demoda kullanmayın:** `data/raw/kilitli*` (kilitli 4 dahil), `data/raw/arkadas_seti`.

## Sorun giderme

| belirti | çözüm |
|---|---|
| "Sanal ortam bulunamadı" | `.venv` eksik; `README.md` dosyasındaki kurulum adımlarını uygulayın. |
| "Model dosyası bulunamadı" | `v5_kural.json` dosyasındaki `dosyalar` yolunun var olduğunu kontrol edin. |
| Açılışta Hugging Face bağlantı hatası | `HF_HUB_OFFLINE=1` ayarlı değil ya da önbellek silinmiş. Demoyu `demo_baslat.bat` ile açın. Önbellek silinmişse bir kez internetle açın. |
| Port 7860 dolu | Başka bir demo açık olabilir; o pencereyi kapatın ya da `--port 7861` kullanın. |
| "Görsel okunamadı" / "çok büyük" | Dosya bozuk, desteklenmeyen biçimde, 60 MB'tan ya da 120 megapikselden büyük. Demo çökmez; başka bir dosya deneyin. |
| "Model yükleniyor…" | Model henüz hazır değil. Üstteki yazı yeşil "Hazır" olunca yeniden "Analiz et" düğmesine basın. |
| CUDA bellek hatası | Eğitim ya da başka bir GPU işi çalışıyor; bitmesini bekleyin. |
| HEIC sürüklenince hiçbir şey olmuyor | "iPhone fotoğrafı (HEIC) yükle" düğmesini kullanın. Düğme de açamazsa sanal ortamda `pip install pillow-heif` gerekir. |
| 9 parça görseli boş | Sayfayı yenileyin (F5). Kaydırınca da gelmiyorsa demoyu yeniden başlatın. |

## Eski demo (4. aşama)

Demo 13 Aralık 2026'da 5. aşama modeline geçirildi. Eski demo yedekte duruyor:

- 4. aşama demosu: `app/app_v4A.py`. Kural dosyası `results/v4/v4_kural.json`.
  - Çalıştırma: `.\.venv\Scripts\python.exe app\app_v4A.py --tarayici`
- Eski başlatıcı: `results/sunum/demo_baslat_yedek_v4A.bat`.
- 4. aşama modeli kilitli test 4'te 5. aşama modeliyle aynı sette ölçüldü. Sonuçlar: `results/v5/kilitli4_sonuc.md`.
