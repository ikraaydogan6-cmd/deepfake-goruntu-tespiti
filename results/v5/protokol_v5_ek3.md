# protokol_v5 ek 3: kilitli test 4 yapay görselleri, plandan sapmalar ve sızıntı kontrolü

- **Tarih:** 12 Aralık 2026, kilitli test 4'ten ÖNCE.
- **Ön koşullar:** Bu ek, `protokol_v5.md` §9, `protokol_v5_ek1.md` ve `protokol_v5_ek2.md` (sha256 `ea090a09…2ec5`) ile birlikte okunur.
- **Model kullanımı:** Model bu sette hiç çalıştırılmadı. Bütün kontroller yalnızca dosya baytları, metaveri ve klasik görüntü özetleriyle yapıldı.
- **Çalıştırma kararı:** Test kullanıcının açık onayıyla ve tek kez çalıştırılacak.

## 1. Yapay görseller (kullanıcı üretti)

| klasör | dosya | biçim |
|---|---|---|
| `data/raw/kilitli4/yapay/gemini` | 70 | JPEG |
| `data/raw/kilitli4/yapay/chatgpt` | 6 | PNG |
| **toplam** | **76** | |

- **Sayı farkı:** Kullanıcının mesajında 73 Gemini görseli yazıyordu; klasörde 70 dosya bulundu. Testte klasördeki ve sabitlenen 70 dosya kullanılır. Eksik 3 dosya sonradan eklenmez, çünkü sabitlemeden sonra ekleme yapılmaz.
- **Üretim:** Kullanıcının beyanına göre görsellerin hepsi tek tek, girdi görseli yüklenmeden üretildi.

## 2. ek2 planından sapmalar (kullanıcı kararı, test öncesi)

| # | Planda | Uygulamada | Sonuç |
|---|---|---|---|
| 1 | 80 istek; tek numaralar Gemini, çift numaralar ChatGPT; dosya adı istek numarasıyla başlar (ek2 §2–3). | ChatGPT kotası bittiği için üreticiler dengeli değil (70 Gemini, 6 ChatGPT). Dosya adlarında istek numarası yok. | İstek bazında birebir eşleşme yapılmaz; istek numarası, tekil kullanım ve oran–istek uyumu dışlama nedeni değildir. Analiz "yapay" sınıfı üzerinden yapılır. Üretici klasörü (gemini/chatgpt) alt grup olarak raporlanır. |
| 2 | Üretici karşılaştırması (Gemini ile ChatGPT). | ChatGPT alt grubunda yalnızca 6 görsel var. | Gemini ile ChatGPT arasında karşılaştırma ya da test yapılmaz. ChatGPT sonucu yalnızca betimleyici olarak (Wilson aralığıyla) verilir. |
| 3 | Görsel oranı istek metninden okunacaktı. | Oran, dosyanın piksel boyutlarından okunur: en yakın 3:4 / 9:16 / 4:3 / 16:9; tolerans 0,03, dışında kalan "diğer". | Oran ayrı bir alt grup tablosu olarak raporlanır (yalnızca betimleyici). |

**Testte değişmeyenler**

- **H2:** Yakalama oranı ≥ 0,85, bütün 76 yapay görsel üzerinden hesaplanır.
- **H1:** Gerçek doğruluğu ≥ 0,90, 117 gerçek fotoğraf üzerinden hesaplanır.
- **Model ve kural:** Eşik, bantlar ve model değişmez.

## 3. C2PA zinciri neden dışlama nedeni sayılmadı

