# v4 protokolü: yeni telefonlara genelleşen modelin yeniden eğitimi

- **Tarih:** 2026-12-06.
- **Yazılma zamanı:** v4 verisiyle hiçbir model eğitilmeden ve v4 kalibrasyon setinde hiçbir model çalıştırılmadan önce yazıldı.
- **Sabitleme:** SHA-256 özeti `protokol_v4.sha256` dosyasına yazıldı. İş kuyruğu (`src/v4_kuyruk.py`) her başlangıçta bu özeti doğrular; özet uyuşmazsa eğitim başlamaz.
- **Kilitli setler:**
  - Kilitli test 1 ve kilitli test 2 bu aşamada hiçbir modelde çalıştırılmaz.
  - Kilitli test 3 (arkadaş seti; `kilitli3_sabitleme.json`, 354 dosya) yalnızca §8'deki son değerlendirmede bir kez kullanılır.
  - Üç kilitli set de hiçbir eğitim, kalibrasyon, eşik veya seçim adımında kullanılmaz.

## 1. Amaç

- Kilitli test 2'de görülen sorun: model sıralamayı iyi yaptı (AUC 0,937), ancak kalibrasyonda seçilen eşik yeni telefonlara taşınmadı (gerçek doğruluğu 7/52).
- Amaç, eğitimi ve eşik seçimini daha çok sayıda ve farklı telefonla yapmak. Eşik yalnızca **eğitimde görülmemiş telefonlarla**, yapay tarafta da **eğitimde görülmemiş üreticilerle** birlikte seçilecek.

## 2. Önceki aşamadan kalanlar (değişmez)

- **Model ailesi:** CLIP ViT-L/14 (`vit_large_patch14_clip_224.openai`, timm). Son K blok, son norm ve sınıflandırma başı eğitilir.
- **Ön işlem (sınıftan bağımsız, iki sınıfa aynı):**
  - Önbellek: EXIF yönü düzeltilir, kısa kenar ≤ 768'e indirilir, JPEG 97 ile kaydedilir.
  - Eğitim artırması:
    - %50 olasılıkla JPEG 60–95 ön sıkıştırma,
    - kısa kenar U(336, 512),
    - JPEG U(70, 96),
    - rastgele 224 kırpma ve yatay çevirme.
  - Eğitime yalnızca önbellekte kısa kenarı ≥ 512 olan görseller girer. Sınıflar sabit tohumla dengelenir: fazla olan sınıf alt örneklenir.
  - Değerlendirme: kısa kenar 448 + JPEG 90, ardından 3×3 = 9 parça; puan, parça olasılıklarının ortalamasıdır.

## 3. Veri ve bölmeler

### 3.1 Dışlamalar

- **Telefon modelleri:** `haric_cihazlar.json` dosyasındaki modeller eğitimden ve kalibrasyondan çıkarılır. Eşleşme alt dize iledir; örneğin "iPhone 17" eşleşmesi "iPhone 17 Pro"yu da çıkarır.
  - Arkadaş seti: iPhone 17, Xiaomi 2312DRA50G, Redmi Note 8.
  - Kilitli 1 ve 2: iPhone 15, Redmi Note 13 Pro, 23117RA68G, 2303CRA44A, 2303ERA42L, Redmi Note 12S.
- **Kopya ve çakışmalar:** `src/v4_cakisma.py` dosyaları `cakisma_haric.txt` listesine yazar ve bunlar manifestten çıkarılır. Kontroller:
  - SHA-256 ile data/raw'ın tamamına karşı,
  - algısal özetle (dHash/pHash ≤ 6) kilitli 1, kilitli 2 ve arkadaş setine karşı,
  - yeni setlerin kendi içinde.
- **Sosyal medya sürümleri:** VISION'ın WhatsApp/Facebook sürümleri **eğitime girmez**. Yapaylarda bunların karşılığı yok; eğitime girerlerse "sosyal medya izi = gerçek" kısayolu oluşur. Bu sürümler yalnızca kalibrasyon cihazlarında, ayrı alt grup olarak ölçülür.

