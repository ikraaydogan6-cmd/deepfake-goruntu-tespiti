# Protokol eki 1 (2026-12-03, hiçbir eğitimden ve model çıktısından önce)

Ana protokol (`protokol.md`, SHA-256 0ad6ab20…583d) değiştirilmedi; aşağıdakiler ek/değişikliktir.

## Neden
Wikimedia Commons `upload.wikimedia.org`, orijinal dosyalara ve küçük boylara bu bağlantıdan HTTP 429 (Retry-After 600)
verdi; 2.174 seçili fotoğraftan yalnızca 10'u indi. Küçük boylar (1920 px) ayrıca ağır yeniden sıkıştırma taşıyor
(niceleme ort. ~15; telefon orijinallerinde ~5), bu yalnızca gerçek sınıfa ait bir iz olurdu; kullanılmadı.

## Yeni gerçek kaynaklar
- **Google HDR+ Burst Photography Dataset** (CC BY-SA 4.0): sabit tohumla 1.600 çekimin `final.jpg` çıktısı (Nexus 5/6/5X/6P,
  Pixel, Pixel XL; ~12 MP, JPEG 95; Google HDR+ hattıyla masaüstünde yeniden işlenmiş). Kalibrasyon/eğitim ayrımı
  **cihaz (EXIF kod adı) bazında**, protokoldeki aynı özet kuralıyla (`device_split`). Hiçbir cihaz kilitli setlerde yok.
- **OpenFake (Hugging Face, CC BY-NC 4.0)**: sabit tohumla 60 validation + 25 test satır grubu. Gerçek: Pexels ve DOCCI
  (kısa kenar ≥ 512) → eğitim; LAION ve ImageNet alınmaz. Yapay: validation (eğitimde görülen üreticiler) → eğitim;
  test (eğitimde olmayan üreticiler: nano-banana-pro, gpt-image-1.5/2, midjourney-7, flux.2-klein, z-image vb.) →
  kalibrasyon, tek bir "hf_cal_fake" grubu olarak (protokoldeki "yeni üretici kalibrasyon yapayları").
- İndirilebilen az sayıdaki Wikimedia orijinali de cihaz kuralıyla eklenir (lisans listesi `wikimedia_lisans.csv`).

## Kalibrasyon telefon gerçekleri (eşik bunlardan)
Galaxy A17 (54, orijinal) + HDR+ kalibrasyon cihaz(lar)ı + varsa Wikimedia kalibrasyon cihazları. HDR+ tek üreticinin
(Google) hattı olduğundan, eşik ve birincil ölçüt ayrıca **yalnızca Galaxy A17** üzerinde de raporlanır (seçimi değiştirmez).
Bir cihazın baskın olmaması için eşik hesabında her cihaz grubuna eşit toplam ağırlık verilir.

## Ek sınıftan bağımsız işlem
Eğitimde, rastgele küçültmeden önce p = 0,5 ile her görsele (sınıfa bakmadan) JPEG kalite ~ U(60, 95) ön sıkıştırma
uygulanır: kaynaklar arasındaki önceki sıkıştırma farkları (PNG yapaylar / JPEG gerçekler) ipucu olmasın diye.
Değerlendirme ön işlemi değişmez.

## Ek kontrol
Seçilen modelde: Galaxy A17 orijinalleri ile aynı fotoğrafların PNG→JPEG/yeniden sıkıştırılmış ve küçültülmüş
kopyaları arasındaki skor farkı (sıkıştırma/boyut duyarlılığı), boyut analizine ek olarak raporlanır.
