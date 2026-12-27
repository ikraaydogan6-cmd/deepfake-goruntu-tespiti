# v4 kopya/çakışma kontrolü

Model çalıştırılmadı. Betik: `python -m src.v4_cakisma`.

- Yeni dosya: 8136; karşılaştırılan kilitli dosya (kilitli 1, kilitli 2, arkadaş seti): 717
- SHA-256 eşleşmesi (data/raw tamamı ve yeni setlerin kendi içi): 7
- Kilitli setlerle algısal çakışma (dHash/pHash ≤ 6): 12
- Yeni setlerin kendi içinde algısal kopya çifti: 91 (VISION aynı sahnenin WA/FB sürüm çiftleri ayrıca: 1575, beklenen)
- Manifestten çıkarılan dosya: 97 (`cakisma_haric.txt`)

## SHA-256

- data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06938.jpg | data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06246.jpg | yeni içi
- data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_07008.jpg | data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06475.jpg | yeni içi
- data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_07061.jpg | data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06246.jpg | yeni içi
- data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_07173.jpg | data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06428.jpg | yeni içi
- data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_1_00144.jpg | data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06243.jpg | yeni içi
- data\raw\commfor_commercial\FLUX-schnell\HFCF_Commercial_0_00929.png | data\raw\commfor_commercial\FLUX-schnell\HFCF_Commercial_0_00893.png | yeni içi
- data\raw\commfor_commercial\MidjourneyV5_2\HFCF_Commercial_1_03765.png | data\raw\commfor_commercial\MidjourneyV5_2\HFCF_Commercial_1_03572.png | yeni içi

## Kilitli algısal

- data\raw\vision\D17_Microsoft_Lumia640LTE\nat\D17_I_nat_0119.jpg | data\raw\kilitli\yapay\Gemini_Generated_Image_ltebs3ltebs3lteb.jpg | 6 | 26
- data\raw\vision\D21_Wiko_Ridge4G\nat\D21_I_nat_0096.jpg | data\raw\kilitli\yapay\Gemini_Generated_Image_ltebs3ltebs3lteb.jpg | 5 | 34
- data\raw\vision\D21_Wiko_Ridge4G\natFBH\D21_I_natFBH_0096.jpg | data\raw\kilitli\yapay\Gemini_Generated_Image_ltebs3ltebs3lteb.jpg | 5 | 34
- data\raw\vision\D21_Wiko_Ridge4G\natWA\D21_I_natWA_0096.jpg | data\raw\kilitli\yapay\Gemini_Generated_Image_ltebs3ltebs3lteb.jpg | 5 | 34
- data\raw\commfor_commercial\Firefly_Image3\HFCF_Commercial_0_03364.jpg | data\raw\kilitli\yapay\Gemini_Generated_Image_ltebs3ltebs3lteb.jpg | 3 | 32
- data\raw\commfor_commercial\IdeogramV1\HFCF_Commercial_0_01255.png | data\raw\kilitli\yapay\Gemini_Generated_Image_ltebs3ltebs3lteb.jpg | 6 | 30
- data\raw\commfor_commercial\IdeogramV1\HFCF_Commercial_0_01889.png | data\raw\kilitli\yapay\Gemini_Generated_Image_ltebs3ltebs3lteb.jpg | 4 | 30
- data\raw\commfor_commercial\Imagen3\HFCF_Commercial_1_00438.png | data\raw\kilitli\yapay\Gemini_Generated_Image_ltebs3ltebs3lteb.jpg | 4 | 30
- data\raw\commfor_commercial\MidjourneyV5_2\HFCF_Commercial_1_04408.png | data\raw\kilitli\yapay\Gemini_Generated_Image_ltebs3ltebs3lteb.jpg | 5 | 30
- data\raw\commfor_commercial\MidjourneyV5_2\HFCF_Commercial_1_04620.png | data\raw\kilitli\yapay\Gemini_Generated_Image_ltebs3ltebs3lteb.jpg | 4 | 30
- data\raw\mllm2026\Nano_Banana_2\Structure\0054.png | data\raw\kilitli\yapay\Gemini_Generated_Image_ltebs3ltebs3lteb.jpg | 2 | 28
- data\raw\wikimedia\realme_realme_12_Pro_5G\ebfb97974b320463.jpg | data\raw\kilitli\yapay\Gemini_Generated_Image_ltebs3ltebs3lteb.jpg | 5 | 28

## Yeni içi algısal

