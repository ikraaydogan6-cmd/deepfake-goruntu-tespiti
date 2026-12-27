# 3. aşama deneme kaydı

## Hazırlık
- 2026-12-02 18:31-18:43: yeni_gelenler kontrolü (52/52 geçti), kilitli2/gercek'e taşındı ve sabitlendi
  (`kilitli2_gercek_sabitleme.json`, SHA-256 8ecf6d6c…0d06). Protokol: `protokol.md` (SHA-256 0ad6ab20…583d).
- 2026-12-02 ~19:26: bilgisayar beklenmedik şekilde yeniden başladı (olay 41, BugcheckCode 0; WHEA-Logger 1:
  düzeltilmeyen donanım hatası, açılışta bildirilen ölümcül kayıt). O sırada eğitim yoktu; yalnızca Wikimedia aday
  listesi (282/400 kategori) ve OpenFake envanteri çalışıyordu, ikisinin de sonucu bellekteydi ve kayboldu.
  İndirme henüz başlamamıştı (yarım dosya yok). Yeniden başlatmadan sonra parmak izleri doğrulandı (değişmemiş;
  kilitli2'deki 52 dosyanın SHA-256'sı kayıtla aynı). Listeleme betikleri her adımı anında diske yazacak şekilde
  değiştirildi ve yeniden başlatıldı. Model çıktısına bu arada hiç bakılmadı.

## Durdurma noktası (2026-12-02, kullanıcı eve gitti; işler elle durduruldu)
- Wikimedia aday listesi: 328/400 kategori `wikimedia_aday_parca.jsonl` içinde (yarım satır yok). İndirme başlamadı.
- OpenFake (HF) envanteri: 284 satır grubu `openfake_hf_rowgroups.jsonl` içinde (test-00000…00004 tam, 00005 kısmen).
- Hiçbir eğitim/model çalıştırılmadı. Kilitli2 ve protokol parmak izleri durdurmadan önce doğrulanmıştı.
- **Devam:** `python -m src.v3_wikimedia list` ve `python -m src.v3_hf survey` (ikisi de kaldığı yerden sürer) →
  `openfake_hf_plan.json` kotaları yaz → `python -m src.v3_hf` → `python -m src.v3_wikimedia download` →
  `python -m src.v3_data manifest` → `python -m src.v3_data cache` → `python -m src.v3_baseline` → deneyler
  (`src.v3_train`, `src.v3_clip`).

## 2026-12-03 veri toplama
- Wikimedia aday listesi tamamlandı: 400 kategori, 20.000 tekil aday, 8.940 uygun, seçim 2.174 (233 cihaz).
  İndirme `upload.wikimedia.org` hız sınırına takıldı (HTTP 429, Retry-After 600; 1920 px küçük boylar da 429).
  Sonuç: Wikimedia'dan kullanılabilir fotoğraf yok (inen 8 orijinal kayda geçmeden silindi). Bkz. `protokol_ek1.md`.
- Yerine: Google HDR+ (1.600 final.jpg, CC BY-SA) ve OpenFake HF (60 validation + 25 test satır grubu) indiriliyor.
- Önbellek (c768) yerel veri için tamam: 16.058 görsel (OpenFake yerel train/val + telefon seti).

## 2026-12-03/04 gece çalışması (tam yetki, 08:00'e kadar)
- İndirmeler bitti: HDR+ 1.600/1.600, OpenFake HF 85/85 satır grubu (5.522 görsel).
- Özet kuralı HDR+ cihazlarının hiçbirini kalibrasyona düşürmedi → **protokol eki 2** (`protokol_ek2.md`, model çıktısından
  önce yazıldı): Nexus 5 + Nexus 5X (149) kalibrasyonda, diğer 4 cihaz (1.451) eğitimde. Ana ölçüt kullanıcının talimatıyla
  **kalibrasyon dengeli doğruluğu** (½ cihaz-eşit telefon gerçek-doğru + ½ ortalama yapay yakalama), karşılaştırma
  çapraz katlı değerle.