- **İlk taramanın bulgusu:** İlk taramada 70 Gemini görselinin hepsinde C2PA "ingredient / parentOf" kaydı bulundu ve bu kayıtlar önce dışlama nedeni olarak işaretlendi. Bu karar geri alındı.
- **Gerekçe:**
  1. **Bağlantılar dosyanın içinde.** Bütün ingredient bağlantıları dosyanın kendi içindeki önceki manifeste gidiyor (`self#jumbf=…`). Dış bir varlığa giden bağlantı sayısı 0.
  2. **Bütün manifestleri Google yazmış.** 70 dosyada da tek imzalayan "Google C2PA Core Generator Library". Manifest sayısı web indirmelerinde 2 (18 dosya), telefondan alınanlarda 5 (52 dosya).
  3. **Zincir Gemini'nin olağan zinciri.** Eylemler şunlar:
     - `c2pa.created` ("Created by Google Generative AI", kaynak türü `trainedAlgorithmicMedia`);
     - `c2pa.edited` ("Added imperceptible SynthID watermark");
     - telefondan alınanlarda ek olarak `c2pa.opened`, `c2pa.resized` ("Resized by Google Generative AI") ve `c2pa.transcoded`.
     
     Telefondaki 52 dosyadaki `compositeWithTrainedAlgorithmicMedia` ve `algorithmicallyEnhanced` türleri bu büyütme adımından geliyor. Bu adım bir kamera fotoğrafını göstermiyor.
  4. **Girdi görseli işareti yok.** Girdi görselli üretimin işareti `inputTo` ilişkisi. 76 dosyanın hiçbirinde yok. `digitalCapture` kaynak türü de hiçbirinde yok.
  5. **Kilitli 2'de de aynı zincir var.** Kilitli 2'nin 52 Gemini görseli aynı ilişkileri taşıyor:

     | manifest | parentOf | inputTo | composite | dosya |
     |---|---|---|---|---|
     | 4 | var | yok | var | 25 |
     | 3 | var | yok | yok | 20 |
     | 5 | var | yok | var | 6 |
     | 2 | var | yok | yok | 1 |

- **ChatGPT görselleri:** 6 PNG'nin her birinde tek manifest var (OpenAI Media Service API). Eylemler `c2pa.created` ve `c2pa.converted`. ingredient ve inputTo yok.
- **Kural (bundan sonra):** `inputTo` ya da dosya dışı bir kaynağa giden ingredient dışlama nedenidir. `parentOf` ya da ingredient kaydının tek başına varlığı dışlama nedeni değildir.

## 4. Sızıntı kontrolü: yapaylar kilitli 4 gerçeklerinden türetilmiş mi?

Betik `src/v5_kilitli4_sizinti.py`, sonuç `results/v5/kilitli4_sizinti.json`.

**Yöntem**

- **Karşılaştırma kümeleri:** Her yapay görsel, klasördeki 122 gerçek dosyanın hepsiyle karşılaştırıldı (dışlanan 5 dosya dahil). Ayrıca yapaylar kendi aralarında karşılaştırıldı.
- **Ölçüler:** dHash, pHash ve 32×32 gri korelasyon. Tam görüntüye ek olarak merkezden %80 ve %60, dört köşeden %70 kırpımlar ve yatay ayna da kullanıldı; iki yönlü karşılaştırıldı.
- **Şüpheli eşiği:** dHash ≤ 10 ya da pHash ≤ 10 ya da korelasyon ≥ 0,90. Kopya eşiği olan 6'dan gevşek.

**Gömülü küçük resimler**

- C2PA küçük resmi (`c2pa.thumbnail`) hiçbir dosyada yok.
- Telefondan alınan 52 Gemini dosyasındaki EXIF küçük resimleri de gerçeklerle karşılaştırıldı.

**Sonuçlar**

| karşılaştırma | şüpheli çift | en yakın değerler |
|---|---|---|
| yapay ↔ yapay | 0 | en küçük dHash 11, pHash 14; en büyük korelasyon 0,898 |
| yapay ↔ gerçek | 3 | aşağıda; ikisi EXIF küçük resminde de aynı çifti verdi |

Şüpheli 3 çift gözle incelendi:

| yapay | en yakın gerçek | ölçü | inceleme |
|---|---|---|---|
| `gemini/1797106123604.jpg` | `klasor_a/20260919_090907.jpg` | kor. 0,947 (d24/p20) | Ayçiçeği tarlası ve rüzgâr türbini; gerçek fotoğraf dağ ve ağaç manzarası. Benzerlik yalnızca üstte gök, altta yeşil dağılımından. Türetme değil. |
| `chatgpt/file_0000000015588210….png` | `klasor_b/20261208_130937.jpg` | kor. 0,906 (d25/p24) | İkisinde de deniz, küçük ada ve martılar var (aynı tema). Ada, fener, kayalık ön plan ve ufuk farklı; gerçek fotoğraf Kız Kulesi. Yeniden üretim ya da düzenleme değil. |
| `gemini/1797106244965.jpg` | `klasor_b/20260814_221816.jpg` | dHash 8 (p22, kor. 0,56) | Orman şelalesi ile gece aydınlatılmış kule. Rastlantısal dHash yakınlığı. |

