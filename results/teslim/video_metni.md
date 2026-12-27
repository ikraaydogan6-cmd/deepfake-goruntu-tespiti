# Video: anlatım metni ve çekim listesi

**Proje:** Deepfake Görüntü Tespiti – GenAI
**Hazırlayanlar:** İkra Aydoğan, Zeynep Aksu, Zafer Büyükyavuz
**Süre:** yaklaşık 4 dakika
**Anlatım:** kendi sesimizle, sakin bir hızda; yaklaşık 500 kelime.

Bütün rakamlar sonuç dosyalarından alınmıştır:

- `results/v5/kilitli4_sonuc.json`;
- `results/v5/secim_v5.json`;
- yayımlanmış çalışmalar: arXiv:2602.07814 ve arXiv:2608.01258.

## Çekimden önce hazırlık (5 dakika)

1. **Demoyu açın.** `demo_baslat.bat` dosyasına çift tıklayın.
   - Tarayıcı birkaç saniye içinde açılır.
   - Üstteki etiket yeşil **"Hazır"** olana kadar bekleyin (yaklaşık 1 dakika). İnternet gerekmez.
2. **Sekmeleri hazırlayın.** Tarayıcıda şu sekmeleri sırayla açın:
   - `results/teslim/video_acilis.png` (açılış ekranı);
   - `results/sunum/Sunum.pptx`, slayt gösterisi modunda;
   - demo: <http://127.0.0.1:7860>;
   - `results/teslim/video_sonuc_tablosu.png` (sonuç ekranı).
3. **Kaydı başlatın.** Ekran kaydı için Windows'ta **Win + Alt + R** (Xbox Game Bar) ya da OBS kullanılabilir. Mikrofonu açın.
4. **Kilitli test dosyalarını kullanmayın.** `data/raw/kilitli*` klasörlerindeki dosyaları demoda göstermeyin; yalnızca sayfadaki örnek düğmelerini kullanın.

## Anlatım ve ekran

Bölümler hocanın değerlendirme listesindeki sırayı izler. Konuşmacı dağılımı yalnızca öneridir; isterseniz tek kişi okuyabilir.

### 1. Açılış (0:00–0:15) · *Konuşmacı: İkra*

**Ekranda:** `video_acilis.png` (proje adı ve üç isim).

> Merhaba. Bu video "Deepfake Görüntü Tespiti – GenAI" projemizi anlatıyor. Projeyi İkra Aydoğan, Zeynep Aksu ve Zafer Büyükyavuz olarak hazırladık.

### 2. Problem ve amaç (0:15–0:45) · *Konuşmacı: İkra*

**Ekranda:** sunumun 2. slaytı ("Laboratuvarda %98, telefonda ters sonuç").

> Bugün Gemini ya da ChatGPT ile telefondan birkaç saniyede fotoğraf gibi görünen görseller üretilebiliyor. Amacımız, bir görselin gerçek bir fotoğraf mı yoksa yapay zekâ üretimi mi olduğunu tahmin eden bir model geliştirmekti.
>
> İlk denememizde model kendi test setinde yüzde 98 doğruluk verdi. Ama telefonumuzla çektiğimiz gerçek bir fotoğrafa yüzde 99 "yapay" dedi. Bu yüzden asıl sorumuz şuna dönüştü: laboratuvardaki başarı gerçek dünyaya taşınıyor mu?

### 3. Proje nasıl çalışıyor (0:45–1:25) · *Konuşmacı: Zeynep*

**Ekranda:** sunumun 5. slaytı ("Beş aşama"). Sonra demoya geçip alttaki 9 parçalı görseli gösterin.

> Son modelimiz, CLIP ViT-L/14 adlı büyük bir görsel-dil modelinin ince ayarlanmış hâli. Bir görsel geldiğinde önce testteki gibi küçültülüyor ve dokuz parçaya bölünüyor. Model her parçaya bir yapay puanı veriyor; görselin puanı bu dokuz puanın ortalaması. Puan on sekiz ve üstündeyse "yapay", altındaysa "gerçek" diyoruz.
>
> Asıl önem verdiğimiz şey değerlendirme oldu:
>
> - Telefonları eğitim ve kalibrasyon arasında bölerek modelin hiç görmediği telefonlarda ölçtük.
> - Görsel boyutu ve JPEG sıkıştırması gibi kısayolları ölçüp bastırdık.
> - Her testin planını ve dosyalarını, test çalışmadan önce SHA-256 özetleriyle dondurduk. Bu "kilitli testleri" yalnızca bir kez çalıştırdık.

