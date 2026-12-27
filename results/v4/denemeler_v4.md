# v4 (yeniden eğitim) karar günlüğü

Bu dosyada v4 kararları ayrıntılı tutulur; özetleri `results/v3/denemeler.md` dosyasına da yazılır.

## 2026-12-06

### Kilitli test 3 (arkadaş seti): indirme
- Kaynak: kullanıcının verdiği Drive klasörü. Model ÇALIŞTIRILMAYACAK; set yeni model bitene kadar kapalı kalacak.
- Dosya listesi iki ayrı yolla çıkarıldı:
  - gdown 6.5.2 (`skip_download`): 451 dosya. Eski gdown sürümlerindeki 50 dosya sınırı bu sürümde yok.
  - Drive'ın `embeddedfolderview` sayfasının özyinelemeli taranması (`src/v4_drive_say.py`): 451 dosya.
  - İki listenin kimlikleri birebir aynı.
- Klasörler: kök 175, `ikinci100` 100, `ikinci100/aifotiklerzafo` 25, `proje_foto/ilk100` 100, `üçüncü51` 51.
  - Uzantılar: 251 jpeg, 190 jpg, 10 heic.
- İndirme dosya kimliğiyle tek tek yapılıyor (`src/v4_arkadas_indir.py`); var olan dosyalar atlandığı için kaldığı yerden sürüyor.
  - Aynı adlı iki dosyada ikincisine `__<id>` eki veriliyor (kökte `IMG-20261129-WA0029.jpg` iki kez var).
  - Kayıt: `arkadas_indirme_manifest.json`.

### İnternet veri setleri: indirme kararları
- **Disk:** 54 GB boş. Bu yüzden yalnızca dengeli alt kümeler indiriliyor.
- **Bant genişliği:** hat yaklaşık 3,5 MB/s. Kullanıcının asıl seti olduğu için arkadaş seti önceliklendirildi.
- **VISION** (CC BY-SA 4.0):
  - Sunucu bağlantı başına yaklaşık 30 KB/s veriyor; ilk plan (cihaz başına 60 özgün + 20 WA + 20 FB) yaklaşık 18 saat sürerdi.
  - Plan cihaz başına 30 özgün `nat` + bunların 15'inin WhatsApp (`natWA`) ve Facebook (`natFBH`) sürümlerine indirildi: 2.100 dosya, 8 paralel bağlantı.
  - Seçim sabit tohumla yapıldı, içeriğe bakılmadı. `flat` (duvar/gökyüzü) görüntüleri doğal içerik olmadığı için alınmadı.
- **Community Forensics, ticari alt küme** (CC BY 4.0; 11 üretici, 14.918 görsel, 16,6 GB, iki parquet):
  - Üretici başına 300 görsel çıkarılıyor: Dalle2, Dalle3, Firefly Image2/3, FLUX-dev/schnell, IdeogramV1/V2, Imagen3, Midjourney 5.2/6.1.
  - `hf_hub_download` (xet) işlemi 1 GB'ı aşan bellek kullandı ve durduruldu. Yerine curl ile doğrudan diske, kaldığı yerden indirme konuldu. Örnekler çıkarıldıktan sonra parquet silinecek. Arkadaş seti bitince başlayacak.
  - Community Forensics-Small (cc-by-nc-sa, 260 GB) ve Eval (206 GB) boyut nedeniyle alınmadı.
- **MLLM-Generated Image Detection** (Zhang ve ark., arXiv:2608.01258; Apache-2.0; FLUX.2, GPT Image 2, Nano Banana 2, Qwen Image 2.1; her biri 9.000):
  - Yalnızca yapaylar alınıyor. Setin "Real" klasörü ortalama 0,1 MB küçük JPEG'lerden, yapaylar ise 1–2,4 MB PNG'lerden oluşuyor. Bu fark sınıfla ilişkili bir boyut/biçim kısayolu olur.
  - Eğitime: Nano Banana 2 ve GPT Image 2 (Texture + Structure, her biri 300).
  - Kalibrasyona:
    - Nano Banana 2 ve GPT Image 2 Hybrid (her biri 300): görülmüş üretici, görülmemiş kategori.
    - Qwen Image 2.1 ve FLUX.2 (her biri 3 × 100): eğitimde görülmemiş sürümler.