**Sonuç:** Hiçbir yapay görsel kilitli 4 gerçeklerinden türetilmemiş ve hiçbiri kopya değil. Hiçbir yapay görsel çıkarılmadı.

## 5. Kopya ve çakışma kontrolleri (`src/v5_kilitli4.py envanter`)

- **SHA-256 ve algısal kopya (eşik 6):**
  - Yapaylar kendi aralarında: 0.
  - Yapaylar ile kilitli 4 gerçekleri arasında: 0.
- **Önceki setlerle çakışma:** 38.921 özetle karşılaştırıldı: kilitli 1/2/3 ve yedekleri, telefon setleri, v5 manifestindeki bütün eğitim/kalibrasyon dosyaları. Ayrıca `data/raw` içinde SHA-256 araması yapıldı. Çakışma 0.
  - En yakın değerler: Gemini için d10–24/p10–22, ChatGPT için p12–16.
  - Kilitli 2'nin Gemini (telefon kaydı) görsellerine en yakın eşleşme hiçbir yapay görselde çıkmadı.
- **C2PA ve metaveri:**
  - 76 dosyanın hepsinde C2PA ve `trainedAlgorithmicMedia` var.
  - inputTo 0.
  - Gemini dosyalarında Google izi, ChatGPT dosyalarında OpenAI izi var.
  - 52 Gemini dosyasında EXIF yazılım alanı "Picasa" (Google Fotoğraflar üzerinden kaydedilmiş). Kamera EXIF'i hiçbir yapay dosyada yok.
- **WhatsApp / ekran görüntüsü adı:** Yapaylarda yok. Gerçeklerde 2 WhatsApp dosyası zaten dışlanmıştı (ek2).

## 6. Format ve boyut dağılımı (kısayol riski)

| grup | n | biçim | kısa kenar (min/ortanca/maks) | MP (ortanca) | JPEG kalitesi | oran |
|---|---|---|---|---|---|---|
| Galaxy A15 | 39 | JPEG | 2296/3060/3060 | 12,5 | 96 | 3:4 36, 4:3 2, 9:16 1 |
| Galaxy S23 Ultra | 38 | JPEG | 2252/2252/2544 | 9,0 | 96–97 | 9:16 36, 16:9 1, 3:4 1 |
| Galaxy S24+ | 33 | JPEG | 3000 | 12,0 | 96–97 | 3:4 26, 4:3 7 |
| iPhone 13 | 7 | HEIF | 3024 | 12,2 | – | 3:4 5, 4:3 2 |
| Gemini | 70 | JPEG | 1512/1728/1752 | 4,0 | 93 (42), 99 (18), 88 (4) | 3:4 41, 9:16 21, 4:3 8 |
| ChatGPT | 6 | PNG | 941/1086/1086 | 1,6 | – | 3:4 4, 9:16 2 |

**Değerlendirme (test öncesi yazıldı)**

- **Biçim ipucu büyük ölçüde siliniyor.** İki model de her görseli aynı ön işlemden geçiriyor:
  - görsel çözülür ve RGB'ye çevrilir;
  - kısa kenar 672'ye (v5) ya da 448'e (v4 A) indirilir;
  - JPEG 90 ile yeniden sıkıştırılır;
  - 3×3 parça çıkarılır.
  
  Bu yüzden PNG/JPEG/HEIF farkı ve özgün JPEG kalitesi doğrudan girdi olarak kalmıyor.
