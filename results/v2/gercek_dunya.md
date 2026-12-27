# Gerçek dünya karşılaştırması

Eşik 0,5. *Gerçek doğru*: gerçek görüntülerin doğru bilinme oranı; *Yapay yakalama*: yapay görüntülerin yakalanma oranı.

† TEST SONUÇLARINI GÖRDÜKTEN SONRA YAPILAN DENEME: önceki modellerin bu üç setteki sonuçları görüldükten sonra tasarlandı; sonuçları keşif amaçlıdır, bağımsız test sonucu sayılmaz (bkz. protokol_son_deneme.md).


## OpenFake test (kaynak içi)

| Model | Accuracy | Dengeli doğruluk | Gerçek doğru | Yapay yakalama | ROC-AUC |
|---|---|---|---|---|---|
| CIFAKE ResNet-18 (+renk) | 60.87 | 59.41 | 47.00 | 71.82 | 0.6243 |
| Yeni ResNet-18 (224px) | 85.43 | 85.15 | 82.78 | 87.52 | 0.9302 |
| CLIP ViT-B/16 linear probe | 86.47 | 86.59 | 87.63 | 85.56 | 0.9409 |
| Parça-512 ResNet-18 (9 parça) | 92.18 | 91.87 | 89.22 | 94.51 | 0.9758 |
| Parça-512 (orta parça, ek) | 90.01 | 89.65 | 86.54 | 92.75 | 0.9632 |
| Rastgele küçültme † (9 parça) | 91.22 | 91.04 | 89.48 | 92.60 | 0.9699 |
| Rastgele küçültme † (orta parça, ek) | 87.48 | 87.38 | 86.48 | 88.27 | 0.9461 |

## GenImage (kaynak dışı)

| Model | Accuracy | Dengeli doğruluk | Gerçek doğru | Yapay yakalama | ROC-AUC |
|---|---|---|---|---|---|
| CIFAKE ResNet-18 (+renk) | 60.78 | 55.49 | 44.92 | 66.06 | 0.5890 |
| Yeni ResNet-18 (224px) | 58.23 | 45.45 | 19.92 | 70.99 | 0.4945 |
| CLIP ViT-B/16 linear probe | 55.48 | 48.39 | 34.21 | 62.56 | 0.4957 |
| Parça-512 ResNet-18 (9 parça) | 50.45 | 52.04 | 55.22 | 48.86 | 0.5231 |
| Parça-512 (orta parça, ek) | 51.01 | 54.03 | 60.07 | 47.99 | 0.5340 |
| Rastgele küçültme † (9 parça) | 65.95 | 57.69 | 41.20 | 74.19 | 0.6590 |
| Rastgele küçültme † (orta parça, ek) | 65.68 | 57.77 | 41.97 | 73.58 | 0.6636 |

## Telefon (54 gerçek + 23 Gemini)

| Model | Accuracy | Dengeli doğruluk | Gerçek doğru | Yapay yakalama | ROC-AUC |
|---|---|---|---|---|---|
| CIFAKE ResNet-18 (+renk) | 32.47 | 43.12 | 16.67 | 69.57 | 0.4666 |
| Yeni ResNet-18 (224px) | 46.75 | 52.05 | 38.89 | 65.22 | 0.6453 |
| CLIP ViT-B/16 linear probe | 62.34 | 70.65 | 50.00 | 91.30 | 0.8494 |
| Parça-512 ResNet-18 (9 parça) | 50.65 | 64.81 | 29.63 | 100.00 | 0.7126 |
| Parça-512 (orta parça, ek) | 46.75 | 59.54 | 27.78 | 91.30 | 0.8043 |
| Rastgele küçültme † (9 parça) | 45.45 | 61.11 | 22.22 | 100.00 | 0.9485 |
| Rastgele küçültme † (orta parça, ek) | 67.53 | 75.60 | 55.56 | 95.65 | 0.8349 |

## GenImage – üretici başına doğruluk (%)

| Model | ADM | BigGAN | Midjourney | VQDM | gercek | glide | stable_diffusion_v_1_5 | wukong |
|---|---|---|---|---|---|---|---|---|
| CIFAKE ResNet-18 (+renk) | 49.4 | 49.1 | 67.2 | 52.2 | 44.9 | 62.6 | 91.7 | 90.2 |
| Yeni ResNet-18 (224px) | 59.3 | 35.4 | 89.2 | 55.1 | 19.9 | 74.5 | 92.4 | 91.0 |
| CLIP ViT-B/16 linear probe | 42.1 | 32.0 | 86.3 | 32.4 | 34.2 | 83.1 | 85.3 | 76.7 |
| Parça-512 ResNet-18 (9 parça) | 13.4 | 2.0 | 89.9 | 9.6 | 55.2 | 50.8 | 93.0 | 83.3 |
| Parça-512 (orta parça, ek) | 15.2 | 3.2 | 90.3 | 11.6 | 60.1 | 47.5 | 87.9 | 80.3 |
| Rastgele küçültme † (9 parça) | 58.5 | 60.6 | 90.2 | 58.6 | 41.2 | 67.2 | 95.0 | 89.2 |
| Rastgele küçültme † (orta parça, ek) | 58.5 | 60.6 | 90.0 | 58.6 | 42.0 | 67.2 | 92.6 | 87.4 |

## Telefon seti – üretici başına doğru / toplam

| Model | Gerçek (Galaxy A17) | Gemini | DALL·E 3 | ChatGPT |
|---|---|---|---|---|
| CIFAKE ResNet-18 (+renk) | 9/54 (%16.7) | 16/23 (%69.6) | 17/25 (%68.0) | 0/1 (%0.0) |
| Yeni ResNet-18 (224px) | 21/54 (%38.9) | 15/23 (%65.2) | 19/25 (%76.0) | 1/1 (%100.0) |
| CLIP ViT-B/16 linear probe | 27/54 (%50.0) | 21/23 (%91.3) | 14/25 (%56.0) | 1/1 (%100.0) |
| Parça-512 ResNet-18 (9 parça) | 16/54 (%29.6) | 23/23 (%100.0) | 0/25 (%0.0) | 1/1 (%100.0) |
| Parça-512 (orta parça, ek) | 15/54 (%27.8) | 21/23 (%91.3) | 1/25 (%4.0) | 1/1 (%100.0) |
| Rastgele küçültme † (9 parça) | 12/54 (%22.2) | 23/23 (%100.0) | 11/25 (%44.0) | 1/1 (%100.0) |
| Rastgele küçültme † (orta parça, ek) | 30/54 (%55.6) | 22/23 (%95.7) | 11/25 (%44.0) | 1/1 (%100.0) |