- **Ek gerçek telefon kaynağı: Wikimedia Commons** ("Taken with ..." kategorileri, dosya başına CC lisansı).
  - 3. aşamadaki aday listesi kullanılıyor: 8.940 uygun aday, 233 cihazdan 2.174 seçim.
  - O zaman HTTP 429 alınmıştı; bugünkü deneme HTTP 200 verdi.
  - Arkadaş setinin cihaz modelleri envanterden çıkınca bu modeller dışlanacak, sonra indirme başlayacak.
- **SCIMD-6** (2025, 6 yeni telefon) incelendi. Zenodo otomatik istekleri reddetti (403). 6.315 görsel için 66 MB olması özgün fotoğraf olmadıklarını düşündürüyor. Alınmadı.

### Kilitli test 3: envanter ve sabitleme (model çalıştırılmadı)
- Envanter `src/v4_arkadas_envanter.py` ile çıkarıldı.
  - Kontroller: EXIF, C2PA/XMP, JPEG kalitesi, set içi kopya (SHA-256 + dHash/pHash ≤ 6), kilitli 1/2 ve telefon setiyle algısal karşılaştırma, data/raw'ın tamamıyla SHA-256 karşılaştırması (175.382 dosya).
- **Bulgu 1:** Setteki 26 yapay görselin hiçbiri yeni değil.
  - 21'i kilitli test 2'nin kendi Gemini görselleriyle birebir aynı.
  - 5'i, kilitli test 2 sırasında inputTo nedeniyle silinen eski sürümler.
  - Hepsi dışarıda bırakıldı. Bu yüzden set yalnızca gerçeklerden oluşuyor.
- **Bulgu 2:** 40 gerçek fotoğraf kilitli test 1 ile birebir aynı (Redmi Note 13 Pro, 23117RA68G, Snapchat); dışarıda bırakıldı.
- **Bulgu 3:** İki iPhone fotoğrafının XMP'sinde `compositeWithTrainedAlgorithmicMedia` var (Apple yapay zekâ düzenlemesi).
  - Bunlar "yapay" sayılmadı. "Düzenleme izi" kuralıyla dışlandı.
  - Gerekçe: kısmi düzenleme, tam üretim değil; proje kısmi düzenleme için tasarlanmadı.
- **Bulgu 4:** Önizleme sayfalarına bakıldı (yalnızca küçük resimler; model yok). ek4'ün "ilgisiz içerik" kuralıyla 12 dosya dışlandı: ekran/TV fotoğrafı 5, kitap sayfası 1, basılı fotoğrafın fotoğrafı 1, çizim/resim 5.
  - Gerekçeler `kilitli3_elle_kararlar.csv` dosyasında.
  - Drive adlarındaki NFD "ü" yüzünden bir karar ilk turda uygulanmamıştı; NFC normalleştirmesiyle düzeltildi.
- **Kalan set:** 354 gerçek fotoğraf.
  - iPhone 17: 246
  - Xiaomi 2312DRA50G: 93
  - Redmi Note 8: 15
  - Sabitleme: `kilitli3_sabitleme.json`, SHA-256 `3e2ed7cd…1f156`.
  - Özet: `kilitli3_envanter.md`.

### İnternet veri setleri
- Ayrıntılar `veri_setleri.md` dosyasında.
- **Community Forensics:** İlk parquet'ten 1.736 örnek çıkarıldı. Parquet, ParquetFile kapatılmadığı için silinemedi; elle silindi ve betik düzeltildi.
- **VISION:** 8 bağlantıda sunucu 429 vermeye başladı. 3 bağlantıya inildi; 429 gelince 120 sn bekleniyor.
- **Wikimedia:**
  - 4 sn ve 30 sn beklemeyle de yaklaşık 8–10 dosyada bir 429 (600 sn) alındı. Hız saatte yaklaşık 30–40 dosya.
  - Karar: seçim sırası zaten rastgele olduğu için veri dondurma anına kadar inenler kullanılacak (protokol §3.4).
  - Arkadaş seti ve kilitli telefonlar seçimden sonra çıkarıldı; diğer seçimler değişmedi: 24 dosya çıktı, 2.150 dosya / 231 cihaz kaldı.

