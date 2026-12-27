# Orijinal dosyalarda boyut ve JPEG sıkıştırması

Parlaklık niceleme tablosunun ortalaması: **düşük = az sıkıştırma (yüksek kalite)**.

| Bölme | Grup | n | Kısa kenar medyan | Kısa kenar < 224 | Niceleme ort. %10 / medyan / %90 |
|---|---|---|---|---|---|
| train | yapay | 5665 | 768 | 0 | 5.8 / 5.8 / 5.8 |
| train | gercek | 5665 | 540 | 0 | 5.8 / 5.8 / 5.8 |
| val | yapay | 795 | 768 | 0 | 5.8 / 5.8 / 5.8 |
| val | gercek | 619 | 534 | 0 | 5.8 / 5.8 / 5.8 |
| test_openfake | gercek | 1568 | 545 | 0 | 5.8 / 5.8 / 5.8 |
| test_openfake | yapay | 1987 | 768 | 0 | 5.8 / 5.8 / 5.8 |
| test_genimage | yapay | 17500 | 256 | 2500 | 4.6 / 4.6 / 4.6 |
| test_genimage | gercek | 5828 | 483 | 0 | 4.6 / 4.6 / 4.6 |
| test_phone | gercek | 54 | 3060 | 0 | 4.7 / 4.8 / 5.0 |
| test_phone | chatgpt | 1 | 1086 | 0 | 5.8 / 5.8 / 5.8 |
| test_phone | dalle3 | 25 | 270 | 0 | 29.0 / 29.0 / 29.0 |
| test_phone | gemini | 23 | 1792 | 0 | 1.0 / 1.0 / 1.0 |
