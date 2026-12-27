# protokol_v5 ek 1: takvimin kaldırılması, bütün adaylar ve kilitli 2 Gemini görselleri

- **Yazılış:** 8 Aralık 2026, ~19:00.
- **Neden yazıldı:** Kullanıcı talimatı. Bilgisayar 18:14'te kapanıp yeniden başladıktan sonra verildi.
- **O andaki durum:**
  - `v5_base` (aday 1) eğitimi 18:39'da başlamış ve sürüyordu.
  - Hiçbir aday sonucu görülmemişti.
- **Hash:** Bu ek, SHA-256 ile `protokol_v5_ek1.sha256` dosyasında sabitlenir. Kuyruk her başlangıçta hem `protokol_v5.md` hem bu ek için özeti doğrular.
- **Öncelik:** Bu ekle çelişen yerlerde `protokol_v5.md` yerine bu ek geçerlidir. Diğer bütün kurallar aynen sürer.

## 1. Takvim kaldırıldı; bütün adaylar yapılır

- Bütün sabit tarihler iptal edildi:
  - 10 Aralık 22:00 model ve kural dondurması (§1, §7);
  - aday 6–7 için "10 Aralık 12:00'ye kadar bitirilebilecekse" koşulu ve 336 giriş için "9 Aralık 18:00" koşulu (§6).
- **Kalan tek tarih:** 8 Aralık veri dondurması. 11:18'de yapıldı; veri artık değişmez, tek istisnası §2.
- **§6'daki bütün adaylar koşulsuz ve arka arkaya çalışır.** GPU adaylar arasında boş beklemez.

| sıra | aday | tarif |
|---|---|---|
| 1 | `v5_base` | v4 A tarifi + yeni veri + düşük çözünürlük zinciri (p = 0,3) |
| 2 | `v5_b8` | son 8 blok + katman bazlı lr düşüşü 0,85 |
| 3 | `v5_b8_ema` | 8 blok, lr 1,5e-5, 8 epoch, EMA 0,999, wd 0,1 |
| 4 | `<1–3'ün en iyisi>_w` | ağırlıklandırma: günümüz telefonu gerçek ×3, güncel üretici ×2 |
| 5 | `<1–4'ün en iyisi>_s1`, `_s2` + `E3_<en iyisi>` | iki tohum + üç modelin puan ortalaması |
| 7 | `<1–4'ün en iyisi>_nolr` | düşük çözünürlük artırması kapalı (ablasyon; seçime girer) |
| 6 | `<1–4'ün en iyisi>_r336` | giriş 336 |

- **"En iyisi" tanımı:** Kalibrasyon ana ölçütüyle belirlenir (§5), §2'deki 52 görsel dahil.
- **336 giriş ayrıntıları:**
  - CLIP ViT-L/14 336 (`vit_large_patch14_clip_336.openai`).
  - Bütün uzunluklar 1,5 kat: eğitimde kısa kenar U(504, 768) ve 336 kırpma; değerlendirmede kısa kenar 672 + JPEG 90 ve 3×3 336 parça. Bu, §6'daki tanımla aynıdır.
  - Önbellek değişmez (kısa kenar ≤ 768). Sınıftan bağımsız artırmalar aynıdır.
  - GPU 8 GB olduğu için gradyan kontrol noktası kullanılır. Önce 30 adımlık bir bellek denemesi yapılır. Yığın 24×2, 16×3, 12×4 sırasıyla denenir; etkin yığın 48 korunur.
  - Değerlendirme, boyut kontrolü, demo ve kilitli test betikleri aynı ayarı `deneme_<ad>.json` içindeki `args.res` değerinden okur (`src/v5_coz.py`).
- **Seçim kuralı (§7) değişmedi.** Bütün adaylar bittikten sonra seçim bir kez yapılır; model ve kural ancak o zaman dondurulur (`v5_kural.json`).
- **Kilitli test 4:** Model dondurulduktan sonra, kullanıcı fotoğrafları ve Gemini görsellerini getirdiğinde çalıştırılır (§9).
  - Testten önce yazılacak ek bundan sonra `protokol_v5_ek2.md` adını taşır. §9.1'de "ek1" olarak anılan dosya budur.
- **Donanım kuralları (§8) aynen sürer:** sıcaklık koruması, yığın küçültme, kontrol noktaları. Bilgisayar kapanırsa ya da uykuya girerse kuyruk kaldığı yerden sürer.

## 2. Kilitli test 2'nin 52 Gemini görseli kalibrasyona eklendi

- **Durum:** Bu 52 görsel artık kullanılmış testtir (kullanıcı kararı).
- **Yalnızca kalibrasyona eklendi, eğitime girmez.**
  - Grup `kilitli2_gemini`; v5_eval'de ayrı bir Gemini/ChatGPT (GC) birimi: `kilitli2_telefon_gemini`.
  - Telefon kaydı biçiminde Gemini görselleri. Bazıları bilgisayara kaydedilmiş; hepsi Gemini çıktısı.
  - `telefon_kaydi_yakalama` altında `kilitli2_52` olarak ayrıca raporlanır.
- **Dosyalar:**
  - Liste ve SHA-256 değerleri `results/v3/kilitli2_yapay_sabitleme.json` dosyasından alındı; özetler doğrulandı.
  - Görseller önbelleğe alındı ve manifestin **sonuna** `split = cal` olarak eklendi.
  - Önceki manifestin yedeği: `results/v5/manifest_yedek_ek1_oncesi.csv`.
  - Kalibrasyon 7.284'ten 7.336 satıra çıktı. Eğitimde bu gruptan 0 satır var.
  - Çakışma kontrolünde `kilitli2/yapay` zaten kilitli karşılaştırma setindeydi; eğitim verisinde bu görsellere benzeyen dosyalar çıkarılmıştı.
- **Puanlama:**
  - `v5_base` eklemeden önce başlamıştı ve yeniden başlatılmadı.
  - Her aday bittiğinde 52 görsel, adayın en iyi ağırlıklarıyla aynı ön işlemle ayrıca puanlanır (`src/v5_kal_ek.py puanla`). Puanlar kalibrasyon dizisinin sonuna eklenir ve ana ölçüt, eşik ve bantlar bütün kalibrasyonda yeniden hesaplanır.
  - Önceki sonuç `kalibrasyon_k2gemini_oncesi` anahtarında saklanır.
  - Topluluk adayı, üyelerin genişletilmiş puanlarından hesaplanır.
  - v4 A ve mevcut model referansları da aynı biçimde yeniden puanlanır.
- **Bilinen fark:**
  - `v5_base`'in en iyi epoch'u 52 görsel olmadan seçildi.
  - Sonraki adayların epoch seçimi eğitim sırasında 52 görseli içerir.
  - Bütün adayların **seçimde kullanılan** ölçütü aynı kalibrasyon kümesiyle hesaplanır.
