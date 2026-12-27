# v5 boyut, biçim ve JPEG dağılımı (eğitimden önce)

| bölme | sınıf | kaynak | n | kısa kenar 5/50/95 | MP ort. | <512 | uzantılar | JPEG kalite ort. (örnek) |
|---|---|---|---|---|---|---|---|---|
| cal | gercek | hdrplus | 149 | 2464/2464/3024 | 8.08 | 0.00 | .jpg:149 | 95 (100% JPEG) |
| cal | gercek | kilitli2 | 48 | 3000/3000/9062 | 12.0 | 0.00 | .jpg:48 | 95 (100% JPEG) |
| cal | gercek | kilitli3 | 108 | 1844/3060/3060 | 12.48 | 0.00 | .jpg:108 | 96 (100% JPEG) |
| cal | gercek | openfake | 801 | 126/468/1000 | 0.31 | 0.59 | .jpg:801 | 95 (100% JPEG) |
| cal | gercek | sim_tel | 60 | 2048/2048/2048 | 5.59 | 0.00 | .jpg:60 | 87 (100% JPEG) |
| cal | gercek | telefon | 54 | 2884/3060/3060 | 12.48 | 0.00 | .jpg:54 | 96 (100% JPEG) |
| cal | gercek | vision | 780 | 720/1536/2976 | 3.15 | 0.00 | .jpg:780 | 92 (100% JPEG) |
| cal | gercek | wikimedia | 86 | 2298/3024/3456 | 12.19 | 0.00 | .jpg:86 | 95 (100% JPEG) |
| cal | gercek | wikimedia_v5 | 263 | 2304/3072/4284 | 12.53 | 0.00 | .jpg:263 | 95 (100% JPEG) |
| cal | yapay | ek_deg | 286 | 1024/1024/1024 | 1.05 | 0.00 | .png:286 | None (0% JPEG) |
| cal | yapay | hf | 1773 | 720/1024/2048 | 1.05 | 0.00 | .jpg:1229, .png:529, .webp:15 | 95 (63% JPEG) |
| cal | yapay | mllm2026 | 1458 | 864/864/1086 | 1.0 | 0.00 | .png:1445, .jpg:13 | None (0% JPEG) |
| cal | yapay | openfake | 795 | 512/768/1024 | 0.88 | 0.04 | .jpg:795 | 95 (100% JPEG) |
| cal | yapay | sim_tel | 574 | 1670/2048/2335 | 4.25 | 0.00 | .jpg:574 | 87 (100% JPEG) |
| cal | yapay | telefon | 49 | 270/351/1792 | 0.12 | 0.51 | .jpg:49 | 75 (100% JPEG) |
| train | gercek | hdrplus | 1451 | 3024/3036/3120 | 12.29 | 0.00 | .jpg:1451 | 95 (100% JPEG) |
| train | gercek | hf | 1469 | 1535/3024/4609 | 12.19 | 0.00 | .jpg:1469 | 95 (100% JPEG) |
| train | gercek | kilitli3 | 246 | 2316/3672/4284 | 17.98 | 0.00 | .jpg:238, .heic:8 | 93 (96% JPEG) |
| train | gercek | openfake | 7206 | 133/480/1060 | 0.32 | 0.56 | .jpg:7206 | 95 (100% JPEG) |
| train | gercek | vision | 658 | 1836/2448/3480 | 7.99 | 0.00 | .jpg:658 | 96 (100% JPEG) |
| train | gercek | wikimedia | 224 | 2160/3024/4314 | 12.19 | 0.00 | .jpg:224 | 95 (100% JPEG) |
| train | gercek | wikimedia_v5 | 593 | 2256/3060/3472 | 12.48 | 0.00 | .jpg:593 | 95 (100% JPEG) |
| train | yapay | commfor | 6563 | 512/1024/2048 | 1.05 | 0.00 | .png:5374, .jpg:1189 | 75 (23% JPEG) |
| train | yapay | hf | 2280 | 512/832/1536 | 1.04 | 0.00 | .png:950, .jpg:1289, .webp:41 | 95 (60% JPEG) |
| train | yapay | mllm2026 | 2873 | 864/1024/1185 | 1.05 | 0.00 | .png:2867, .jpg:6 | None (0% JPEG) |
| train | yapay | openfake | 7153 | 512/768/1024 | 0.88 | 0.04 | .jpg:7153 | 95 (100% JPEG) |

## Toplamlar

- TOPLAM train | gercek: {'n': 11847, 'kisa_kenar_5_25_50_75_95': [150.0, 429.0, 720.0, 3024.0, 3858.0], 'kisa_lt512': 0.342, 'kisa_ge768': 0.48}
- TOPLAM train | yapay: {'n': 18869, 'kisa_kenar_5_25_50_75_95': [512.0, 768.0, 1024.0, 1024.0, 2048.0], 'kisa_lt512': 0.016, 'kisa_ge768': 0.827}
- TOPLAM cal | gercek: {'n': 2349, 'kisa_kenar_5_25_50_75_95': [180.0, 634.0, 1536.0, 2704.0, 3072.0], 'kisa_lt512': 0.201, 'kisa_ge768': 0.668}
- TOPLAM cal | yapay: {'n': 4935, 'kisa_kenar_5_25_50_75_95': [600.0, 864.0, 1024.0, 1024.0, 2048.0], 'kisa_lt512': 0.012, 'kisa_ge768': 0.923}
- EGITIM_ONBELLEK | gercek: {'n': 7794, 'kisa_kenar_5_50_95': [549.6500000000001, 768.0, 768.0], 'kisa_kenar_768_orani': 0.73}
- EGITIM_ONBELLEK | yapay: {'n': 18567, 'kisa_kenar_5_50_95': [512.0, 768.0, 768.0], 'kisa_kenar_768_orani': 0.84}