- Kalibrasyon: telefon gerçekleri 203 (Galaxy A17 54, Nexus 5 102, Nexus 5X 47); yapay: Gemini/ChatGPT 24,
  OpenFake val 795, HF yeni üreticiler ~1.800 (20 üretici). Eğitim: OpenFake yerel 14.359 + HF 3.749 + HDR+ 1.451.
- `gemini_istekleri.md` hazırlandı (52 istek; fotoğraflara yalnızca küçük önizlemeyle bakıldı, model çalıştırılmadı).
- `v3_train`: her epoch sonunda tam durum kaydı (`v3_<ad>_last.pt`) ve kaldığı yerden devam; epoch seçimi ana ölçütle.

### Denemeler (her biri ayrıca `deneme_<ad>.json`)
- **v2_patchscale_referans** (2. aşama modeli, yeniden eğitim yok). Demodaki hâliyle (kendi ön işlemi, eşik 0,5):
  dengeli doğruluk 0,648 (telefon gerçeklerinin %56'sına "yapay"; yakalama Gemini/ChatGPT 1,00, OpenFake val 0,91,
  HF yeni üretici 0,72). AUC 0,727.
- **v2_esik_ayari** (yalnızca eşik ayarı, aynı model, kendi ön işlemi): ana (çapraz) 0,785; AUC değişmez (0,727).
  3. aşama ön işlemiyle (448 + JPEG 90) aynı model daha kötü: ana 0,674, AUC 0,718.
- **clip_b16** (CLIP ViT-B/16 özellik + lojistik regresyon, C ana ölçütle 0,001): ana 0,889, AUC 0,988.
- **clip_l14** (CLIP ViT-L/14, C 0,0003): ana 0,896, AUC 0,994; zayıf nokta Gemini/ChatGPT (24 görsel).
- **ens_clipb16_l14** (logit ortalaması, ağırlık 0,25/0,75): ana 0,901, AUC 0,995. Ağırlık ızgarasında ana 0,867–0,901
  arasında oynuyor → çapraz katlı ölçütün gürültüsü ~±0,02 (küçük Gemini grubu); küçük farklar anlamlı sayılmayacak.
- **Boyut/sıkıştırma kontrolü, clip_l14** (`kontrol_boyut_clip_l14.json`): Galaxy A17'nin 54 orijinali kısa kenar
  1536/1024/768'e küçültülüp JPEG/PNG olarak yeniden kaydedildiğinde ortalama skor farkı ≤ 0,01; "yapay" deme oranı
  %11 → %13–15. Boyut kısayolu görünmüyor. Eğitimde yalnızca boyutla sınıflandırma AUC 0,99 (kaynaklar arası boyut
  farkı büyük) ama model sınıftan bağımsız ön işlemle bunu kullanamıyor; kontrol bunu doğruluyor.
- **clip_l14_aile** (eğitimde kaynak ailelerine eşit ağırlık: OpenFake / HF Pexels+DOCCI / HDR+; OpenFake / HF yapay):
  ana 0,906, AUC 0,992, Galaxy gerçek-doğru 0,963, Gemini/ChatGPT 0,583. clip_l14 ile fark gürültü içinde.
- **clip_l14_aile_hdr3** (ayrıca HDR+ ×3): ana 0,895 — fayda yok.
- Gözlem: Gemini kalibrasyon görselleri (1792×2400) CLIP'te 0,06–0,60 arası, kararsız; asıl zayıflık burada.
  OpenFake val gerçeklerinin (web fotoğrafları) çoğuna düşük eşikte "yapay" deniyor: modeller "telefon kamerası
  fotoğrafı mı" sorusuna kayıyor; ana ölçüt telefon gerçeklerine göre tanımlı olduğu için seçimi etkilemiyor, raporda not.
- **r18_v3** (ResNet-18, ImageNet başlangıçlı, 8 epoch, tüm eğitim, sınıftan bağımsız ölçek + JPEG): en iyi epoch 7,
  ana 0,803, AUC ~0,90; Galaxy/Gemini ayrımı zayıf (AUC 0,58). CLIP'in gerisinde.
