# Kilitli test 3 (arkadaş seti): envanter ve sabitleme

Bu sette hiçbir model çalıştırılmadı. Set yeni model bitene kadar kapalı kalacak.

**Betikler:**

- `src/v4_arkadas_indir.py`
- `src/v4_arkadas_envanter.py`
- `src/v4_kilitli3_sabitle.py`

**Çıktılar:**

- `kilitli3_envanter.csv`: dosya başına bilgi ve dışlama gerekçesi
- `kilitli3_envanter.json`
- `kilitli3_elle_kararlar.csv`: önizleme incelemesinden gelen içerik kararları
- `kilitli3_sabitleme.json`: SHA-256 değeri `3e2ed7cd…1f156`

## İndirme

- Drive klasörünün dosya listesi iki yöntemle çıkarıldı (gdown ve embeddedfolderview). İkisi de aynı 451 dosyayı verdi; 451'inin hepsi indi, toplam 1,53 GB.
- Klasörler:
  - kök: 175
  - `ikinci100`: 100
  - `ikinci100/aifotiklerzafo`: 25
  - `proje_foto/ilk100`: 100
  - `üçüncü51`: 51

## Sonuç: 354 gerçek fotoğraf, 0 yapay görsel

| Telefon (EXIF) | Dahil | Klasör | Biçim | Ortanca MP | Çekim tarihi |
|---|---|---|---|---|---|
| Apple iPhone 17 | 246 | `ikinci100` 97, `proje_foto` 91, `üçüncü51` 50, kök 8 | MPO/JPEG 238, HEIC 8 | 18,0 | 2025-12 – 2026-09 |
| Xiaomi 2312DRA50G (Redmi Note 13 Pro 5G) | 93 | kök | JPEG | 12,5 | 2025-07 – 2026-12 |
| Xiaomi Redmi Note 8 | 15 | kök | JPEG | 7,4 | 2021-03 – 2021-04 |

- Set **3 telefon modelinden** oluşuyor. Klasör ve cihaz bilgisine göre fotoğraflar büyük olasılıkla **2–3 kişiden** geliyor:
  - "zafo" adlı iPhone 17 klasörleri tek kişiye ait görünüyor.
  - Kökteki Xiaomi fotoğrafları bir başka kişiden.
  - Redmi Note 8 fotoğrafları 2021 tarihli.
- Kişi bilgisi dosyalarda yok; bu yüzden "kişi" yerine klasör ve cihaz kullanılacak.
- Kilitli test 2 ile aynı etkinlikten fotoğraf yok (2303CRA44A/23117RA68G, 1 Kasım 2026: 0 dosya).
- Bu üç modelin hiçbiri eğitimde ve kalibrasyonda yok. v4'te bu modeller (ve kilitli 1/2 telefonları) internet setlerinden de çıkarıldı: `haric_cihazlar.json`.

## Dışarıda bırakılan 97 dosya (ek4 §3.1 kurallarına göre)

| Neden | Dosya |
|---|---|
| **Kilitli test 1 ile aynı dosya** (SHA-256 birebir): Redmi Note 13 Pro 29, 23117RA68G 10, Snapchat 1 (bunların 3'ü kilitli 1'in "elenen" klasöründeydi) | 40 |
| **Kilitli test 2'nin kendi Gemini görselleri** (SHA-256 birebir): `aifotiklerzafo` içinde 20, kökte 1 | 21 |
| **Kilitli test 2'nin silinmiş eski sürümleri**: `inputTo` kayıtlı 5 Gemini görseli (talimat gereği yeniden üretilip silinmişlerdi) | 5 |
| Algısal kopya (art arda çekim ya da HEIC–JPEG çifti; ilk dosya tutuldu) | 9 |
| WhatsApp dosyası (ad `-WA`, EXIF yok) ve onun birebir kopyası | 1 + 1 |
| Kamera EXIF'i olmayan gerçekler (2021 tarihli, cihaz bilinmiyor) | 6 |
| İlgisiz içerik (önizleme incelemesi): ekran/TV fotoğrafı 5, kitap sayfası 1, basılı fotoğrafın fotoğrafı 1, çizim/resim 5 | 12 |
| Apple yapay zekâ düzenleme izi (XMP `compositeWithTrainedAlgorithmicMedia`) taşıyan iPhone fotoğrafı | 2 |

Not: Bir dosya birden fazla nedenle dışlanmış olabilir. Tablodaki sayılar ana nedene göredir: 40 + 21 + 5 + 9 + 2 + 6 + 12 + 2 = 97 = 451 − 354.

## Önemli sonuç

- Setteki **26 yapay görselin tamamı yeni değil**: 21'i kilitli test 2'nin Gemini görselleriyle birebir aynı, 5'i onların silinen inputTo'lu eski sürümleri.
- Bu yüzden kilitli test 3 şu an **yalnızca gerçek fotoğraflardan** oluşuyor.
- ek4 §3.2'deki "yalnızca gerçek varsa" planı uygulanacak: gerçek doğruluğu ve Wilson aralığı, bant dağılımı, cihaz tablosu. AUC ve dengeli doğruluk hesaplanmayacak.
- Kullanıcı yeni ve bağımsız yapay görseller eklerse, bunlar sabitlemeden önce ayrı bir ek ile işlenmeli.