- **Kalan olası ipucu: küçültme oranı.** v5'te küçültme oranları:

  | grup | küçültme |
  |---|---|
  | gerçekler | 3,4–4,6 kat |
  | Gemini | 2,3–2,6 kat |
  | ChatGPT | 1,4–1,6 kat |

  Küçültme miktarına bağlı doku/yumuşama farkı bir kısayol olabilir. Bu, protokol_v5'in boyut kontrolünün konusu; seçilen model o kontrolden geçti. Yine de bu, sonuçların yorumunda sınırlılık olarak raporlanacak.
- **Oran dağılımı iki sınıfta benzer.** Gerçeklerde 9:16 neredeyse yalnızca S23 Ultra'dan geliyor. Bu yüzden oran alt grubu telefonla karışık okunmalı.

## 7. Son set ve sabitleme

- **Gerçek:** 117 (ek2'deki sabitleme, değişmedi).
- **Yapay:** 76 (Gemini 70, ChatGPT 6), `kilitli4_sabitleme.json` dosyasına ayrı bir parti olarak eklendi ("ekler", 2026-12-12T23:48:39).
- **Toplam:** 193 dosya.
- **SHA-256 özetleri:**

| dosya | sha256 |
|---|---|
| `results/v5/kilitli4_sabitleme.json` | `c36457ba9306ae38e0e1797dfd4261e620f6caede3b42f0da836a876429b7444` |
| `results/v5/kilitli4_envanter.csv` | `2ef30acbccb0a9325e1c76e51af118c9954909fbfd508b7560f85a0aae35755d` |
| `results/v5/kilitli4_sizinti.json` | `4710a8bbca52f6d2339acfa209df9e8227a03350284892e1de26e43a5ecb3a8d` |
| `src/v5_kilitli4.py` | `402b658ec9157b5b98366f8f49b9a26bfa10930ed342fb33e3cc7fffd2ac1e29` |
| `src/v5_kilitli4_sizinti.py` | `ba3f85c57aa2c3b5d91770ec38aeb5baaecf60ab066f0ed46b01715d45b301d9` |
| `src/v5_kilitli4_test.py` | `3e57558966f43e22b89f756f1d79aa610975b2d31aa16521128459eb26885fe6` |

## 8. Test edilecek modeller ve ölçütler (değişmez)

**Birincil model: v5**

- Model: `v5_b8_ema_w_r336`, seçim kuralı §7 + ek1 ile seçildi.
- Ayarlar: 336 giriş, kısa kenar 672, 3×3 parça. Eşik 0,18; belirsiz bant 0,24–0,285.
- `results/v5/v5_kural.json`: `ca01a52355bc93680404339675809fc22248c1efbb07469a851dd3ef50d0a956`
- `results/models/v5_v5_b8_ema_w_r336_best.pt`: `cc5725dc1278778cbc3e10bf0b00f83b1d99687abdbbfcc28e5112a7ceec4c3b`

**Yan yana model: v4 A**

- Model: `v4_l14_l4`.
- `results/v4/v4_kural.json`: `b3d4b7a2292e8301f600dffd9650da047485147df46493df0f30ccd0569b1919`
- `results/models/v4_v4_l14_l4_best.pt`: `6a63f988d928d09326fd063806b260c6b5a7a7f77672f309435336aead936047`

**Ölçütler**

- Genel ölçütler:
  - gerçek doğruluğu (H1);
  - yakalama (H2);
  - dengeli doğruluk (telefon/üretici içinde bootstrap, 2000 tekrar);
  - AUC (bootstrap);
  - Wilson aralıkları;
  - bant dağılımı.
- Alt gruplar: telefon/üretici, kişi/grup, telefon modelinin eğitimde görülüp görülmediği, görsel oranı (bu ekle eklendi; betimleyici).
- Eşli karşılaştırma: v5 ile v4 A arasında, sınıf başına McNemar kesin testi ve dengeli doğruluk farkı (bootstrap).

**Kurallar**

- Test bir kez çalıştırılır. `kilitli4_BASLADI.json` varsa betik yeniden çalışmayı reddeder.
- Ön işlem tutarlılık kontrolü (≤ 0,02) geçmeden test başlamaz.
- Sonuç görüldükten sonra model, eşik ve bantlar değiştirilmez.
