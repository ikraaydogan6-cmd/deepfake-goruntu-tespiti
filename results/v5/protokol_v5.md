# v5 protokolü: günümüz telefonlarına ve güncel Gemini/ChatGPT görsellerine yönelik yeniden eğitim

- **Tarih:** 2026-12-07.
- **Yazılma zamanı:** v5 verisiyle hiçbir model eğitilmeden ve v5 kalibrasyon setinde hiçbir model çalıştırılmadan önce yazıldı. Bu sırada yalnızca indirmeler sürüyordu.
  - GPU'da yalnızca v4 verisiyle 100 adımlık hız/bellek denemesi yapıldı; ölçüt hesaplanmadı.
  - Sunum için UnivFD v4 kalibrasyon setinde çalıştırıldı. Bu, yayımlanmış dedektörle karşılaştırma içindir ve seçime girmez.
- **Sabitleme:** SHA-256 özeti `protokol_v5.sha256` dosyasına yazılır. İş kuyruğu (`src/v5_kuyruk.py`) her başlangıçta bu özeti doğrular; uyuşmazsa eğitim başlamaz.
- **Takvim:**
  - 7–10 Aralık: veri ve denemeler.
  - **10 Aralık 22:00: model ve kural dondurulur.**
  - 11 Aralık: kilitli test 4.
  - 12–13 Aralık: rapor, demo, sunum.
  - Takvime sığmayan deneme yapılmaz; nedeni `denemeler_v5.md` dosyasına yazılır.

## 1. Hedefler (kilitli test 4'te ölçülecek)

| hedef | ölçü | eşik |
|---|---|---|
| H1 | günümüz telefonlarında (2022 ve sonrası çıkmış modeller) gerçek doğruluğu | ≥ 0,90 |
| H2 | yeni Gemini/ChatGPT görsellerinde yakalama | ≥ 0,85 |

- **Test 3'teki en zayıf noktalar:**
  - iPhone 17: gerçek doğruluğu 0,695.
  - Telefondan kaydedilmiş Gemini/ChatGPT görselleri: kalibrasyonda yakalama 0,67.

## 2. Kilitli setlerin durumu

- **Kilitli test 1** (`data/raw/kilitli`, `kilitli_yedek`): hiçbir adımda kullanılmaz. Kullanıcı yalnızca kilitli 2 ve 3'ün gerçeklerini serbest bıraktı.
- **Kilitli test 2:**
  - 52 gerçek fotoğraf artık **kullanılmış testtir**. Eğitimde ya da kalibrasyonda kullanılabilir (kullanıcı kararı, 7 Aralık).
  - 52 Gemini görseli serbest bırakılmadı ve kullanılmaz.
- **Kilitli test 3** (arkadaş seti): 354 gerçek fotoğraf artık **kullanılmış testtir**; eğitimde ya da kalibrasyonda kullanılabilir.
- **Kilitli test 4** (`data/raw/kilitli4/{gercek,yapay}`): hiçbir eğitim, kalibrasyon, eşik ya da seçim adımında kullanılmaz. Yalnızca §9'daki son değerlendirmede bir kez çalıştırılır.
- **Rapora yazılacak:** Kilitli 2 ve 3'ün gerçekleri bu aşamada eğitim/kalibrasyon verisi olarak kullanıldı. Bu yüzden bu iki set artık bağımsız test değildir. Önceki sonuçları (0,567 ve 0,729) yalnızca kendi aşamalarının sonucudur.
- **Telefon modeli dışlaması kalktı:** v4'te kilitli setlerin telefon modelleri eğitimden çıkarılıyordu. Test 1–3 kullanıldığı için v5'te bu dışlama yapılmaz.
  - Kilitli test 1'in *dosyaları* yine dışarıdadır; SHA-256 ve algısal özetle de kontrol edilir.
  - Kilitli test 4'ün telefon modelleri önceden bilinmiyor. Testte "eğitimde görülmüş model / yalnızca kalibrasyonda görülmüş / hiç görülmemiş" diye ayrı satırlarla raporlanır.

## 3. Veri

### 3.1 v4'ten kalanlar

- v4 manifestindeki bütün eğitim ve kalibrasyon satırları aynı bölmeyle kalır:
  - VISION, Wikimedia (v3/v4 indirmesi), HDR+, Galaxy A17;
  - OpenFake, HF OpenFake üreticileri, Community Forensics, MLLM.
