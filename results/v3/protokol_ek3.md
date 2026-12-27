# 3. aşama protokol eki 3 — kilitli test 2 analiz planı (test öncesi ön kayıt)

Tarih: 2026-12-04. Kilitli test 2'de bu ek yazılıp hash'i `protokol.sha256` dosyasına eklenmeden önce hiçbir model çalıştırılmadı.
Önceki protokol (`protokol.md`, ek 1 ve ek 2) değişmiyor. Bu ek yalnızca analizi ayrıntılandırıyor.

## 1. Veri

- **Gerçek:** `data/raw/kilitli2/gercek`, 52 dosya. 2026-12-02'de `kilitli2_gercek_sabitleme.json` ile sabitlendi.
  - Telefonlar: Xiaomi 2303CRA44A (47 fotoğraf) ve 23117RA68G (5 fotoğraf).
- **Yapay:** `data/raw/kilitli2/yapay`, 52 Gemini görseli. Dosya başına SHA-256 ile `kilitli2_yapay_sabitleme.json` dosyasında sabitlendi.
  - Her yapay görsel, `gemini_istekleri.md` dosyasındaki bir istekle bir gerçek fotoğrafın eşi olarak üretildi.
  - Eşleşme `kilitli2_eslesme.csv` dosyasında.
- **Ön kontrol:** `src/v3_kilitli2_kontrol.py` ile yapıldı; model çalıştırmıyor. Rapor `kilitli2_yapay_kontrol.md` dosyasında. Kontrol edilenler:
  - eksik ya da fazla dosya, tekrar kullanılan dosya,
  - istekle yön uyumu,
  - SHA-256 ile algısal hash (dHash, pHash) kopyaları; yapay–gerçek çakışmaları ve önceki verilerle çakışmalar,
  - EXIF, C2PA ve `inputTo` kayıtları.
  - Sonuç: temiz.

### Değiştirilen 5 dosya

