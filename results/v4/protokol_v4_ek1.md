# v4 protokolü, ek 1: kilitli test 3 öncesi ek (B modeli betimleyici olarak eklendi)

- **Tarih:** 2026-12-07.
- **Yazılma zamanı:** Kilitli test 3'te hiçbir model çalıştırılmadan önce yazıldı. SHA-256 özeti `protokol_v4_ek1.sha256` dosyasında.
- **Kapsam:** Bu ek `protokol_v4.md` §8'i yalnızca aşağıdaki maddelerle genişletir. Diğer her şey aynı kalır.

## 1. Birincil analiz (değişmedi)

- Model: **A `v4_l14_l4`** (`results/models/v4_v4_l14_l4_best.pt`).
- Kural: `v4_kural.json` dosyasındaki tek eşik **0,0814**, bantlar **0,126 / 0,164**. Puan eşiğe eşit ya da büyükse "yapay" sayılır.
  - Bant karşılıkları: puan < alt → gerçek; alt ≤ puan < üst → belirsiz; puan ≥ üst → yapay.
- Birincil ölçüt: A'nın tek eşikteki gerçek doğruluğu ve %95 Wilson aralığı.

## 2. Karşılaştırma: mevcut model (protokoldeki gibi)

- Model: `clipft_l14_l4` (`results/models/v3_clipft_l14_l4_best.pt`). İki kuralla raporlanır:
  - (i) Eşik **0,202**: kilitli test 2'nin resmi kuralı.
  - (ii) **ek4 kuralı**: tek eşik 0,455 ve bantlar 0,33 / 0,56.
- Eşli karşılaştırmalar (aynı 354 fotoğraf):
  - A ile mevcut (0,202),
  - A ile mevcut (0,455).
- Her eşli karşılaştırmada iki istatistik raporlanır:
  - kesin McNemar testi (iki yönlü, binom),
  - doğruluk farkı için %95 bootstrap aralığı: 2000 tekrar, tohum 0; her telefon modelinin içinde ayrı ayrı yeniden örnekleme.

## 3. Ek, yalnızca betimleyici: B modeli

- Model: **B `v4_l14_l4_tel2`** (`results/models/v4_v4_l14_l4_tel2_best.pt`).
- Kural: kendi kalibrasyon raporundaki eşik **0,212**, bantlar **0,249 / 0,498** (`deneme_v4_l14_l4_tel2.json`).
- **Gerekçe:** A'nın eşiği düşük ve bandı dar. Kilitli test 2'de düşük eşik yeni telefonlara taşınmamıştı. B'nin eşiği daha yüksek; bu durumun yeni telefonlarda nasıl davrandığını görmek bilgi verir.
- **Sınır:** Bu karşılaştırmayla hiçbir model seçimi yapılmaz. B için McNemar (A ile) ve bootstrap yalnızca betimleyici olarak raporlanır.

## 4. Çalıştırma

- Tek betik: `src/v4_kilitli3_test.py`. Üç model aynı çalıştırmada, her biri bir kez çalışır.
- **Başlamadan önce:**
  - `protokol_v4.md` ve bu ekin özetleri doğrulanır.
  - `kilitli3_BASLADI.json` dosyası varsa betik durur.
  - `data/raw/arkadas_seti` altındaki 354 dosyanın SHA-256 özeti `kilitli3_sabitleme.json` ile doğrulanır.
  - Ardından işaret dosyası yazılır.
- **Ön işlem:** kalibrasyonla aynı.
  - EXIF yönü düzeltilir; kısa kenar ≤ 768 (LANCZOS) ve JPEG 97 ile önbellek eşdeğeri üretilir.
  - Sonra kısa kenar 448 ve JPEG 90 uygulanır, 3×3 parçaya bölünür; puan parça ortalamasıdır.
  - HEIC dosyaları pillow-heif ile açılır; MPO dosyalarında ilk kare kullanılır.
- **Ön işlem tutarlılık kontrolü (kilitli veri kullanılmaz):** Testten önce, rastgele 8 kalibrasyon görselinde betiğin puanları kalibrasyon puanlarıyla karşılaştırılır. Mutlak fark > 0,02 olursa test başlatılmaz.

## 5. Raporlananlar

- **Çıktılar:** `kilitli3_sonuc.json`, `kilitli3_sonuc.md`, `kilitli3_puanlar.csv`, `kilitli3_puan_dagilimi.png`.
- **Her model ve kural için:**
  - gerçek doğruluğu ve %95 Wilson aralığı,
  - bant dağılımı (gerçek / belirsiz / yapay), sayı ve oran olarak.
- **Telefon tablosu** (iPhone 17 / Xiaomi 2312DRA50G = Redmi Note 13 Pro 5G / Redmi Note 8): n, her kuralın gerçek doğruluğu ve Wilson aralığı, bant dağılımı, ortanca puan.
- **Klasör tablosu:** kök, `ikinci100`, `proje_foto`, `üçüncü51`.
- **Biçim tablosu:** HEIC / MPO / JPEG.
- **MP dilimleri:** < 10, 10–20, ≥ 20.
- **Eşli karşılaştırmalar:** §2 ve §3'tekiler.
- **Puan dağılımı grafiği:** üç modelin puanları, telefona göre renklendirilmiş, logit ekseninde; eşikler ve bantlar işaretli.
- AUC ve dengeli doğruluk hesaplanmaz: set yalnızca gerçek fotoğraflardan oluşuyor.

## 6. Yorum kuralı

- Test sonucu görüldükten sonra hiçbir eşik, bant veya model değiştirilmez.
- Demo, protokol gereği seçilen A modeline ve `v4_kural.json` dosyasına geçirilir. Uyarı metinleri kilitli test 2 ve 3'ün gerçek rakamlarıyla yazılır.
- Kilitli test 2'nin resmi sonucu değişmez: `clipft_l14_l4`, eşik 0,202, dengeli doğruluk 0,567.