- **Tek istisna, cihaz kuralı (§4):** v4'teki Wikimedia cihazlarından biri §4'teki sabit atamalarla çelişirse o cihaz sabit atamanın tarafına geçer.
- v4'teki kopya/çakışma dışlamaları (`results/v4/cakisma_haric.txt`) geçerlidir.

### 3.2 Yeni gerçekler

| kaynak | açıklama |
|---|---|
| `wikimedia_v5` | Commons'tan 2022 ve sonrasında çekilmiş, öncelikle günümüz telefonlarıyla (iPhone 13–17, Galaxy S22+ ve A53+, Pixel 6+, yeni Xiaomi/Redmi/POCO/OPPO/vivo) çekilmiş özgün fotoğraflar. Seçim kuralları `src/v5_wikimedia.py` dosyasında. İndirme sırası cihazlar arasında döngüseldir, bu yüzden dondurma anında inenler cihazlara dengeli dağılır. Lisans listesi: `results/v5/wikimedia_v5_lisans.csv`. |
| `kilitli2_gercek` | 52 dosya. Xiaomi 2303CRA44A (Redmi Note 12S) ve 23117RA68G. |
| `kilitli3_gercek` | 354 dosya: iPhone 17 246, Xiaomi 2312DRA50G 93, Redmi Note 8 15. Yalnızca `kilitli3_sabitleme.json` dosyasındaki dahil dosyalar. |

### 3.3 Yeni yapaylar

| kaynak | bölme |
|---|---|
| MLLM 2026: Nano Banana 2 ve GPT Image 2, Texture + Structure, her biri +300 | eğitim |
| MLLM 2026: Qwen Image 2.1, Texture + Structure, 300'er | eğitim (yeni). v4 kalibrasyonundaki Qwen satırları kalibrasyonda kalır ama artık "görülmüş" sayılır ve ölçütten çıkar (ayrı satır). |
| MLLM 2026: FLUX.2, 3 kategori, +100'er | kalibrasyon (görülmemiş) |
| Community Forensics ticari: 11 üretici, her biri +300 (v4 satırları hariç) | eğitim |
| **Yalnızca ek değerlendirme:** `bitmind/nano-banana` (300) ve `Scam-AI/gpt-image-2` (300) | ayrı satır |

- Son satırdaki iki setin kökeni ve üretim bilgisi sınırlı. Kullanıcı kuralı gereği eğitime, eşiğe ve seçime girmez; yalnızca ayrı satırda raporlanır.
- **Telefona kaydedilmiş Gemini/ChatGPT biçimi:** Lisansı ve kökeni belgeli bir set bulunamadı.
  - Telefon setindeki örnekler 1792×2400 JPEG'tir: kalite 87, yaklaşık 2 kat büyütülmüş, C2PA'da "Resized by Google Generative AI" kaydı var.
  - Bu biçim iki yolla ele alınır:
    1. **Eğitim artırması (sınıftan bağımsız; §6):** "düşük çözünürlük zinciri". Görsel küçültülür, JPEG ile kaydedilir ve yeniden büyütülür. İki sınıfa aynı olasılıkla uygulanır.
    2. **Kalibrasyon benzetimi:** MLLM NB2 ve GPT Image 2 Hybrid kalibrasyon görsellerinin ayrı bir kopyası 2 kat büyütülür (LANCZOS) ve JPEG 87 ile kaydedilir (`sim_tel_nb2`, `sim_tel_gpt2`).
       - Aynı dönüşüm 60 günümüz telefonu kalibrasyon gerçeğine de uygulanır (`sim_tel_gercek`). Bu satır yalnızca bir kısayol kontrolüdür: "büyütülmüş = yapay" öğrenilirse burada görünür. Seçime girmez.

### 3.4 Kopya ve çakışma kontrolü (`src/v5_cakisma.py`)

- Yeni dosyaların tamamı şu kontrollerden geçer:
  - SHA-256 ile `data/raw` altının tamamına karşı. Kilitli 1, kilitli 2 yapay ve kilitli 4 de buna dahil.
  - Algısal özetle (dHash ya da pHash ≤ 6) şunlara karşı:
    - kilitli 1, kilitli 2, kilitli 3, kilitli 4 (o an klasörde ne varsa);
    - Wikimedia v5, kilitli 2/3 gerçekleri ve v4 telefon gerçekleri arasında;
    - yeni setlerin kendi içinde.
