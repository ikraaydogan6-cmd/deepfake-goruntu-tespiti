# protokol_v5 ek 2: kilitli test 4 istek planı ve yapay görsel kuralları

> **Yazılış:** 9 Aralık 2026. Kilitli test 4'ün yapay görselleri üretilmeden ve model kilitli 4'te hiç çalıştırılmadan önce yazıldı. Kullanıcı kararıdır.
>
> **Dayanak:** `protokol_v5.md` §9 ve `protokol_v5_ek1.md` aynen geçerlidir. Bu ek yalnızca aşağıdaki noktaları ekler ya da netleştirir.
>
> **Kuyruk durumu:** Yazıldığı anda biten adaylar: v5_base, v5_b8, v5_b8_ema, v5_b8_ema_w, v5_b8_ema_w_s1. Seçim henüz yapılmadı.

## 1. Gerçek fotoğraflar (sabitlendi)

- **Kaynak:** 2 Drive klasörü, toplam 122 dosya.
- **Dışlanan 5 dosya:**
  - 2 WhatsApp dosyası,
  - 1 yapay zekâ düzenleme işareti,
  - 2 algısal kopya.
- **Dahil 117 dosya:** `kilitli4_sabitleme.json`, SHA-256 `3aee7ae33b005b9cf4061532d9c40a7724c04c958747a58bfcc1ba7f0c44da1f`.
- **Telefonlar:**

| klasör | telefon | dosya | v5 eğitiminde |
|---|---|---|---|
| a | Galaxy A15 | 39 | görülmüş model |
| a | Galaxy S23 Ultra | 38 | görülmemiş |
| a | iPhone 13 | 7 | görülmemiş |
| b | Galaxy S24+ | 33 | görülmemiş |

- **Yeni Drive linkleri:** Sonradan gelirse `sabitle --ek` ile ayrı bir parti olarak eklenir. Bu partiler de test öncesi ek 3'te sayılarıyla kayda geçer.

## 2. İstek planı (bu ekle sabit)

- **İstek listesi:** `kilitli4_istekleri_olculu.md`, SHA-256 `ebcf198c9f4e15346a9b5d2f10e8df283f483d1439506f5c4ff8d675a4da8ca8`.
  - `kilitli4_istekleri.md` dosyasındaki 80 istekle metin olarak birebir aynıdır. Bu, 80 isteğin hepsinde denetlendi. Özgün dosyanın SHA-256'sı `00cdd7ceca7940d922e8f77e0c7c67f042f427c973f153cb52c8202b3002e136`.
  - Her isteğin sonuna üretici ve görsel oranı eklendi.
- **Üretici dağılımı:** Her istek **bir kez** kullanılır. Tek numaralı istekler Gemini'de, çift numaralı istekler ChatGPT'de üretilir. Toplam 80 görsel: 40 Gemini + 40 ChatGPT.
- **Oranlar:** 117 gerçek fotoğrafın dağılımına göre belirlendi.

| oran | toplam | Gemini | ChatGPT |
|---|---|---|---|
| dikey 3:4 | 48 | 27 | 21 |
| dikey 9:16 | 24 | 13 | 11 |
| yatay 4:3 | 8 | 0 | 8 |

  - Yatay isteklerin hepsi ChatGPT'ye düştü. Bu, sonuçlarda bir sınırlılık olarak belirtilir.
- **Üretim kuralları:**
  - Her istek için yeni sohbet açılır.
  - Görsel yüklenmez.
  - İlk çıkan görsel kaydedilir; seçme ya da düzenleme yapılmaz.
- **Kayıt:**
  - Gemini görselleri `data/raw/kilitli4/yapay/gemini/`, ChatGPT görselleri `data/raw/kilitli4/yapay/chatgpt/` klasörüne kaydedilir.
  - Dosya adı istek numarasıyla başlar (ör. `07_...`).

## 3. Yapay görsel kontrolleri (model çalıştırılmaz)

`src/v5_kilitli4.py envanter` her yapay dosya için aşağıdakileri denetler.