### Protokol v4 (eğitimden önce sabitlendi)
- `protokol_v4.md`, SHA-256 `3da72c3d…8c63` (`protokol_v4.sha256`). Kuyruk her başlangıçta bu özeti doğruluyor.
- **Bölme:**
  - VISION: cihaz MODELİNE göre özet ile (yaklaşık %37 kalibrasyon).
  - Wikimedia: v3 cihaz özet kuralı.
  - HDR+: Nexus 5/5X kalibrasyonda (tek başına değil, dört gerçek kaynağından biri).
  - Galaxy A17: kalibrasyonda.
- Kuru denemede (o anda inmiş dosyalarla) eğitim ve kalibrasyon cihazlarının kesişimi boş çıktı.
- **Sosyal sürümler eğitime alınmadı.** Gerekçe: yapaylarda karşılığı yok; "WhatsApp izi = gerçek" kısayolu oluşur. Kalibrasyonda ayrı alt grup olarak ölçülecek.
- **Kalibrasyon ölçütü:** dört gerçek kaynağı eşit (kaynak içinde cihaz eşit) ve üç yapay grubu eşit (grup içinde üretici eşit). Yapay grupları: görülmemiş, güncel aile, OpenFake.
  - Ana ölçüt: gerçeklerde cihaz yarılarıyla çapraz katlı dengeli doğruluk.
  - Gerekçe: v3'te cihaz eşit ağırlık HDR+'ı baskın yapıyordu. Kaynak eşit ağırlık bunu önlüyor.
- **Adaylar:**
  - A: v3 tarifinin aynısı.
  - B: A + eğitimdeki telefon gerçekleri ×2. Kilitli test 2'deki hata telefon gerçeklerinde olduğu için seçildi.
- **Seçim kuralı:** fark < 0,01 ise A seçilir. Boyut kontrolü ölçütleri: ortalama mutlak fark ≤ 0,05, yanlış "yapay" artışı ≤ 10 puan.
- **Son değerlendirme:** kilitli test 3'te iki model bir kez. Set yalnızca gerçek olduğu için birincil ölçüt gerçek doğruluğu (Wilson aralığı, McNemar, cihaz içi bootstrap).

### Kesinti dayanıklılığı
- `src/v4_kuyruk.py` adımları:
  - indirmeleri bekleme ve yeniden deneme,
  - çakışma, manifest, önbellek, boyut,
  - mevcut modelin ölçümü,
  - A ve B eğitimi,
  - seçim.
- Her adım `kuyruk_durum.json` dosyasına yazılıyor.
- Eğitim her 300 adımda ve her epoch sonunda kontrol noktası kaydediyor.
- Başlangıç klasöründe `deepfake_v4_egitim.lnk` → `egitim_devam.bat`. Kuyruk bitince kısayol kendini siliyor.
- Kuyruk 13:35'te başlatıldı.
- 13:37: Community Forensics indirme betiği çalışırken düzenlenmişti. Bash, betiği kaldığı bayt konumundan okuduğu için döngüden sonraki satırlar bozuk çalışabilirdi. Bu yüzden indirme durduruldu ve yeni betikle yeniden başlatıldı; curl kaldığı yerden devam etti.
  - Çıkarıcıya bir sınır eklendi: bir üretici başka parquet'te zaten alınmışsa toplam 300'ü aşmıyor. Yalnızca Firefly_Image2 iki dosyaya orantılı bölünüyor.
- **Süre tahmini (13:40):**
  - Community Forensics dosya 1: yaklaşık 3 MB/s ile kalan yaklaşık 5 GB, 30 dakika civarı.
  - VISION: sunucu sınırlı, dakikada 2–4 dosya. Kalan yaklaşık 1.550 dosya, 7–13 saat.
  - Ardından çakışma kontrolü + önbellek + mevcut model ölçümü yaklaşık 1 saat sürecek, A ve B eğitimi toplam yaklaşık 3–4 saat.
  - Kuyruk tahminen yarın (7 Aralık) öğleden sonra bitecek.