- Eşleşen dosyalar `cakisma_haric_v5.txt` listesine yazılır ve manifestten çıkarılır.
  - Kilitli 2/3 gerçeklerinin kendi aralarındaki ve Wikimedia ile eşleşmeleri de çıkarılır. Amaç, aynı sahnenin eğitimle kalibrasyon arasında bölünmesini önlemek.
- **Kilitli test 4'e karşı kontrol iki kez yapılır:**
  1. Veri dondurulurken (klasör boşsa kayıt "boş" diye düşülür).
  2. Kilitli 4 sabitlenirken. Bu ikinci kontrolde kilitli 4 dosyaları v5'in bütün eğitim ve kalibrasyon dosyalarıyla karşılaştırılır; eşleşen kilitli 4 dosyası testten çıkarılır.

### 3.5 Veri dondurma

- **Zaman:** 8 Aralık 14:00. O ana kadar inip lisans kaydına yazılmış Wikimedia dosyaları kullanılır.
  - Kuyruk `results/v5/VERI_DONDURULDU` dosyasını yazar; indirici bunu görünce durur.
- Community Forensics ve MLLM indirmeleri o saatte bitmemişse:
  - inenler kullanılır;
  - eksik kalan üretici sayıları `bolme_ozeti_v5.json` dosyasına yazılır.
- Dondurmadan sonra veri değişmez.
- **Boyut/biçim/JPEG karşılaştırması** (`src.v5_data boyut`), eğitimden önce:
  - sınıf × bölme × kaynak için özgün kısa kenar yüzdelikleri, MP, uzantı, JPEG kalite tahmini dağılımı;
  - `boyut_dagilimi_v5.{json,md}`.
  - Kısayol riski raporlanır.

## 4. Bölme: cihaz MODELİ bazında

- **Cihaz tablosu** (`results/v5/cihaz_tablosu.csv`), model çıktısı görülmeden önce yazılır. Her telefon modeli için şunlar bulunur:
  - normalleştirilmiş ad,
  - marka ailesi,
  - çıkış yılı ve "günümüz" etiketi (çıkış yılı ≥ 2022),
  - bölme.
  - Çıkış yılı kural tablosu `src/v5_data.py` (`cikis_yili`) içindedir. Yılı belirlenemeyen modeller "günümüz değil" sayılır.
- **Sabit atamalar:**
  - iPhone 17 (kilitli 3'ün 246 fotoğrafı ve Wikimedia'daki tam "iPhone 17" modeli) → **eğitim**.
  - Kilitli 2'nin Xiaomi'leri (2303CRA44A, 23117RA68G) → **kalibrasyon**.
  - Kilitli 3'ün Xiaomi 2312DRA50G ve Redmi Note 8'i → **kalibrasyon**.
  - Galaxy A17 → kalibrasyon.
  - Aynı modelin Wikimedia fotoğrafları da aynı tarafa gider. Böylece hiçbir telefon modeli hem eğitimde hem kalibrasyonda bulunmaz.
- **Gerekçe:**
  - iPhone 17 testteki en zayıf ve en güncel iPhone. Kilitli 4'te de iPhone bulunması olası, bu yüzden eğitime alınıyor.
  - Kilitli 2 ve 3'ün Xiaomi'leri, kalibrasyonda yeni telefon zincirini temsil eden en büyük örnekler.
- **v4 manifestinde zaten bulunan cihazlar:** v4'teki taraflarında kalır. Aynı modelin yeni Wikimedia v5 fotoğrafları da o tarafa gider.
  - Cihaz adları kanonikleştirilir (`canon`). Örneğin Samsung SM-S911B, Galaxy S23 olur; Xiaomi 2312DRA50G, Redmi Note 13 Pro 5G olur.
  - Kanonik adı aynı olan v4 cihazları farklı taraflardaysa çoğunluğun tarafı kullanılır. Taşınan satırlar `bolme_ozeti_v5.json` dosyasına yazılır.
