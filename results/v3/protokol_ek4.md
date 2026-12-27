# 3. aşama protokol eki 4: test sonrası karar kuralı ve kilitli test 3 (arkadaş seti) planı

Tarih: 2026-12-06. **Bu ek, kilitli test 2'nin sonucu görüldükten SONRA yazıldı (test sonrası, keşif amaçlı).**

- Kilitli test 2'nin resmi sonucu değişmez: `clipft_l14_l4`, eşik 0,202, dengeli doğruluk 0,567 (`kilitli2_sonuc.md`).
- Bu ekteki kural kilitli test 2 verisi de kullanılarak seçildi. Bu yüzden kilitli test 2'deki başarısı bağımsız bir ölçüm değildir.
- Kuralın ilk bağımsız sınaması kilitli test 3 (arkadaş seti) olacak.
- Ek, arkadaş setinde hiçbir dosya açılmadan ve hiçbir model çalıştırılmadan yazıldı; o sırada `data/raw/arkadas_seti_zip` henüz yoktu.

## 1. Model

Model değişmiyor: `results/models/v3_clipft_l14_l4_best.pt`.

Puanlama, kalibrasyon ve kilitli test 2 ile aynı (`src.v3_kontrol.make_scorer`):

1. EXIF yönü düzeltilir.
2. Kısa kenar 768'e indirilir, JPEG 97 ile kaydedilir.
3. Kısa kenar 448'e indirilir, JPEG 90 ile kaydedilir.
4. 9 parçanın yapay olasılıklarının ortalaması alınır.

## 2. Karar kuralı (üç bant)

| puan | karar |
|---|---|
| puan < 0,33 | **gerçek** |
| 0,33 ≤ puan < 0,56 | **belirsiz** (model karar veremiyor) |
| puan ≥ 0,56 | **yapay** |

İki sınıflı özet ölçütler (dengeli doğruluk, gerçek doğruluğu, yakalama) için tek eşik **0,455** kullanılır: puan ≥ 0,455 ise yapay.

### Seçim yöntemi

Kural, kalibrasyon ile kilitli test 2 birlikte kullanılarak seçildi. Eşik ızgarası 0,01–0,985 aralığında, 0,005 adımlıdır.

**Gerçek kaynakları** (her biri eşit ağırlıklı):

- HDR+ kalibrasyon (Nexus 5 ve 5X, 149 fotoğraf)
- Galaxy A17 kalibrasyon (54)
- Xiaomi, kilitli test 2 (52)

**Yapay grupları** (her biri eşit ağırlıklı):

- Gemini/ChatGPT: kalibrasyondan 24 ve kilitli test 2'den 52, toplam 76
- OpenFake doğrulama (795)
- HF yeni üreticiler (1773)

Eşikler şöyle belirlendi:

- **Tek eşik 0,455:** Dengeli doğruluğu en yüksek yapan eşik. Dengeli doğruluk = ½ × gerçek kaynaklarının ortalama gerçek doğruluğu + ½ × yapay gruplarının ortalama yakalaması. Birleşik veride bu değer 0,890; 0,35–0,50 aralığında eğri neredeyse düzdür (0,88–0,89).
- **Üst sınır 0,56:** Her gerçek kaynağında yanlış "yapay" oranının ≤ %5 olduğu en küçük eşik. Amaç, "yapay" kararının gerçek fotoğrafa nadiren verilmesi.
- **Alt sınır 0,33:** Yapay gruplarının ortalama kaçırma oranının ≤ %10 olduğu en büyük eşik. Amaç, "gerçek" kararının yapay görsele nadiren verilmesi.
  - Gemini/ChatGPT kalibrasyon görsellerinin bir kısmı 0,05'in altında puan alıyor. Bu yüzden "gerçek" kararı Gemini görsellerine karşı güvenilir değildir; demoda bu uyarı yer alacak.

### Beklenen başarı (iyimser, test sonrası)

Kilitli test 2'nin çiftleri istek numarasının tek/çift olmasına göre ikiye bölündü. Kural her seferinde kalibrasyon ve bir yarı ile seçildi, öbür yarıda ölçüldü:

