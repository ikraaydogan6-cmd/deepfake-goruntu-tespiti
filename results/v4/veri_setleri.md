# v4 internet veri setleri: araştırma ve indirme kararları (2026-12-06)

İndirme kayıtları:

- `vision_secim.csv`
- `commfor_secim.csv`
- `mllm_secim.csv`
- `results/v3/wikimedia_lisans.csv`

Kararların gerekçeleri `denemeler_v4.md` dosyasında. Bu dosyadaki bütün indirme ve seçim adımları modele bakılmadan yapıldı.

## 1. VISION (Shullani ve ark., 2017)

| | |
|---|---|
| Kaynak | lesc.dinfo.unifi.it/VISION (Floransa Üniversitesi), makale DOI 10.1186/s13635-017-0067-2 |
| Lisans | **CC BY-SA 4.0** (README). Atıf ve aynı lisansla paylaşım gerekir; bu projede yeniden dağıtım yok. |
| İçerik | 35 cihaz, 11 marka. Telefonların yanında 3 tablet var: iPad 2, iPad Mini, Galaxy Tab 3/A. Cihazlar 2013–2016 dönemine ait (iPhone 4–6 Plus, Galaxy S3–S5, Huawei P8/P9, OnePlus A3000/A3003, Redmi Note 3 vb.). |
| Görüntü türleri | `flat` (duvar/gökyüzü), `nat` (doğal sahne), `natWA` (WhatsApp), `natFBH` / `natFBL` (Facebook yüksek/düşük kalite) |
| Boyut | Toplam 34.427 görüntü ve 1.914 video. `nat` özgün görüntü sayısı 7.565. |
| İndirilen | Cihaz başına 30 `nat` özgün + bunların 15'inin `natWA` ve `natFBH` sürümleri: 2.100 dosya (yaklaşık 3,5 GB). |
| Not | Sunucu bağlantı başına yaklaşık 30 KB/s veriyor; indirme saatler sürüyor. `flat` görüntüler doğal içerik olmadığı için alınmadı. README'deki errata yalnızca videolarla ilgili. |

## 2. Community Forensics (Park ve Owens, CVPR 2025; OwensLab, Hugging Face)

| | |
|---|---|
| Ana set | `OwensLab/CommunityForensics`, **CC BY 4.0**. 2,7 milyon yapay görsel, 4.803 üretici; tamamı yaklaşık 1,1 TB. |
| Ticari alt küme | 14.918 görsel, 11 üretici, 2 parquet (16,6 GB). Hepsi `test` bölmesinde ve yalnız yapay. Üreticiler ve çözünürlükleri: Dalle2, Dalle3, IdeogramV1, IdeogramV2, Imagen3, MidjourneyV5.2, MidjourneyV6.1 (1024²); Firefly Image2 ve Image3 (2048², JPEG); FLUX-dev ve FLUX-schnell (512²). |
| Community Forensics-Small | **CC BY-NC-SA 4.0**. Ana setin yaklaşık %11'i, yeniden dağıtılabilir gerçeklerle eşli. 186 parquet, 260 GB. Disk sınırı nedeniyle **alınmadı**. |
| Community Forensics-Eval | CC BY-NC-SA 4.0, 206 GB. **Alınmadı.** |
| İndirilen | Ticari alt kümeden üretici başına 300 görsel (sabit tohum), yaklaşık 3.300 görsel. Parquet dosyaları curl ile indirilip örnekler çıkarıldıktan sonra silindi. |

## 3. MLLM-Generated Image Detection: GPT Image2 & Nano Banana2 (Zhang ve ark., arXiv:2608.01258, 2026)

| | |
|---|---|
| Kaynak | `zr-zhang/MLLM-Generated-Image-Detection-Dataset` (Hugging Face), kod: github.com/xbrainnet/SAP-DSP |
| Lisans | **Apache-2.0**. Kart, kullanımı yapay görsel tespiti araştırmasıyla sınırlıyor; sahtecilik amaçlı kullanım yasak. Bizim kullanımımız bu kapsamda. |
| İçerik | Dört üretici: FLUX.2, GPT Image 2, Nano Banana 2, Qwen Image 2.1. Her biri Texture, Structure ve Hybrid kategorilerinde 3 × 3.000 görsel. Ayrıca 9.000 "Real" görsel. Toplam 45.104 dosya. |
| Gerçekler | Ortalama 0,1 MB küçük JPEG'ler; yapaylar 0,65–2,4 MB PNG. Sınıfla ilişkili biçim/boyut farkı (kısayol riski) nedeniyle **gerçekler alınmadı**. |
| İndirilen | 2.400 yapay görsel, 3,78 GB. Eğitim: NB2 ve GPT2 Texture + Structure (4 × 300). Kalibrasyon: NB2 ve GPT2 Hybrid (2 × 300); Qwen 2.1 ve FLUX.2 (her kategoriden 100). |