- **Diğer günümüz modelleri (Wikimedia v5):**
  - Marka ailesi içinde (Apple, Samsung, Google, Xiaomi grubu, BBK grubu [OPPO/vivo/realme/OnePlus], diğer) modeller sha256("v5-" + ad) sırasına dizilir.
  - Her ailede modellerin ilk %40'ı (yukarı yuvarlanır) kalibrasyona, kalanı eğitime gider.
- **Günümüz olmayan yeni Wikimedia modelleri:** sha256("v5-" + ad)[0] < 77 (yaklaşık %30) → kalibrasyon.
- **Kural uygulaması:** Bütün kurallar yalnızca cihaz adına bakar. Kesişim boş olmalıdır; boş değilse kuyruk durur.

## 5. Kalibrasyon ve seçim ölçütü (`src/v5_eval.py`)

### 5.1 Birimler

**Gerçek birimleri** (kalibrasyonda, cihaz modeli başına bir birim; n ≥ 4 olan cihazlar ölçüte girer):

- **M, günümüz telefonları:** günümüz etiketli bütün kalibrasyon cihazları. Kaynağı fark etmez: Wikimedia v3/v4/v5, kilitli 2, kilitli 3 Xiaomi, Galaxy A17.
- **O, eski telefonlar:** VISION kalibrasyon cihazları, günümüz olmayan Wikimedia cihazları ve Redmi Note 8, HDR+ (Nexus 5/5X). Üç kaynak eşit ağırlıklıdır: VISION, eski telefonlar, HDR+.

**Yapay birimleri** (üretici başına bir birim):

- **GC, Gemini/ChatGPT:**
  - telefon Gemini/ChatGPT (24),
  - `sim_tel_nb2`, `sim_tel_gpt2`,
  - MLLM NB2 Hybrid, MLLM GPT Image 2 Hybrid,
  - HF gpt-image-2, nano-banana-pro, gpt-image-1.5.
- **U, görülmemiş:**
  - HF kalibrasyon üreticileri (yukarıdaki üçü hariç),
  - MLLM FLUX.2.
- **OF:** OpenFake doğrulama yapayları.

### 5.2 Eşik kuralı (seçim kuralı denemelerden önce yazıldı)

Kullanılan büyüklükler:

- R_M(t): M birimlerinin gerçek doğruluk ortalaması (puan < t ise gerçek).
- C_GC(t): GC birimlerinin yakalama ortalaması (puan ≥ t ise yapay).

**t\*** = argmax_t min( R_M(t) − 0,90 , C_GC(t) − 0,85 )

- Bu, iki hedefin **aynı anda en iyi sağlandığı** eşiktir.
- İki hedef birlikte sağlanamıyorsa, en kötü kalan hedefin açığını en aza indirir. Ödünleşim eğrisi (R_M ve C_GC'nin t'ye göre değişimi) her denemede raporlanır.
- Eşit değerler arasında ortadaki eşik seçilir.
- Izgara: 0,0025 adımlı değerler ve puan yüzdelikleri.

### 5.3 Ana ölçüt: telefon modeli bazında dışarıda bırakmalı dengeli doğruluk

**Dışarıda bırakma:**

- Her gerçek birimi d için t\*₋d, d çıkarılarak hesaplanır; d'nin doğruluğu bu eşikte ölçülür.
- Her GC yapay birimi g için aynı işlem yapılır: t\*₋g.
- O ve U birimleri eşik kuralına girmez. Onlar t\*'da ölçülür, yani zaten dışarıda bırakılmış sayılır.

**Formül:**

- R^LO = 0,6 · ort_M(acc_d(t\*₋d)) + 0,4 · R_O(t\*)
- C^LO = 0,45 · ort_GC(yak_g(t\*₋g)) + 0,35 · C_U(t\*) + 0,20 · C_OF(t\*)
- **ana = ½ · R^LO + ½ · C^LO**

**Her denemede ayrıca raporlananlar:**

- günümüz telefonlarında dışarıda bırakmalı gerçek doğruluğu (H1 tahmini),
- GC dışarıda bırakmalı yakalaması (H2 tahmini),
- telefon kaydı Gemini/ChatGPT yakalaması (gerçek 24 ve benzetim),
- görülmemiş üretici yakalaması,
- VISION WhatsApp/Facebook alt grupları,
- hedef marjı min(R_M − 0,90, C_GC − 0,85),
- AUC,
- ek değerlendirme setleri,
- `sim_tel_gercek`,
- cihaz ve üretici tablosu.