- Tek eşikli dengeli doğruluk 0,808 oldu (gerçek doğruluğu 0,769, yakalama 0,846).
- Aynı etkinlikten geldiği için bu tahmin de iyimserdir.

Birleşik verideki değerler (örneklem içi; bağımsız değil):

- Eşik 0,455'te Xiaomi gerçek doğruluğu 0,769, Gemini/ChatGPT yakalaması 0,763.
- Üç bantta Xiaomi gerçekleri: %56 gerçek, %40 belirsiz, %4 yapay.

## 3. Kilitli test 3 (arkadaş seti) değerlendirme planı

### 3.1 Dosya alımı (model çalıştırılmadan)

1. `data/raw/arkadas_seti_zip` içindeki zip'ler `data/raw/arkadas_seti` klasörüne açılır.
2. Envanter çıkarılır:
   - gerçek/yapay ayrımı (klasör adı ya da kullanıcı beyanı),
   - EXIF marka/model, boyut,
   - C2PA ve `inputTo` kayıtları,
   - yazılım alanı.
3. Kopya ve çakışma kontrolü SHA-256 ve algısal hash (dHash/pHash, eşik ≤ 6 bit) ile yapılır:
   - set içinde,
   - kilitli 1 ve kilitli 2 ile,
   - bütün eğitim/kalibrasyon kaynaklarıyla (`data/raw` altında).
4. Aşağıdaki dosyalar gerekçesiyle dışarıda bırakılır ve gerekçeler bir dosyaya yazılır:
   - kopyalar (ilk dosya tutulur),
   - başka setlerle çakışanlar,
   - `inputTo` kaydı olan yapaylar,
   - ekran görüntüleri: dosya adı, ekran boyutu ya da kamera EXIF'inin yokluğu ile birlikte içerik ölçüt alınır,
   - WhatsApp ve benzeri yeniden sıkıştırılmış dosyalar,
   - düzenleme yazılımı izi olanlar,
   - ilgisiz içerik: belge, ekran, çizim.
   - Ayrıca: kilitli test 2 ile aynı etkinlikten gelen fotoğraflar tutulur ama ayrı işaretlenir.
5. Kalan dosyalar `kilitli3_sabitleme.json` ile dosya başına SHA-256 kullanılarak sabitlenir. Ardından model **bir kez** çalıştırılır; `kilitli3_BASLADI.json` dosyası varsa yeniden çalıştırılmaz.

### 3.2 Raporlanacaklar (iki kural yan yana)

İki kural da raporlanır:

- **(i)** eski eşik 0,202 (resmi kilitli test 2 kuralı),
- **(ii)** bu ekteki kural: tek eşik 0,455 ve üç bant 0,33/0,56.

**Hem gerçek hem yapay varsa:**

- dengeli doğruluk, gerçek doğruluğu ve yakalama; oranlar için %95 Wilson aralığı,
- dengeli doğruluk ve AUC için %95 bootstrap aralığı (sınıf içinde yeniden örnekleme, 2000 tekrar, tohum 0),
- karışıklık matrisi,
- üç bant tablosu: her sınıfta gerçek/belirsiz/yapay sayıları; kapsama (belirsiz olmayan oran) ve karar verilenlerde doğruluk,
- yanlış sınıflanan dosyaların listesi.

**Yalnızca gerçek varsa:**

- yalnızca gerçek doğruluğu ve %95 Wilson aralığı (0,202 ve 0,455 için),
- üç bant dağılımı ve oranların Wilson aralıkları,
- AUC ve dengeli doğruluk raporlanmaz.

**Her durumda:**

- cihaz bazında betimleyici tablo (EXIF marka/model): n, gerçek doğruluğu (iki kural), bant dağılımı, ortanca puan, boyutlar,
- etkin örnek uyarısı: aynı kişi/etkinlik/cihazdan gelen fotoğraflar bağımsız değildir.

### 3.3 Yorum kuralı

- Bu ekteki kural kilitli test 3'te 0,202'den daha iyi sonuç verse bile, kilitli test 2'nin resmi sonucu değişmez.
- Kilitli test 3 sonucuna göre kural yeniden ayarlanmaz. Yeni bir ayar yapılırsa ayrı bir ek ile ve yeni bir bağımsız set gerekçesiyle yapılır.
