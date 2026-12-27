# Deneylerin özet tablosu

`python -m src.report` ile kayıtlı sonuç dosyalarından üretildi; hiçbir model yeniden çalıştırılmadı.

## Bütün deneyler

CIFAKE testi ve OpenFake val: **doğruluk**. Diğer setler: **dengeli doğruluk**, parantezde **AUC**. Eşik 0,5. CIFAKE testinde sınıflar eşit olduğu için doğruluk = dengeli doğruluk. – : bu sette değerlendirilmedi.

| No | Aşama | Model | Eğitim verisi | CIFAKE testi | OpenFake val | OpenFake testi (aynı kaynak*) | GenImage (farklı kaynak) | Telefon: 54 gerçek + 23 Gemini | Kilitli test: 51 + 51 | Not |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | Basit CNN (32 px) | CIFAKE | %97,4 | – | – | – | – | – | Başlangıç modeli |
| 2 | 1 | EfficientNet-B0 (128 px) | CIFAKE | %98,1 | – | – | – | – | – | Önceden eğitilmiş |
| 3 | 1 | ResNet-18 (128 px) | CIFAKE | %98,5 | – | – | – | – | – | CIFAKE testinde en yüksek |
| 4 | 1 | ResNet-18 + renk artırma (128 px) | CIFAKE | %98,3 | – | %59,4 (0,62) | %55,5 (0,59) | %43,1 (0,47) | %44,1 (0,46) | İlk demo; kilitli testte ikincil analiz |
| 5 | 2 | ResNet-18 (256→224 px) | OpenFake | – | %85,0 | %85,1 (0,93) | %45,5 (0,49) | %52,1 (0,65) | – | Yüksek çözünürlüklü veriyle ilk model |
| 6 | 2 | CLIP ViT-B/16 linear probe | OpenFake | – | %85,4 | %86,6 (0,94) | %48,4 (0,50) | %70,7 (0,85) | %61,8 (0,69) | Kodlayıcı donmuş; kilitli testte ikincil analiz |
| 7 | 2 | Parça-512 ResNet-18 (9 parça) | OpenFake | – | %92,4 | %91,9 (0,98) | %52,0 (0,52) | %64,8 (0,71) | – | Kısa kenar 512; küçükler büyütüldü |
| 8 | 2 | **ResNet-18 + rastgele küçültme (9 parça) †** | OpenFake (kısa kenar ≥ 448 px) | – | %90,9 | %91,0 (0,97) | %57,7 (0,66) | %61,1 (0,95) | %58,8 (0,93) | Yalnızca val ve önceden yazılan kuralla seçildi; kilitli testte ana sonuç |

\* OpenFake, 5–8 numaralı modellerin eğitim kaynağıdır; 4 numaralı CIFAKE modeli için farklı kaynaktır.

† **Test sonuçlarını gördükten sonra yapılan deneme:** önceki modellerin OpenFake, GenImage ve telefon sonuçları görüldükten sonra tasarlandı; bu üç setteki sonuçları keşif amaçlıdır. Kilitli set eğitimde ve model seçiminde kullanılmadı; test planı önceden sabitlendi ve test bir kez çalıştırıldı.

Val, en iyi epoch'u (ResNet) ve C değerini (CLIP) seçmek için kullanıldı; val sayıları biraz iyimser olabilir. Telefon setinde DALL·E 3 ve ChatGPT görselleri ana sonuca dahil değildir.

## 1. aşama ayrıntısı (CIFAKE testi: 10.000 gerçek + 10.000 yapay)

| Model | Doğruluk | AUC | Gri tonlamalı görselde doğruluk | Fark (puan) |
|---|---|---|---|---|
| Basit CNN (32 px) | %97,4 | 0,9969 | %94,8 | -2,7 |
| EfficientNet-B0 (128 px) | %98,1 | 0,9980 | %94,4 | -3,7 |
| ResNet-18 (128 px) | %98,5 | 0,9985 | %93,7 | -4,8 |
| ResNet-18 + renk artırma (128 px) | %98,3 | 0,9985 | %97,4 | -0,9 |

## Model seçimi (yalnızca OpenFake val, 1.414 görsel)

| Model | Dengeli doğruluk | AUC |
|---|---|---|
| CLIP ViT-B/16 | %85,7 | 0,937 |
| **ResNet-18 + rastgele küçültme (seçildi)** | %90,9 | 0,968 |

Fark +5,1 puan (%95 GA +3,1 … +7,2). Kural eğitimden önce yazıldı, seçim yeni model test setlerinde çalıştırılmadan önce kaydedildi.

## Kilitli test (bir kez çalıştırıldı, 30 Kasım 2026)

| Model | Rol | Gerçek doğru | Gemini doğru | Dengeli doğruluk [%95 GA] | AUC [%95 GA] |
|---|---|---|---|---|---|
| ResNet-18 + rastgele küçültme | ANA SONUÇ | 9/51 | 51/51 | %58,8 [%53,9–%64,7] | 0,931 [0,882–0,971] |
| CLIP ViT-B/16 | önceden ilan edilmiş ikincil analiz | 19/51 | 44/51 | %61,8 [%53,9–%69,6] | 0,694 [0,606–0,779] |
| CIFAKE ResNet-18 | önceden ilan edilmiş ikincil analiz | 14/51 | 31/51 | %44,1 [%36,3–%52,0] | 0,459 [0,375–0,544] |

Dengeli doğrulukta ana modelin farkı: CIFAKE ResNet-18 modeline göre +14,7 puan (%95 GA 4,9 … 24,5); CLIP ViT-B/16 modeline göre −2,9 puan (%95 GA -11,8 … 6,9). CLIP ile farkın aralığı 0'ı içerir: hangisinin daha iyi olduğu söylenemez, eşit oldukları da söylenemez. İkincil analiz model seçimini değiştirmez.

## Tamamlanmayan denemeler (tabloya alınmadı)

- **Orijinal çözünürlüklü parça ResNet-18 (`_patch`):** 10 epoch'un 7'sinden sonra durduruldu (o ana kadarki en iyi val doğruluğu %93,35, eğitim çıktısından). Eğitim tamamlanmadığı için sonuç sayılmaz, test setlerinde değerlendirilmedi.
- **CLIP ViT-L/14:** düşük bellek nedeniyle, ağırlıklar tam inmeden durdu. Yerine ViT-B/16 kullanıldı; L/14 sonucu yok.

## Okurken dikkat

- **Aynı kaynakta başarı ≠ gerçek dünyada başarı:** seçilen model OpenFake val'de %90,9, kilitli testte %58,8 dengeli doğruluk aldı.
- Setlerin kaynağı, boyutu, sıkıştırması ve içeriği farklıdır; sütunlar arası farkın tek bir nedeni olduğu söylenemez.
- Parça modellerinde yalnızca önceden belirlenen 9 parça ortalaması verildi. Orta parça sonuçları (ek bilgi) `results/v2/gercek_dunya.md` dosyasındadır.
