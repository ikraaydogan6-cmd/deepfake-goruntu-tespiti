# 3. aşama protokolü (eğitimden önce yazıldı, 2026-12-02)

**Amaç:** gerçek telefon fotoğraflarına "yapay" deme oranını belirgin şekilde düşürmek, yapay görselleri yakalamaya devam etmek.

## Kullanılmayacak veriler
- **İlk kilitli set** (`data/raw/kilitli`, 2. aşamada bir kez kullanıldı) ve **kilitli test 2** (`data/raw/kilitli2`):
  hiçbir eğitimde, ayarda, eşik ya da model seçiminde kullanılmaz. Kilitli test 2 en sonda, seçilen model ve eşikle bir kez çalıştırılır.
- Kilitli test 2'nin telefon modelleri (Xiaomi 2303CRA44A, 23117RA68G; olası adları Redmi Note 12S, Redmi Note 13 Pro)
  indirilen eğitim/kalibrasyon fotoğraflarından çıkarılır.
- GenImage 2. aşamada test setiydi; 3. aşamada da yalnızca tanımlayıcı (ek) değerlendirme olarak kullanılır, seçime girmez.

## Veri bölmeleri (model çıktısına bakılmadan, yalnızca dosya bilgileriyle)
- **Eğitim, gerçek:** OpenFake (yerel) train gerçekleri + Wikimedia Commons telefon fotoğrafları (eğitim cihazları)
  + gerekirse OpenFake (Hugging Face) gerçek fotoğrafları.
- **Eğitim, yapay:** OpenFake (yerel) train yapayları + gerekirse OpenFake (Hugging Face) yeni üretici görselleri.
- **Kalibrasyon (model, epoch, eşik seçimi yalnızca burada):**
  - gerçek telefon: Wikimedia'dan **cihaz bazında ayrılmış** telefonlar (cihaz adının SHA-256 özetine göre ~%25'i;
    bu cihazların hiçbir fotoğrafı eğitime girmez) + eski telefon seti gerçekleri (Samsung Galaxy A17, 54; eğitime girmez);
  - yapay: eski telefon setinin Gemini (23) + ChatGPT (1) görselleri, OpenFake (yerel) val yapayları ve indirilirse
    yeni üretici görsellerinin ayrılmış kısmı. DALL·E 3 (270-351 px kopyalar) yalnızca ayrı satır olarak raporlanır.
- OpenFake (yerel) val gerçekleri de kalibrasyonda ayrı grup olarak raporlanır (web fotoğrafları).

## Sınıftan bağımsız ön işlem (her deneyde)
- Önbellek: her görsel (sınıfa bakmadan) EXIF yönüne çevrilir, kısa kenarı 768'den büyükse 768'e küçültülür
  (Lanczos), JPEG kalite 97 ile kaydedilir. Büyütme yok.
- Eğitim: kısa kenar hedefi S ~ U(336, 512), yalnızca küçültme; ardından JPEG kalite ~ U(70, 96) (her görsele),
  rastgele 224 px kırpma ve yatay çevirme. Kısa kenarı 512'den küçük görseller eğitime alınmaz (her görsel küçültülür).
- Değerlendirme: kısa kenar 448'e küçültülür, JPEG kalite 90, 3×3 düzende 9 parça (224 px), skor = 9 olasılığın ortalaması.
  CLIP gibi bütün görsele bakan modellerde: aynı 448 + JPEG 90 adımından sonra modelin kendi girdi boyutuna küçültme.
- **Boyut analizi (her deney):** (a) yalnızca özgün genişlik/yükseklikle sınıflandırıcı (veride ipucu ne kadar güçlü),
  (b) kalibrasyonda skor ile özgün kısa kenar arasındaki sınıf içi Spearman ilişkisi, (c) telefon gerçeklerinde
  megapiksele göre yanlış "yapay" oranı.

## Seçim ölçütü (kalibrasyon)
1. Eşik: kalibrasyon **telefon gerçeklerinde** yanlış "yapay" oranı %10 olacak şekilde (90. yüzdelik).
   Tahmin iyimser olmasın diye cihaz gruplarında 2 katlı çapraz uygulama da raporlanır (bir yarıdan eşik, öbüründe ölçüm).
2. Birincil ölçüt: bu eşikte yapay yakalama oranlarının ortalaması (Gemini 23 + ChatGPT 1; OpenFake val yapay;
   varsa yeni üretici kalibrasyon yapayları — her grup eşit ağırlık).
3. Eşitlik/yakınlık durumunda (fark < 2 puan): telefon gerçekleri ile tüm yapaylar arasındaki AUC'si yüksek ve
   boyut analizi daha temiz olan, sonra daha basit model.
4. Epoch seçimi de yalnızca bu ölçütle yapılır.

## Kayıt
Her deneme `results/v3/denemeler.md` dosyasına (ne denendi, kalibrasyon sonucu) ve `results/v3/deneme_<ad>.json` dosyasına yazılır.
Kilitli test 2 sonuçları ne olursa olsun raporlanır; sonradan model ve eşik değiştirilmez.