### 3.2 Gerçek fotoğraflar

| Kaynak | Eğitim | Kalibrasyon | Bölme kuralı |
|---|---|---|---|
| VISION (35 cihaz, 2013–2016) | `vision` | `vision_cal` (özgün); `vision_cal_wa`, `vision_cal_fb` (ayrı) | Cihaz **modeline** göre: sha256("vision-" + model)[0] < 96 → kalibrasyon (yaklaşık %37). Aynı modelin farklı örnekleri aynı tarafta kalır. |
| Wikimedia Commons (2018+ telefonlar) | `wiki_phone` | `wiki_phone_cal` | v3 kuralı: sha256(cihaz)[0] < 64 → kalibrasyon (yaklaşık %25) |
| HDR+ (Google Nexus/Pixel) | `hdrplus` (Nexus 6/6P, Pixel, Pixel XL) | `hdrplus_cal` (Nexus 5, 5X) | v3 ek 2 |
| Samsung Galaxy A17 (54) | – | `galaxy_a17` | kalibrasyon |
| OpenFake yerel ve HF Pexels/DOCCI | eğitim | OpenFake val gerçekleri (ölçütte kullanılmaz) | v3 |

- Kalibrasyondaki her telefon gerçeği, eğitimde görülmemiş bir telefon modelinden gelir.
- HDR+ kalibrasyonu tek başına kullanılmaz; dört gerçek kaynağından biridir. HDR+ ailesinin başka cihazları eğitimdedir.

### 3.3 Yapay görseller

| Kaynak | Eğitim | Kalibrasyon |
|---|---|---|
| OpenFake yerel | train | val (`openfake_val_fake`) |
| OpenFake HF | v3 eğitim üreticileri | v3 kalibrasyon üreticileri (20). Bunların gpt-image-2 ve nano-banana-pro dışındakiler "görülmemiş"tir. |
| Community Forensics ticari | 11 üretici × 300 | – |
| MLLM 2026 | Nano Banana 2 ve GPT Image 2, Texture + Structure (4 × 300) | NB2 ve GPT2 Hybrid (2 × 300; görülmüş aile); Qwen Image 2.1 ve FLUX.2 (2 × 300; görülmemiş sürüm) |
| Telefon seti Gemini/ChatGPT (24) | – | kalibrasyon (görülmüş aile) |
| DALL·E 3 küçük kopyalar (25) | – | ayrı satır (ölçütte yok) |

### 3.4 Veri dondurma

- İş kuyruğu "indirmeler" adımında önce VISION indirmesini ve yeniden deneme turunu bekler. Ardından Community Forensics indirmesini bekler.
- Sonra Wikimedia indirmesini durdurur. O ana kadar inmiş ve `wikimedia_lisans.csv`'ye yazılmış dosyalar kullanılır.
  - İndirme sırası, içeriğe bakılmadan sabit tohumla karıştırılmış seçim sırasıdır. Bu yüzden inenler rastgele bir alt kümedir.
- VISION'da sunucu hatası nedeniyle inemeyen dosyalar kullanılmaz.
- Dondurmadan sonra veri değişmez. Bütün sayılar `bolme_ozeti.json` ve `boyut_dagilimi.json` dosyalarına yazılır.

## 4. Boyut dağılımları (eğitimden önce, betimleyici)

`src.v4_data boyut` şunları yazar:

- eğitim ve kalibrasyonda, gerçek ve yapay için özgün kısa kenar yüzdelikleri, ortanca MP, uzantılar;
- kaynak bazında ortanca kısa kenar.

Boyut farkları önbellekteki ≤ 768 küçültmesi ve sınıftan bağımsız ölçekle azaltılır. Bunların etkisi §6'daki kontrolle ölçülür.

## 5. Kalibrasyon ölçütü (`src/v4_eval.py`)

- **Gerçek kaynakları:** `vision_cal`, `wiki_phone_cal`, `galaxy_a17`, `hdrplus_cal`.
  - Her kaynak eşit ağırlıklıdır; kaynak içinde her cihaz eşit ağırlıklıdır.
  - Kaynağın gerçek doğruluğu, cihaz doğruluklarının ortalamasıdır.