- **clip_l14_p9** (CLIP L/14, 448 + JPEG 90 sonrası 3×3 parça özelliklerinin ortalaması): ana 0,902; Gemini/ChatGPT 0,875
  (bütün görselde 0,625) ama Galaxy gerçek-doğru 0,685 (0,889). Bütün görselle tamamlayıcı.
- **ens_l14_p9** (bütün + 9 parça, logit ortalaması): ana 0,907. **clip_l14_both_aile** (iki özelliğin birleşimi tek
  probe, aile ağırlığı): ana 0,906, dengeli 0,923, eski birincil 0,940, Gemini 0,833, Galaxy 0,759.
- **ens_clip_l14_aile_v2ref_v2onislem** (CLIP L/14 aile + 2. aşama modeli kendi ön işlemiyle): ana **0,939**, Gemini 0,917,
  Galaxy 0,889; ama boyut kontrolünde Galaxy orijinalleri 1024 px PNG'ye küçültülünce yanlış-yapay %11 → %28, JPEG 75
  ile %2'ye iniyor (CLIP tek başına: değişim ≤ %4). 2. aşama modelinin Galaxy–Gemini ayrımı (AUC 0,95) sınıftan
  bağımsız 3. aşama ön işlemiyle 0,70'e düşüyor → gücünün bir kısmı özgün çözünürlük/sıkıştırma ipucundan.
  **Kural gereği seçilmez** (boyut/ölçek kısayolu). Aynı birleşim 3. aşama ön işlemiyle: ana 0,870 (fayda yok).
- **Boyut kontrolü, CLIP adayları**: clip_l14_aile, clip_l14_both_aile, clip_l14_p9 → tüm varyantlarda ortalama skor farkı
  ≤ 0,013, ortalama mutlak fark ≤ 0,018; temiz.
- **clipft_b16_l4** (CLIP B/16 son 4 blok + baş ince ayar, 5 epoch, sınıftan bağımsız ölçek + JPEG, 9 parça
  değerlendirme): en iyi epoch 3, ana 0,877, AUC ~0,98. Probe'un (0,889) gerisinde; ince ayar fayda sağlamadı.
- **clip_l14_336 / clip_l14_336_aile** (CLIP L/14 336 px): ana 0,893 / 0,896 — 224'ten farksız.
- **dinov2_l / dinov2_l_aile** (DINOv2 L/14, 336 px): ana 0,815 / 0,803 — CLIP'in belirgin gerisinde.
- **ens_clip_l14_aile_clipft_b16_l4**: 0,901; **ens_clip_l14_aile_r18_v3**: 0,867 (R18 zarar veriyor).
- **ens_clip_l14_both_aile_clipft_b16_l4** (CLIP L/14 bütün+9 parça probu + ince ayarlı CLIP B/16, 0,5/0,5): ana **0,927**,
  dengeli 0,932, AUC 0,995, Galaxy 0,889, Gemini/ChatGPT 0,750, HF yeni üretici 0,956. İkisi de sınıftan bağımsız ön işlemli.
- Bootstrap (200, grup içi, eşleştirilmiş; `bootstrap_adaylar.json`): CLIP adayları eşik ayarlı 2. aşamaya göre
  +0,10…+0,11 (%95 GA alt sınırı ≥ +0,05). CLIP adayları arasındaki farklar GA içinde.
- **Boyut kontrolü, ens_clip_l14_both_aile_clipft_b16_l4**: Galaxy yanlış-yapay orijinal %13, varyantlarda %7–11; ortalama mutlak fark ≤ 0,012. Temiz.
- **clipft_l14_l4** (CLIP L/14 son 4 blok + baş ince ayar, 4 epoch, bs 48, lr 3e-5 / baş ×20, sınıftan bağımsız ölçek +
  JPEG, 9 parça değerlendirme): epoch'lar 0,878 → 0,890 → … → **0,921** (epoch 4, en iyi tek model). AUC 0,991,
  Galaxy 0,907, Gemini/ChatGPT 0,708, HF yeni üretici 0,937.
