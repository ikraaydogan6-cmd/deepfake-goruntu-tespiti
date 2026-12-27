# Kilitli test 3 (arkadaş seti): sonuç

- Zaman: 2026-12-07T12:57:54
- Protokol: `protokol_v4.md` §8 + `protokol_v4_ek1.md`. Tek seferlik çalıştırma.
- Set: 354 gerçek fotoğraf, 0 yapay. 3 telefon modeli, 2–3 kişi.
- Yalnızca gerçek fotoğraf olduğu için AUC ve dengeli doğruluk yok. Ölçüt: gerçek doğruluğu, yani 'gerçek' denen fotoğrafların oranı.

## 1. Genel

| kural | eşik | gerçek doğruluğu | %95 Wilson | ortanca puan | bant: gerçek / belirsiz / yapay |
|---|---|---|---|---|---|
| A (v4_l14_l4) | 0,081 | 258/354 = **0,729** | [0,680, 0,772] | 0.0434 | 299 (0,845) / 18 (0,051) / 37 (0,105) |
| mevcut, eşik 0,202 | 0,202 | 261/354 = **0,737** | [0,689, 0,780] | 0.1026 | – |
| mevcut, ek4 (0,455; 0,33/0,56) | 0,455 | 333/354 = **0,941** | [0,911, 0,961] | 0.1026 | 315 (0,890) / 33 (0,093) / 6 (0,017) |
| B (v4_l14_l4_tel2; betimleyici) | 0,212 | 273/354 = **0,771** | [0,725, 0,812] | 0.0921 | 289 (0,816) / 48 (0,136) / 17 (0,048) |

## Telefon bazında

| grup | n | A (v4_l14_l4) | mevcut, eşik 0,202 | mevcut, ek4 (0,455; 0,33/0,56) | B (v4_l14_l4_tel2; betimleyici) |
|---|---|---|---|---|---|
| Redmi Note 13 Pro 5G (2312DRA50G) | 93 | 0,785 [0,691, 0,856] | 0,849 [0,763, 0,908] | 0,978 [0,925, 0,994] | 0,796 [0,703, 0,865] |
| Redmi Note 8 | 15 | 0,933 [0,702, 0,988] | 0,800 [0,548, 0,930] | 0,933 [0,702, 0,988] | 0,800 [0,548, 0,930] |
| iPhone 17 | 246 | 0,695 [0,635, 0,749] | 0,691 [0,631, 0,745] | 0,927 [0,887, 0,953] | 0,760 [0,703, 0,809] |

Bant dağılımı (gerçek / belirsiz / yapay) ve ortanca puan:

| telefon | A (v4_l14_l4) | mevcut, ek4 (0,455; 0,33/0,56) | B (v4_l14_l4_tel2; betimleyici) |
|---|---|---|---|
| Redmi Note 13 Pro 5G (2312DRA50G) | 76/2/15 (ort. 0.024) | 86/6/1 (ort. 0.039) | 76/11/6 (ort. 0.052) |
| Redmi Note 8 | 14/0/1 (ort. 0.035) | 13/2/0 (ort. 0.144) | 13/1/1 (ort. 0.066) |
| iPhone 17 | 209/16/21 (ort. 0.049) | 216/25/5 (ort. 0.120) | 200/36/10 (ort. 0.105) |

## Klasör bazında

| grup | n | A (v4_l14_l4) | mevcut, eşik 0,202 | mevcut, ek4 (0,455; 0,33/0,56) | B (v4_l14_l4_tel2; betimleyici) |
|---|---|---|---|---|---|
| (kök) | 116 | 0,784 [0,701, 0,850] | 0,810 [0,730, 0,871] | 0,966 [0,915, 0,987] | 0,793 [0,711, 0,857] |
| ikinci100 | 97 | 0,670 [0,572, 0,756] | 0,619 [0,519, 0,709] | 0,897 [0,821, 0,943] | 0,691 [0,593, 0,774] |
| proje_foto | 91 | 0,692 [0,591, 0,778] | 0,703 [0,603, 0,787] | 0,945 [0,878, 0,976] | 0,769 [0,673, 0,844] |
| üçüncü51 | 50 | 0,780 [0,648, 0,872] | 0,860 [0,738, 0,930] | 0,960 [0,865, 0,989] | 0,880 [0,762, 0,944] |

## Biçim bazında

| grup | n | A (v4_l14_l4) | mevcut, eşik 0,202 | mevcut, ek4 (0,455; 0,33/0,56) | B (v4_l14_l4_tel2; betimleyici) |
|---|---|---|---|---|---|
| HEIF | 8 | 0,500 [0,215, 0,785] | 0,375 [0,137, 0,694] | 0,875 [0,529, 0,978] | 0,750 [0,409, 0,929] |
| JPEG | 109 | 0,807 [0,723, 0,870] | 0,835 [0,754, 0,893] | 0,972 [0,922, 0,991] | 0,798 [0,713, 0,863] |
| MPO | 237 | 0,700 [0,639, 0,755] | 0,705 [0,644, 0,759] | 0,928 [0,888, 0,955] | 0,759 [0,701, 0,809] |

## Megapiksel bazında

| grup | n | A (v4_l14_l4) | mevcut, eşik 0,202 | mevcut, ek4 (0,455; 0,33/0,56) | B (v4_l14_l4_tel2; betimleyici) |
|---|---|---|---|---|---|
| 10-20 | 204 | 0,706 [0,640, 0,764] | 0,750 [0,686, 0,804] | 0,926 [0,882, 0,955] | 0,765 [0,702, 0,818] |
| <10 | 45 | 0,733 [0,590, 0,840] | 0,533 [0,391, 0,671] | 0,933 [0,821, 0,977] | 0,578 [0,433, 0,710] |
| >=20 | 105 | 0,771 [0,682, 0,841] | 0,800 [0,714, 0,865] | 0,971 [0,919, 0,990] | 0,867 [0,789, 0,919] |

## Eşli karşılaştırmalar (aynı fotoğraflar)

| karşılaştırma | ilk doğru, ikinci yanlış | ilk yanlış, ikinci doğru | McNemar kesin p | doğruluk farkı | %95 bootstrap (telefon içi) |
|---|---|---|---|---|---|
| A (v4_l14_l4) vs mevcut, eşik 0,202 | 32 | 35 | 0.807 | -0,008 | [-0,054, 0,037] |
| A (v4_l14_l4) vs mevcut, ek4 (0,455; 0,33/0,56) | 1 | 76 | 1.03e-21 | -0,212 | [-0,254, -0,172] |
| A (v4_l14_l4) vs B (v4_l14_l4_tel2; betimleyici) | 20 | 35 | 0.0581 | -0,042 | [-0,085, 0,000] |

B karşılaştırması yalnızca betimleyicidir; model seçimi yapılmaz (ek1 §3).
Test sonucu görüldükten sonra hiçbir eşik, bant veya model değiştirilmez (ek1 §6).

![puan dağılımı](kilitli3_puan_dagilimi.png)
