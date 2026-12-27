# v5 (5. aşama) karar günlüğü

Bu dosyada v5 kararları ayrıntılı tutulur. Kısa özetleri `results/v3/denemeler.md` dosyasına da yazılır.

## 2026-12-07 (Pazartesi)

### Görev ve takvim (kullanıcı talimatı)

- **Hedefler** (kilitli test 4'te ölçülecek):
  - günümüz telefonlarında gerçek doğruluğu ≥ %90,
  - yeni Gemini/ChatGPT görsellerinde yakalama ≥ %85.
- **Takvim:**
  - 7–10 Aralık: veri ve denemeler.
  - **10 Aralık 22:00:** model ve kural dondurulur.
  - 11 Aralık: kilitli test 4.
  - 12–13 Aralık: rapor, demo, sunum.
- Yalnızca eşik değiştirmek yeterli sayılmıyor; model gerçekten iyileştirilecek.
- **Kullanıcı kararı:** Kilitli 2'nin gerçekleri (52) ve kilitli 3'ün gerçekleri (354) artık kullanılmış testlerdir; eğitim ve kalibrasyonda kullanılabilir.
  - Bu karar raporda açıkça yazılacak.
- **Kapsam dışı bırakılanlar:**
  - **Kilitli 2'nin 52 Gemini görseli** serbest bırakılmadı. Talimat yalnızca gerçeklerden söz ediyor; bu görseller kullanılmıyor. Telefon kaydı Gemini hedefi için değerli olurdu; kullanıcıya sorulacak.
  - **Kilitli test 1** hiçbir adımda kullanılmıyor.

### Saat 14:38–15:25: veri indirmeleri (arka planda)

- **Wikimedia, günümüz telefonları** (`src/v5_wikimedia.py`):
  - **Öncelikli aileler:** iPhone 13–17, Galaxy S22+ / A53+, Pixel 6+, yeni Xiaomi/Redmi/POCO/OPPO/vivo. Diğer 2022+ telefonlar da alınıyor.
  - **Seçim kuralları v3'teki gibi:** özgün JPEG, EXIF, ≥ 5 MP, kırpılmamış, düzenleme yazılımı yok, CC lisansı; ayrıca çekim tarihi ≥ 2022.
  - **Sınırlar:** cihaz başına en çok 24 (diğer cihazlarda 10), yükleyici başına en çok 6.
  - **İndirme sırası** cihazlar arasında döngüsel: her turda her cihazdan 1 dosya. Böylece dondurma anında ne inmişse cihazlara dengeli dağılır.
  - **İlk seçim** (v3 aday listesinden): 1.836 dosya, 155 cihaz, 1.221'i öncelikli.
  - **Hız sınırı:** Commons hem API'de hem özgün dosyalarda 429 veriyor (yaklaşık 10 dosyada bir 600 sn). Beklenen hız saatte 30–40 dosya.
    - Betik Retry-After süresine uyuyor ve her dosyadan sonra kaydı atomik yazıyor.
  - **Ek liste:** Öncelikli kategorilerden 250'şer dosyalık yeni aday listesi ayrıca çıkarılıyor (329 kategori, API sınırı nedeniyle yavaş).
- **MLLM 2026** (`src/v5_mllm.py`):
  - Eğitime: NB2 ve GPT Image 2 için Texture/Structure +300'er; Qwen Image 2.1 için Texture/Structure 300'er (yeni).
  - Kalibrasyona: FLUX.2 için 3 kategori +100'er.
  - Toplam 2.100 dosya, tamamlandı.
- **Community Forensics ticari** (`src/v5_commfor.py`):
  - 11 üretici, her birinden v4 satırları dışında +300.
  - Parquet dosyaları curl ile kaldığı yerden iniyor; örnekler çıkarılınca parquet siliniyor.
- **Telefona kaydedilmiş Gemini/ChatGPT biçiminde örnek araması:**
  - HF'de "nano banana", "gemini image", "gpt-image", "chatgpt image", "4o image" aramaları yapıldı.
  - Telefona kaydedilmiş biçimde (düşük çözünürlük, JPEG, EXIF), lisansı ve kökeni belgeli bir set bulunamadı.
  - **Karar:** biçim, sınıftan bağımsız eğitim artırmasıyla ve kalibrasyon benzetimiyle taklit edilecek (protokol §3.3).
    - Telefon setindeki Gemini görselleri 1792×2400, JPEG 87 ve 2 kat büyütülmüş.
- **Yalnızca ek değerlendirme için:** `bitmind/nano-banana` (MIT; Gemini 2.5 Flash Image; istem/üretim bilgisi yok) ve `Scam-AI/gpt-image-2` (CC BY-NC-SA; sosyal medyadan toplanmış JPEG'lere benziyor), her birinden 300.
  - Kökenleri ve hazırlanışları sınırlı belgelendiği için kullanıcı kuralı gereği eğitime, eşiğe ve seçime girmiyorlar; yalnızca ayrı satırda raporlanacaklar.
  - `FreedomIntelligence/ShareGPT-4o-Image` boyut nedeniyle (262 GB) alınmadı.
- Disk: başlangıçta 40 GB boş.

### Donanım ölçümleri (yalnızca hız/bellek; v4 verisiyle, ölçüt hesaplanmadı)

| ayar | adım süresi | tepe GPU belleği |
|---|---|---|
| son 4 blok, yığın 48 | 2,1 sn | 3,5 GB |
| son 8 blok + EMA + düşük çözünürlük artırması, yığın 48, 5 işçi | 2,7 sn | 6,1 GB |

- O sırada 4 indirme süreci de CPU kullanıyordu. v4 eğitiminde 4 blok için adım süresi yaklaşık 1,0 sn'ydi; veri yükleme darboğazı var. GPU 54–59 °C'de kaldı.
- **CPU sıcaklığı** yönetici izni olmadan okunamıyor (WMI "Access denied"). Yalnızca GPU sıcaklığı, gücü, saati ve kısma nedeni kaydediliyor (`sicaklik.csv`).
- **WHEA:** kuyruk başında Windows Sistem günlüğünde 1 WHEA-Logger olayı var (eski olay). Her deneme sonunda yeniden sayılacak.

### Protokol v5 (eğitimden önce sabitlendi)

- `protokol_v5.md`, SHA-256 `29c24444…50db` (`protokol_v5.sha256`). Kuyruk her başlangıçta bu özeti doğruluyor.
- **Bölme: cihaz modeli bazında.**
  - **Sabit atamalar:**
    - iPhone 17 (kilitli 3) → eğitim. Testin en zayıf telefonu ve kilitli 4'te de iPhone bulunması olası.
    - Kilitli 2'nin Xiaomi'leri (Redmi Note 12S, 23117RA68G) ve kilitli 3'ün Redmi Note 13 Pro 5G ile Redmi Note 8'i → kalibrasyon.
  - Hiçbir model iki tarafta birden bulunmuyor.
  - Yeni günümüz modelleri marka ailesi içinde özet sırasına göre %40 kalibrasyon, %60 eğitim.
  - **Ad birleştirme:** Aynı telefonun farklı EXIF adları birleştiriliyor; örneğin 2312DRA50G = Redmi Note 13 Pro 5G, SM-S911 = Galaxy S23.
- **"Günümüz" tanımı:** çıkış yılı ≥ 2022 (`cikis_yili` kural tablosu). Kullanıcı listesindeki iPhone 13 ve Pixel 6 de dahil.
- **Seçim ölçütü:** telefon modeli bazında dışarıda bırakmalı dengeli doğruluk.
  - Eşik kuralı: t\* = argmax min(R_M − 0,90, C_GC − 0,85), yani iki hedefin aynı anda en iyi sağlandığı nokta.
  - Her günümüz telefonu ve her Gemini/ChatGPT üreticisi için eşik, o birim çıkarılarak seçiliyor ve o birimde ölçülüyor.
  - **Ağırlıklar:**
    - Gerçek tarafı: günümüz 0,6, eski 0,4.
    - Yapay tarafı: Gemini/ChatGPT 0,45, görülmemiş 0,35, OpenFake 0,20.
  - **Gerekçe:** kilitli test 2 ve 3'teki asıl hata, eşiğin görülmemiş bir telefona taşınmamasıydı. Bu ölçüt tam olarak bunu ölçüyor.
- **Adaylar (öncelik sırasıyla):**
  - `v5_base` (v4 A tarifi + yeni veri),
  - `v5_b8` (8 blok + katman bazlı lr düşüşü 0,85),
  - `v5_b8_ema` (lr 1,5e-5, 8 epoch, EMA 0,999, wd 0,1),
  - en iyisi + ağırlıklandırma (günümüz telefonu ×3, güncel üretici ×2),
  - en iyisi + 2 tohum ve topluluk,
  - süre kalırsa: düşük çözünürlük artırması ablasyonu ve 336 giriş.
- **Bütün v5 adaylarında yeni, sınıftan bağımsız "düşük çözünürlük zinciri" artırması (p = 0,3) var.**
  - **Gerekçe:** kullanıcı talimatında, telefona kaydedilmiş biçim bulunamazsa eğitim artırmasıyla taklit edilmesi isteniyor. Bu yüzden artırma "yeni veri" tarafının parçası sayıldı.
  - Etkisi ablasyonla (aday 7) ölçülecek; ablasyon ancak takvime sığarsa yapılacak.
- **336 giriş (aday 6):** değerlendirme, boyut kontrolü, demo ve test betiklerinin hepsinin değiştirilmesini gerektiriyor; tahmini süre 6–8 saat.
  - Yalnızca kuyruk 9 Aralık 18:00'den önce biterse elle başlatılacak.
- **Veri dondurma:** 8 Aralık 14:00. Kuyruk o saatte `VERI_DONDURULDU` dosyasını yazıyor, indiricileri durduruyor; ardından çakışma, manifest, benzetim, önbellek, boyut ve v4 A referans adımlarına geçiyor.
- **Kuru deneme** (o ana kadar inenlerle): 33.053 satır; eğitim ile kalibrasyonun cihaz kesişimi boş.
  - Günümüz telefonu gerçekleri: eğitimde 304, kalibrasyonda 231.
  - Bir çıkış yılı kuralı hatası (vivo V20xx kodları) düzeltildi.

### Kesinti dayanıklılığı

- `src/v5_kuyruk.py` + `egitim_devam_v5.bat` + Başlangıç klasöründe `deepfake_v5_egitim.lnk`. Kuyruk 15:24'te başlatıldı.
- **Yeniden başlatmada:**
  - Dondurmadan önce indirmeler yeniden başlatılıyor.
  - Sonra kalan adımlar sürüyor; eğitim her 200 adımda ve her epoch sonunda kontrol noktası kaydediyor (EMA dahil).
- **Sıcaklık koruması:**
  - GPU ≥ 86 °C → adımlar duraklıyor, ≤ 76 °C olunca devam.
  - Bekleme eğitim süresinin %20'sini aşarsa ya da yeni WHEA olayı görülürse sonraki denemeler yığın 24 × 2 ile çalışıyor.
  - Elle duraklatma için `results/v5/DURAKLAT` dosyası oluşturulabilir.

### Yayımlanmış dedektörle karşılaştırma (sunum için)

- UnivFD (Ojha ve ark., CVPR 2023), resmî `fc_weights.pth` ağırlıklarıyla v4 kalibrasyon setinde çalıştırıldı.
  - Kullanılan: donmuş CLIP ViT-L/14 ve ProGAN ile eğitilmiş doğrusal katman.
  - Ön işlem bizimkiyle aynı (448 + 9 parça). Kilitli setlerde çalıştırılmadı.
  - Sonuç `univfd_karsilastirma.json` dosyasında. Seçime girmez.
- **Adil olmayan yönler sunumda açıkça yazıldı:**
  - Bizim modelimiz benzer kaynaklarla eğitildi ve eşiği bu sette seçildi.
  - UnivFD yalnızca ProGAN ile eğitildi ve varsayılan 0,5 eşiğiyle çalıştırıldı.

### Diğer

- `Demo_Calistirma.md` yazıldı.
- `README.md` güncellendi: güncel durum tablosu ve demo bölümü. Yedek: `results/v5/README_yedek_v5_oncesi.md`.
- **Sunum taslağı:** `results/sunum/Sunum.pptx`, üretici `results/sunum/sunum_olustur.js`. 15 slayt; 5. aşama ve kilitli test 4 için yer tutucular var.

### UnivFD sonucu (15:40)

- v4 kalibrasyon setinde AUC değerleri: UnivFD **0,242**, v4 A **0,992**.
- Varsayılan 0,5 eşiğiyle UnivFD:
  - gerçek doğruluğu 0,79–0,89;
  - yakalama: OpenFake 0,150, güncel aile 0,011, görülmemiş üreticiler 0,058;
  - dengeli doğruluk 0,454.
- AUC'nin 0,5'in altında çıkması, UnivFD'nin bu setteki güncel üretici görsellerine gerçeklerden daha *düşük* puan verdiğini gösteriyor. Örneklem içinde en iyi eşik seçilse bile dengeli doğruluk 0,508.
- **Uygulama kontrolü:** timm CLIP başı 1024→768 izdüşümü; resmî `fc_weights` boyutu 1×768; normalleştirme CLIP ortalama/std.
- **Yorum:** ProGAN ile eğitilmiş doğrusal başlık 2025–2026 üreticilerine taşınmıyor. Bu, literatürdeki "eğitim dışı üreticiye genelleme" sorunuyla uyumlu.
- **Adil olmayan yönler:**
  - Bizim modelimiz bu kaynak ailelerine benzer verilerle eğitildi.
  - UnivFD'nin ön işlemi bizimkine uyarlandı; resmî ön işlem 224 merkez kırpma, burada 448 + JPEG 90 + 9 parça kullanıldı.

### Sunum kontrolü (15:55)

- LibreOffice 26.8 msiexec /a ile `C:\Tools\LO` klasörüne kurulumsuz açıldı. Sunum PDF'e ve görüntüye çevrildi, 15 slaytın hepsine bakıldı.
- **Düzeltmeler:**
  - İki satıra taşan 6 başlık kısaltıldı.
  - Slayt 7'deki "Eşik taşınmadı" kutusunda metin taşıyordu, küçültüldü.
- `validate.py` denetiminden geçti.

## 2026-12-08 (Salı)

### 11:15: durum kontrolü (kullanıcı talimatı: "devam et"; onay beklemeden ilerle)

- **Bilgisayar ve süreçler:** bilgisayar kapanmadı. Saat ve internet doğru. Kuyruk tek kopya hâlinde çalışıyordu, indiriciler de tek kopyaydı.
- **Dosyalar:** sıfır baytlık ya da yarım (.part/.tmp) dosya yok.
- **Disk:** 25 GB boş.
- **İndirme durumu:**

| kaynak | sonuç |
|---|---|
| Wikimedia | 850 dosya (sıra 849/1836); saatte ~42 dosya, yaklaşık 10 dosyada bir 600 sn 429 beklemesi |
| Community Forensics ticari | bitti; 3.300 (11 üretici × 300) |
| MLLM | bitti; 2.100 |
| BitMind nano-banana | 300, yalnızca ek değerlendirme |

- **Scam-AI/gpt-image-2 alınamadı:** set gated (erişim izni ve oturum istiyor), indirmelerin hepsi sessizce başarısız olmuş. Yalnızca ek değerlendirme seti olduğu için atlandı; oturum açılmayacak.

### 11:20: veri erken donduruldu (kullanıcı kuralı)

- **Kural (kullanıcı):** Wikimedia 1.500 dosyaya ulaşınca ya da indirme hızı eğitimi belirgin biçimde geciktirecek kadar düşükse veri dondurulur.
- **Hesap:**
  - Saatte ~42 dosya hızla 1.500'e ulaşmak ~15,5 saat sürer (9 Aralık ~03:00).
  - Aday 1–5'in tahmini toplam süresi ~35–50 saat.
  - Model dondurma 10 Aralık 22:00'de. O saate kadar 14:00'te başlansa ~56 saat, şimdi başlansa ~59 saat var.
  - 1.500'ü beklemek tohum ve topluluk adımlarını (aday 5) takvimden çıkarır.
- **Karar:** veri şimdi donduruldu (`DONDUR_SIMDI`). 850 Wikimedia dosyası cihazlar arasında döngüsel sırayla indiği için dağılım dengeli.
- **Not:** Bu, protokol_v5 §3.5'teki "8 Aralık 14:00" saatinden 2,7 saat önce. Kural değişikliği kullanıcı talimatıdır, sonuç görülmeden yapıldı. Protokol dosyası değiştirilmedi (hash korunuyor); değişiklik burada kayıtlı.

### 11:30–12:10: UnivFD doğrulaması (kullanıcı talimatı: "AUC 0,242 şüpheli")

- **Betikler:** `src/v5_univfd_dogrula.py` ve `src/v5_univfd_ayni_ornek.py`.
- **Çıktı:** `univfd_dogrulama.json`. GenImage'den 300'er, v4 kalibrasyonundan 400 gerçek + 400 yapay görsel; sabit tohum.
- **Sonuçlar:**

| kontrol | sonuç |
|---|---|
| bilinen GAN (resmî ön işlem, CenterCrop 224) | BigGAN AUC 0,897; ADM 0,735; SD 1.5 0,648; Midjourney 0,622 |
| bilinen GAN (Resize 224 + CenterCrop) | BigGAN 0,946; ADM 0,864 |
| çıktı işareti | BigGAN ortalama logit +5,2, ImageNet gerçekleri −1,8: işaret doğru |
| v4 kalibrasyon örneği, resmî ön işlem | AUC **0,462**; 0,5 eşiğinde gerçek 0,61, yakalama 0,29, dengeli 0,45 |
| aynı örnek, bizim ön işlem (448 + JPEG 90 + 9 parça) | AUC 0,313 |
| aynı örnek, v4 A | AUC 0,933, dengeli 0,839 |

- **Yorum:**
  - Uygulama doğru. Bilinen GAN sonuçları yayımlanmış GenImage tablolarıyla tutarlı (BigGAN yüksek, difüzyonda düşük).
  - 0,242'nin büyük kısmı bizim ön işlemimizden geliyordu: büyük gerçek fotoğrafları küçültmek UnivFD'nin gerçek/yapay sinyalini tersine çeviriyor.
  - Resmî ön işlemle UnivFD güncel üreticilerde şans düzeyinde.
  - v4 A'nın bu örnekteki 0,84'ü, cihaz/üretici eşit ağırlıklı 0,94'ten düşük. Bu örnek dosya bazında ve web gerçekleri ağırlıkta.
- **Karar:** Doğrulama geçtiği için slayt 9 sunumda kaldı ama yenilendi:
  - aynı 800 görselde, resmî ön işlemle UnivFD ile v4 A yan yana;
  - BigGAN kontrolü ve adil olmayan yönler slaytta;
  - ilk denemenin 0,24 sonucu konuşmacı notunda açıklandı.

### 12:00–12:15: rapor düzeltmeleri (kullanıcı talimatı; model çalıştırılmadı, Word COM kullanılmadı)

- **Yedek:** `Proje_Raporu_yedek_v5_duzeltme_oncesi.docx` (+ pdf). Kullanıcının 7 Aralık 22:00'de Word'de kaydettiği sürüm temel alındı.
- **Şekil 12:**
  - Kayıtlı `kilitli3_puanlar.csv` puanlarından yeniden çizildi.
  - Eksen adı "yapay puanı (olasılık değildir; logit ekseni)".
  - `src/v5_rapor_duzelt.py sekil`.
- **"12. Aşama 4"** yeni sayfadan başlıyor (pageBreakBefore).
- **İçindekiler:** sayfa numaraları LibreOffice çıktısından yeniden hesaplandı.
  - 12. bölüm 22 → 23; Yapay Zekâ Kullanım Beyanı ve Kaynakça 27 → 28.
  - Word'ün sayfalaması küçük farklar gösterebilir; Word'de "Alanı güncelleştir" ile doğrulanabilir.
- **Dosyalar:** `results/rapor/Proje_Raporu.pdf` LibreOffice ile yeniden üretildi. docx doğrulaması (validate.py) geçti.

### 11:23: çakışma kontrolü sonucu

- **Kapsam:** 7.278 yeni dosya karşılaştırıldı.
- **SHA-256 eşleşmesi: 22.** Hepsi Community Forensics içinde birebir yinelenen görseller.
- **Kilitli setlerle algısal eşleşme: 21.** Hepsi kilitli 1'deki tek bir Gemini görseliyle (`..._ltebs3...`) dHash ≤ 6 eşleşmesi; pHash 22–34.
  - Bu, düz ya da az ayrıntılı bir görselin dHash'te yanlış eşleşmesi. Gerçek bir kopya değil.
  - Yine de kural gereği temkinli davranıldı ve dışlandı.
- **Sonuç:** manifestten toplam 137 dosya çıkarıldı. Kilitli 4 klasörü boş olduğu için onunla bir karşılaştırma yapılmadı; kilitli 4 envanteri gelince ters yönde karşılaştıracak.

### 2026-12-08 11:26: kapatma

- **Neden:** Kullanıcı bilgisayarı kapattı.
- **Durum:** Kuyruk "sim" adımındaydı.
- **Tamamlanan adımlar:** veri_dondurma, cakisma, manifest.
- **Devam:** "sim" yarım kalan dosyaları atlayıp kaldığı yerden sürer (geçici dosyaya yazıp yeniden adlandırıyor). Açılışta Başlangıç kısayolu kuyruğu yeniden başlatır.

### 17:22: devam

- **Uyku:** Bilgisayar 11:27'de uykuya alındı, ~17:15'te açıldı. Kuyruk ve süreçler uykudan sorunsuz döndü; manifest2 12:34'te bitti (uyku süresi araya girdi).
- **Önbellek:** 7.465 yeni dosya önbelleğe alınıyor, dakikada ~200 (tahmini 35–40 dk).
- **Plan:**
  - önbellek → boyut → v4 A referansı → ~18:30'da `v5_base` eğitimi.
  - Kullanıcı ~21:30'da bilgisayarı yine uykuya alacak.
    - Uyku süreçleri dondurur; eğitim açılınca aynı adımdan sürer.
    - Kapatılırsa son kontrol noktasından devam eder (en çok 200 adım, ~7 dk kayıp).
- **Süre ölçümüne etkisi:** Uyku süresi eğitimin duvar saati süresine (`egitim_dk`) eklenir. Bu, aday 6–7 için yapılan "takvime sığar mı" tahminini temkinli yöne kaydırır (daha uzun tahmin); bilerek kabul edildi.

### 17:45: boyut/biçim/JPEG dağılımı ve kısayol riski (eğitimden önce; `boyut_dagilimi_v5.md`)

- **Ham dosyalardaki farklar (sınıf ile bağlantılı):**
  - **Biçim:** Eğitimdeki gerçeklerin hepsi JPEG (q ~93–96). Yapaylar çoğunlukla PNG: Community Forensics %82, MLLM %100. JPEG olan yapaylar OpenFake ve bir kısım HF verisi.
  - **Boyut:** Telefon gerçeklerinin kısa kenarı 2.200–4.300 piksel; yapaylar 512–2.048 (ortanca 1.024). OpenFake gerçekleri küçük (ortanca 480; %56'sı < 512).
- **Önlemler (v4'ten aynen):**
  - Herkes kısa kenar ≤ 768 + JPEG 97 ile önbelleğe alınıyor. Böylece ham biçim (PNG/JPEG) ve yüksek çözünürlük ortadan kalkıyor.
  - Kısa kenarı < 512 olanlar iki sınıftan da eğitime girmiyor.
  - Eğitimde rastgele ölçek 336–512 + JPEG 70–96 + %50 ek JPEG; yeni olarak p = 0,3 düşük çözünürlük zinciri. Hepsi sınıftan bağımsız.
- **Kalan risk:**
  - Önbellekte kısa kenarı tam 768 olanların oranı gerçeklerde 0,73, yapaylarda 0,84. Gerçeklerde 512–768 arası web görselleri daha çok.
  - Eğitimde görseller 336–512'ye yeniden ölçeklendiği için mutlak boyut doğrudan görülmüyor. Yine de "önceden küçültülmüş ve yeniden sıkıştırılmış doku" farkı az da olsa kalabilir. Telefona kaydedilmiş Gemini görselleri (2× büyütülmüş JPEG) bu yüzden önemli.
- **Ölçüm:**
  - Seçimde boyut kontrolü yapılacak: küçültme / PNG / JPEG 75 / 2× büyütme + JPEG 87 kopyalarında ortalama mutlak puan farkı ≤ 0,05 ve FPR artışı ≤ 10 puan.
  - Ayrıca `sim_tel_gercek` satırı bakılacak: 2× büyütülmüş + JPEG 87 gerçek telefon fotoğrafları, yani yapay biçiminin gerçek sınıftaki karşılığı. Bu satır "büyütülmüş JPEG = yapay" kısayolunu doğrudan ölçüyor.

### 18:14–18:50: kapanma sonrası kontrol ve kullanıcı kararları (protokol_v5_ek1)

**Kontrol**

- Bilgisayarın şarjı bitmiş ve tamamen kapanmıştı. Kuyruk 18:14'te Başlangıç kısayoluyla yeniden başladı.
- Tek kopya çalışıyordu: venv başlatıcısı ile asıl Python sürecinden oluşan normal çift.
- `v4A_referans` baştan çalıştı ve 18:39'da bitti; sonuç: ana 0,903, eşik 0,105, hedef marjı −0,037.
- `v5_base` 18:39'da başladı. Epoch 1 ~5,5 dk sürdü; GPU 69–73 °C, bellek 3,5 GB.

**Kullanıcı kararları (`protokol_v5_ek1.md`; SHA-256 `d3cf516b…d22f`)**

1. **Takvim kaldırıldı.** 10 Aralık 22:00 dondurması dahil bütün tarihler iptal edildi. Protokoldeki bütün adaylar koşulsuz çalışır: base, b8, b8_ema, `_w`, iki tohum + topluluk, `_nolr`, `_r336`. Seçim kuralı aynı kaldı. Model, bütün adaylar bitip seçim yapıldıktan sonra dondurulur.
2. **Kilitli 2'nin 52 Gemini görseli** (kullanılmış test) yalnızca kalibrasyona eklendi. Ayrı GC birimi `kilitli2_telefon_gemini`; eğitimde 0 satır. Kalibrasyon 7.284 → 7.336 satır.
   - `v5_base` yeniden başlatılmadı.
   - Her aday bitince 52 görsel ayrıca puanlanır ve ölçüt bütün kalibrasyonda yeniden hesaplanır (`src/v5_kal_ek.py`).
   - **v4A referansı yeniden puanlandı:**
     - ana 0,903 → 0,911;
     - eşik 0,1075;
     - hedef marjı −0,023;
     - 52 görselin hepsi yakalandı (1,00).
3. **Kesinti dayanıklılığı:** Kapanmada da uykuda da kuyruk kaldığı yerden sürer.

**Kod değişiklikleri**

- `src/v5_coz.py`: 224/336 ayarları ve genellenmiş değerlendirme veri kümesi. 224'te eski veri kümesiyle birebir aynı çıktıyı verdiği 8 görselde doğrulandı.
- `src/v5_train.py`: `--res`, `--grad_ckpt`. Yedek: `results/v5/v5_train_yedek_ek1_oncesi.py`.
- `src/v5_sec.py`: puanlayıcı çözünürlüğü adayın kendi kaydından okuyor. Yedek: `results/v5/v5_sec_yedek_ek1_oncesi.py`.
- `src/v5_eval.py`: yeni GC birimi eklendi.
- `src/v5_kilitli4_test.py`: testten önce yazılacak ek artık `protokol_v5_ek2.md`.
- 336 ağırlıkları önceden indirildi.

**Kuyruk değişimi**

- Eski kuyruk süreci 18:48'de durduruldu, yenisi başlatıldı. Eğitim süreci (`v5_base`) durdurulmadı; yeni kuyruk onun bitmesini bekliyor ve ardından 52 görseli puanlayacak.
- Eski konsol penceresi `v5_base` eğitimini barındırıyor. `v5_base` bitene kadar o pencere kapatılmamalı.

**Tahmini süreler** (v5_base'in ölçülen hızından; eğitim + her epoch sonunda 7.336 × 9 parçalık değerlendirme)

| aday | süre |
|---|---|
| base | ~1,2–1,5 sa |
| b8 | ~1,5–2 sa |
| b8_ema (8 epoch) | ~3–4 sa |
| `_w` | ~1,5–4 sa |
| tohumlar | 2 × (1,5–4) sa |
| `_nolr` | 1,5–4 sa |
| `_r336` (~2,3 kat işlem + gradyan kontrol noktası) | ~4–10 sa |

- **Toplam:** ~18–35 saat. Uyku süreleri buna eklenir.

### 19:48: aday 1 `v5_base` bitti

- **Eğitim:** 4 epoch, toplam eğitim süresi ~17 dk (+ değerlendirmeler). Sıcaklık beklemesi 0. WHEA 1 → 1, yeni olay yok.
- **En iyi epoch 1:** Kalibrasyon ölçütü sonraki epoch'larda düştü. v4'teki aşırı uyum örüntüsü sürüyor; aday 3 (düşük lr + EMA) tam bu nedenle var.
- **52 Gemini görseliyle yeniden hesap:** ana 0,8925 → 0,8984; eşik 0,22; 52 görselin yakalaması 0,865.
- **Karşılaştırma:** v4 A referansı aynı ölçütte 0,911. v5_base, v4 A'nın altında kaldı.

**Ayrıntı (aynı ölçüt; her model kendi t\* eşiğinde)**

| ölçüt | v5_base | v4 A |
|---|---|---|
| ana | 0,898 | 0,911 |
| hedef marjı | −0,051 | −0,023 |
| günümüz gerçek | 0,856 | 0,877 |
| LOPO günümüz | 0,856 | 0,877 |
| GC yakalama | 0,799 | 0,831 |
| LOGO GC | 0,795 | 0,823 |
| görülmemiş üreticiler | 0,985 | 0,971 |
| AUC | 0,972 | 0,976 |

- **Telefon kaydı yakalaması (v5_base / v4 A):**
  - telefon seti Gemini/ChatGPT 0,625 / 0,542;
  - sim NB2 0,615 / 0,703;
  - sim GPT2 0,737 / 0,784;
  - kilitli 2 Gemini 0,865 / 1,00.
- **Ayrı satırlar:**

| satır | v5_base | v4 A |
|---|---|---|
| büyütülmüş + JPEG 87 gerçek telefon fotoğrafı (`sim_tel_gercek`) | 0,85 | 0,92 |
| OpenFake val gerçekleri | 0,40 | 0,56 |
| VISION WA / FB | 0,97 / 0,97 | 0,98 / 0,99 |

- **Gözlem:**
  - Düşük çözünürlük artırması görülmemiş üreticilerde yakalamayı artırdı.
  - Buna karşılık küçük ya da büyütülmüş gerçekleri yapaya iterek (OpenFake gerçek, sim_tel_gercek) eşiği yukarı taşıdı ve modern gerçek / GC ödünleşimini kötüleştirdi.
  - Bu, ablasyon adayının (`_nolr`) önemini artırıyor. Protokol gereği hiçbir şey değiştirilmedi.
- **Sıradaki:** `v5_b8`, 19:48'de başladı.

### 20:15–20:40: disk alanı (kullanıcı talimatı; eğitim durdurulmadı)

- **Uyarı anında:** C: 4,0 GB boş.
- **Ölçümler:**

| yer | boyut | not |
|---|---|---|
| `data/raw` | 45,1 GB | ham veriler; korunuyor |
| `data/processed/v3` | 9,7 GB | c768 önbelleği; **v5 eğitimi bunu kullanıyor** |
| `data/processed/v2` | 5,0 GB | 2. aşama önbelleği; ham veriden yeniden üretilebilir |
| `data/processed/v5` | 0,3 GB | |
| `results/models` (silmeden önce) | ~17 GB | |
| Hugging Face önbelleği | 5,7 GB | |
| pip önbelleği | 2,2 GB | |
| `C:\Tools` | 1,8 GB | LibreOffice açılmış hâli + QA ortamı |
| `%TEMP%` | 17,9 GB | büyük kısmı proje dışı: Dragon Center zip'leri, Docker/WinGet kurulumları vb.; proje kaynaklı kısım (Claude çalışma klasörü) ~0,4 GB |
| İndirilenler | 55 GB | kişisel dosyalar: ISO, sanal makine görüntüleri; dokunulmadı |

- **Silinenler (kullanıcı onayıyla):**
  - **v3 modelleri:** `v3_clipft_l14_l4_google4`, `_s2`, `_l6_e6`, `v3_clipft_b16_l4` (4,3 GB).
    - Sonuçlar `results/v3/deneme_*.json` ve `cal_*.npy` dosyalarında; deneme tablosunda da var.
  - **v2 `_last.pt` dosyaları:** 4 dosya, 0,5 GB.
    - Silmeden önce eğitim geçmişleri (hist/best/epoch) `results/v2/v2_last_checkpoint_gecmisi.json` dosyasına çıkarıldı.
    - Yarım kalan `_patch` koşusunun (7/10 epoch, en iyi val 0,934) sonucu başka dosyada yoktu; artık bu JSON'da.
  - **LibreOffice kurulum dosyası:** `C:\Tools\lo_dl\LibreOffice.msi`, 0,36 GB. İndirilenler'de değildi. Açılmış kurulum `C:\Tools\LO` kalıyor; sunum ve rapor çıktısı için gerekli.
  - **pip önbelleği:** 2,2 GB; `pip cache purge`.
  - **Kullanılmayan Hugging Face ağırlıkları:** DINOv2-L ve CLIP B/16, 1,8 GB. Kullanılan L/14 224 ve 336 kaldı; küçük ResNet-18 ve EfficientNet kayıtları da kaldı.
- **Bulunamayanlar:** Projede ve indirme klasörlerinde 10 MB'tan büyük parquet/zip ara dosyası yok; CF parquet'leri çıkarıldıktan sonra zaten silinmişti.
- **Bitmiş v5 adaylarının `_last.pt` dosyaları:** `v5_train` her adayın sonunda bu dosyayı zaten siliyordu (v5_base'inki silinmiş). Kuyruk artık bunu ayrıca kontrol edip siliyor.
- **Sonuç:** Boş alan 4,0 → ~8,7 GB.

**Disk tasarrufu değişikliği (sonuçları etkilemez)**

- Bundan sonraki adayların en iyi ağırlıkları yalnızca **eğitilen** parametrelerle kaydediliyor (`v5_fark` biçimi; `src/v5_coz.py`). Boyut 1,16 GB → ~0,22 GB (4 blok) / ~0,45 GB (8 blok).
- Donmuş parametreler timm'in önceden eğitilmiş ağırlıklarıyla birebir aynı; yüklerken onların üstüne yazılıyor.
- **Doğrulama:** Her aday sonrası `v5_kal_ek puanla`, yüklenen ağırlıklarla 52 görseli yeniden puanlıyor ve eğitimdeki puanlarla karşılaştırıyor (en büyük fark ≤ 0,02, yoksa kuyruk durur).
- `v5_base` ve `v5_b8` tam biçimde kaldı; yükleyici iki biçimi de okuyor.

**Disk koruması (kuyruk)**

- Her yeni adaydan önce boş alan ve kalan adayların tahmini ihtiyacı log'a yazılıyor. Tahmin: aday başına 0,45 GB + geçici `_last.pt` 1,3 GB.
- Boş alan **8 GB'ın altındaysa** yeni aday başlatılmıyor; kuyruk "HATA: DİSK" yazıp duruyor.
- **İhtiyaç:** `v5_b8`'den sonra kalan 6 aday için ~4,0 GB; +10 GB payla **~14 GB**. Şu an ~8,7 GB boş, yani pay kuralının ~5 GB altında. Ek yer için kullanıcıya soruldu.
- **Kuyruk:** Kuyruk 20:35'te yeni kodla yeniden başlatıldı. `v5_b8` eğitimi durdurulmadı; yeni kuyruk bitmesini bekliyor.
- **20:55 güncelleme:** C: boş alanı ~50 GB'a çıktı. Kullanıcı proje dışında yer açmış olmalı; proje dosyaları yerinde: `data/raw` 21 klasör, kilitli klasörler, `results/models`, manifest. Pay kuralı (kalan ihtiyaç + 10 GB ≈ 14 GB) artık karşılanıyor. `data/processed/v2` silinmedi, v5 ağırlıkları dönüştürülmedi; ek silme gerekmiyor. 8 GB koruması kuyrukta duruyor.

### 21:13: aday 2 `v5_b8` bitti

- **Kalibrasyon:** Eğitim 52 görsel eklendikten sonra başladığı için kalibrasyonda 7.336 satır vardı; ek puanlama gerekmedi.
- **Sonuç:** ana 0,9157, en iyi epoch 1. Eşik 0,2675, hedef marjı −0,013. Kilitli 2'nin 52 Gemini görselinde yakalama 0,808.
- **Karşılaştırma:** v5_base 0,898; v4 A referansı 0,911.
  - Şimdilik aday 1–3 arasında önde.
  - v4 A'yı geçiyor, ama fark küçük (+0,005).
  - Eşikleri hâlâ hedefin biraz altında.
- **Ağırlık yükleme kontrolü:** Yeniden yükleme ile eğitimdeki puanlar arasında en büyük fark 0,004 (sınır 0,02). Puanlama tutarlı.
- **Sıcaklık ve donanım:** Sıcaklık beklemesi 0. WHEA olay sayısı 1'de kaldı, yeni olay yok.
- **Sıradaki:** `v5_b8_ema` (8 epoch, düşük lr + EMA) 21:13'te başladı.
  - Disk: 64,2 GB boş; ihtiyaç + pay 14,4 GB.
  - Bu ilk aday küçük ağırlık biçiminde kaydedilecek.

## 9 Aralık

### 13:38: uyku sonrası kontrol

**Süreç ve aday durumu**

- Kuyruk tek kopya çalışıyor; iki süreç çifti normal: venv başlatıcısı + Python.
- `v5_b8_ema` eğitimi 6. epoch'ta (8 epoch'tan); uyku dönüşü kaldığı yerden devam etti.
- Biten adaylar (2):
  - `v5_base`: ana 0,898
  - `v5_b8`: ana 0,916

**`v5_b8_ema` epoch sonuçları**

| epoch | ana | eşik | hedef marjı |
|---|---|---|---|
| 1 | 0,850 | 0,41 | −0,066 |
| 2 | 0,913 | 0,31 | −0,013 |
| 3 | 0,921 | 0,235 | −0,007 |
| 4 | **0,924** | 0,18 | **−0,001** |
| 5 | 0,918 | 0,145 | −0,008 |

- Şu ana kadarki en iyi kalibrasyon sonucu epoch 4: ana 0,924, hedef marjı −0,001, yani hedefe çok yakın.

**Disk ve dosya biçimi**

- C: diskinde 50 GB boş.
- Yeni biçimdeki `best` dosyası 385 MB (eski tam biçim 1.157 MB).
- `_last.pt` dosyaları:
  - Bitmiş iki adayın `_last.pt` dosyası yok; silme doğrulandı.
  - Sürmekte olan adayın `_last.pt` dosyası 1,5 GB; aday bitince silinecek.
- Kuyrukta 8 GB koruması aktif.
- İnternet: Drive'a erişim var.

**Protokol eki**

- Kullanıcının 3. maddesi (takvimin kaldırılması, bütün adaylar, 52 Gemini görselinin kalibrasyona eklenmesi) dün `protokol_v5_ek1.md` dosyasına yazılmıştı.
- Hash yeniden doğrulandı (`d3cf516b…d22f`); yeni ek yazılmadı.

### Kilitli test 4: gerçek fotoğraflar (model ÇALIŞTIRILMADI)

**İndirme (`src/v5_kilitli4_indir.py`)**

- gdown'ın klasör indirmesi 50 dosyada kesiliyor. Bu yüzden dosya listesi Drive'ın klasör görünümü sayfasından alınıyor; alt klasörler izleniyor ve yapı korunuyor. Her dosya kendi kimliğiyle gdown ile indiriliyor.
- Kaynak listesi: `results/v5/kilitli4_kaynaklar.json`. Yeni link gelince bu listeye bir satır eklenip komut yeniden çalıştırılır; var olan dosyalar yeniden indirilmez.
- Drive listesi:

| klasör | dosya | alt klasör |
|---|---|---|
| a | 87 | yok |
| b | 35 | yok |

**Envanter (`src/v5_kilitli4.py`)**

- Kişi/telefon grubu = klasör + cihaz modeli + EXIF gövde seri numarasının kısa özeti.
- Seri numarasının kendisi saklanmıyor, yalnızca 8 karakterlik SHA-256 özeti tutuluyor.

**Sabitleme ve test**

- `sabitle --ek`, yeni linklerden gelen dosyaları ayrı bir parti olarak ekler; önceki kayıtlar değişmez.
- `v5_kilitli4_test` ekleri de okuyor.

#### İndirme sonucu

- İki klasördeki 122 dosyanın hepsi indi: a 87/87, b 35/35. Hiçbiri HTML hata sayfası değil.
- Biçimler: 115 JPEG, 7 HEIC.
- Ayrıntı: `results/v5/kilitli4_indirme_listesi.json`.

#### Envanter (`results/v5/kilitli4_envanter.{csv,json,md}`)

- Bazı Galaxy A15 dosyalarında marka alanı `\x00` ile doldurulmuştu; ilk envanter bu yüzden aynı telefonu iki cihaz saydı. Alanlar temizlenerek envanter yeniden çıkarıldı.
- Kişi/telefon grupları (dahil / hepsi):

| klasör | telefon | dahil / hepsi | not |
|---|---|---|---|
| a | Samsung Galaxy A15 | 39/40 | **v5 eğitiminde görülmüş model** (Wikimedia, 9 görsel) |
| a | Samsung Galaxy S23 Ultra | 38/40 | görülmemiş; EXIF benzersiz kimlik öneki iki-üç farklı değer alıyor, tek kişi mi belirsiz |
| a | Apple iPhone 13 (HEIC) | 7/7 | görülmemiş |
| b | Samsung Galaxy S24+ | 33/35 | görülmemiş; v5'te yalnızca S24 FE kalibrasyonda |

- **Kişi sayısı:** Klasör a'da üç farklı telefon var. Bunlar üç kişi olabileceği gibi bir aile ya da tek bir kişinin birden fazla telefonu da olabilir; EXIF'ten kişi çıkarılamıyor. Rapor telefon düzeyinde gruplanacak (`kisi_telefon` = klasör | cihaz).
- **Önceki setlerle çakışma:**
  - Kilitli 1, 2, 3, telefon seti ve arkadaş setinde bu dört telefon modelinin hiçbiri yok.
  - Algısal çakışma da yok. 38.921 özetle karşılaştırıldı; en yakın mesafe dHash 10–12.
  - `data/raw` içinde aynı SHA'ya sahip dosya yok.
- **Dışlananlar (5):**
  - `IMG-20261206-WA0018.jpeg`, `IMG-20261207-WA0024.jpeg`: WhatsApp kopyaları (ad; q90, 2052×3648, model alanı `SM-S918B`).
  - `20260514_164124(1).jpg`: Samsung yapay zekâ düzenleme işareti (C2PA).
  - `20260610_194236.jpg`: 2 saniye önceki kareyle algısal kopya (d7/p6).
  - `20261207_080252.jpg`: algısal kopya kuralı (dHash 6).
    - Not: pHash 18 olduğu için aynı sahnenin bir saat sonraki farklı bir karesi olabilir. Kural önceden yazıldığı için elle geri alınmadı.
- **Kuşkulu ama kurala göre dahil:**
  - 6 Galaxy A15 dosyasının EXIF yazılım alanında firmware sürümü var; diğer 34'ünde "MediaTek Camera Application". Düzenleme yazılımı değil, kamera uygulaması farkı olabilir.
  - Yapay görsel izi yok: C2PA yalnızca dışlanan tek dosyada var; Gemini büyütme izi yok.
  - "google" bayt izi 67 dosyada çıktı. Bu ölçüt zayıf ve Samsung metaverisinde de geçiyor; dışlama nedeni sayılmadı.
- **Sabitleme:** 117 gerçek fotoğraf `results/v5/kilitli4_sabitleme.json` dosyasına yazıldı.
  - SHA-256: `3aee7ae3…a1f`
  - Envanter CSV: `a527e13e…a3d4`
  - Yapay görseller ve yeni Drive linkleri `sabitle --ek` ile ayrı parti olarak eklenecek.
- **Model bu sette çalıştırılmadı.**

#### İstekler (`results/v5/kilitli4_istekleri.md`)

- Yalnızca 200 piksellik önizlemelere bakılarak 80 istek yazıldı.
- Sahne dağılımı:

| tür | istek |
|---|---|
| yiyecek-içecek | 15 |
| hayvan | 9 |
| doğa | 11 |
| şehir-gece | 12 |
| seyahat-tarihi | 9 |
| iç mekân-nesne | 17 |
| araç-uçak | 7 |

- Yüz, logo ve marka tarif edilmedi; her istek tek başına anlaşılır.
- **Önizleme içeriği notu:** Gerçeklerin ~%10'u Japonya'da çekilmiş turistik yerler (tapınak, geyik, kule). Ayrıca birkaç fotoğrafta tanınabilir kişi yüzü var. İsteklerde benzer sahneler yer aldı, ama hiçbir yer adı verilmedi.

### 14:52: aday 3 `v5_b8_ema` bitti; aday 1–3 seçimi

- **Sonuç:**
  - 8 epoch tamamlandı; eğitim 54 dk, değerlendirmeyle birlikte uyku dahil ~2,5 saat.
  - En iyi epoch 4: ana 0,9243, eşik 0,1825, hedef marjı −0,001.
  - Kilitli 2'nin 52 görselinde yakalama 0,865.
  - Sıcaklık beklemesi 0; WHEA olay sayısı değişmedi (1 → 1).
- **Kontroller:**
  - Ağırlık yükleme kontrolü: en büyük fark 0,004. `v5_fark` biçiminin ilk kullanımı doğrulandı (385 MB).
  - `_last.pt` dosyası silindi.
- **Aday 1–3 içinde en iyi: `v5_b8_ema`** (0,924; `v5_b8` 0,916, `v5_base` 0,898). Protokole göre aday 4 (ağırlıklandırma) bu ayarın üstüne kuruldu.
- **Sıradaki:** `v5_b8_ema_w` 14:52'de başladı (`modern_gercek:3, guncel_yapay:2`). Boş disk 56 GB.

### 18:20: aday 4 `v5_b8_ema_w` bitti; aday 1–4 seçimi

- **Sonuç:** 8 epoch; en iyi epoch 3.
  - Ana ölçüt 0,9260; eşik 0,23.
  - Hedef marjı **+0,0003**: günümüz gerçek 0,900, GC yakalama 0,852.
  - Kalibrasyonda iki hedefi birlikte geçen ilk aday; marj çok dar.
  - Kilitli 2'nin 52 Gemini görselinde yakalama 0,827.
- **Kontroller:** ağırlık yükleme farkı 0,003. Sıcaklık beklemesi 0. WHEA 1 → 1.
- **Aday 1–4 içinde en iyi: `v5_b8_ema_w`** (0,926 > `v5_b8_ema` 0,924). Protokol gereği tohumlar, ablasyon ve 336 bu ayarın üstüne kuruluyor.
- **Sıradaki:** `v5_b8_ema_w_s1` (tohum 1), 18:20'de başladı. Ardından tohum 2 ve topluluk (E3). Disk: 56,7 GB boş.

### 21:55: aday 5a `v5_b8_ema_w_s1` (tohum 1) bitti

- **Sonuç:** en iyi epoch 3.
  - Ana ölçüt 0,9266; eşik 0,1775.
  - Hedef marjı **+0,0046**: günümüz gerçek 0,906, GC yakalama 0,855.
  - Kilitli 2'nin 52 Gemini görselinde yakalama 0,846.
- **Kontroller:** ağırlık yükleme farkı 0,002; WHEA olay sayısı değişmedi (1 → 1).
- **Tohum tutarlılığı:** Tohum 0 ile tohum 1 aynı epoch'ta tepe yaptı ve ana ölçüt neredeyse aynı (0,9260 / 0,9266). Ağırlıklandırmanın kazancı tohuma bağlı görünmüyor.
- **Sıradaki:** `v5_b8_ema_w_s2` (tohum 2) 21:55'te başladı; ardından topluluk (E3). Boş disk 55 GB.

### 23:10: kilitli 4 istek planı (kullanıcı kararı) ve protokol_v5_ek2

**Ölçülü istek listesi (`kilitli4_istekleri_olculu.md`, claude.ai'de hazırlandı)**

- 80 istek metninin hepsi özgün listeyle birebir aynı; kontrol edildi.
- Üretici ataması kurala uygun: tek numaralar Gemini, çift numaralar ChatGPT (40 + 40). Her istek bir kez kullanılacak.
- Oran dağılımı:

| oran | toplam | Gemini | ChatGPT |
|---|---|---|---|
| dikey 3:4 | 48 | 27 | 21 |
| dikey 9:16 | 24 | 13 | 11 |
| yatay 4:3 | 8 | 0 | 8 |

- Not: Yatay isteklerin hepsi ChatGPT'ye düştü. Bu, ek 2'de sınırlılık olarak yazıldı.

**`protokol_v5_ek2.md` (SHA-256 `ea090a09…2ec5`)**

- Kapsamı:
  - gerçeklerin sabitlenmiş sayıları;
  - istek planı ve iki istek dosyasının hash'leri;
  - yapay görsel dışlama kuralları;
  - uyarılar: oran farkı ve C2PA yokluğu dışlama nedeni değil, raporlanır.
- Yapaylar sabitlendikten sonra, test öncesi `protokol_v5_ek3.md` yazılacak. İçeriği: son sayılar, sabitleme hash'i, seçilen model ve `v5_kural.json` hash'i.
- `v5_kilitli4_test` artık ek3'ün hash'i de tutmadan çalışmaz.
- Model kilitli 4'te yalnızca bütün adaylar bitip seçim yapıldıktan sonra çalıştırılacak.

**Kod**

- `src/v5_kilitli4.py` yapaylar için:
  - dosya adının başındaki istek numarasını okur;
  - numarayı üretici klasörüyle, tekil kullanımla ve oranla karşılaştırır;
  - eksik numaraları listeler.
- Sahte satırlarla kuru denendi.
- Yedek: `results/v5/v5_kilitli4_yedek_ek2_oncesi.py`.
- Klasörler oluşturuldu: `data/raw/kilitli4/yapay/gemini`, `.../chatgpt` (boş).

### 23:44: gece kapatma (kullanıcı isteği)

- `v5_b8_ema_w_s2` epoch 4 sonunda duraklatıldı. Kontrol noktası epoch 4, adım 0; ana 0,914.
- Kuyruk ve eğitim süreçleri kapatıldı; DURAKLAT dosyası silindi.
- Açılışta Başlangıç kısayoluyla epoch 5'ten devam edilecek.
- Ayrıntı: `DEVAM_NOTU.md`.

## 11 Aralık

### 07:34–08:22: açılış, devam hatası ve tohum 2'nin baştan başlatılması

**Açılış**

- Kuyruk Başlangıç kısayoluyla 07:34'te başladı ve tek kopya çalıştı.
- Tohum 2 "devam: epoch 5, adım 0" ile sürdü.

**Fark edilen sorun**

- Devamdan sonra eğitim kaybı öbür tohumlardan çok daha hızlı düştü:

| tohum | ep5 kaybı | ep6 kaybı |
|---|---|---|
| tohum 0 | 0,087 | 0,068 |
| tohum 1 | 0,085 | 0,069 |
| tohum 2 (devamdan sonra) | 0,056 | 0,018 |

**Neden: hata**

- `v5_train.py` devam ederken veri yükleyicinin üretecini aynı tohumla yeniden kuruyordu.
- Kalıcı işçilerin tohumu da bu üreteçten türüyor. Sonuç olarak devam edilen epoch, 1. epoch'un karıştırma sırasını **ve** artırmalarını birebir tekrarladı: ep5 = ep1, ep6 = ep2 …
- Model önceden gördüğü kırpıntıları yeniden gördü ve onları ezberledi.
- Küçük bir veri yükleyici deneyiyle doğrulandı. Eski kodda devam epoch'u = kesintisiz ep1 → **True**; düzeltilmiş kodda → False.

**Etki**

- Yalnızca bu koşu etkilendi. v5'te daha önce hiçbir eğitim kontrol noktasından devam etmemişti; uykular süreci durdurmuyor.
- Diğer adayların sonuçları geçerli.

**Düzeltme**

- Devamda üreteç `seed, epoch, adım`'a bağlı yeni bir tohumla kuruluyor.
- Kesintisiz eğitimler bundan etkilenmez; ep0 = 1 iken hiçbir şey değişmez.
- Yedek: `results/v5/v5_train_yedek_devam_duzeltme_oncesi.py`.

**Karar**

- Tohum 2, öbür tohumlarla aynı reçeteyi izlesin diye **baştan, kesintisiz** yeniden başlatıldı (08:22).
- Hatalı koşunun dosyaları silinmedi, `results/v5/s2_devam_hatali/` klasörüne taşındı:
  - `_last.pt`
  - `best` (epoch 4, ana 0,914)
  - `cal` puanları
  - log
- Hatalı koşunun puanları hiçbir yerde kullanılmayacak.
- Maliyet: ~2,5–3 saat ek süre.

### 08:55: 336 hazırlığı (eğitim sürerken; kuru çalıştırma CPU'da, kilitli setlere dokunulmadı)

**Kod değişiklikleri**

- `src/v5_sec.py`:
  - `scorer(ad, cihaz)`: CPU ya da GPU; normalizasyon tensörleri modelin bulunduğu cihaza taşınıyor.
  - `v5_kural.json` artık şu alanları da yazıyor: `cozunurluk`, `arch`, `parca`, `deger_kisa_kenar`, `agirlik_bicimi`.
  - Seçim, boyut kontrolü, kilitli test 4 ve demo bu puanlayıcıyı kullanıyor.
  - Yedek: `results/v5/v5_sec_yedek_336_oncesi.py`.
- `app/app_v5.py` (yeni demo):
  - Model ve kuralı `v5_kural.json` dosyasından okur.
  - 224 ya da 336 giriş, tek model ya da topluluk, tam ya da `v5_fark` ağırlık dosyalarıyla çalışır.
  - `--kuru <görsel>` ile arayüz açmadan deneme yapılabilir.
  - Uyarı metni kilitli test 4 sonucuyla doldurulacak.
  - Eski demo `app/app.py` (v4 A) değişmedi.

**Kuru çalıştırma** (`src/v5_336_kuru.py`; sonuç `results/v5/kuru336_sonuc.json`)

| # | kontrol | sonuç |
|---|---|---|
| 1 | Sahte 336 ağırlığını `v5_fark` biçiminde kaydedip yükleme | çıktı farkı 0,0; dosya 384 MB |
| 2 | Eğitim içi değerlendirme (önbellek) ile puanlayıcının (orijinal dosya) 9 parçası | 224'te ve 336'da 4 kalibrasyon görselinde **piksel piksel aynı** |
| 3 | Puanlayıcı ile eğitim içi yolun puanı, aynı sahte 336 modeliyle | 0,7517 / 0,7508 ve 0,7921 / 0,7904; fark ≤ 0,002, sınır 0,02 |
| 4 | Eğitim veri kümesi | 336×336 parça üretiyor |
| 5 | Demo, iki üyeli sahte 336 topluluğuyla (CPU) | çalıştı |
| 6 | Seçimin kural dosyasına çözünürlük yazması | doğrulandı |

**Kalanlar**

- 336'nın GPU bellek denemesi (30 adım; yığın 24×2 → 16×3 → 12×4) kuyrukta sırası gelince yapılır. Eğitim sürerken GPU'da denenemez.
- `v5_kilitli4_test --kuru` seçimden sonra çalıştırılır; `v5_kural.json` gerekiyor.

**Uyarı düzeni** (kullanıcı isteği)

- `araclar/uyar.py` şunları yapıyor:
  - `BENDEN_ISTENENLER.md` dosyasına tarih ve saatle bir madde yazar;
  - Windows bildirimi gösterir (toast, olmazsa görev çubuğu balonu);
  - kısa bir uyarı sesi çalar.
- Kullanım: `--tamam <no>` maddeyi "tamamlandı" olarak işaretler.
- İlk deneme 08:00'de yapıldı; toast gösterildi.

**09:20 disk notu**

- Boş alan 55 GB'tan 40 GB'a indi.
- Nedeni: Kuru çalıştırma sırasında RAM dolunca Windows sayfa dosyasını (`pagefile.sys`) 29 GB'a büyüttü. Hatalı tohum 2 yedeği de ~1,9 GB yer tutuyor.
- Sayfa dosyası sistem tarafından yönetiliyor ve yeniden başlatmada küçülür.
- Kalan 4 aday için ihtiyaç + pay ~13 GB; 40 GB yeterli.
- Kuru çalıştırmanın sahte ağırlıkları silindi (geçici klasör).
- Tohum 2'nin 1. epoch'u, kuru çalıştırmayla CPU paylaşıldığı için yavaş geçti: 300 adım 13,6 dk, normalde ~6 dk.

### 13:45: kullanıcının yeniden başlatma isteği

**Durdurma**

- Tohum 2, epoch 5'in değerlendirmesi sırasında durduruldu. Değerlendirme yavaş gittiği için sonu beklenmedi.
- Kontrol noktası epoch 5, adım 200. Atomik yazıldığı için bozulma riski yok; yükleyerek kontrol edildi.

**Açılışta devam**

- Düzeltilmiş kodla devam edilir: veri üreteci yeniden tohumlanır, 1. epoch tekrar edilmez.
- Epoch 5'in kalan 173 adımı yeni bir karıştırmayla yapılır. Bazı örnekler bu epoch'ta iki kez görülür, bazıları hiç görülmez; fark küçük ve yansız.
- Bunun için yeniden başa dönülmedi.

**Yeni sorun: değerlendirme yavaşladı**

- Epoch sonu değerlendirmesi bugün (08:22'den sonraki koşu) ~66 dk sürüyor. Önceki bütün adaylarda ~19 dk sürüyordu; `v5_b8_ema`, `_w` ve `_s1` epoch'larının hepsinde 18–20 dk.
- GPU çoğunlukla boş bekliyor (%0 kullanım, 210 MHz); darboğaz veri okuma ve çözme.
- Olası neden: sabahki kuru çalıştırmada RAM doldu ve sayfa dosyası 29 GB'a büyüdü.
- Yeniden başlatmadan sonra süre kontrol edilecek.

### 20:30: yeniden başlatma sonrası

**Devam**

- Kuyruk 19:31'de Başlangıç kısayoluyla başladı ve tek kopya çalışıyor.
- Tohum 2 "devam: epoch 5, adım 200 (veri üreteci yeniden tohumlandı)" ile sürdü.
- Devamdan sonraki kayıp normal aralıkta, tekrar izi yok:

| tohum | ep6 kaybı |
|---|---|
| tohum 0 | 0,068 |
| tohum 1 | 0,069 |
| tohum 2 (bu koşu) | 0,063 |

**Değerlendirme hızı düzeldi**

| epoch | değerlendirme süresi | not |
|---|---|---|
| ep5 | 20,8 dk | |
| ep6 | 13,8 dk | yeniden başlatmadan önce ~66 dk |

- Yavaşlamanın nedeni büyük olasılıkla sabahki RAM dolması ve sayfa dosyası şişmesiydi; yeniden başlatma çözdü.
- Ders: eğitim sürerken büyük modelli kuru çalıştırma yapılmayacak; RAM 16 GB.

**Tohum 2 ara sonuçları**

| epoch | ana |
|---|---|
| 4 (şu ana kadarki en iyi) | 0,9152 |
| 5 | 0,9116 |
| 6 | 0,9079 |

- Şu an epoch 7'de.

### 21:14: aday 5 bitti (tohum 2 + topluluk E3)

**Tohum 2 sonucu**

- `v5_b8_ema_w_s2`: en iyi epoch 4.
  - ana 0,9152, eşik 0,1375, hedef marjı −0,016.
  - günümüz gerçek 0,884, GC 0,837.
  - Kilitli 2'nin 52 Gemini görselinde yakalama 0,827.
  - Ağırlık yükleme farkı 0,003.
- Koşu baştan başlatıldı (devam hatası). Epoch 5'te bir kez, düzeltilmiş kodla devam etti.

**Üç tohum ve topluluk**

| koşu | ana | eşik | hedef marjı | günümüz gerçek | GC | AUC | 52 Gemini görseli |
|---|---|---|---|---|---|---|---|
| tohum 0 (`_w`) | 0,9260 | 0,23 | +0,0003 | 0,900 | 0,852 | 0,986 | 0,827 |
| tohum 1 | 0,9266 | 0,1775 | +0,0046 | 0,906 | 0,855 | 0,983 | 0,846 |
| tohum 2 | 0,9152 | 0,1375 | −0,0161 | 0,884 | 0,837 | 0,978 | 0,827 |
| **E3** (üçünün puan ortalaması) | **0,9278** | 0,1875 | +0,0022 | 0,902 | 0,857 | 0,986 | 0,808 |

**Gözlem**

- Tohumlar arası fark ~0,011 (0,915–0,927). Tek koşunun ana ölçütü bu kadar oynayabiliyor.
- E3, en iyi tek tohumdan biraz yüksek ve daha kararlı.
- Seçim kuralı (§7, değişmedi):
  1. En yüksek ana ölçüte 0,005'ten yakın adaylar arasında hedef marjı büyük olan seçilir.
  2. Eşitlikte tek model topluluğa, 4 blok 8 bloğa tercih edilir.
  3. Seçilen aday boyut kontrolünden geçmelidir.
- Bu kurala göre şu an **tohum 1** (marj +0,0046) E3'ün (+0,0022) önüne geçer.
  - Not: Bu, tohum şansından yararlanan bir seçim olabilir. Kural önceden yazıldığı için değiştirilmedi; raporda belirtilecek.
  - Son seçim ablasyon ve 336'dan sonra yapılacak.

**Sıradaki**

- `v5_b8_ema_w_nolr` (ablasyon: `--p_lowres 0`) 21:14'te başladı.
- Boş disk 52,6 GB.

### 00:51 (12 Aralık): ablasyon bitti, 336 başladı

**Aday 7: `v5_b8_ema_w_nolr`** (düşük çözünürlük artırması kapalı)

- En iyi epoch 4: ana 0,9227, eşik 0,1625, hedef marjı +0,0001.
- Ayrıntılı ölçütler:

| ölçüt | değer |
|---|---|
| günümüz gerçek | 0,900 |
| GC yakalama | 0,851 |
| görülmemiş üretici | 0,984 |
| AUC | 0,983 |

- Telefon kaydı yakalaması:

| küme | değer |
|---|---|
| telefon seti | 0,542 |
| sim NB2 | 0,804 |
| sim GPT2 | 0,827 |
| kilitli 2'nin 52 Gemini görseli | 0,846 |

- Büyütülmüş gerçeklerde doğruluk 0,85; OpenFake gerçeklerinde 0,387.
- **Yorum:**
  - Artırmanın kapatılması ana ölçütü belirgin değiştirmedi: 0,923, artırmalı üç tohumun aralığında (0,915–0,927).
  - Artırma kapalıyken küçük gerçeklerdeki yanlış "yapay" oranı da azalmadı (OpenFake gerçek doğruluğu 0,387).
  - Yani base'te görülen "küçük gerçekleri yapaya itme" etkisi artırmadan değil, başka nedenlerden geliyor olabilir.
- Ağırlık yükleme farkı 0,003.

**336 bellek denemesi**

- Yığın 24 × 2 ilk denemede sığdı: tepe bellek 3,74 GB, GPU 61 °C.
- Hız: 30 mikro adım 115 sn, yani ~3,8 sn/adım.
- Tahmini süre:
  - epoch başına 746 mikro adım → eğitim ~48 dk;
  - değerlendirme ~30–45 dk;
  - 8 epoch toplamı **~11–12 saat**.

**Sıradaki:** `v5_b8_ema_w_r336` 00:51'de başladı. Ardından seçim yapılacak.

### 12 Aralık, 23:50: kilitli 4 yapay görselleri kontrol edildi ve sabitlendi (test ÇALIŞTIRILMADI)

**Kuyruk sonucu**

- Kuyruk 07:34'te tamamlandı.
- Seçilen model: `v5_b8_ema_w_r336`. Ana ölçüt 0,9337 (epoch 4), hedef marjı +0,009, eşik 0,18.
- Not: 336 eğitimi 03:55'te bir kez kesildi; çıkış kodu 0x40010004, sistem tarafından sonlandırma. Kuyruk kendiliğinden devam etti.

**Yapay görseller**

- Klasörlerde 76 dosya var: Gemini 70, ChatGPT 6. Kullanıcı 73 Gemini görseli yazmıştı.
- Envanter betiğine iki ekleme yapıldı:
  - tam bayt C2PA taraması (PNG dahil);
  - yapay görsel için en yakın gerçek görsel.
- İstek eşleşmesi kaldırıldı.
- İlk taramada "ingredient/parentOf" dışlama nedeni olarak eklenmişti ve 70 Gemini görselini dışlıyordu. Bu kural kaldırıldı; gerekçesi ek3 §3'te. Kullanıcı da aynı kararı verdi.
- Sızıntı kontrolü için `src/v5_kilitli4_sizinti.py` yazıldı:
  - 3 şüpheli yapay–gerçek çifti gözle incelendi; hiçbiri türetme değil;
  - yapay–yapay şüpheli çift 0;
  - çıkarılan görsel yok.
- 76 yapay görsel `sabitle --ek` ile sabitlendi.
- `protokol_v5_ek3.md` yazıldı ve SHA-256 ile sabitlendi.

**Durum:** Test kullanıcının onayını bekliyor.

## 13 Aralık, 00:18: KİLİTLİ TEST 4 sonucu (tek seferlik; model ve eşik değiştirilmedi)

**Ön kontroller**

- Kullanıcı "testi çalıştır" dedi.
- Ön işlem tutarlılık kontrolü geçti: en büyük fark v5'te 0,0016, v4 A'da 0,0028.
- Protokol ve 193 dosyanın SHA-256 özetleri doğrulandı.
- `kilitli4_BASLADI.json` yazıldı.
- Sonuç dosyaları: `kilitli4_sonuc.{json,md}`, `kilitli4_puanlar.csv`, `kilitli4_puan_dagilimi.png`.

**Genel sonuç** (117 gerçek, 76 yapay)

| model | eşik | gerçek doğruluğu [Wilson] | yakalama [Wilson] | dengeli [bootstrap] | AUC |
|---|---|---|---|---|---|
| v5 `v5_b8_ema_w_r336` | 0,18 | 101/117 = 0,863 [0,789; 0,914] | 39/76 = 0,513 [0,403; 0,622] | 0,688 [0,625; 0,751] | 0,783 |
| v4 A | 0,081 | 94/117 = 0,803 [0,722; 0,865] | 45/76 = 0,592 [0,480; 0,696] | 0,698 [0,635; 0,757] | 0,749 |

**Hedefler:** H1 (≥ 0,90) ve H2 (≥ 0,85) iki modelde de **sağlanmadı**.

**Eşli karşılaştırma (v5 ile v4 A)**

| sınıf | v5 doğru, v4 A yanlış | v4 A doğru, v5 yanlış | McNemar p |
|---|---|---|---|
| gerçek | 12 | 5 | 0,143 |
| yapay | 8 | 14 | 0,286 |

- Dengeli doğruluk farkı −0,010, aralık [−0,075; 0,060]. Anlamlı bir fark yok.

**Telefon bazında gerçek doğruluğu**

| telefon | n | v5 | v4 A |
|---|---|---|---|
| Galaxy S24+ | 33 | 0,939 | 0,879 |
| Galaxy A15 | 39 | 0,872 | 0,821 |
| Galaxy S23 Ultra | 38 | 0,816 | 0,763 |
| iPhone 13 | 7 | 0,714 | 0,571 |

- Telefon modeli eğitimde görülmüş olanlarda 0,872, görülmemiş olanlarda 0,859. Belirgin bir fark yok.

**Üretici bazında yakalama**

| üretici | n | v5 | v4 A |
|---|---|---|---|
| Gemini | 70 | 0,529 | 0,629 |
| ChatGPT (betimleyici) | 6 | 0,333 | 0,167 |

**Yorum**

1. **Gerçek tarafı.** v5, gerçek fotoğraflarda v4 A'dan daha iyi (+0,060, anlamlı değil). Kilitli test 3'teki çöküş (0,729) tekrarlanmadı, ama 0,90 hedefine ulaşılamadı. Kalibrasyonda günümüz telefonlarındaki gerçek doğruluğu 0,909'du; testte 0,863. Bu farkın büyük kısmı Wilson aralığının içinde.
2. **Yapay tarafı (asıl başarısızlık).** Yakalama kalibrasyonda 0,864'tü (güncel aile), testte 0,513'e düştü. Uyarı işareti kalibrasyonda zaten vardı. Seçilen modelin telefonla kaydedilmiş yapay alt kümelerindeki yakalaması:

   | alt küme | yakalama |
   |---|---|
   | kilitli 2'nin 52 Gemini görseli | 0,750 |
   | telefon setindeki 24 Gemini/ChatGPT görseli | 0,542 |
   | sim NB2 | 0,811 |
   | sim GPT2 | 0,935 |

   Güncel aile ortalaması (0,864), web kaynaklı alt grupların etkisiyle yüksek çıkmıştı. Kullanıcının telefonla ürettiği yeni görsellerde yakalama, bu zayıf alt kümelere yakın çıktı. Olası nedenler (sınanmadı):
   - kullanıcının istekleri gündelik, telefon fotoğrafına benzeyen sahneler (yemek, manzara, iç mekân) olarak yazılmıştı; bu, gerçeklere benzeyen zor yapaylar demek;
   - kalibrasyondaki güncel aile görselleri farklı istek tarzlarından geliyordu;
   - Gemini ve Nano Banana sürümü değişmiş olabilir.
3. **Sıralama gücü.** AUC 0,783 (v4 A 0,749). Model görselleri kalibrasyondaki kadar iyi sıralamıyor; kalibrasyonda AUC 0,987'ydi. Açıklayıcı bir eşik taraması (karar için kullanılmaz) iki hedefi aynı anda sağlayan bir eşik olmadığını gösteriyor:

   | eşik | gerçek doğruluğu | yakalama |
   |---|---|---|
   | 0,05 | 0,393 | 0,895 |
   | 0,10 | 0,684 | 0,763 |
   | 0,18 | 0,863 | 0,513 |
   | 0,30 | 0,974 | 0,276 |

   Sorun eşikten çok genelleme.
4. **Sonradan yapılmış açıklayıcı alt gruplar** (önceden kayıtlı değil; yalnızca betimleyici):

   | grup | n | v5 yakalama | v4 A yakalama |
   |---|---|---|---|
   | Gemini, telefondan (Picasa/"Resized by Google", kısa kenar 1512–1728) | 52 | 0,577 | 0,654 |
   | Gemini, web indirmesi (kısa kenar 1530–1752) | 18 | 0,389 | 0,556 |
   | ChatGPT (kısa kenar 941–1086) | 6 | 0,333 | 0,167 |

5. **Sonuç.** v5 kalibrasyonda belirgin biçimde daha iyiydi, kilitli testte ise v4 A'dan ayırt edilemiyor. Kalibrasyon, kullanıcının yeni yapay görsellerini temsil etmiyordu: seçim yanlılığı ve dağılım kayması var. Model, eşik ve bantlar değiştirilmeyecek. Demo, rapor ve sunum bu rakamlarla dürüstçe güncelleniyor.
6. **Kullanıcının koşulu.** "Gerçek doğruluğu < 0,80 ya da v4 A'dan kötü" koşulunda gerçek doğruluğu 0,80'in üstünde. Ancak dengeli doğrulukta ve yakalamada v5, v4 A'nın gerisinde (anlamlı değil). Bu yüzden `BENDEN_ISTENENLER.md` dosyasının başına "⚠️ test sonucu beklenenden düşük" notu eklendi.

### 13 Aralık: demo v5'e geçirildi

- **Yedekler:** `app/app.py` (v4 A) dosyası `app/app_v4A.py` adıyla yedeklendi. Taslak `app/app_v5.py`, `results/v5/app_v5_taslak.py` konumuna taşındı.
- **Yeni demo:** `app/app.py` artık v5 demosu. Model, `v5_kural.json` dosyasından okunuyor: `v5_b8_ema_w_r336`, 336 giriş, eşik 0,18, bantlar 0,24 / 0,285.
- **Uyarı metinleri:**
  - kilitli test 4'ün gerçek rakamlarını içeriyor;
  - kalibrasyon rakamları ayrıca "kalibrasyon" diye belirtildi;
  - sonuca özel uyarılar da kilitli 4 rakamlarıyla yazıldı ("gerçek" bandı: 76 yapaydan 50'si bu bantta; "yapay" bandı: 117 gerçekten 4'ü).
- **`demo_baslat.bat`:** `HF_HUB_OFFLINE=1` eklendi. Donmuş katmanlar timm önbelleğinden okunuyor; çevrimdışı deneme geçti.
- **Denemeler (kilitli olmayan GenImage örnekleri):**

  | örnek | puan | sonuç |
  |---|---|---|
  | `gercek_1` | 0,064 | gerçek |
  | `gercek_2` | 0,156 | gerçek |
  | `yapay_Midjourney_5` | 0,824 | yapay |

- **Uçtan uca deneme:** `demo_baslat.bat` ile başlatıldı, başsız Edge ile görsel yüklendi ve ekran görüntüsü alındı (`results/sunum/demo_ekran.png`). Ardından sunucu kapatıldı.

### 13 Aralık: Word raporu güncellendi

**Dosyalar**

- Yedekler: `results/rapor/Proje_Raporu_yedek_asama5_oncesi.{docx,pdf}`.
- Betik: `src/v5_rapor_word.py`. Word COM kullanılmadı, XML doğrudan düzenlendi. Rakamlar yalnızca `results/v5` altındaki sonuç dosyalarından alındı.

**Eklenen ve güncellenen bölümler**

- Yeni bölüm "13. Aşama 5: İnternet Verisiyle Yeniden Eğitim ve Kilitli Test 4", alt başlıklarıyla:
  - 13.1 amaç;
  - 13.2 veri ve lisanslar (Tablo 15);
  - 13.3 cihaz ve üretici bölmesi;
  - 13.4 kopya ve sızıntı kontrolleri;
  - 13.5 C2PA kararı;
  - 13.6 adaylar ve seçim (Tablo 16);
  - 13.7 kilitli test 4 tasarımı;
  - 13.8 sonuçlar (Tablo 17 ve 18, Şekil 13);
  - 13.9 yorum;
  - 13.10 sınırlılıklar.
- Özete 5. aşama paragrafı eklendi; 4. aşama paragrafında küçük bir düzeltme yapıldı.
- Sonuç bölümüne (Bölüm 10) 5. aşama paragrafı eklendi.
- İçindekilere 13. bölüm eklendi; sayfa numaraları PDF'ten okunarak güncellendi.
- Yapay zekâ beyanına 5. aşama paragrafı eklendi.

**Yeni kaynaklar**

- [27] BEiT, arXiv:2106.08254.
- [28] Polyak ve Juditsky, DOI 10.1137/0330046.
- [29] SynthID-Image, arXiv:2510.09263.
- Crossref ve arXiv kayıtları `results/rapor/kaynak_kontrol/v5_*` dosyalarında.

**Kontrol**

- Şekil 13 kayıtlı puanlardan yeniden çizildi: Türkçe ondalık, eksen etiketi "olasılık değildir".
- PDF LibreOffice ile üretildi (35 sayfa); 13. bölümün sayfaları ve özet görüntüye çevrilip kontrol edildi.
- İlk taslakta kopya kontrolü paragrafına sayı yerine dosya listeleri yazılmıştı. Bu düzeltildi.

### 13 Aralık: Sunum güncellendi

- **Yedekler:** `results/sunum/Sunum_yedek_k4_oncesi.pptx` ve `sunum_olustur_yedek_k4_oncesi.js`.
- **Değişen slaytlar** (rakamlar `secim_v5.json`, `v5_kural.json` ve `kilitli4_sonuc.json` dosyalarından okunuyor):
  - Slayt 5: 5. aşama kartı.
  - Slayt 10: demo ekranı (`demo_ekran.png`) ve notlar.
  - Slayt 11: 9 adayın kalibrasyon ana ölçütleri; kalibrasyonda modern gerçek 90,9, yakalama 86,4.
  - Slayt 12: kilitli test 4'te v4 A ile v5 yan yana.
  - Slayt 13 (yeni): telefon ve üretici bazında sonuçlar.
  - Slayt 14: sınırlamalar.
  - Slayt 15: sonuç ve notlar.
- **Kontrol:** 16 slayt görüntüye çevrildi. Taşma görülmedi. Yer tutucu taraması temiz, `validate.py` geçti.
- **Not:** pptxgenjs yalnızca geçici klasöre kuruldu (`NODE_PATH`), proje bağımlılıklarına eklenmedi.

### 13 Aralık: Belgeler ve kapanış

- **Belgeler:** `Demo_Calistirma.md` ve `README.md` güncellendi: v5 demosu, `HF_HUB_OFFLINE` ayarı, kilitli test 4 sonuçları ve eski demonun (`app_v4A.py`) yeri.
- **Yedekler:** `results/sunum/Demo_Calistirma_yedek_v4A.md` ve `results/v5/README_yedek_k4_oncesi.md`.
- **Kapanış:** Sabah özeti `BENDEN_ISTENENLER.md` dosyasına 4. madde olarak yazıldı ve Windows bildirimi gönderildi.
- **Gece görevlerinin durumu:** Hepsi bitti. Geri alınamaz yeni bir karar alınmadı.

### 15 Aralık: Teslim hazırlığı (1/3) — demo

**Talimat:** Teslim 17 Aralık'ta, video 16 Aralık'ta çekilecek.

**1. Eşik**

Demo artık resmi tek eşiği kullanıyor (`v5_kural.json` içindeki `esik` = 0,18): 0,18 ve üstü "yapay", altı "gerçek".

- Eşik kilitli test 4'ten önce kalibrasyonla sabitlenmişti. Kilitli test rakamları da bu eşikle hesaplandı, yani bu değişiklik sonuçları değiştirmez.
- Eski demo bantları (0,24 / 0,285) kaldırıldı. Bu bantlar ikili kuraldan farklıydı ve kilitli testte yapayların 50'sini "gerçek" bandına koyuyordu.
- **Gösterim şeridi (yeni karar):** 0,16–0,20 arası ekranda "belirsiz" diye gösterilir.
  - Genişliği ±0,02 olarak keyfi seçildi, kilitli test sonucu görüldükten sonra.
  - Bu yüzden yalnızca gösterim içindir; hiçbir ölçüte girmez.
  - Kayıtlı puanlardan sayıldı (model çalıştırılmadı):

    | | "gerçek" | "belirsiz" | "yapay" |
    |---|---|---|---|
    | 117 gerçek | 99 | 4 | 14 |
    | 76 yapay | 31 | 11 | 34 |

**2. Arayüz**

- Gradio Soft teması ve özel CSS kullanıldı.
- Başlık "Deepfake Görüntü Tespiti – GenAI", altında üç hazırlayanın adı.
- Renkli sonuç kartı: yeşil, kırmızı ya da gri; büyük puan ve eşik çizgili ölçek.
- 9 parça görselinde parça puanları büyük etiketlerle gösteriliyor.
- Kısa uyarı kutusu: kilitli test 4 rakamları ve "en yeni Gemini'de sınırlı" notu.
- Sistem karanlık temada olsa da açık tema kullanılıyor (`?__theme=light`).

**3. Örnekler** (`app/examples_v5/`, 8 dosya)

- Hepsi kalibrasyon bölümünden; kilitli setlerden hiçbiri yok.
  - 3 Wikimedia telefon fotoğrafı (CC BY / CC BY-SA; yazarlar `ornekler.json` dosyasında).
  - OpenFake'ten Midjourney 7, GPT Image 1.5 ve Sora 2.
  - Ekibin kendi telefon setinden DALL·E 3 ve Gemini.
- Gemini örneği bilerek model tarafından kaçırılan bir görsel seçildi (kalibrasyon puanı 0,0245). Demoda sınırı göstermek için kullanılıyor ve öyle etiketlendi.
- Kalibrasyonda üretici bazında yakalama oranları `results/teslim/kalibrasyon_grup_oranlari.json` dosyasına yazıldı (kayıtlı puanlardan). Bu rakamlar iyimserdir:

  | Grup | Yakalama |
  |---|---|
  | Telefonda kaydedilmiş Gemini (ekip seti) | 13/23 |
  | Kilitli 2 Gemini | 39/52 |
  | Midjourney 7 | 122/123 |
  | GPT Image 1.5 | 216/216 |
  | DALL·E 3 | 25/25 |

**4. Sağlamlık**

- `HF_HUB_OFFLINE=1` ayarı uygulamanın içinde. Yazı tipleri yerel; internet gerekmiyor.
- Arayüz yaklaşık 17 saniyede açılıyor. Model arka planda yükleniyor (43–75 saniye) ve durum etiketi "Model yükleniyor… → Hazır" olarak değişiyor.
- Hatalı dosyalar Türkçe mesajla karşılanıyor, demo çökmüyor:
  - bozuk dosya;
  - 60 MB'tan büyük dosya;
  - 120 MP'den büyük görsel;
  - beklenmeyen hata.
- Bozuk dosyada Gradio'nun kendi İngilizce hatasını atlamak için `preprocess=False` kullanıldı.
- Gradio, PIL'in piksel sınırını kapatıyordu; sınır uygulamanın kendi sabitiyle denetleniyor.

**5. Prova** (`demo_baslat.bat` ile, API üzerinden)

| Dosya | Sonuç | Puan |
|---|---|---|
| 3 gerçek örnek | "gerçek" | 1,0–1,4 |
| Midjourney 7 | "yapay" | 81,5 |
| GPT Image 1.5 | "yapay" | 94,0 |
| Sora 2 | "yapay" | 96,0 |
| DALL·E 3 | "yapay" | 99,1 |
| Gemini | "gerçek" (beklendiği gibi kaçırıldı) | 2,4 |
| GenImage Stable Diffusion | "yapay" | 82,2 |
| GenImage gerçek | "gerçek" | 15,6 |
| Bozuk dosya | "Görsel okunamadı" | – |
| 132 MP görsel | "Görsel çok büyük" | – |

- Puanlar kalibrasyondaki kayıtlı puanlarla aynı çıktı.
- Görsel başına süre 2–6 saniye.
- Ekran görüntüleri: `results/teslim/demo_ekran.png` (yapay), `demo_ekran_gemini.png`, `demo_ekran_gercek.png`.

**6. Yedekler ve not**

- Yedekler: `app/app_v5_eski.py`, `results/v5/Demo_Calistirma_yedek_teslim_oncesi.md`, `results/v5/demo_baslat_yedek_arayuz_oncesi.bat`.
- 17:03'te açılmış eski bir demo süreci 7860 portunu tutuyordu. Yeni sürümü başlatmak için kapatıldı.

### 15 Aralık: Teslim hazırlığı (2/3) — proje belgesi

**Dosyalar**

- `results/teslim/Proje_Dosyasi.docx` ve `.pdf`: 20 sayfa, A4, Times New Roman.
- Üretici betik: `results/teslim/proje_dosyasi_olustur.js` (docx-js).
- İçindekiler sayfaları ikinci geçişte PDF'ten hesaplanıyor (`toc_hesapla.py` → `toc_sayfalar.json`). İki geçiş arasında değişmedi.

**İçerik**

- Kapak: proje adı ve hazırlayanlar. Ders, öğretim üyesi ve tarih için sarı `[DOLDUR: ...]` yer tutucuları bırakıldı.
- Bölüm sırası, talimattaki gibi: Giriş, Literatür Taraması, Literatür Boşluğu, Özgün Değer, Yöntem, Sonuç; ardından Kaynakça ve Ek (yapay zekâ beyanı).
- Rakamlar `kilitli4_sonuc.json`, `secim_v5.json`, `v5_kural.json`, `univfd_dogrulama.json` ve `kalibrasyon_grup_oranlari.json` dosyalarından okunuyor. Diğer rakamlar Word raporundan ve önceki kilitli test sonuç dosyalarından alındı.
- docx `validate.py` denetiminden geçti. PDF'in bütün sayfaları görüntüye çevrilip kontrol edildi; taşma yok.
- Model adlarındaki alt çizgilerin italik işareti sanılması hatası düzeltildi.

**Kaynaklar** (19, hepsi doğrulandı)

- 17 akademik kaynak doğrulandı:
  - Ren ve ark. (arXiv:2602.07814) yeni eklendi. arXiv API ile doğrulandı.
  - Zhang ve ark. (arXiv:2608.01258) yeniden kontrol edildi.
  - Kalanlar önceden Crossref ve arXiv ile doğrulanmıştı.
- C2PA belirtimi ve Wikimedia Commons web kaynağıdır.

**Yayımlanmış rakamlar**

Makalelerin HTML sürümlerinden metin olarak doğrulandı. Kopyalar `results/rapor/kaynak_kontrol/teslim_*` dosyalarında.

- Ren ve ark.:
  - Flux Dev, Firefly v4 ve Midjourney v7'de ortalama %18–30;
  - Nano-banana'da ortalama %44,6;
  - en iyi dedektörün genel ortalaması %75,0, en yeni ticari üreticilerde %35–42.
- Zhang ve ark.:
  - GPT Image 2'de %57,21–82,52;
  - Nano Banana 2'de %72,25–81,14;
  - UFD ve GenImage'de %90,6–98,3.

**Çıkarılan rakam**

Talimattaki "Hive Gemini'de ~%55" rakamı hiçbir kaynakta bulunamadı. Uydurma olmaması için belgeye, sunuma ve videoya **alınmadı**.

**Lisanslar**

- OpenFake (Hugging Face) lisansı veri seti kartından CC BY-NC 4.0 olarak alındı. `ornekler.json` dosyası buna göre düzeltildi.
- HDR+ lisansı proje kayıtlarında doğrulanmadığı için "veri setinin kendi koşulları" diye yazıldı.

### 15 Aralık: Teslim hazırlığı (3/3) — video

- `results/teslim/video_metni.md`:
  - 7 bölüm, yaklaşık 500 kelimelik anlatım (yaklaşık 4 dakika);
  - her bölüm için ekranda gösterilecekler, demo adım tablosu ve beklenen sonuçlar;
  - `video_aciklamasi` ve değerlendirme kontrol listesi.
- `results/teslim/video_gorselleri.py` iki görsel üretiyor (rakamlar JSON'dan):
  - `video_acilis.png`: proje adı ve üç isim;
  - `video_sonuc_tablosu.png`: kilitli test 4 ve yayımlanmış sonuçlar.
- Teknolojiler listesine yalnızca projede kullanılan kütüphaneler yazıldı. open_clip ve python-docx kullanılmadığı için talimattaki örnek listeden çıkarıldı. Bunun yerine timm, docx (JavaScript) ve pptxgenjs yazıldı.

### 16 Aralık: Proje belgesinin kapağı dolduruldu

- Kullanıcının verdiği bilgilerle kapaktaki üç `[DOLDUR]` alanı dolduruldu: Ders "Çoklu Ortam", öğretim üyesi "Türker Tuncer", tarih "16 Aralık 2026". Sarı vurgular kaldırıldı.
- Geçici klasördeki docx modülü silinmiş olduğu için belge yeniden üretilmedi. Bunun yerine `Proje_Dosyasi.docx` içindeki `word/document.xml` doğrudan düzenlendi (yalnızca bu üç metin ve üç vurgu etiketi değişti). Aynı değişiklik `proje_dosyasi_olustur.js` betiğine de işlendi.
- PDF LibreOffice ile yeniden üretildi: 20 sayfa, içindekiler sayfaları değişmedi, belgede `DOLDUR` kalmadı.
- Önceki sürümler `results/teslim/yedek_kapak_oncesi/` klasöründe.

### 16 Aralık: Demo — analiz yalnızca düğmeyle, uyarı kutusu kaldırıldı

Kullanıcının isteğiyle `app/app.py` dosyasında iki değişiklik yapıldı. Yedek: `app/app_v5_yedek_otomatik_analiz_oncesi.py`.

1. **Otomatik analiz kapatıldı.**
   - `inp.change` artık `analyze` yerine `temizle` işlevini çağırıyor. Görsel yüklenince ya da örnek seçilince model çalışmıyor.
   - Önceki sonuç kartı ve 9 parça görseli siliniyor; sonuç alanında "Görsel yüklendi — Sonucu görmek için 'Analiz et' düğmesine basın" yazıyor.
   - Analiz yalnızca `btn.click` ile yapılıyor. Boş durum metnine de "sonra 'Analiz et' düğmesine basın" eklendi.
2. **Sarı uyarı kutusu kaldırıldı.** `UYARI_HTML` sabiti, sayfadaki kullanımı ve `.uyari` CSS kuralları silindi. Sonuç kartındaki kısa not (ör. "'Gerçek' sonucu kanıt değildir…") olduğu gibi duruyor.

**Doğrulama.** Demo `demo_baslat.bat` ile açıldı; başsız Edge ile şunlar denendi:

- (a) "Midjourney 7" örneği seçildi. 10 saniye sonra sonuç kartı yoktu, "Görsel yüklendi" mesajı vardı.
- (b) "Analiz et"e basıldı. 2 saniyede sonuç geldi: "Yapay zekâ üretimi", 81,5 (önceki provayla aynı). 9 parça görseli de doldu.
- (c) Sayfada `.uyari` öğesi ve "Kilitli test 4" metni yok.
- Ek: sonra "Pixel 9 Pro" örneği seçildi. Eski sonuç ve 9 parça görseli silindi.
- Günlükte hata yok.

**Bağlı dosyalar** (yedekleri `results/v5/yedek_analiz_dugmesi_oncesi/` klasöründe):

- `results/teslim/video_metni.md`: demo adımlarına "Analiz et"e basma eklendi; sarı kutu adımı yerine sonuç kartındaki not; anlatım ve kontrol listesi güncellendi.
- `Demo_Calistirma.md` ve `README.md`: uyarı kutusuna yapılan atıflar düzeltildi.
- `results/teslim/demo_ekran.png`: yeni arayüzle yeniden çekildi.

Başlatmadan önce kullanıcının 14:46'da açtığı demo süreci eski kodu çalıştırdığı için kapatıldı. Doğrulamadan sonra test için açılan demo da kapatıldı.

### 16 Aralık: Demo — 9 parça görseli bazen boş kalıyordu; HEIC yüklenemiyordu

Kullanıcı, "gerçek" sonucunda 9 parça görselinin görünmediğini bildirdi. Yedek: `app/app_v5_yedek_parca_duzeltme_oncesi.py`.

**Neden.**

- Kodda karara göre fark yok: `analyze` her başarılı analizde `box_view` döndürüyor. `btn.click` ve `inp.change` ikisi de `[sonuc, parcalar]` çıkışlarına bağlı. `temizle` sonrasında da analiz görseli yeniden dolduruyor.
- Asıl sorun Gradio'nun görseli `loading="lazy"` ile eklemesi. Başsız Edge'de 1280×650 pencerede (dizüstü ekranı) 9 parça görseli ekranın altında kaldı. Sekiz örnekten yedisinde resim hiç indirilmedi (`naturalWidth=0`), aşağı kaydırınca da gelmedi. Bu "gerçek" ve "yapay" sonuçlarında aynı; kullanıcının gördüğü belirti bununla açıklanıyor.

**Düzeltmeler** (`app/app.py`):

1. `HEAD` betiğine bir `MutationObserver` eklendi: sayfadaki bütün `img[loading=lazy]` öğeleri `eager` yapılıyor ve bekleyen resim yeniden isteniyor.
2. `box_view` daha okunur hâle getirildi:
   - önce bütün çerçeveler, sonra etiketler çiziliyor;
   - puan etiketi köşe yerine parçanın ortasında. Parça merkezleri ayrık olduğu için dikey ve kare görsellerde etiketler çakışmıyor;
   - etiket boyutu kısa kenarın 1/13'ü; yuvarlak köşeli ve beyaz kenarlı;
   - "belirsiz" rengi koyulaştırıldı (#5a6473).
3. **Test sırasında ayrı bir hata bulundu:** iPhone HEIC dosyası görsel alanına verilince tarayıcı onu sessizce reddediyordu. Windows'ta dosya türü boş geliyor ve alan yalnızca `image/*` kabul ediyor. Sunucuya hiç istek gitmiyordu. `Demo_Calistirma.md` HEIC desteği vaat ettiği için şunlar eklendi:
   - "iPhone fotoğrafı (HEIC) yükle" düğmesi (`gr.UploadButton`, `.heic`/`.heif`);
   - `heic_cevir`: yönü düzeltip **kayıpsız PNG**'ye çeviriyor ve görsel alanına koyuyor. `--kuru` ile denetlendi: `deneme.heic` ve çevrilmiş PNG aynı puanı (0,0862) ve aynı 9 parça puanını aldı;
   - çeviri sürerken "Analiz et" düğmesi kapalı. Testte çeviri bitmeden basılınca eski görselin analiz edildiği görüldü.

**Doğrulama** (`demo_baslat.bat` ile açıldı; başsız Edge, 1280×650, kaydırmadan ölçüldü):

- 8 örneğin hepsinde 9 parça görseli yüklendi. Puanlar önceki provayla aynı: 1,4 / 1,0 / 1,4 / 81,5 / 94,0 / 96,0 / 99,1 / 2,4.
- Yüklenen dosyalar: dikey 3:4, dikey 9:16, panorama 3:1, küçük dikey 450×600, uzun dikey PNG, iki HEIC (479×500 ve 1536×2040), HDR+ fotoğrafı ve Flux görseli. Hepsinde sonuç kartı ve 9 parça görseli geldi; 9 parça bloklarının ekran görüntüleri boş değil.
- Bu dosyalar kilitli setlerden değil; örneklerden ve önceki denemelerin dosyalarından türetildi. Kendi çektiğimiz fotoğraf değiller, çünkü bu ortamda fotoğraf çekilemiyor.
- 132 MP dosya "Görsel çok büyük" mesajını verdi (beklenen). Günlükte hata yok.
- `results/teslim/demo_ekran.png` yeni etiketlerle yeniden çekildi.
- `Demo_Calistirma.md` ve `video_metni.md` HEIC düğmesine göre güncellendi; yedekleri `results/v5/yedek_analiz_dugmesi_oncesi/` klasöründe.

### 18 Aralık: Disk temizliği (proje bitti)

Kullanıcının isteğiyle yer açıldı. Demo ve teslim dosyaları korundu.

**Önce doğrulananlar**

- `v5_kural.json` yalnızca `results/models/v5_v5_b8_ema_w_r336_best.pt` dosyasını gösteriyor (403 MB). Dosya yerinde ve silinmedi.
- Demonun dondurulmuş katmanları HuggingFace önbelleğindeki `timm/vit_large_patch14_clip_336.openai` modelinden geliyor. Bu yüzden önbellek tamamen silinmedi; yalnızca diğer modeller silindi.
- Demo kodu `data/` klasöründen hiçbir şey okumuyor (yalnızca eğitim işlevleri okuyor).
- Kilitli 3 seti `data/raw/arkadas_seti` klasöründe; korunanlar arasında.

**Güvenli yöntem.** Silinecekler önce aynı diskte `C:\Projeler\_silinecek` klasörüne taşındı (anında ve geri alınabilir). Demo bu hâliyle `demo_baslat.bat` ile açılıp denendi, ardından bekleme klasörü kalıcı olarak silindi.

**Silinenler**

- `data/raw`: vision, wikimedia, wikimedia_v5, commfor_commercial, mllm2026, hdrplus, cifake, openfake, openfake_hf, genimage_unbiased, yeni_gelenler, ek_deg, _mllm_dl, _tmp_ekdeg.
- `data/processed` (bütün önbellekler; boş klasör ve `.gitkeep` bırakıldı).
- `results/models`: `v5_v5_b8_ema_w_r336_best.pt` dışındaki 19 `.pt` dosyası. `univfd/` ve `.npz` dosyaları kaldı.
  - Not: eski demolar (`app_v4A.py`, `app_v3_*`, `app_v2_*`, `app_cifake.py`) bu ağırlıklar olmadan artık çalışmaz. Raporlardaki sayılar sonuç dosyalarında olduğu için etkilenmez.
- HuggingFace önbelleği:
  - efficientnet_b0, resnet18 ve vit_large_patch14_clip_224 modelleri silindi (kütüphanenin `delete_revisions` aracıyla);
  - `xet` indirme önbelleği silindi.
  - Bir hata yapıldı ve düzeltildi: yetim dosya temizliğinde demo modelinin `.refs` başvuru kaydı yanlışlıkla silindi. Kütüphanenin kendi işleviyle yeniden yazıldı ve doğrulandı. Bu kayıt yalnızca önbellek temizliğinde kullanılan bir ipucu; model yüklemeyi etkilemez.
- pip önbelleği (`pip cache purge`). Torch önbelleği zaten yoktu.
- `%TEMP%` içinde projeye ait olanlar: `gradio`, `heic_*` ve bu projenin eski Claude oturum klasörleri. `%TEMP%` içindeki başka programlara ait yaklaşık 19 GB'a dokunulmadı.

**Kullanıcıya soruldu, silinmedi**

`*_yedek` kalıbına uyan iki klasör bırakıldı:

- `data/raw/kilitli_yedek`: kilitli 1'in 14 gerçek fotoğrafının orijinal iPhone HEIC dosyaları; ekibin kendi çektiği, yeniden elde edilemeyecek ham fotoğraflar (20 MB).
- `data/raw/telefon_yedek`: içindeki "Yoğurtlu Mantı Tabağı.png" dosyası `telefon` klasöründe yok (75 MB).

**Doğrulama** (temizlikten sonra `demo_baslat.bat` ile açıldı):

- Model 93–138 sn'de yüklendi.
- 8 örneğin puanları öncekiyle aynı (1,4 / 1,0 / 1,4 / 81,5 / 94,0 / 96,0 / 99,1 / 2,4).
- HEIC (8,6 ve 1,0), dikey 9:16 ve HDR+ fotoğrafı doğru sonuç verdi. 1280×650 pencerede, kaydırmadan, bütün 9 parça görselleri yüklendi.

**Bu sırada bulunup düzeltilen hata.** HEIC yüklendikten sonra görsel göründüğü anda "Analiz et"e basılınca tıklama yok sayılıyordu. Düğme ayrı bir adımda yaklaşık 0,2 sn sonra açılıyordu. Düğme artık `heic_cevir` çıktısında, görselle aynı güncellemede açılıyor. Yedek: `app/app_v5_yedek_heic_dugme_oncesi.py`.

**Açılan yer**

| Yer | Önce | Sonra |
|---|---|---|
| Proje klasörü | 75,2 GB | 9,5 GB |
| HuggingFace önbelleği | 4,0 GB | 1,1 GB |
| pip önbelleği | 0,08 GB | 0 |
| `%TEMP%` (projeye ait) | yaklaşık 0,6 GB | 0 |

Toplam yaklaşık **69 GB** açıldı. Bekleme klasörünün silinmesi 1037 sn sürdü. Son durumda C: sürücüsünde 114 GB boş yer var.

## 27 Aralık 2026 — GitHub'a hazırlık (push yapılmadı)

- Yedek: `results/teslim/yedek_github_oncesi/` (.gitignore, README.md, denemeler_v5.md).
- `git init -b main` yapıldı; commit ve push yok. `git status` ile 490 dosya (≈50 MB) eklenecek görünüyor.
- Bütün görseller tek tek bakılarak kontrol edildi (68 PNG/JPG + docx/pptx içindeki 16 gömülü görsel).
  - **Hariç:** `results/v3/test_sonrasi/4_gradcam.png` — kilitli test 2'deki tanınabilir kişilerin fotoğrafları.
  - Rapor/sunum/teslim dosyalarına gömülü görsellerde gerçek kişi yok (grafikler, demo ekranları, yapay görseller).
- Ek olarak hariç tutulanlar:
  - Google Drive klasör/dosya kimlikleri içeren 5 dosya (arkadaş seti ve kilitli test 4 indirme listeleri); bağlantı herkese açıksa fotoğraflara erişim sağlar.
  - `*yedek*` (yedek dosya ve klasörleri), `results/v5/s2_devam_hatali/` (1,9 GB .pt), bütün `*.pt/*.pth`.
  - Büyük Wikimedia aday listeleri (10–32 MB), `kaynak_kontrol/*.html` (başkalarına ait sayfa kopyaları).
  - `app/examples/`, `app/examples_v2/` (eski demoların CIFAKE/GenImage örnekleri; biri © filigranlı).
  - `BENDEN_ISTENENLER.md`, `*.log/*.err/*.done`.
- Metinlerde GPS/e-posta/anahtar taraması: proje kayıtlarında yok. Wikimedia aday listelerinde fotoğrafçıların herkese açık e-postaları vardı (zaten hariç). `app/examples_v5/1_…` ve `2_…` Wikimedia fotoğraflarında fotoğrafçının yayınladığı GPS EXIF'i var (kamuya açık; dokunulmadı).
- README GitHub için yeniden yazıldı. Sayılar: kalibrasyon yakalama 0,864 / günümüz gerçek 0,909 / AUC 0,987 (`secim_v5.md`), kilitli 4: 39/76, 101/117, dengeli 0,688, AUC 0,783 (`kilitli4_sonuc.md`). Model SHA-256 `cc5725dc…` dosyayla yeniden doğrulandı.
- LICENSE eklenmedi: kullanıcıya soruldu.

## 27 Aralık 2026 — GitHub kararları ve ilk commit

- Kullanıcı kararları: MIT lisansı, eklenecek liste onaylandı, depo herkese açık (public), model GitHub Releases'e yüklenecek.
- `LICENSE` eklendi: MIT, 2026, "İkra Aydoğan, Zeynep Aksu, Zafer Büyükyavuz". README'nin lisans bölümü buna göre güncellendi.
- `.gitattributes` (`* -text`) eklendi: Git satır sonlarını dönüştürseydi, klonlanan protokol dosyalarının SHA-256 özetleri kayıtlarla tutmazdı. Bütün `*.sha256` kayıtları, depoya girecek dosyalarla tek tek karşılaştırıldı; hepsi tuttu.
- Commit `abb39bb` (492 dosya; ilk hâli 0bc93ad, e-posta değişince yeniden yazıldı). Öncesinde kontrol edildi: `data/raw`, `.pt/.pth`, Grad-CAM, Drive listeleri ve yedekler yok.
- Push yapılamadı: GitHub CLI (`gh`) bu bilgisayarda kurulu değil. Kullanıcıya soruldu.
- Kullanıcı kararı: commit e-postası GitHub'ın gizli adresi (`…+ikraaydogan6-cmd@users.noreply.github.com`) olsun. Yalnızca bu depo için `git config user.email` ayarlandı (genel ayar değişmedi). Commit `--amend --reset-author` ile yeniden yazıldı (push öncesi olduğu için güvenli).
- README "Hazırlayanlar" satırı GitHub profillerine bağlandı: İkra → `ikraaydogan6-cmd` (depo sahibi; kullanıcı adı git ayarından ve noreply adresinden), Zeynep → `zeynep-aksuu`, Zafer → `Zaff1`. Kullanıcı isteğiyle henüz commit edilmedi.

## 27 Aralık 2026 — GitHub'a yükleme

- GitHub CLI 2.108.0 kuruldu (winget), kullanıcı `ikraaydogan6-cmd` hesabıyla giriş yaptı (hesap kimliği 284275295, noreply adresiyle aynı). `gh auth setup-git` ile git, gh kimlik bilgisini kullanıyor.
- Depo: https://github.com/ikraaydogan6-cmd/deepfake-goruntu-tespiti (public). İlk commit `abb39bb` push edildi.
- Release `v1.0` — "v5 model (kilitli test 4)": `v5_v5_b8_ema_w_r336_best.pt`, 403.123.713 bayt. GitHub'ın hesapladığı özet `sha256:cc5725dc…c4c3b`, kayıttakiyle aynı. Doğrudan indirme bağlantısı oturum açmadan da çalışıyor.
- README "Model ağırlıkları" bölümü: Releases'ten indirme (bağlantı + PowerShell komutu) ve SHA-256 doğrulaması. Profil bağlantıları ve bu not aynı commit'te.