- Birleşimler: + clip_l14_both_aile 0,920; + clip_l14_aile 0,918; + clipft_b16 0,918; üçlü (both_aile + l14ft + b16ft,
  ağırlık 0,5/0/0,5 = önceki ikili) 0,927. Hepsi 0,92 civarında; farklar < 0,01 → ek 2 gereği daha basit olan tercih edilir.
- Son epochta hâlâ iyileştiği için bir deneme daha: **clipft_l14_l6_e6** (son 6 blok, 6 epoch) başlatıldı.
- **Boyut kontrolü, clipft_l14_l4**: Galaxy yanlış-yapay orijinal %9,3, varyantlarda %9–13; ortalama mutlak fark ≤ 0,018. Temiz.
- **clipft_l14_l6_e6** (son 6 blok, 6 epoch): 0,877 → 0,902 → 0,906 → 0,900 → 0,894 → 0,909; en iyi 0,909. Daha uzun /
  daha çok blok fayda sağlamadı (eğitim kaybı hızla düşüyor, aşırı uyum).
- Bootstrap (ikinci tur): clipft_l14_l4 0,914 [0,875–0,951]; en iyi birleşim (clip_l14_both_aile + clipft_b16) 0,925
  [0,880–0,955]; eşik ayarlı 2. aşamaya göre fark +0,12 / +0,13 (alt sınır ≥ +0,07).
- Kararlılık için **clipft_l14_l4_s2** (aynı ayar, tohum 7) başlatıldı.
- Gözlem: clipft_l14_l4 24 Gemini/ChatGPT görselinin 7'sine < 0,05 veriyor (kesin "gerçek"); eşik düşürmek çözmüyor. Hipotez (sonuçtan önce yazıldı): eğitimdeki Google ailesi yapaylarını (nano-banana-2, imagen-3/4; 121 görsel) ×4 tekrarlamak Gemini yakalamayı artırır → **clipft_l14_l4_google4** sıraya alındı.
- **clipft_l14_l4_s2** (aynı ayar, tohum 7): 0,888 → 0,907 → **0,912** → 0,884. İlk tohum 0,921 → ayarın tohum oynaması ~±0,01;
  beklenen değer ~0,915.
- **ens_clipft_l14_l4_2tohum** (iki tohum birleşimi): 0,921 — tek modelden farksız.
- **clipft_l14_l4_google4** (Google ailesi eğitim yapayları ×4): 0,908 → 0,904 → 0,902 → 0,900; Gemini/ChatGPT 0,67–0,71. Hipotez doğrulanmadı; Gemini zayıflığı bu yolla çözülmüyor.

### Gece sonu (2026-12-04 06:30)
- **Seçim: `clipft_l14_l4`** (ana 0,921, eşik 0,202). Gerekçe ve karşılaştırma: `sabah_ozeti.md`.
- Çalışan iş yok. Kilitli2 parmak izi yeniden doğrulandı (52/52 eşleşiyor); `protokol.md` SHA-256 değişmemiş (0ad6ab20…).
- Kilitli test 1/2 çalıştırılmadı, demo değiştirilmedi.

## Kilitli test 2 — yapay klasörü kontrolü (2026-12-04)
- Kontrol betiği: `src/v3_kilitli2_kontrol.py`, model çalıştırmıyor. Rapor: `kilitli2_yapay_kontrol.md`.
- Dosya, yön ve kopya kontrolleri temiz.
- **BAŞARISIZ:** 4, 10, 14, 15 ve 19 numaralı görsellerin C2PA kaydında `inputTo` girdi görseli var. Kural gereği test ÇALIŞTIRILMADI.
- protokol_ek3 ve yapay sabitlemesi yazılmadı. Kullanıcı kararı bekleniyor.

## Kilitli test 2: tek seferlik çalıştırma (2026-12-04 20:37)
- Kurulum:
  - Yeniden üretilen 5 dosyayla kontroller temiz çıktı.
  - protokol_ek3.md yazıldı ve hash'lendi.
  - Yapay klasörü sabitlendi.
  - Çalıştırma betiği: `src/v3_kilitli2_test.py --calistir`.