- **Yapay grupları:** her grup eşit ağırlıklıdır; grup içinde her üretici eşit ağırlıklıdır.
  - `gorulmemis`: HF kalibrasyon üreticileri (gpt-image-2 ve nano-banana-pro hariç), MLLM Qwen Image 2.1 ve FLUX.2.
  - `guncel_aile`: telefon Gemini/ChatGPT, HF gpt-image-2 ve nano-banana-pro, MLLM NB2 ve GPT2 Hybrid.
  - `openfake`: OpenFake val yapayları.
- **Dengeli doğruluk(t)** = ½ · ortalama gerçek doğruluğu + ½ · ortalama yakalama. Puan > t ise "yapay" sayılır.
- **Ana ölçüt:** çapraz katlı dengeli doğruluk.
  - Gerçekler **cihaz** yarılarına bölünür (sha256(cihaz)[2] mod 2), yapaylar dosya yarılarına.
  - Eşik bir yarıda seçilir, öbür yarıda ölçülür; iki yönün ortalaması alınır.
- **Eşik:** bütün kalibrasyonda dengeli doğruluğu en yüksek yapan değer. Izgara: puan yüzdelikleri ve 0,005 adım.
- **Bantlar (ek4 yöntemi):**
  - Üst sınır: her gerçek kaynağında yanlış "yapay" oranının ≤ %5 olduğu en küçük eşik.
  - Alt sınır: ortalama kaçırma oranının ≤ %10 olduğu en büyük eşik.
  - Alt ≥ üst olursa bant yoktur; yalnızca tek eşik kullanılır.
- **Ayrı raporlananlar (seçime girmez):**
  - VISION WhatsApp ve Facebook sürümlerinde gerçek doğruluğu,
  - DALL·E 3 küçük kopyalarında yakalama,
  - cihaz ve üretici bazında oranlar, AUC.

## 6. Adaylar (önceden sabit; başka aday eklenmez)

Ortak ayarlar: 4 epoch, yığın 48, lr 3e-5 (baş ×20), AdamW wd 0,05, OneCycle (%10 ısınma), tohum 42, son 4 blok. En iyi epoch, ana ölçüte göre seçilir.

- **A `v4_l14_l4`:** v3'te seçilen `clipft_l14_l4` tarifinin aynısı, v4 verisiyle.
- **B `v4_l14_l4_tel2`:** A ile aynı, tek fark eğitimdeki telefon gerçeklerinin (`vision`, `wiki_phone`, `hdrplus`) dengelemeden önce ×2 tekrarlanması.
  - Gerekçe: kilitli test 2'deki hata yeni telefon gerçeklerindeydi; telefon işleme zinciri çeşitliliğinin ağırlığı artırılıyor.

**Mevcut model** (`v3_clipft_l14_l4_best.pt`) aynı kalibrasyon setinde aynı ölçütle ölçülür. Ayrıca sabit 0,202 ve 0,455 eşiklerinde de ölçülür. Mevcut model seçimde aday değildir. Kalibrasyonun bir kısmı (Galaxy, HDR+ Nexus 5/5X, HF kalibrasyon, OpenFake val, Gemini/ChatGPT) onun 3. aşamadaki seçiminde kullanıldığı için sonucu iyimserdir.

## 7. Seçim kuralı (`src/v4_sec.py`)

1. Ana ölçütü en yüksek aday seçilir. Fark 0,01'den küçükse A seçilir (daha basit, v3 tarifinin aynısı).
2. Seçilen aday boyut kontrolünden geçmelidir (`src/v4_boyut_kontrol.py`).
   - Galaxy A17'nin 54 özgün fotoğrafı ve sabit tohumla seçilen 60 VISION kalibrasyon özgününe şu varyantlar uygulanır: JPEG 75; kısa kenar 1536 + JPEG 90; kısa kenar 1024 PNG; kısa kenar 1024 + JPEG 90; kısa kenar 768 + JPEG 85.
   - Her varyantta iki koşul aranır:
     - özgüne göre ortalama mutlak puan farkı ≤ 0,05,
     - seçilen eşikte yanlış "yapay" oranı artışı ≤ 10 puan.
   - Seçilen aday geçmezse öbür aday denenir. İkisi de geçmezse A seçilir ve uyarı yazılır.
