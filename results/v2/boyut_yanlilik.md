# Boyut kısayolu analizi (OpenFake train/val)

## Yalnızca boyuttan sınıf tahmini (görüntü kullanılmaz)

| Eğitim verisi | Özellik | n | val AUC | val dengeli doğruluk |
|---|---|---|---|---|
| mevcut | kısa kenar | 11330 / val 1414 | 0.990 | %97.4 |
| mevcut | genişlik+yükseklik+oran | 11330 / val 1414 | 0.998 | %99.4 |
| kısa kenara göre eşli (64 px grup) | kısa kenar | 2950 / val 328 | 0.968 | %94.2 |
| kısa kenara göre eşli (64 px grup) | genişlik+yükseklik+oran | 2950 / val 328 | 0.990 | %97.6 |
| tam boyuta göre eşli (g x y) | kısa kenar | 140 / val 12 | 0.500 | %50.0 |
| tam boyuta göre eşli (g x y) | genişlik+yükseklik+oran | 140 / val 12 | 0.500 | %50.0 |

## Kısa kenar 512 yapılırsa (ölçek = 512 / kısa kenar)

| Bölme | Grup | n | büyütülür (<512) | aynı (=512) | küçültülür (>512) | ölçek %10 / medyan / %90 |
|---|---|---|---|---|---|---|
| train | gercek | 5665 | %44.3 | %0.5 | %55.2 | 0.53 / 0.95 / 1.52 |
| train | yapay | 5665 | %4.3 | %17.5 | %78.2 | 0.50 / 0.67 / 1.00 |
| val | gercek | 619 | %46.8 | %0.3 | %52.8 | 0.56 / 0.96 / 1.51 |
| val | yapay | 795 | %4.5 | %18.0 | %77.5 | 0.50 / 0.67 / 1.00 |
| test_openfake | gercek | 1568 | %43.5 | %0.6 | %55.9 | 0.57 / 0.94 / 1.50 |
| test_openfake | yapay | 1987 | %4.5 | %17.6 | %77.9 | 0.50 / 0.67 / 1.00 |
| test_genimage | ADM | 2500 | %100.0 | %0.0 | %0.0 | 2.00 / 2.00 / 2.00 |
| test_genimage | BigGAN | 2500 | %100.0 | %0.0 | %0.0 | 4.00 / 4.00 / 4.00 |
| test_genimage | Midjourney | 2500 | %0.0 | %0.0 | %100.0 | 0.50 / 0.50 / 0.50 |
| test_genimage | VQDM | 2500 | %100.0 | %0.0 | %0.0 | 2.00 / 2.00 / 2.00 |
| test_genimage | gercek | 5828 | %100.0 | %0.0 | %0.0 | 1.02 / 1.06 / 1.12 |
| test_genimage | glide | 2500 | %100.0 | %0.0 | %0.0 | 2.00 / 2.00 / 2.00 |
| test_genimage | stable_diffusion_v_1_5 | 2500 | %0.0 | %100.0 | %0.0 | 1.00 / 1.00 / 1.00 |
| test_genimage | wukong | 2500 | %0.0 | %100.0 | %0.0 | 1.00 / 1.00 / 1.00 |
| test_phone | chatgpt | 1 | %0.0 | %0.0 | %100.0 | 0.47 / 0.47 / 0.47 |
| test_phone | dalle3 | 25 | %100.0 | %0.0 | %0.0 | 1.90 / 1.90 / 1.90 |
| test_phone | gemini | 23 | %0.0 | %0.0 | %100.0 | 0.29 / 0.29 / 0.29 |
| test_phone | gercek | 54 | %0.0 | %0.0 | %100.0 | 0.17 / 0.17 / 0.17 |