- Community Forensics tamamlandı: 11 üretici × 300 = 3.300 görsel. Geçici parquet dosyaları silindi; boş disk 45 GB.

### Veri donduruldu (21:13) ve kopya/çakışma kontrolü (`cakisma_kontrolu.md`)
- **Dondurulan veri:**
  - VISION: 2.100/2.100 dosya, 3,43 GB.
  - Wikimedia: 313 dosya. İndirme kuyruk tarafından durduruldu.
  - Community Forensics: 3.300 görsel.
  - MLLM: 2.400 görsel.
- **SHA-256:** Kilitli ya da eski verilerle birebir eşleşme yok. Community Forensics içinde 7 birebir kopya bulundu (Firefly_Image2 5, FLUX-schnell 1, MJ 5.2 1); kopyalar çıkarıldı.
- **Kilitli setlerle algısal eşleşme (12):**
  - Hepsi aynı tek kilitli-1 Gemini görseline karşı yalnızca dHash ile eşleşiyor; pHash uzaklığı 26–34. Yani gerçek kopya değil: o görselin düşük ayrıntılı dHash'i birçok görsele yakın düşüyor.
  - Kural gereği (dHash ≤ 6 ya da pHash ≤ 6) yine de çıkarıldı. Kayıp 12 dosya, zararsız.
- **Yeni setlerin kendi içinde algısal çift: 91** (MLLM 82, Community Forensics 9). Her çiftin ikinci dosyası çıkarıldı. VISION'daki aynı sahnenin WA/FB sürümleri beklenen eşleşmelerdir ve çıkarılmadı.
- **Manifest:**
  - Kopya/çakışma nedeniyle 95 satır çıktı. Listedeki diğer 2 dosya zaten manifestte değildi.
  - Toplam 30.538 satır.
  - Eğitim 134 cihaz, kalibrasyon 60 cihaz; **iki tarafın cihaz kesişimi boş**.
  - VISION: eğitim 658, kalibrasyon 390 özgün + 195 WA + 195 FB.
  - Wikimedia: eğitim 224, kalibrasyon 88.

### Boyut dağılımı (`boyut_dagilimi.json`, eğitimden önce; özgün kısa kenar)
- **Eğitim:**
  - Gerçek: 11.008 dosya, ortanca 667 px. %37'sinin kısa kenarı 512'nin altında; bunların çoğu OpenFake gerçekleri (ortanca 480).
  - Yapay: 13.873 dosya, ortanca 896 px. Yalnızca %2'sinin kısa kenarı 512'nin altında.
- **Kalibrasyon:**
  - Gerçek: ortanca 960 px.
  - Yapay: ortanca 1.015 px.
- **Telefon gerçekleri çok büyük:** VISION 1.536–2.448 px, Wikimedia ve HDR+ yaklaşık 3.000 px. Yapaylar 768–1.024 px aralığında.
- **Kısayol riski:** "büyük = gerçek" kısayolu riski sürüyor. Önlemler sınıftan bağımsız:
  - önbellek ≤ 768 px,
  - eğitim ölçeği U(336, 512),
  - kısa kenarı 512'nin altındaki görseller her iki sınıftan da eğitime alınmıyor.
- **Kontrol:** etki §7'deki boyut kontrolüyle (1536/1024/768 küçültme ve JPEG 75) ölçülecek.
- **Biçim:** gerçeklerin hepsi JPEG; yapayların %35'i PNG. Biçim farkı önbellekte JPEG 97'ye çevirme ve eğitim JPEG artırmasıyla siliniyor.

### Mevcut model (clipft_l14_l4) v4 kalibrasyonunda (`deneme_mevcut_clipft_l14_l4.json`)
- Ana ölçüt (çapraz katlı dengeli doğruluk): **0,903**. AUC 0,960. Eşik 0,278. Bantlar 0,162 / 0,461.
- Sonuç iyimser, çünkü kalibrasyonun bir kısmı mevcut modelin 3. aşama seçiminde kullanılmıştı.
- **Gerçek doğruluğu (eşik 0,278):**
  - VISION 0,97
  - Wikimedia 0,92
  - Galaxy 0,98
  - HDR+ 1,00
  - WhatsApp 0,98, Facebook 0,97