### 5.4 Bantlar (ek4 yöntemi, v5 birimleriyle)

- **Üst sınır:** M grubunda ve O'nun her kaynağında yanlış "yapay" oranının ≤ %5 olduğu en küçük eşik.
- **Alt sınır:** ağırlıklı kaçırma oranının (1 − C) ≤ %10 olduğu en büyük eşik.
- Alt ≥ üst olursa bant yoktur.
- t\* bantların dışında kalırsa tek eşik yine t\*'dır. Bantlar yalnızca demonun üç kademeli gösterimi içindir.

## 6. Eğitim tarifi ve adaylar (önceden sabit; öncelik sırasıyla)

**Ortak ayarlar (v4 A tarifi):**

- Model ve optimizasyon:
  - CLIP ViT-L/14 (`vit_large_patch14_clip_224.openai`),
  - yığın 48, AdamW, OneCycle (%10 ısınma), baş öğrenme hızı ×20, tohum 42.
- Ön işlem ve artırma:
  - önbellek ≤ 768 + JPEG 97;
  - %50 JPEG 60–95 ön sıkıştırma; kısa kenar U(336, 512); JPEG U(70, 96); 224 kırpma ve çevirme.
- Veri seçimi:
  - kısa kenarı ≥ 512 olan görseller;
  - sınıflar sabit tohumla dengelenir.
- **Değerlendirme:** 448 + JPEG 90, 3×3 parça ortalaması.

**v5 artırması (bütün adaylarda; sınıftan bağımsız):**

- p = 0,3 olasılıkla düşük çözünürlük zinciri uygulanır:
  - f ~ U(0,4; 0,8) oranında küçültme (rastgele enterpolasyon),
  - JPEG U(75, 95),
  - eski boyuta büyütme.
- Gerekçe: telefona kaydedilmiş, büyütülmüş Gemini/ChatGPT görsellerinin biçimi (§3.3).

**Adaylar** (süreler 100 adımlık ölçümden: 4 blokta ~2,1 sn/adım, 8 blokta ~2,7 sn/adım; değerlendirme dahil epoch başına 4 blokta ~17 dk, 8 blokta ~22 dk):

| # | ad | fark | tahmini süre |
|---|---|---|---|
| 1 | `v5_base` | v4 A tarifi + v5 verisi: son 4 blok, lr 3e-5, wd 0,05, 4 epoch | ~1,2 sa |
| 2 | `v5_b8` | son **8 blok**, **katman bazlı lr düşüşü 0,85**, lr 3e-5, 4 epoch | ~1,5 sa |
| 3 | `v5_b8_ema` | son 8 blok, düşüş 0,85, **lr 1,5e-5, 8 epoch, EMA 0,999, wd 0,1** (değerlendirme EMA ağırlıklarıyla) | ~3 sa |
| 4 | `<en iyi>_w` | 1–3'ün en iyisinin tarifi + **ağırlıklandırma**: günümüz telefon gerçekleri ×3, güncel üretici yapayları ×2 (dengelemeden önce) | 1,2–3 sa |
| 5 | `<en iyi>_s1`, `_s2` ve topluluk `E3` | 1–4'ün en iyisinin tarifi, tohum 1 ve 2. Topluluk, üç modelin puan ortalamasıdır. | 2,4–6 sa |
| 6 | (süre kalırsa) `<en iyi>_336` | giriş 336, değerlendirme 672 + 3×3 parça 336 | ~6–8 sa (tahmin) |
| 7 | (süre kalırsa) `<en iyi>_nolr` | düşük çözünürlük artırması kapalı (ablasyon; seçime girer) | 1,2–3 sa |

- **Ağırlıklandırma etiketleri:**
  - Günümüz telefon gerçekleri: §4'teki tabloda "günümüz" olan eğitim cihazları.
  - Güncel üretici yapayları:
    - MLLM NB2, GPT Image 2, Qwen 2.1;
    - HF nano-banana-2, gpt-image-1, imagen-4.0, imagen-3.0-002, seedream-v4.0/4.5, flux.2-dev/klein;
    - CF Imagen3, Dalle3, FLUX-dev/schnell, Firefly Image3, IdeogramV2, Midjourney 6.1.