- **Dışlama nedenleri (§9.1'e ek olarak):**
  1. C2PA `inputTo` (girdi görselli üretim).
  2. Set içi kopya: SHA-256 ya da dHash/pHash ≤ 6.
  3. Önceki setlerle ya da v5 eğitim/kalibrasyonuyla kopya veya algısal eşleşme. Karşılaştırma 38.921 özetle yapılır, ayrıca `data/raw` içinde SHA-256 aranır.
  4. Okunamayan dosya.
  5. **İstek eşleşmesi sorunu:**
     - dosya adında istek numarası yok ya da numara listede yok;
     - numara ile üretici klasörü uyuşmuyor (tek numara Gemini, çift numara ChatGPT);
     - aynı numara birden fazla dosyada.
- **İstek eşleşmesi sorunlarının çözümü:**
  - Sorunlu dosyalar sabitlemeden önce kullanıcıya bildirilir.
  - Kullanıcı dosya adını düzeltirse kontrol yeniden çalışır.
  - Aynı numaraya birden fazla görsel varsa "ilk çıkan görsel" kuralı uygulanır: kullanıcının belirttiği ilk görsel tutulur.
  - Kullanıcı kararları gerekçeleriyle `kilitli4_elle_kararlar.csv` dosyasına yazılır.
- **Uyarılar (dışlama nedeni değildir; raporlanır):**
  - Görsel oranının istenenden farklı olması. Üreticinin kendi davranışıdır.
  - C2PA bulunmaması.
  - Gemini büyütme izi.
- **İçerik kontrolü:**
  - Yalnızca küçük önizlemeye bakılarak açıkça başarısız üretimler dışlanır: ret mesajı, metin görseli, kolaj ya da istekle ilgisiz içerik. Gerekçe elle kararlar dosyasına yazılır.
  - Bir görselin "gerçekçi görünmediği" dışlama nedeni değildir.

## 4. Sabitleme ve test öncesi son ek

- **Yapay görsellerin sabitlenmesi:** Kontroller bitip sorunlu dosyalar kullanıcıyla çözüldükten sonra yapay görseller `sabitle --ek` ile ayrı bir parti olarak `kilitli4_sabitleme.json` dosyasına eklenir. Gerçeklerin kaydı değişmez.
- **Ek 3:** Ardından, model çalıştırılmadan önce `protokol_v5_ek3.md` yazılıp hash'lenir. İçeriği:
  - son sayılar (üretici ve oran dağılımı);
  - dışlananlar ve gerekçeleri;
  - sabitleme dosyasının son SHA-256'sı;
  - seçilen v5 modeli ve `v5_kural.json` SHA-256'sı.
- **Hash kontrolü:** `src/v5_kilitli4_test.py`, ek 1, ek 2 ve ek 3'ün hash'leri tutmazsa çalışmaz.

## 5. Ne zaman çalıştırılır

- Model kilitli 4'te **yalnızca** şu koşulların hepsi sağlandığında, **bir kez** çalıştırılır:
  1. `protokol_v5_ek1.md` dosyasındaki bütün adaylar bitti;
  2. seçim yapılıp `v5_kural.json` donduruldu;
  3. yapay görseller sabitlendi;
  4. ek 3 yazılıp hash'lendi.
- **Analiz planı:** §9.2 aynen geçerlidir. Ek olarak:
  - H2 (yeni Gemini/ChatGPT yakalaması ≥ 0,85) 80 yapay görselin tamamında ölçülür.
  - Gemini ve ChatGPT ayrıca raporlanır. Her birinde 40 görsel olduğu için Wilson aralıkları geniş olacaktır.
  - Gerçeklerde "eğitimde görülmüş model" (Galaxy A15) ve "görülmemiş" ayrımı raporlanır.
  - Oranlara göre ayrı bir döküm verilir. Bu döküm tanımlayıcıdır, karar için kullanılmaz.
- **Yorum kuralı:** §9.2'deki yorum kuralı aynen geçerlidir. Sonuca göre hiçbir şey değiştirilmez.