- **Yakalama:**
  - OpenFake 0,99
  - Görülmemiş üreticiler 0,93
  - **Güncel aile (Gemini/ChatGPT, NB2, GPT Image 2) 0,65.** En zayıf nokta bu.
- **Sabit eşiklerde:**
  - 0,202: dengeli 0,908
  - 0,455: dengeli 0,882; güncel aile yakalaması 0,51
- **Not:** Bu kalibrasyondaki eski VISION telefonlarında (2013–2016) mevcut model gerçekleri iyi tanıyor. Kilitli test 2'de ise yeni telefonlarda başarısız olmuştu. Kalibrasyon setinin yeni telefon zinciri sorununu tam yansıtmayabileceği not edildi.
- **Eğitim A** 22:12'de başladı.

## 2026-12-07: eğitim ve seçim tamamlandı (kuyruk 00:44; Başlangıç kısayolu silindi)

| model | ana | eşik | AUC | gerçek: VISION / Wiki / Galaxy / HDR+ | yakalama: OpenFake / güncel aile / görülmemiş | bantlar |
|---|---|---|---|---|---|---|
| **A v4_l14_l4** (en iyi epoch 1) | **0,941** | 0,081 | 0,992 | 0,99 / 0,90 / 0,91 / 0,95 | 0,99 / 0,87 / 0,98 | 0,126 / 0,164 |
| B v4_l14_l4_tel2 (en iyi epoch 4) | 0,924 | 0,212 | 0,986 | 0,99 / 0,87 / 0,89 / 0,98 | 0,99 / 0,79 / 0,98 | 0,249 / 0,498 |
| mevcut clipft_l14_l4 (iyimser) | 0,903 | 0,278 | 0,960 | 0,97 / 0,92 / 0,98 / 1,00 | 0,99 / 0,65 / 0,93 | 0,162 / 0,461 |

- **Seçim (kural §7):** A'nın ana ölçütü daha yüksek, bu yüzden önce A denendi. A boyut kontrolünden geçti:
  - en büyük ortalama mutlak fark 0,007,
  - yanlış "yapay" artışı yok.
  - **Seçilen: A.** Kural `v4_kural.json` dosyasında: eşik 0,081, bantlar 0,126 / 0,164.
- **WhatsApp/Facebook (ayrı satır):** A'da gerçek doğruluğu 0,985 / 0,979.
- **En büyük kazanç güncel aile yakalamasında:** 0,65'ten 0,87'ye çıktı.
- **Dikkat edilecek nokta (kural değiştirilmedi, yalnızca not):**
  - A'nın eşiği çok düşük (0,081) ve bandı çok dar (0,126–0,164). Gerçek puanları sıfıra çok yakın toplanıyor.
  - En iyi epoch 1, yani model kısa eğitimde en iyi.
  - Kilitli test 2'deki sorun, eşiğin yeni telefonlara taşınmamasıydı. Düşük ve dar eşik bu açıdan risk taşıyor: yeni bir telefonun puanları biraz kayarsa gerçekler "yapay" görünebilir.
  - Kalibrasyondaki Galaxy ve Wikimedia gerçek doğruluğu 0,90–0,91. Bu, yeni telefonlarda zayıflığın sürebileceğini düşündürüyor.
  - Bu risk kilitli test 3'te (yalnızca gerçek, 3 yeni telefon) doğrudan ölçülecek.

## 2026-12-07: kilitli test 3

### Ek 1 (testten önce)
- `protokol_v4_ek1.md` yazıldı ve SHA-256 ile sabitlendi: `be576b1c…ba64` (`protokol_v4_ek1.sha256`). Kullanıcının isteği doğrultusunda:
  - **Birincil analiz değişmedi:** A modeli, eşik 0,081, bantlar 0,126 / 0,164.
  - **Mevcut model** iki kuralla raporlanacak: eşik 0,202 ve ek4 kuralı (0,455; bantlar 0,33 / 0,56).
  - **B modeli** yalnızca betimleyici olarak eklendi: eşik 0,212, bantlar 0,249 / 0,498. Gerekçe: A'nın eşiği düşük ve bandı dar. B ile model seçimi yapılmayacak.