- **En iyi epoch:** her adayda ana ölçüte göre seçilir.
- **Ezber önlemi:** EMA, düşük lr ve wd. En iyi epoch geçmişi (her epoch'un ölçütü) raporlanır.
- **Sıra kuralı:**
  - 4. ve 5. adımların "en iyi" tarifi ana ölçüte göre mekanik olarak seçilir.
  - 6 ve 7 ancak 10 Aralık 12:00'ye kadar bitirilebilecekse başlatılır.
    - 7 iş kuyruğunda otomatiktir.
    - 6 (336 giriş) için değerlendirme, boyut kontrolü, demo ve kilitli test betiklerinin de değiştirilmesi gerekir. Bu yüzden ancak kuyruk 9 Aralık 18:00'den önce biterse elle başlatılır; aksi hâlde yapılmaz ve nedeni yazılır.
- Kesilen ya da sığmayan denemeler `denemeler_v5.md` dosyasına gerekçesiyle yazılır.

## 7. Seçim kuralı (`src/v5_sec.py`)

1. Bütün tamamlanmış adaylar ve E3 topluluğu arasından ana ölçütü en yüksek olan seçilir.
   - Fark 0,005'ten küçükse sırasıyla şunlar tercih edilir:
     - hedef marjı daha büyük olan,
     - tek model (topluluk yerine),
     - daha az bloklu olan.
2. **Boyut/biçim kontrolü:** seçilen aday bundan geçmelidir; geçemezse sıradaki aday denenir.
   - Kontrol verisi:
     - Galaxy A17'nin 54 özgünü,
     - sabit tohumla 60 VISION kalibrasyon özgünü,
     - sabit tohumla 60 günümüz telefonu kalibrasyon özgünü.
   - Varyantlar:
     - JPEG 75;
     - kısa kenar 1536 + JPEG 90;
     - 1024 PNG;
     - 1024 + JPEG 90;
     - 768 + JPEG 85;
     - **2× büyütme + JPEG 87** (yeni).
   - Her varyantta iki koşul aranır:
     - ortalama mutlak puan farkı ≤ 0,05,
     - t\*'da yanlış "yapay" artışı ≤ 10 puan.
3. Eşik t\* ve bantlar `v5_kural.json` dosyasına yazılır. Topluluk seçilirse üye dosyaları ve "ortalama" kuralı da yazılır.
   - Kural **10 Aralık 22:00'de dondurulur** ve sonradan değiştirilmez.
4. **Ödünleşim raporu:** Seçilen modelde H1 ve H2 kalibrasyonda birlikte sağlanamıyorsa bu durum `secim_v5.md` dosyasında ödünleşim eğrisiyle açıkça yazılır.

## 8. Donanım ve kesinti

- **Sıcaklık:** Eğitim süreci 15 sn'de bir nvidia-smi ile ölçüm alır ve `sicaklik.csv` dosyasına yazar: GPU sıcaklığı, güç, kullanım, saat, kısma nedeni.
  - GPU ≥ 86 °C olursa eğitim adımları durur ve ≤ 76 °C'ye inene kadar bekler.
  - Toplam bekleme bir denemede eğitim süresinin %20'sini aşarsa sonraki denemeler yığın 24 × biriktirme 2 ile çalıştırılır. Etkin yığın aynı kalır.
  - CPU sıcaklığı yönetici izni olmadan okunamıyor (WMI "Access denied"). Bu not edilir; CPU için ayrıca bir şey yapılmaz.
- **WHEA:** Kuyruk başında ve her deneme sonunda Windows Sistem günlüğündeki WHEA-Logger olayı sayısı `kuyruk_v5.log` dosyasına yazılır.
  - Yeni WHEA olayı görülürse sonraki deneme yığın 24 × 2 ile ve epoch aralarında 5 dk beklemeyle çalışır.
- **Kontrol noktası:** her 200 adımda ve her epoch sonunda kaydedilir (EMA dahil). Kesintiden sonra aynı komut kaldığı yerden sürer.
- **Başlangıç kısayolu:** `deepfake_v5_egitim.lnk` → `egitim_devam_v5.bat`. Kuyruk bitince kısayol silinir.

## 9. Kilitli test 4 (11 Aralık; bir kez)

### 9.1 Hazırlık (model çalıştırılmaz)

- **Klasörler:**
  - `data/raw/kilitli4/gercek/`: kişi alt klasörleri varsa kişi bilgisi buradan alınır.
  - `data/raw/kilitli4/yapay/`.
- **Envanter** (`src/v5_kilitli4.py envanter`):
  - EXIF (marka, model, tarih, yazılım), C2PA/XMP (inputTo, trainedAlgorithmicMedia), JPEG kalitesi, boyut.
  - Set içi kopyalar (SHA-256 + dHash/pHash ≤ 6).
  - v5'in bütün eğitim ve kalibrasyon dosyalarına ve kilitli 1/2/3'e karşı SHA-256 ve algısal karşılaştırma.
- **Dışlama kuralları:**
  - **Gerçeklerde:**
    - ekran görüntüsü / WhatsApp adı / EXIF'siz yeniden kaydedilmiş dosya;
    - düzenleme yazılımı izi;
    - Apple/Google yapay zekâ düzenleme işareti;
    - ekran, TV ya da basılı fotoğraf çekimi, çizim gibi ilgisiz içerik (yalnızca küçük önizlemeye bakılarak).
  - **Yapaylarda:**
    - C2PA `inputTo` (girdi görselli üretim);
    - önceki setlerle kopya.
  - **Her iki sınıfta:** eğitim/kalibrasyonla algısal eşleşme.
- **İstek listesi:** Gerçekler geldiğinde, yalnızca küçük önizlemelere bakılarak (model çalıştırılmadan) 60–80 Gemini/ChatGPT isteği yazılır: `kilitli4_istekleri.md`.
  - İsteklerde kişi yüzü ve logo tarif edilmez.
  - Her istek tek başına anlaşılır.
- **Sabitleme** (`src/v5_kilitli4.py sabitle`): SHA-256 listesi `kilitli4_sabitleme.json` dosyasına yazılır. Ardından testten önce `protokol_v5_ek1.md` yazılıp hash'lenir: son sayılar ve dışlamalar.

### 9.2 Analiz planı (şimdiden sabit)

- **Modeller (yan yana raporlanır):**
  - **v5 seçilen model + `v5_kural.json`** (birincil),
  - **v4 A + `v4_kural.json`** (eşik 0,081, bantlar 0,126 / 0,164).
- **Birincil ölçüt:** v5'in tek eşikteki **dengeli doğruluğu** = ½ (gerçek doğruluğu + yakalama).
  - Gerçek ve yapay tarafları dosya eşit ağırlıklıdır. Kişi/telefon eşit ağırlıklı sürüm ayrıca verilir.
- **Ayrıca:**
  - gerçek doğruluğu, yakalama, AUC; her biri için %95 aralık: oranlar için Wilson, AUC ve dengeli doğruluk için telefon/üretici içinde 2000 tekrarlı bootstrap, tohum 0;
  - H1 (günümüz telefonlarında gerçek doğruluğu ≥ 0,90) ve H2 (yeni Gemini/ChatGPT yakalaması ≥ 0,85) sağlandı mı;
  - bant dağılımı;
  - kişi / telefon modeli / üretici bazında tablo;
  - "eğitimde görülmüş telefon modeli / görülmemiş" ayrımı.
- **v5 ile v4 A karşılaştırması:**
  - gerçeklerde ve yapaylarda ayrı ayrı kesin McNemar;
  - dengeli doğruluk farkı için tabakalı bootstrap aralığı.
- **Puan dağılımı grafiği:** iki modelin puanları, sınıf ve telefon/üreticiye göre, logit ekseninde.
- **Çalıştırma:**
  - Tek betik: `src/v5_kilitli4_test.py`.
  - Başlamadan önce `kilitli4_BASLADI.json` dosyası varsa durur.
  - Sabitlenmiş özetleri doğrular, ardından işaret dosyasını yazar.
  - **Ön işlem tutarlılık kontrolü:** 8 kalibrasyon görselinde mutlak fark ≤ 0,02.
- **Yorum kuralı:** sonuca göre model, eşik ya da bant değiştirilmez. Demo ve rapor, sonuçlar ne çıkarsa çıksın gerçek rakamlarla güncellenir.