İlk kontrolde 4, 10, 14, 15 ve 19 numaralı görsellerin C2PA kaydında `inputTo` ilişkisiyle girdi görseli vardı (4 numarada 4, diğerlerinde 2'şer JPEG girdi). Bu, görsellerin Gemini'ye verilen başka görsellerle üretildiği anlamına gelir. Kural gereği test çalıştırılmadı.

Kullanıcı bu beş görseli bilgisayarda yeniden üretti: her biri yeni bir Gemini sohbetinde, hiçbir görsel yüklenmeden üretildi ve indirme düğmesiyle indirildi. Eski dosyalar silindi.

| # | eski dosya (silindi) | yeni dosya |
|---|---|---|
| 4 | Gemini_Generated_Image_fsbq1afsbq1afsbq.jpg | Gemini_Generated_Image_i6a26ki6a26ki6a2.jpg |
| 10 | Gemini_Generated_Image_8y3o98y3o98y3o98.jpg | Gemini_Generated_Image_lykc19lykc19lykc.jpg |
| 14 | Gemini_Generated_Image_lm6dmolm6dmolm6d.jpg | Gemini_Generated_Image_bgk7phbgk7phbgk7.jpg |
| 15 | Gemini_Generated_Image_w2ft3cw2ft3cw2ft.jpg | Gemini_Generated_Image_4fbnvs4fbnvs4fbn.jpg |
| 19 | Gemini_Generated_Image_utdhfautdhfautdh.jpg | Gemini_Generated_Image_e7612ie7612ie761.jpg |

- Kullanıcı CSV'yi güncellemeyi unutmuştu. Yeni dosyalar istek numaralarıyla içerik, yön ve indirme saati sırasına bakılarak eşleştirildi; kullanıcı bu eşleştirmeyi 2026-12-04'te onayladı.
- Eski CSV `kilitli2_eslesme_eski_inputTo.csv` dosyasında saklanıyor.
- Yeni dosyalarda `inputTo` yok. Hepsinde C2PA var, EXIF yok; hepsi yaklaşık 4 MP ve Gemini tarafından büyütülmüş.

### Boyut bulgusu

- Yaklaşık 4 MP yapay görsellerin hepsinin (2400x1792, 1792x2400, 2048x2048) C2PA kaydında "Resized by Google Generative AI" eylemi var.
- Yaklaşık 1 MP görsellerin hiçbirinde (1200x896, 896x1200) bu eylem yok.
- Boyut kayıt yolundan bağımsız. İki kayıt yolunda da iki boyut görülüyor, ama oranlar farklı:
  - bilgisayar: 25 tane ~4 MP, 1 tane ~1 MP,
  - telefon: 6 tane ~4 MP, 20 tane ~1 MP.
- EXIF yalnızca telefon uygulamasıyla kaydedilenlerde var (26/26; yazılım alanı "Picasa", kamera bilgisi yok). Bilgisayar indirmelerinde EXIF yok (26/26).
- Gerçek fotoğrafların boyutları:
  - 4000x3000 veya 3000x4000: 45,
  - 3264x2448: 2,
  - 3072x3072: 1,
  - 12288x16320 veya 16320x12288: 4.
- Bütün gerçekler 8–200 MP; bütün yapaylar 1–4 MP. Bu yüzden ham çözünürlük sınıfı tam ayırır.
  - Model değerlendirmede her görseli sınıftan bağımsız olarak aynı işlemden geçirir: önbellek kısa kenarı 768 ve JPEG 97, sonra kısa kenar 448 ve JPEG 90, sonra 9 parça.
  - Yine de kaynak boyutun etkisi tamamen silinmiş sayılmaz. Bu risk aşağıdaki tablolarda görünür kılınır.

## 2. Birincil analiz (değişmiyor)

- **Model:** `results/models/v3_clipft_l14_l4_best.pt`. Değerlendirme kalibrasyondakiyle aynı (`src.v3_kontrol.make_scorer`). Fotoğraf EXIF yönüne göre döndürülür, sonra kısa kenar 768 ve JPEG 97, sonra kısa kenar 448 ve JPEG 90 uygulanır; 3x3 = 9 parçanın yapay olasılığının ortalaması alınır.
- **Eşik:** 0.20197141662240028 (≈ 0.202), kalibrasyonda dengeli doğruluğu en yüksek yapan eşik. Puan bu eşiğe eşit ya da üstündeyse "yapay".
- **Ölçütler:**
  - Dengeli doğruluk = (gerçek-doğru oranı + yapay yakalama oranı) / 2.
  - AUC (yapay puanı ile gerçek–yapay ayrımı).
  - Gerçek-doğru ve yapay yakalama oranları ile %95 Wilson aralıkları.
  - Dengeli doğruluk ve AUC için %95 bootstrap aralıkları: sınıf içinde yeniden örnekleme, 2000 tekrar, tohum 0.
  - Karışıklık matrisi.
  - Yanlış sınıflanan dosyaların puanlı listesi.
- Model ve eşik test sonucuna göre değiştirilmez. Test bir kez çalıştırılır. `kilitli2_BASLADI.json` dosyası varsa test başlamış demektir; yeniden çalıştırılmaz.

## 3. Ek betimleyici alt grup analizleri (hipotez testi değil, seçim yok)

- **(a) Kayıt yolu (yapaylar):**
  - Bilgisayar indirmesi (EXIF yok) ve telefon uygulaması kaydı (EXIF var), EXIF ile doğrulanmış.
  - Her grup için yakalama oranı, Wilson aralığı, ortanca puan ve tüm gerçeklere karşı AUC.
- **(b) Çözünürlük grubu (yapaylar):**
  - ~1 MP (Gemini büyütmesi yok) ve ~4 MP (Gemini büyütmesi var).
  - Ölçütler (a) ile aynı.
  - Ayrıca kayıt yolu × çözünürlük çapraz tablosu.
- **Gerçekler için aynı tabloda:** boyut grubu ve telefon modeli bazında gerçek-doğru oranı ile ortanca puan. Gerçek ve yapay boyutları yan yana gösterilir; boyut kısayolu riski böylece görünür.
- Eşleşmiş çiftler (52 çift) için yapay puanının eşinin puanından büyük olduğu çiftlerin oranı: betimleyici.

## 4. Sınırlamalar (sonuçtan önce yazıldı)

- **Tek etkinlik:** Gerçeklerin hepsi tek bir etkinlikten, aynı gün, iki Xiaomi telefonla çekildi. Ortam, ışık ve kişiler ortak; birkaç fotoğraf seri çekim çifti. Etkin örnek sayısı 52'den küçüktür; Wilson ve bootstrap aralıkları belirsizliği olduğundan dar gösterebilir.
- **Tek üretici:** Yapaylar tek bir üreticiden (Gemini) ve tek bir istek listesinden geliyor. Sonuç diğer üreticilere genellenemez.
- **Küçük alt gruplar:** Alt grup sayıları küçük (1 MP: 21, 4 MP: 31; bilgisayar: 26, telefon: 26). Kayıt yolu ile çözünürlük birbirine güçlü bağlı (bilgisayar indirmelerinin 25/26'sı 4 MP), bu yüzden iki etki ayrılamaz.
- **Eşleşme sırası:** 19/20 eşleşme sırası belirsiz (iki gerçek fotoğraf 1 saniye arayla neredeyse aynı). 20 ve 27 numaralı eşlerin içerik uyumu zayıf. Bu durum birincil ölçütleri etkilemez, yalnızca eşleşmiş çift analizini etkiler.
- **Boyut kısayolu:** Bütün gerçekler 8 MP ve üstünde, bütün yapaylar 4 MP ve altında. Önişlem sınıftan bağımsız olsa da kaynak çözünürlüğün etkisi dışlanamaz.
- **Kalibrasyondaki zayıflık:** Kalibrasyondaki Gemini/ChatGPT yakalama oranı 0,71 idi (24 görsel). Bu test, o zayıflığın yeni Gemini görsellerinde sürüp sürmediğini gösterecek.