- Eşli karşılaştırmalar: A ile mevcut (0,202), A ile mevcut (0,455), A ile B (betimleyici). Her biri için kesin McNemar testi ve telefon içinde 2000 tekrarlı bootstrap.
- **Kararlar ve gerekçeleri:**
  - **Ön işlem:** kilitli test 2'deki yol kullanıldı: önbellek eşdeğeri (≤ 768, JPEG 97), sonra 448 + JPEG 90 ve 9 parça. Kalibrasyon puanlarıyla aynı olmalı.
  - **Tutarlılık kontrolü:** Bunu doğrulamak için testten önce 8 kalibrasyon görselinde (kilitli veri değil) betiğin puanı kalibrasyon puanlarıyla karşılaştırıldı.
    - En büyük mutlak fark: A 0,003, mevcut 0,002, B 0,006. Sınır 0,02; geçti.
    - Gerekçe: A'nın bandı yalnızca 0,04 genişliğinde; ön işlem farkı sonucu bozmamalı.
  - **Kuru çalıştırma:** rapor ve grafik kodu, kilitli görsel açılmadan rastgele puanlarla sınandı. Grafikteki etiket hatası (ondalık virgül) düzeltildi; histogramlar telefon bazında yığılmış hâle getirildi.
- **Çalıştırma:** test 12:57'de bir kez başlatıldı. 354 SHA-256 özeti doğrulandı ve `kilitli3_BASLADI.json` yazıldı.

### Kilitli test 3 sonuçları (12:57–13:5x; tek çalıştırma; `kilitli3_sonuc.md`)

| kural | gerçek doğruluğu (354) | %95 Wilson | bant: gerçek / belirsiz / yapay |
|---|---|---|---|
| **A, eşik 0,081 (birincil)** | **258 = 0,729** | 0,680–0,772 | 299 / 18 / 37 |
| mevcut, 0,202 | 261 = 0,737 | 0,689–0,780 | – |
| mevcut, ek4 (0,455) | 333 = 0,941 | 0,911–0,961 | 315 / 33 / 6 |
| B, 0,212 (betimleyici) | 273 = 0,771 | 0,725–0,812 | 289 / 48 / 17 |

- **Telefon bazında (A / mevcut 0,202 / mevcut 0,455 / B):**
  - iPhone 17: 0,695 / 0,691 / 0,927 / 0,760
  - Redmi Note 13 Pro: 0,785 / 0,849 / 0,978 / 0,796
  - Redmi Note 8: 0,933 / 0,800 / 0,933 / 0,800
- **Eşli karşılaştırmalar:**
  - A ile mevcut (0,202): fark −0,008, McNemar p = 0,81, bootstrap [−0,054; 0,037]. **Fark yok.**
  - A ile mevcut ek4 (0,455): fark −0,212, p ≈ 1e−21. Mevcut kural gerçeklerde açıkça daha iyi.
  - A ile B: fark −0,042, p = 0,058 (betimleyici).
- **Yorum (kural değiştirilmedi):**
  - Yeni model A gerçek fotoğraflarda eski resmi kural (0,202) kadar başarılı. Ama A'nın düşük eşiği, yeni telefonlardaki gerçeklerin %27'sine "yapay" dedirtiyor.
  - Kalibrasyonda A'nın telefon gerçeklerindeki yanlış "yapay" oranı yalnızca %1,5–9 idi. Yani **eşik yeni telefonlara yine tam taşınmadı.** Kilitli test 2'deki sorun hafifledi ama sürüyor.
  - A'nın üç bandında yanlış "yapay" oranı %10,5. ek4 kuralında %1,7, B'de %4,8.
  - Set yalnızca gerçeklerden oluştuğu için yüksek eşikli kural (0,455) bu testte doğal olarak avantajlı.
    - Yakalama ölçülemedi. Kalibrasyonda 0,455 eşiğinde mevcut modelin güncel aile yakalaması 0,51; A'nın kendi eşiğinde 0,87.
    - Bu nedenle "hangi kural daha iyi" sorusu bu testle yanıtlanamaz; yalnızca gerçek tarafı ölçüldü.
  - Puanlar bütün modellerde en yüksek iPhone 17 fotoğraflarında. En zayıf klasör `ikinci100`.