## 4. Ek kaynaklar

### 4a. Wikimedia Commons "Taken with <telefon>" kategorileri (yeni telefon gerçekleri)

| | |
|---|---|
| Lisans | Dosya başına: CC0, kamu malı, CC BY veya CC BY-SA. Lisans, yazar ve sayfa `wikimedia_lisans.csv` dosyasına yazılıyor. |
| Seçim | 3. aşamanın önceden yazılmış kuralları (`src/v3_wikimedia.py`):<br>• EXIF'li özgün JPEG, en az 5 MP, 2018 ve sonrası;<br>• kırpılmamış, düzenleme yazılımı yok;<br>• cihaz başına en çok 12, yükleyici başına en çok 6 dosya.<br>Aday listesi 20.000; seçim 2.174. Arkadaş seti ve kilitli test telefonları çıkarıldıktan sonra 2.150 dosya, 231 cihaz kaldı. |
| Durum | Wikimedia özgün dosyalarda sıkı hız sınırı uyguluyor (HTTP 429, 600 sn bekleme). İndirme sırası sabit tohumla karıştırılmış seçim sırasıdır. Bu yüzden protokol sabitlenene kadar inen dosyalar rastgele bir alt küme oluşturur (`protokol_v4.md`). |
| Kim hazırladı | Kategoriler ve dosyalar tek tek Commons kullanıcılarına ait. Yalnızca EXIF'e ve lisansa dayanılıyor; dosya başına kaynak kaydı var. |

### 4b. İncelenip alınmayanlar

- **SCIMD-6** (2025; 6 yeni telefon: Moto G64/G85, Nothing A001, Realme 8 Pro, Redmi, Xiaomi):
  - Zenodo'daki lisans CC BY 4.0, IEEE DataPort'taki Apache-2.0; kaynaklar çelişiyor.
  - Zenodo otomatik isteklere 403 verdi.
  - 6.315 görselin toplamı 66 MB; bu, görüntülerin özgün kamera çıktısı olmadığını düşündürüyor.
- **Forchheim Image Database (FODB):** 27 telefon, sosyal ağ sürümleri var. Resmî indirme adresi ve veri lisansı doğrulanamadı.
- **ForensiCam-215K (ICASSP 2025):** 130 telefon. Yayımlandığı doğrulanamadı.
- **CSAFE Multi-camera Smartphone Image Database (Figshare 2024):** 60 telefon, yaklaşık 50.000 görüntü. Lisans alanı görülemedi; boyutu büyük. İleride değerlendirilebilir.
- Kimin hazırladığı belli olmayan küçük Hugging Face setleri: kullanıcı kuralı gereği eğitime girmez. Bu turda ek değerlendirmeye de alınmadı.

## 5. Mevcut veriyle ilişkisi

- 3. aşama verisi aynen korunuyor: OpenFake yerel alt kümesi, OpenFake HF (Pexels/DOCCI gerçekleri ve 60+ üretici), HDR+.
- Aynı model ailesinden üreticiler hem eskide hem yenide var: HF'de `gpt-image-1/1.5/2`, `nano-banana-2/pro`, `flux.2-*`, `qwen-image`.
  - v4'te GPT Image 2 ve Nano Banana 2 eğitime girdiği için HF kalibrasyonundaki `gpt-image-2` ve `nano-banana-pro` "görülmüş aile" grubuna taşındı.
  - Qwen Image 2.1 ve FLUX.2 (MLLM seti), eğitimde aynı ailenin eski sürümleri (`qwen-image`, `flux.2-dev/klein`) bulunduğu için "görülmemiş sürüm" olarak adlandırılıyor.