3. Eşik ve bantlar seçilen modelin kalibrasyon raporundan alınır ve `v4_kural.json` dosyasına yazılır. Sonradan değiştirilmez.

## 8. Son değerlendirme: kilitli test 3 (arkadaş seti)

- **Zaman ve kapsam:** Yeni model seçildikten sonra, kullanıcının onayıyla yapılır. Değerlendirme **bir kez** çalıştırılır; iki model aynı betikte, aynı dosyalarda çalışır.
  - Başlamadan önce `kilitli3_BASLADI.json` işaret dosyası yazılır. Bu dosya varsa betik yeniden çalışmaz.
  - Betik önce `kilitli3_sabitleme.json` dosyasındaki 354 özeti doğrular.
- **Modeller ve kurallar:**
  1. **Mevcut model** (`clipft_l14_l4`), ek4 kuralıyla: tek eşik 0,455 ve bantlar 0,33 / 0,56. Ek bilgi olarak 0,202 eşiği de raporlanır.
  2. **Yeni model**, `v4_kural.json` dosyasındaki eşik ve bantlarla.
- **Set şu an yalnızca gerçeklerden oluşuyor** (354 gerçek, 0 yapay). Bu yüzden ek4 §3.2'deki "yalnızca gerçek" planı uygulanır:
  - **Birincil:** iki modelin tek eşikteki gerçek doğruluğu ve %95 Wilson aralıkları.
  - **İki modelin farkı:** aynı fotoğraflar üzerinde eşli karşılaştırma.
    - Kesin McNemar testi.
    - Fark için %95 bootstrap aralığı: 2000 tekrar, tohum 0, cihaz içinde yeniden örnekleme.
  - **Üç bant dağılımı:** her model için gerçek/belirsiz/yapay sayıları ve Wilson aralıkları.
  - **Cihaz tablosu** (iPhone 17, Xiaomi 2312DRA50G, Redmi Note 8): n, iki modelin gerçek doğruluğu, bant dağılımı, ortanca puan, boyutlar.
  - **Betimleyici alt gruplar:** klasör, biçim (HEIC / MPO-JPEG), MP dilimleri (< 10, 10–20, ≥ 20).
  - AUC ve dengeli doğruluk raporlanmaz.
- **Yapay görsel eklenirse:** Kullanıcı sete yeni ve bağımsız yapay görseller eklerse, bunlar **model çalıştırılmadan önce** ayrı bir ekle sabitlenir. Değerlendirme o zaman ek4 §3.2'nin "gerçek ve yapay" planıyla yapılır: dengeli doğruluk, gerçek doğruluğu, yakalama, AUC, bantlar.
- **Uyarı:** Fotoğraflar 2–3 kişiden ve 3 telefondan geliyor. Bağımsız değiller; güven aralıkları belirsizliği olduğundan az gösterebilir.
- **Yorum kuralı:**
  - Kilitli test 3 sonucuna göre model, eşik veya bant değiştirilmez.
  - Kilitli test 2'nin resmi sonucu değişmez.

## 9. Kesinti ve devam

- İş kuyruğu adımları `kuyruk_durum.json` dosyasına yazılır. Eğitim, her 300 adımda ve her epoch sonunda kontrol noktası kaydeder.
- Bilgisayar yeniden başlarsa Windows Başlangıç klasöründeki `deepfake_v4_egitim` kısayolu `egitim_devam.bat` dosyasını çalıştırır. Kuyruk kaldığı adımdan sürer.
  - Epoch ortasında kesilmişse o epoch'un kalan adımları yeni bir karıştırmayla tamamlanır.
- Kuyruk bitince kısayol silinir.