- **Ek bulgu (kalibrasyon, `A_kalibrasyon_bantlari.json`):** A, OpenFake doğrulama gerçeklerinin (küçük web görselleri; protokol gereği ölçüt dışı) %53'üne tek eşikte "yapay" diyor.
  - İnternetten alınmış küçük gerçek görsellerde A'nın yanlış alarm riski yüksek.
  - Bu bilgi demoya uyarı olarak yazılacak.

### Demo (testten sonra)
- Yedek: `app/app_v3_clipft_l14_l4.py`.
- `app/app.py` artık A modelini kullanıyor; model dosyası ve eşikler `v4_kural.json` dosyasından okunuyor. Bantlar 0–12,6 gerçek, 12,6–16,4 belirsiz, 16,4–100 yapay.
- HEIC desteği eklendi (pillow-heif).
- **Uyarılar:**
  - Kilitli test 3'ün gerçek rakamları: 258/354; üç bantla %84,5 / %5,1 / %10,5; iPhone 17 %69,5.
  - Kilitli test 2'nin resmi sonucu, önceki modelle ve "bu model kilitli test 2'de çalıştırılmadı" notuyla.
  - Kalibrasyon rakamları ayrıca "kalibrasyon" diye belirtildi.
  - Eşiğin yeni telefonlara taşınmadığı (%1–10 → %27) ve küçük web görsellerinde yanlış "yapay" riski yazıldı.
- **Doğrulama:** `demo_baslat.bat` ile açıldı ve sunucu yaklaşık 60 sn'de hazır oldu. Kilitli olmayan örnekler denendi:
  - GenImage gerçek fotoğrafları 3/3 "gerçek".
  - Midjourney ve SD 1.5 örnekleri "yapay"; BigGAN örneği "gerçek" (eski GAN üreticisi).
  - HEIC'e çevrilmiş bir örnek de doğru okundu.
  - Deneme bitince sunucu kapatıldı.

### Word raporu
- Yedek: `results/rapor/Proje_Raporu_yedek_asama4_oncesi.docx`. Bölüm `src/v4_rapor_word.py` ile XML düzenlenerek eklendi; Word COM kullanılmadı.
- **Eklenen bölüm:** "12. Aşama 4: İnternet Verisiyle Yeniden Eğitim ve Kilitli Test 3".
  - Alt bölümler 12.1–12.8.
  - Tablo 11–14, Şekil 12.
  - Bütün rakamlar sonuç dosyalarından okunuyor.
  - Sayılardan sonraki Türkçe ekler, sayının okunuşuna göre otomatik üretiliyor.
- **Diğer güncellemeler:**
  - Özet: 3. aşama paragrafındaki "henüz sınanmamıştır" cümlesi düzeltildi ve 4. aşama paragrafı eklendi.
  - Bölüm 10'a 4. aşama sonuç paragrafı eklendi.
  - 11.7'deki "set henüz alınmamıştı" cümlesi güncellendi.
  - İçindekiler'e 12. bölüm eklendi; sayfa numaraları önizlemeden alındı.
  - Yapay zekâ beyanına 4. aşama eklendi.
- **Yeni kaynaklar:** [23] VISION, [24] Community Forensics, [25] MLLM benchmark, [26] Wikimedia Commons.
  - Crossref ve arXiv yanıtları `results/rapor/kaynak_kontrol/v4_*` dosyalarında.
  - VISION: Crossref, c. 2017, sayı 1, makale 15.
  - Community Forensics: Crossref DOI 10.1109/CVPR52734.2025.00772, ss. 8245–8257.
  - MLLM benchmark: arXiv kaydından altı yazar ve başlık.
- **Doğrulama:** docx doğrulayıcısı geçti. Edge (docx-preview) önizlemesi 28 sayfa; Word'de açılarak bakılmadı.
