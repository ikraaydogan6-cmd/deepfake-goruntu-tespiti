# Kilitli test 2 — sonuç (tek seferlik, protokol_ek3.md)

- **Çalıştırma:** 2026-12-04T20:37:55. Model `clipft_l14_l4`, model SHA-256 `57b6e0b4015918fe…`, eşik 0.202 (≥ eşik → yapay). Test bir kez çalıştırıldı; model ve eşik değiştirilmedi.
- **Veri:** 52 gerçek (2 Xiaomi telefon, tek etkinlik) ve 52 Gemini görseli.

## Birincil sonuç

| ölçüt | değer | %95 aralık |
|---|---|---|
| Dengeli doğruluk | **0.567** | [0.529, 0.615] (bootstrap) |
| Gerçek-doğru oranı | 0.135 | [0.067, 0.253] (Wilson) |
| Yapay yakalama oranı | 1.000 | [0.931, 1.000] (Wilson) |
| AUC | 0.937 | [0.889, 0.974] (bootstrap) |

## Karışıklık matrisi

| gerçek \ tahmin | gerçek | yapay |
|---|---|---|
| gerçek | 7 | 45 |
| yapay | 0 | 52 |

## Alt gruplar (betimleyici)

Yapaylarda "doğru" = yakalanan, gerçeklerde "doğru" = gerçek dendi. AUC, alt gruptaki yapayların bütün gerçeklere karşı AUC'sidir.

| alt grup | n | doğru | oran | Wilson %95 | ortanca puan | AUC |
|---|---|---|---|---|---|---|
| Yapay, kayıt yolu: bilgisayar (EXIF yok) | 26 | 26 | 1.000 | [0.871, 1.000] | 0.751 | 0.936 |
| Yapay, kayıt yolu: telefon (EXIF) | 26 | 26 | 1.000 | [0.871, 1.000] | 0.729 | 0.937 |
| Yapay, çözünürlük: ~1 MP | 21 | 21 | 1.000 | [0.845, 1.000] | 0.729 | 0.920 |
| Yapay, çözünürlük: ~4 MP | 31 | 31 | 1.000 | [0.890, 1.000] | 0.739 | 0.948 |
| Yapay, kayıt yolu × çözünürlük: bilgisayar (EXIF yok) / ~1 MP | 1 | 1 | 1.000 | [0.207, 1.000] | 0.283 | 0.404 |
| Yapay, kayıt yolu × çözünürlük: bilgisayar (EXIF yok) / ~4 MP | 25 | 25 | 1.000 | [0.867, 1.000] | 0.763 | 0.958 |
| Yapay, kayıt yolu × çözünürlük: telefon (EXIF) / ~1 MP | 20 | 20 | 1.000 | [0.839, 1.000] | 0.735 | 0.946 |
| Yapay, kayıt yolu × çözünürlük: telefon (EXIF) / ~4 MP | 6 | 6 | 1.000 | [0.610, 1.000] | 0.679 | 0.907 |
| Gerçek, boyut: 16320x12288 (yön birleşik) | 4 | 0 | 0.000 | [0.000, 0.490] | 0.278 | — |
| Gerçek, boyut: 3072x3072 (yön birleşik) | 1 | 0 | 0.000 | [0.000, 0.793] | 0.243 | — |
| Gerçek, boyut: 3264x2448 (yön birleşik) | 2 | 2 | 1.000 | [0.342, 1.000] | 0.080 | — |
| Gerçek, boyut: 4000x3000 (yön birleşik) | 45 | 5 | 0.111 | [0.048, 0.235] | 0.328 | — |
| Gerçek, telefon: 2303CRA44A | 47 | 7 | 0.149 | [0.074, 0.277] | 0.320 | — |
| Gerçek, telefon: 23117RA68G | 5 | 0 | 0.000 | [0.000, 0.434] | 0.243 | — |

Eşleşmiş çiftler: 52 çiftin 96.2% kadarında yapayın puanı gerçek eşininkinden yüksek.

## Yanlış sınıflanan dosyalar