- Model ve eşik: clipft_l14_l4, eşik 0,202.
- Dengeli doğruluk: **0,567** [0,529–0,615].
- Gerçek-doğru: 7/52 = 0,135 [0,067–0,253].
- Yapay yakalama: 52/52 = 1,000 [0,931–1,000].
- AUC: 0,937 [0,889–0,974].
- Sonuçlar: kilitli2_sonuc.md, kilitli2_sonuc.json ve kilitli2_puanlar.csv.
- Model ve eşik değiştirilmedi. TEKRAR ÇALIŞTIRMA (kilitli2_BASLADI.json).

## Test sonrası çalışma (2026-12-06), kullanıcı talimatı A–E

Kilitli test 2'nin resmi sonucu değişmiyor: `clipft_l14_l4`, eşik 0,202. Aşağıdaki her şey **test sonrası ve keşif amaçlıdır**.

### A) Test sonrası analiz

Betik `src/v3_test_sonrasi.py`, çıktılar `results/v3/test_sonrasi/`.

**Puan dağılımları (ortanca):**

| grup | ortanca puan |
|---|---|
| Kalibrasyon gerçekleri: Nexus 5 | 0,001 |
| Kalibrasyon gerçekleri: Nexus 5X | 0,002 |
| Kalibrasyon gerçekleri: Galaxy A17 | 0,055 |
| Kilitli2 gerçekleri: 2303CRA44A | 0,320 (%85'i eşik üstünde) |
| Kilitli2 gerçekleri: 23117RA68G | 0,243 (5/5 eşik üstünde) |
| Kilitli2 yapayları (Gemini) | 0,738 |
| Kalibrasyon yapayları: Gemini/ChatGPT | 0,353 |

**Eşik taraması (kilitli2):**

- Dengeli doğruluk eşik 0,46–0,50 arasında en yüksek: 0,846. Eşik 0,46'da gerçek doğruluğu 0,769, yakalama 0,923.
- Eşik 0,202'de dengeli doğruluk 0,567.
- AUC 0,937: sorun sıralamada değil, eşiğin cihazlar arasında taşınmamasında.

**EXIF ve boyut (kilitli1'de model çalıştırılmadı):**

| grup | ortanca ISO |
|---|---|
| Kilitli2 2303CRA44A | 936 |
| Galaxy kalibrasyon | 320 |
| Kilitli1 Xiaomi | 50 |
| iPhone | 112 |

- Kilitli2 2303CRA44A fotoğraflarının ortanca boyutu 12 MP; bayt/piksel 0,26 (Galaxy'de 0,31). Bu, loş iç mekânda güçlü gürültü azaltmaya işaret ediyor.
- Kilitli2 içinde puan ile ISO arasındaki Spearman korelasyonu 0,15 (p = 0,29); puan ile bayt/piksel arasında −0,25 (p = 0,08). Tek başına açıklayıcı bir EXIF değişkeni yok.

**Önemli gözlem: kalibrasyonun gerçek kısmı kolaydı.** Kalibrasyon gerçeklerinin 149/203'ü HDR+ (Nexus) fotoğrafı ve bu veri kümesinin diğer cihazları eğitimde var; puanları ≈ 0. Eğitimle ilişkisi olmayan tek telefon Galaxy A17 (n = 54). Bu yüzden 0,202 eşiği yeni telefonlar için fazla düşük kaldı.

**Grad-CAM (5 örnek):**

- Haritalar dağınık, belirli bir nesneye odaklanmıyor.
- Parça puanları ise yakın plan, kalabalık ve loş iç mekân parçalarında yüksek (0,7–0,99). Geniş açılı tavan sahnesinde düşük (0,01–0,3).
- 3264x2448 boyutundaki iki fotoğrafın (farklı kamera modu) ikisi de doğru bilindi.
- Yorum: cihazın işlem zinciri (gürültü azaltma/keskinleştirme) ile sahne birlikte etkili. Örnek az; kesin sonuç değil.

### B) Yeni karar kuralı (protokol_ek4.md, hash protokol.sha256'da)

**Kural:**

- Üç bant: puan < 0,33 → gerçek; 0,33–0,56 → belirsiz; ≥ 0,56 → yapay.
- Özet ölçütler için tek eşik 0,455.

**Gerekçe:**

- Kullanıcı "basit tut" dedi.
- Birleşik dengeli doğruluk eğrisi 0,35–0,50 arasında düz (0,88–0,89). Bu yüzden tek bir sayı yerine belirsiz bandı daha dürüst.
- Üst sınır her gerçek kaynağında yanlış "yapay" ≤ %5 olacak şekilde, alt sınır yapay gruplarının ortalama kaçırma oranı ≤ %10 olacak şekilde seçildi.

**Ağırlıklandırma:**

- Gerçek kaynakları eşit ağırlıklı: HDR+, Galaxy, Xiaomi. Kolay HDR+ kaynağının 149 fotoğrafla sonucu baskılamasını önlemek için kaynak bazında ağırlık kullanıldı.
- Gemini kalibrasyon (24) ve kilitli2 (52) yapayları tek grup olarak birleştirildi.

**Çapraz tahmin:** Kilitli2 çiftleri tek/çift istek numarasına göre ikiye bölündü. Yarıda seçilip öbür yarıda ölçülen tek eşikli dengeli doğruluk 0,808; aynı etkinlikten geldiği için iyimser.

**Sıra:** Ek4, arkadaş seti açılmadan yazıldı (zip yok).

### C) Arkadaş seti

`data/raw/arkadas_seti_zip` klasörü yok. Talimat gereği C atlandı; plan ek4 §3'te önceden kaydedildi.

### D) Demo
- `app/app.py` dosyası `clipft_l14_l4` modeline ve ek4 bantlarına geçirildi. Eski hâli `app/app_v2_patchscale.py` olarak yedeklendi.
- Arayüz: puan, bant (gerçek/belirsiz/yapay) ve 9 parçanın renkli puanları gösteriliyor.
- Grad-CAM kaldırıldı. Gerekçe: test sonrası incelemede haritalar dağınıktı, yanıltıcı olabilir.
- Uyarılar:
  - kilitli test 2 rakamları,
  - eşiğin test sonrası belirlendiği,
  - Gemini zayıflığı.
- Test: 6 GenImage örneği, 2 kalibrasyon Galaxy görseli ve 2 kalibrasyon Gemini görseli kullanıldı.
  - Demo puanları referans puanlayıcıyla aynı (en büyük fark 0,6/100).
  - HTTP üzerinden `/analyze` uç noktası denendi: yapay (96,7), gerçek (19,4) ve belirsiz (43,6) sonuçları doğru göründü.
  - Gözlem: GenImage BigGAN ve SD 1.5 örnekleri "gerçek" bandında (13–14). Model bu eski üreticilerde zayıf.

### E) Word raporu
- Eski rapor `results/rapor/Proje_Raporu_yedek_asama2.docx` olarak yedeklendi.
- `Proje_Raporu.docx` dosyasına "11. Aşama 3: İyileştirme ve Kilitli Test 2" bölümü eklendi. Betik `src/v3_rapor_word.py` XML'i doğrudan düzenliyor; Word COM kullanılmadı.
  - İçerik: amaç, veri ve protokol, Tablo 8 (modeller), kilitli test 2'nin tasarımı ve ön kaydı, C2PA/inputTo süreci, Tablo 9 (sonuçlar), test sonrası analiz (Şekil 10–11), ek4 kuralı (Tablo 10), sınırlılıklar.
  - Rakamlar betik içinde sonuç JSON'larından okunuyor.
- Rapordaki diğer değişiklikler:
  - Özet'e bir paragraf eklendi.
  - Bölüm 10'daki "3. aşama" paragrafı güncellendi.
  - Yapay zekâ beyanına 3. aşama cümlesi eklendi.
  - Kaynakça'ya [21] HDR+ ve [22] DINOv2 eklendi; ikisi de Crossref/arXiv ile doğrulandı.
  - [6] Crossref ile doğrulandı (yazarlar, dergi, cilt 7, ss. 571–604, 2021); değiştirilmedi.
- Grad-CAM şekli tanınabilir kişiler içerdiği için rapora konmadı; dosya `results/v3/test_sonrasi/` içinde.
- Kontrol ve önizleme:
  - validate.py: geçti.
  - Edge (docx-preview) ile yaklaşık önizleme alındı; İçindekiler sayfaları bu önizlemeden konuldu. Word açılışta alanları güncellemeyi soracak (updateFields).

## 2026-12-06 (öğleden sonra) – Plan değişikliği: v4 yeniden eğitim
Kullanıcı talimatı: teslim tarihi ileride. Model yeni telefonlara genellenecek şekilde, internet veri setleriyle yeniden eğitilecek. Sunum adımı yapılmayacak. v4 kararları `results/v4/denemeler_v4.md` dosyasında da tutulacak; özetleri burada.

### 0) Demo tek tıkla açılış
- Proje kök klasörüne `demo_baslat.bat` yazıldı.
  - `.venv\Scripts\python.exe app\app.py --tarayici` komutunu çalıştırıyor. Activate.ps1 kullanılmadığı için betik iznine takılmıyor.
  - Pencere en sonda `pause` ile bekliyor, böylece hata çıkarsa görünür kalıyor.
- `app.py` dosyasına `--tarayici` bayrağı eklendi. Gradio `inbrowser=True` ile çalışıyor; tarayıcı sunucu hazır olunca açılıyor.
  - Gerekçe: tarayıcıyı ayrı bir bekleme döngüsüyle açmaktan daha basit ve güvenilir.
- Masaüstüne "Deepfake Tespit Demo.lnk" kısayolu kondu (OneDrive\Desktop).
- Doğrulama:
  - `.bat` çalıştırıldı, sunucu 20 saniyede HTTP 200 döndü.
  - `/analyze` uç noktası `gercek_1.jpeg` için 🟢 sonucu verdi.
  - Süreçler sonra kapatıldı.
- Not: `scratchpad/app.log` içindeki `load_example` hatası, önceki testte gradio_client'ın örnek yükleyiciye fn_index ile çağrı yapmasından kaynaklanıyordu; arayüz hatası değil.

### 1) Rapor düzeltmeleri
- Yedek: `results/rapor/Proje_Raporu_yedek_asama3_oncesi_duzeltme.docx`.
- Ekler ve yazım taranırken kesme işaretiyle gelen bütün ekler tek tek okundu (yaklaşık 110 tane). Düzeltilenler:
  - %96,2'ında → %96,2'sinde
  - 0,135'tür → 0,135'tir
  - -0,25'tür → −0,25'tir
  - "mevcut haliyle" → "mevcut hâliyle"
  - "0,006 puan iyi" → "0,006 puan daha iyi"
- Bu hataların kaynağı, `src/v3_rapor_word.py` içine sabit yazılmış eklerdi. Üretici betik de düzeltildi; `tr()` artık eksi işareti olarak "−" yazıyor.
- Kaynaklar: `results/rapor/kaynak_kontrol.md` (tablo) ve `src/v4_kaynak_kontrol.py`.
  - [6]: Crossref yanıtı bu kez 12.196 bayt; cilt 7, sayı 1, sayfa 571–604 açıkça yazıyor. Cilt ve sayfa bırakıldı, sayı eklendi.
  - [2]: Crossref sayfaları 8692–8701 olduğu için sayfalar düzeltildi.
  - [2], [3], [16], [19]: DOI eklendi.
  - [20]: adres güncellendi (spec.c2pa.org, sürüm 2.2).
- validate.py: geçti. Paragraf sayısı değişmedi, metin değişiklikleri birkaç karakter olduğu için sayfa numaraları korunuyor.

### 2) Arkadaş seti, 3) internet setleri, 4) protokol v4, 5) eğitim (özet; ayrıntı `results/v4/denemeler_v4.md`)
- Arkadaş seti indirildi: 451/451 dosya; iki ayrı listeleme yöntemiyle doğrulandı.
  - 354 gerçek dahil: iPhone 17 246, Xiaomi 2312DRA50G 93, Redmi Note 8 15. Sabitlendi.
  - 26 yapay görselin hepsi kilitli test 2'nin kopyası ya da silinen eski sürümleri; dışarıda.
  - Model ÇALIŞTIRILMADI.
- İndirilenler:
  - VISION (CC BY-SA 4.0): cihaz başına 30 özgün + 15 WA + 15 FB.
  - Community Forensics ticari (CC BY 4.0): 11 üretici × 300.
  - MLLM 2026 (Apache-2.0): yalnız yapaylar, 2.400 dosya.
  - Wikimedia: dondurmaya kadar inenler.
- `protokol_v4.md` eğitimden önce sabitlendi. İş kuyruğu Başlangıç kısayoluyla kesintiden sonra devam ediyor.
- 2026-12-07: v4 eğitimi bitti.
  - Seçilen model A (`v4_l14_l4`, v3 tarifinin aynısı).
  - Kalibrasyonda ana ölçüt 0,941. B adayı 0,924; mevcut model 0,903 (iyimser).
  - Eşik 0,081, bantlar 0,126 / 0,164.
  - Kilitli test 3 henüz çalıştırılmadı, kullanıcı onayı bekleniyor. Ayrıntı: `results/v4/denemeler_v4.md`, `results/v4/secim.md`.
- 2026-12-07: **Kilitli test 3** tek kez çalıştırıldı: 354 gerçek fotoğraf, 3 telefon. Ek 1 testten önce sabitlendi.
  - Gerçek doğruluğu:
    - A (0,081): 0,729 [0,680; 0,772]
    - mevcut 0,202: 0,737
    - mevcut ek4 0,455: 0,941
    - B 0,212: 0,771
  - A ile mevcut (0,202) arasında fark yok (McNemar p = 0,81). Eşik yeni telefonlara hâlâ tam taşınmıyor.
  - Ayrıntı: `results/v4/kilitli3_sonuc.md`.
- 2026-12-07: Demo A modeline ve `v4_kural.json` kuralına geçirildi (yedek `app/app_v3_clipft_l14_l4.py`). Rapora Bölüm 12 eklendi (yedek `Proje_Raporu_yedek_asama4_oncesi.docx`). Ayrıntı: `denemeler_v4.md`.
- 2026-12-07: **5. aşama (v5) başladı** (kullanıcı talimatı). Hedefler: günümüz telefonlarında gerçek doğruluğu ≥ %90, yeni Gemini/ChatGPT yakalaması ≥ %85; ölçüm kilitli test 4'te.
  - Kullanıcı kararıyla kilitli 2 ve 3'ün gerçekleri artık eğitim/kalibrasyon verisi.
  - `protokol_v5.md` eğitimden önce sabitlendi (SHA-256 `29c24444…`).
    - Cihaz modeli bazında bölme.
    - Telefon modeli bazında dışarıda bırakmalı seçim ölçütü.
    - Eşik, iki hedefin birlikte en iyi sağlandığı noktada seçilecek.
  - Veri dondurma 8 Aralık 14:00, model/kural dondurma 10 Aralık 22:00, kilitli test 4 11 Aralık.
  - Ayrıntı: `results/v5/denemeler_v5.md`.
- 2026-12-08: v5 verisi kullanıcı kuralıyla erken donduruldu (Wikimedia 850 dosya; hız saatte ~42 dosya, 1.500'ü beklemek eğitimi ~15 saat geciktirirdi).
  - UnivFD doğrulandı: BigGAN AUC 0,90; resmî ön işlemle bizim sette 0,46. Sunum güncellendi.
  - Rapor düzeltmeleri yapıldı: Şekil 12 ekseni, 12. bölüm yeni sayfadan, içindekiler. Ayrıntı: `results/v5/denemeler_v5.md`.