### 4. Kullanılan teknolojiler (1:25–1:50) · *Konuşmacı: Zeynep*

**Ekranda:** VS Code'da (ya da Dosya Gezgini'nde) proje klasörü: `src/`, `app/app.py` ve `results/`. Sunumda ayrı bir teknolojiler slaytı yok.

> Projeyi Python ile yazdık.
>
> - Model eğitimi için PyTorch'u, CLIP modelini yüklemek için timm kütüphanesini kullandık.
> - Görsel işleme için Pillow ve pillow-heif'i, hesaplama ve istatistik için NumPy, pandas, scikit-learn ve SciPy'yi, grafikler için matplotlib'i kullandık.
> - Demo arayüzünü Gradio ile yaptık. Model ağırlıkları Hugging Face önbelleğinden geliyor.
> - Rapor ve sunum belgelerini docx ve pptxgenjs kütüphaneleriyle ürettik ve LibreOffice ile PDF'e çevirdik.
> - Eğitimi NVIDIA ekran kartında yaptık.

### 5. Canlı demo (1:50–3:00) · *Konuşmacı: Zafer*

**Ekranda:** demo (<http://127.0.0.1:7860>). Bu bölümde demonun temel özellikleri sırayla denenir.

| Adım | Ekranda ne yapılacak | Beklenen sonuç |
|---|---|---|
| a | Üstteki yeşil **"Hazır"** etiketini gösterin. | Model yüklü; internet gerekmiyor. |
| b | **"Gerçek · Google Pixel 9 Pro"** örneğine tıklayın, sonra **"Analiz et"** düğmesine basın. (Örnek seçmek tek başına analiz başlatmaz; sonuç alanında "Görsel yüklendi" yazar.) | Yeşil **"Gerçek fotoğraf"** kartı, puan 1,4 |
| c | Aşağı kaydırıp 9 parça görselini gösterin. | Dokuz yeşil çerçeve ve parça puanları |
| d | **"Yapay · Midjourney 7"** örneğini seçip **"Analiz et"**e basın; ardından **"Yapay · GPT Image 1.5"** için aynısını yapın. Yeni örnek seçilince önceki sonuç silinir. | Kırmızı **"Yapay zekâ üretimi"**; puanlar 81,5 ve 94,0 |
| e | **"Yapay · Gemini (model kaçırıyor)"** örneğini seçip **"Analiz et"**e basın. | Yeşil **"Gerçek fotoğraf"**, puan 2,4: bu bir hata, sınırı gösteriyor |
| f | Sonuç kartının altındaki küçük notu gösterin. | "“Gerçek” sonucu kanıt değildir: kilitli test 4'te yeni Gemini/ChatGPT görsellerinin yaklaşık yarısı da bu sonucu aldı." |
| g | *(isteğe bağlı)* Görsel alanını temizleyip (çarpı) kendi telefonunuzla çektiğiniz yeni bir fotoğrafı sürükleyin ve **"Analiz et"**e basın. iPhone HEIC fotoğrafı için **"iPhone fotoğrafı (HEIC) yükle"** düğmesini kullanın. | Çoğunlukla "Gerçek fotoğraf"; sonuç kanıt değildir |

> Şimdi demoyu deneyelim. Üstteki etiket modelin yüklendiğini gösteriyor; uygulama internet olmadan çalışıyor.
>
> Önce bir Google Pixel 9 Pro fotoğrafı seçip "Analiz et" düğmesine basıyoruz. Model "Gerçek fotoğraf" diyor, puan 100 üzerinden 1,4. Aşağıda modelin baktığı dokuz parçayı ve her parçanın puanını görüyoruz.
>
> Şimdi Midjourney 7 ile üretilmiş bir görsel deneyelim: "Yapay zekâ üretimi", puan 81,5. GPT Image ile üretilmiş görselde de puan 94.
>
> Son olarak en yeni Gemini ile üretilmiş bir sınıf fotoğrafı yüklüyoruz. Model bunu yanlışlıkla "gerçek" sanıyor. Bunu bilerek gösteriyoruz: modelimiz en yeni Gemini görsellerinde sınırlı. Sonuç kartının altında da "gerçek sonucu kanıt değildir" notu var. Kilitli testin rakamlarını birazdan göstereceğiz.

### 6. Test sonuçları (3:00–3:40) · *Konuşmacı: İkra*

**Ekranda:** `video_sonuc_tablosu.png`. İsterseniz ardından sunumun 12. ve 13. slaytları.

> Son modeli, önceden kaydettiğimiz ve yalnızca bir kez çalıştırdığımız kilitli test 4'te ölçtük. Sette dört telefonla çekilmiş 117 gerçek fotoğraf ve aynı sahneler için ürettiğimiz 76 yeni Gemini ve ChatGPT görseli vardı.
>
> Model gerçek fotoğrafların yüzde 86,3'ünü doğru bildi, ama yapay görsellerin yalnızca yüzde 51,3'ünü yakaladı. Önceden koyduğumuz yüzde 90 ve yüzde 85 hedeflerine ulaşamadık. Önceki modelimizle aramızdaki fark da anlamlı değil.
>
> Bu sonuç alandaki yayımlanmış çalışmalarla uyumlu. 2026'da yayımlanan bir çalışmada 16 açık kaynak dedektör, en yeni ticari üreticilerde ortalama yalnızca yüzde 18 ile 30 arasında başarı gösterdi. Gemini'nin Nano-banana görsellerinde ortalama yüzde 44,6'da kaldı.

### 7. Kapanış (3:40–4:05) · *Konuşmacı: Zafer*

**Ekranda:** sunumun 15. slaytı ("Sonuç"), ardından yeniden `video_acilis.png`.

> Sınırlılıklarımız da var:
>
> - Test seti küçük ve yapayların çoğu Gemini'den geliyor.
> - Model kısmi düzenlemeleri bulmak için eğitilmedi.
>
> Projemizden çıkardığımız ders şu: kalibrasyonda yüzde 86 yakalayan bir model, telefonda üretilmiş yeni Gemini görsellerinde yarıya düşebiliyor. Bunu ancak önceden kaydedilmiş, bir kez çalıştırılan bir testle görebildik. Projemizin özgün değeri de bu titizlik.
>
> Dinlediğiniz için teşekkür ederiz.

## video_aciklamasi

> **Deepfake Görüntü Tespiti – GenAI** | İkra Aydoğan, Zeynep Aksu, Zafer Büyükyavuz
>
> Gerçek fotoğrafları yapay zekâ üretimi görsellerden ayıran CLIP tabanlı bir dedektör geliştirdik. Dedektörü önceden kaydedilmiş, tek seferlik kilitli testlerle dürüstçe ölçtük ve demosunu canlı olarak gösteriyoruz. Kilitli test 4'te gerçek fotoğrafların %86,3'ü doğru bilindi; yeni Gemini/ChatGPT görsellerinin %51,3'ü yakalandı.

## DEĞERLENDİRME KONTROL LİSTESİ

| Hocanın maddesi | Karşılayan bölüm | Durum |
|---|---|---|
| Projenin adı ve hazırlayanların isimleri | 1. Açılış (`video_acilis.png`; demo başlığında da var) | ✅ |
| Sesli anlatım | Bütün bölümler; metin yukarıda | ✅ (kayıtta okunacak) |
| Projenin nasıl çalıştığı | 3. Proje nasıl çalışıyor; 5c'de 9 parça görseli | ✅ |
| Kullanılan teknolojiler, yazılımlar ve kütüphaneler | 4. Kullanılan teknolojiler | ✅ |
| Çalışır gösterim | 5. Canlı demo (`demo_baslat.bat`, "Hazır" etiketi) | ✅ |
| Temel özellikler | 5a–5g: görsel yükleme, örnekler, "Analiz et" düğmesi, sonuç kartı, puan ve eşik ölçeği, 9 parça puanları, sonuç kartındaki not | ✅ |
| Özelliklerin denenmesi | 5b: gerçek → doğru; 5d: iki farklı üretici → yakalıyor; 5e: en yeni Gemini → sınır; 5g: kendi fotoğrafınız | ✅ |
| Test sonuçları | 6. Test sonuçları (`video_sonuc_tablosu.png`, kilitli test 4 ve yayımlanmış sonuçlarla kıyas) | ✅ |
| Problem ve amaç | 2. Problem ve amaç | ✅ |
| Sonuç, sınırlılık ve özgün değer | 7. Kapanış | ✅ |

**Not:** Teknolojiler bölümünde yalnızca projede gerçekten kullanılan kütüphaneler sayıldı. open_clip ve python-docx kullanılmadı: CLIP modeli timm ile yüklendi, Word belgeleri docx (JavaScript) ile üretildi ya da XML'i doğrudan düzenlendi.