| dosya | sınıf | # | puan | boyut | kayıt yolu | çözünürlük |
|---|---|---|---|---|---|---|
| `IMG_20261101_142722.jpg` | gercek | 41 | 0.211 | 3000x4000 | — | — |
| `IMG_20261101_142828.jpg` | gercek | 43 | 0.215 | 12288x16320 | — | — |
| `IMG_20261101_114248.jpg` | gercek | 2 | 0.216 | 4000x3000 | — | — |
| `IMG_20261101_114707.jpg` | gercek | 5 | 0.218 | 4000x3000 | — | — |
| `IMG_20261101_143100.jpg` | gercek | 46 | 0.220 | 3000x4000 | — | — |
| `IMG_20261101_130017.jpg` | gercek | 28 | 0.225 | 3000x4000 | — | — |
| `IMG_20261101_144116.jpg` | gercek | 52 | 0.243 | 3072x3072 | — | — |
| `IMG_20261101_143156.jpg` | gercek | 49 | 0.243 | 16320x12288 | — | — |
| `IMG_20261101_125558.jpg` | gercek | 15 | 0.244 | 3000x4000 | — | — |
| `IMG_20261101_142806.jpg` | gercek | 42 | 0.254 | 4000x3000 | — | — |
| `IMG_20261101_130018.jpg` | gercek | 29 | 0.259 | 3000x4000 | — | — |
| `IMG_20261101_114611.jpg` | gercek | 3 | 0.264 | 4000x3000 | — | — |
| `IMG_20261101_125934.jpg` | gercek | 26 | 0.270 | 4000x3000 | — | — |
| `IMG_20261101_130132.jpg` | gercek | 34 | 0.271 | 3000x4000 | — | — |
| `IMG_20261101_125938.jpg` | gercek | 27 | 0.287 | 4000x3000 | — | — |
| `IMG_20261101_143127.jpg` | gercek | 47 | 0.288 | 4000x3000 | — | — |
| `IMG_20261101_143213.jpg` | gercek | 51 | 0.288 | 4000x3000 | — | — |
| `IMG_20261101_143128.jpg` | gercek | 48 | 0.301 | 4000x3000 | — | — |
| `IMG_20261101_125718.jpg` | gercek | 19 | 0.310 | 3000x4000 | — | — |
| `IMG_20261101_142831.jpg` | gercek | 44 | 0.313 | 12288x16320 | — | — |
| `IMG_20261101_130050.jpg` | gercek | 30 | 0.320 | 4000x3000 | — | — |
| `IMG_20261101_114704.jpg` | gercek | 4 | 0.328 | 4000x3000 | — | — |
| `IMG_20261101_143207.jpg` | gercek | 50 | 0.332 | 16320x12288 | — | — |
| `IMG_20261101_125519.jpg` | gercek | 13 | 0.338 | 3000x4000 | — | — |
| `IMG_20261101_115353.jpg` | gercek | 9 | 0.346 | 4000x3000 | — | — |
| `IMG_20261101_130105.jpg` | gercek | 32 | 0.355 | 4000x3000 | — | — |
| `IMG_20261101_125739.jpg` | gercek | 22 | 0.356 | 3000x4000 | — | — |
| `IMG_20261101_130055.jpg` | gercek | 31 | 0.376 | 3000x4000 | — | — |
| `IMG_20261101_124634.jpg` | gercek | 11 | 0.397 | 4000x3000 | — | — |
| `IMG_20261101_125625.jpg` | gercek | 17 | 0.408 | 4000x3000 | — | — |
| `IMG_20261101_125830.jpg` | gercek | 24 | 0.443 | 4000x3000 | — | — |
| `IMG_20261101_125618.jpg` | gercek | 16 | 0.450 | 4000x3000 | — | — |
| `IMG_20261101_140915.jpg` | gercek | 40 | 0.451 | 4000x3000 | — | — |
| `IMG_20261101_130108.jpg` | gercek | 33 | 0.477 | 4000x3000 | — | — |
| `IMG_20261101_125732.jpg` | gercek | 21 | 0.480 | 3000x4000 | — | — |
| `IMG_20261101_124616.jpg` | gercek | 10 | 0.496 | 3000x4000 | — | — |
| `IMG_20261101_130444.jpg` | gercek | 37 | 0.507 | 4000x3000 | — | — |
| `IMG_20261101_125505.jpg` | gercek | 12 | 0.512 | 3000x4000 | — | — |
| `IMG_20261101_130242.jpg` | gercek | 36 | 0.512 | 4000x3000 | — | — |
| `IMG_20261101_130445.jpg` | gercek | 38 | 0.520 | 4000x3000 | — | — |
| `IMG_20261101_140912.jpg` | gercek | 39 | 0.535 | 4000x3000 | — | — |
| `IMG_20261101_130144.jpg` | gercek | 35 | 0.553 | 4000x3000 | — | — |
| `IMG_20261101_125639.jpg` | gercek | 18 | 0.558 | 4000x3000 | — | — |
| `IMG_20261101_125752.jpg` | gercek | 23 | 0.565 | 4000x3000 | — | — |
| `IMG_20261101_125844.jpg` | gercek | 25 | 0.649 | 4000x3000 | — | — |

## Sınırlamalar

Bkz. protokol_ek3.md §4: tek etkinlik ve iki telefon (etkin örnek < 52, aralıklar iyimser), tek üretici, küçük ve birbirine bağlı alt gruplar, 19/20 eşleşme belirsizliği, boyut kısayolu riski (bütün gerçekler ≥ 8 MP, bütün yapaylar ≤ 4 MP).