- data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06243.jpg | data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_1_00144.jpg | 0 | 0
- data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06246.jpg | data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06938.jpg | 0 | 0
- data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06246.jpg | data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_07061.jpg | 0 | 0
- data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06428.jpg | data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_07173.jpg | 0 | 0
- data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06475.jpg | data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_07008.jpg | 0 | 0
- data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_06938.jpg | data\raw\commfor_commercial\Firefly_Image2\HFCF_Commercial_0_07061.jpg | 0 | 0
- data\raw\commfor_commercial\FLUX-schnell\HFCF_Commercial_0_00893.png | data\raw\commfor_commercial\FLUX-schnell\HFCF_Commercial_0_00929.png | 0 | 0
- data\raw\commfor_commercial\MidjourneyV5_2\HFCF_Commercial_1_03572.png | data\raw\commfor_commercial\MidjourneyV5_2\HFCF_Commercial_1_03765.png | 0 | 0
- data\raw\commfor_commercial\MidjourneyV6_1\HFCF_Commercial_1_06553.png | data\raw\commfor_commercial\MidjourneyV6_1\HFCF_Commercial_1_07219.png | 6 | 10
- data\raw\mllm2026\FLUX.2\Structure\0335.png | data\raw\mllm2026\FLUX.2\Structure\1024.png | 6 | 10
- data\raw\mllm2026\FLUX.2\Structure\1082.png | data\raw\mllm2026\FLUX.2\Structure\1493.png | 8 | 6
- data\raw\mllm2026\FLUX.2\Structure\1082.png | data\raw\mllm2026\FLUX.2\Structure\1851.png | 8 | 6
- data\raw\mllm2026\GPT_Image_2\Hybrid\0040.png | data\raw\mllm2026\GPT_Image_2\Hybrid\0048.png | 4 | 4
- data\raw\mllm2026\GPT_Image_2\Hybrid\0040.png | data\raw\mllm2026\GPT_Image_2\Hybrid\0930.png | 5 | 6
- data\raw\mllm2026\GPT_Image_2\Hybrid\0048.png | data\raw\mllm2026\GPT_Image_2\Hybrid\0930.png | 1 | 2
- data\raw\mllm2026\GPT_Image_2\Hybrid\0059.png | data\raw\mllm2026\GPT_Image_2\Hybrid\0151.png | 8 | 6
- data\raw\mllm2026\GPT_Image_2\Hybrid\0078.png | data\raw\mllm2026\GPT_Image_2\Hybrid\1116.png | 5 | 6
- data\raw\mllm2026\GPT_Image_2\Hybrid\0078.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2120.png | 6 | 10
- data\raw\mllm2026\GPT_Image_2\Hybrid\0151.png | data\raw\mllm2026\GPT_Image_2\Hybrid\1133.png | 6 | 6
- data\raw\mllm2026\GPT_Image_2\Hybrid\0248.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2035.png | 4 | 6
- data\raw\mllm2026\GPT_Image_2\Hybrid\0466.png | data\raw\mllm2026\GPT_Image_2\Hybrid\0849.png | 2 | 10
- data\raw\mllm2026\GPT_Image_2\Hybrid\0495.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2511.png | 8 | 6
- data\raw\mllm2026\GPT_Image_2\Hybrid\0629.png | data\raw\mllm2026\GPT_Image_2\Hybrid\0780.png | 10 | 6
- data\raw\mllm2026\GPT_Image_2\Hybrid\0712.png | data\raw\mllm2026\Nano_Banana_2\Hybrid\0104.jpeg | 7 | 6
- data\raw\mllm2026\GPT_Image_2\Hybrid\0750.png | data\raw\mllm2026\GPT_Image_2\Hybrid\0887.png | 4 | 10
- data\raw\mllm2026\GPT_Image_2\Hybrid\0750.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2222.png | 5 | 6
- data\raw\mllm2026\GPT_Image_2\Hybrid\0768.png | data\raw\mllm2026\GPT_Image_2\Hybrid\1724.png | 1 | 2
- data\raw\mllm2026\GPT_Image_2\Hybrid\0887.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2222.png | 3 | 10
- data\raw\mllm2026\GPT_Image_2\Hybrid\1015.png | data\raw\mllm2026\GPT_Image_2\Hybrid\3007.png | 10 | 4
- data\raw\mllm2026\GPT_Image_2\Hybrid\1144.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2000.png | 3 | 2
- data\raw\mllm2026\GPT_Image_2\Hybrid\1210.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2688.png | 8 | 6
- data\raw\mllm2026\GPT_Image_2\Hybrid\1218.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2875.png | 0 | 6
- data\raw\mllm2026\GPT_Image_2\Hybrid\1284.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2253.png | 6 | 10
- data\raw\mllm2026\GPT_Image_2\Hybrid\1758.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2421.png | 6 | 10
- data\raw\mllm2026\GPT_Image_2\Hybrid\1860.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2258.png | 7 | 4
- data\raw\mllm2026\GPT_Image_2\Hybrid\2351.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2590.png | 6 | 10
- data\raw\mllm2026\GPT_Image_2\Hybrid\2437.png | data\raw\mllm2026\GPT_Image_2\Hybrid\2632.png | 3 | 8
- data\raw\mllm2026\GPT_Image_2\Hybrid\2914.png | data\raw\mllm2026\Nano_Banana_2\Hybrid\1487.png | 7 | 6
- data\raw\mllm2026\GPT_Image_2\Structure\0071.png | data\raw\mllm2026\GPT_Image_2\Structure\2995.png | 10 | 6
- data\raw\mllm2026\GPT_Image_2\Structure\0071.png | data\raw\mllm2026\Nano_Banana_2\Structure\1022.png | 6 | 8
- data\raw\mllm2026\GPT_Image_2\Structure\0080.png | data\raw\mllm2026\GPT_Image_2\Structure\2943.png | 2 | 6
- data\raw\mllm2026\GPT_Image_2\Structure\0157.png | data\raw\mllm2026\GPT_Image_2\Structure\0196.png | 6 | 10
- data\raw\mllm2026\GPT_Image_2\Structure\0173.png | data\raw\mllm2026\GPT_Image_2\Structure\1683.png | 4 | 6
- data\raw\mllm2026\GPT_Image_2\Structure\0235.png | data\raw\mllm2026\GPT_Image_2\Structure\2157.png | 6 | 0
- data\raw\mllm2026\GPT_Image_2\Structure\0302.png | data\raw\mllm2026\GPT_Image_2\Structure\0535.png | 4 | 2
- data\raw\mllm2026\GPT_Image_2\Structure\0346.png | data\raw\mllm2026\GPT_Image_2\Structure\1650.png | 2 | 4
- data\raw\mllm2026\GPT_Image_2\Structure\0526.png | data\raw\mllm2026\GPT_Image_2\Structure\1034.png | 8 | 6
- data\raw\mllm2026\GPT_Image_2\Structure\0550.png | data\raw\mllm2026\GPT_Image_2\Structure\1408.png | 9 | 4
- data\raw\mllm2026\GPT_Image_2\Structure\0583.png | data\raw\mllm2026\GPT_Image_2\Structure\1667.png | 4 | 4
- data\raw\mllm2026\GPT_Image_2\Structure\0634.png | data\raw\mllm2026\GPT_Image_2\Structure\2606.png | 9 | 6
- data\raw\mllm2026\GPT_Image_2\Structure\0699.png | data\raw\mllm2026\GPT_Image_2\Structure\2730.png | 6 | 6
- data\raw\mllm2026\GPT_Image_2\Structure\0817.png | data\raw\mllm2026\Nano_Banana_2\Structure\0921.png | 1 | 4
- data\raw\mllm2026\GPT_Image_2\Structure\0831.png | data\raw\mllm2026\GPT_Image_2\Structure\1587.png | 4 | 6
- data\raw\mllm2026\GPT_Image_2\Structure\0848.png | data\raw\mllm2026\Nano_Banana_2\Structure\0109.png | 7 | 4
- data\raw\mllm2026\GPT_Image_2\Structure\0982.png | data\raw\mllm2026\GPT_Image_2\Structure\2141.png | 4 | 6
- data\raw\mllm2026\GPT_Image_2\Structure\1015.png | data\raw\mllm2026\GPT_Image_2\Structure\1122.png | 6 | 0
- data\raw\mllm2026\GPT_Image_2\Structure\1015.png | data\raw\mllm2026\Nano_Banana_2\Structure\0641.png | 5 | 0
- data\raw\mllm2026\GPT_Image_2\Structure\1053.png | data\raw\mllm2026\GPT_Image_2\Structure\2446.png | 3 | 4
- data\raw\mllm2026\GPT_Image_2\Structure\1122.png | data\raw\mllm2026\Nano_Banana_2\Structure\0641.png | 7 | 0
- data\raw\mllm2026\GPT_Image_2\Structure\1408.png | data\raw\mllm2026\Nano_Banana_2\Structure\2423.png | 8 | 6
- data\raw\mllm2026\GPT_Image_2\Structure\1485.png | data\raw\mllm2026\Nano_Banana_2\Structure\0990.png | 2 | 10
- data\raw\mllm2026\GPT_Image_2\Structure\1597.png | data\raw\mllm2026\GPT_Image_2\Structure\1617.png | 3 | 2
- data\raw\mllm2026\GPT_Image_2\Structure\1747.png | data\raw\mllm2026\Nano_Banana_2\Structure\1341.png | 10 | 6
- data\raw\mllm2026\GPT_Image_2\Structure\1786.png | data\raw\mllm2026\GPT_Image_2\Structure\2070.png | 7 | 4
- data\raw\mllm2026\GPT_Image_2\Structure\1862.png | data\raw\mllm2026\Nano_Banana_2\Structure\2811.png | 6 | 4
- data\raw\mllm2026\GPT_Image_2\Structure\2204.png | data\raw\mllm2026\GPT_Image_2\Structure\2539.png | 6 | 8
- data\raw\mllm2026\GPT_Image_2\Structure\2758.png | data\raw\mllm2026\Nano_Banana_2\Structure\2133.png | 6 | 10
- data\raw\mllm2026\GPT_Image_2\Structure\2868.png | data\raw\mllm2026\Nano_Banana_2\Structure\2001.png | 8 | 6
- data\raw\mllm2026\GPT_Image_2\Structure\2995.png | data\raw\mllm2026\Nano_Banana_2\Structure\1022.png | 6 | 6
- data\raw\mllm2026\GPT_Image_2\Texture\0146.png | data\raw\mllm2026\GPT_Image_2\Texture\1327.png | 5 | 10
- data\raw\mllm2026\GPT_Image_2\Texture\0285.png | data\raw\mllm2026\GPT_Image_2\Texture\2898.png | 9 | 6
- data\raw\mllm2026\GPT_Image_2\Texture\0408.png | data\raw\mllm2026\GPT_Image_2\Texture\0884.png | 6 | 8
- data\raw\mllm2026\GPT_Image_2\Texture\0437.png | data\raw\mllm2026\GPT_Image_2\Texture\0823.png | 3 | 10
- data\raw\mllm2026\GPT_Image_2\Texture\0709.png | data\raw\mllm2026\GPT_Image_2\Texture\2391.png | 8 | 6
- data\raw\mllm2026\GPT_Image_2\Texture\0911.png | data\raw\mllm2026\GPT_Image_2\Texture\2592.png | 3 | 6
- data\raw\mllm2026\GPT_Image_2\Texture\1103.png | data\raw\mllm2026\GPT_Image_2\Texture\1428.png | 9 | 6
- data\raw\mllm2026\GPT_Image_2\Texture\1193.png | data\raw\mllm2026\GPT_Image_2\Texture\1723.png | 6 | 2
- data\raw\mllm2026\GPT_Image_2\Texture\1454.png | data\raw\mllm2026\GPT_Image_2\Texture\1516.png | 6 | 8
- data\raw\mllm2026\Nano_Banana_2\Hybrid\0697.jpeg | data\raw\mllm2026\Nano_Banana_2\Hybrid\1440.png | 7 | 6
- data\raw\mllm2026\Nano_Banana_2\Hybrid\1039.jpeg | data\raw\mllm2026\Nano_Banana_2\Hybrid\1466.jpeg | 7 | 2
- data\raw\mllm2026\Nano_Banana_2\Structure\0295.png | data\raw\mllm2026\Nano_Banana_2\Structure\1589.png | 2 | 0
- data\raw\mllm2026\Nano_Banana_2\Structure\0555.png | data\raw\mllm2026\Nano_Banana_2\Structure\2097.png | 0 | 0
- data\raw\mllm2026\Nano_Banana_2\Structure\1022.png | data\raw\mllm2026\Nano_Banana_2\Structure\2872.png | 6 | 4
- data\raw\mllm2026\Nano_Banana_2\Structure\1471.png | data\raw\mllm2026\Nano_Banana_2\Structure\2508.png | 0 | 0
- data\raw\mllm2026\Nano_Banana_2\Structure\1471.png | data\raw\mllm2026\Nano_Banana_2\Structure\2990.png | 4 | 4
- data\raw\mllm2026\Nano_Banana_2\Structure\2150.png | data\raw\mllm2026\Nano_Banana_2\Structure\2955.png | 3 | 4
- data\raw\mllm2026\Nano_Banana_2\Structure\2508.png | data\raw\mllm2026\Nano_Banana_2\Structure\2990.png | 4 | 4
- data\raw\mllm2026\Nano_Banana_2\Structure\2524.png | data\raw\mllm2026\Nano_Banana_2\Structure\2978.png | 4 | 8
- data\raw\mllm2026\Qwen_Image_2.1\Hybrid\0731.png | data\raw\mllm2026\Qwen_Image_2.1\Hybrid\1203.png | 9 | 4
- data\raw\mllm2026\Qwen_Image_2.1\Structure\0566.png | data\raw\mllm2026\Qwen_Image_2.1\Structure\1042.png | 7 | 6
- data\raw\mllm2026\Qwen_Image_2.1\Structure\0566.png | data\raw\mllm2026\Qwen_Image_2.1\Structure\2126.png | 5 | 4
