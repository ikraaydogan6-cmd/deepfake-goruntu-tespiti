# Son deneme protokolü (2026-11-29, eğitim başlamadan yazıldı)

**Etiket: TEST SONUÇLARINI GÖRDÜKTEN SONRA YAPILAN DENEME.** Bu deneme, önceki modellerin OpenFake, GenImage ve
telefon sonuçları görüldükten sonra tasarlandı. Bu üç set bu model için artık tam bağımsız test sayılmaz;
sonuçları keşif amaçlıdır. Bu son eğitimdir: sonuç ne olursa olsun yeni eğitim yapılmayacak.

## Model: ResNet-18, sınıftan bağımsız rastgele küçültme (`_patchscale`)

- Eğitim: orijinal dosyadan, oran ~ U(0,5; 1,0). 224/oran piksellik rastgele kare kesilip 224 px'e KÜÇÜLTÜLÜR.
  Oran sınıfa ve görsel boyutuna bakılmadan çekilir. Büyütme ve kenar dolgusu yoktur.
- Bunun her görselde mümkün olması için eğitimde kısa kenar >= 448 px koşulu var; sonra sınıflar eşitlenir
  (sınıf başına 4.053). 448 = 224 / 0,5 olduğu için seçildi. Bedeli: eğitim verisi %28 azalır.
- Diğer eğitim ayarları Parça-512 ile aynı: 10 epoch, bs 64, lr 3e-4, aynı artırmalar. En iyi epoch: OpenFake val accuracy.
- Val/test: sabit oran 0,75 (aralığın ortası; 299 px -> 224 px), 3x3 = 9 parçanın olasılık ortalaması, eşik 0,5.
  Kısa kenar 224-298 px ise alan kısa kenara indirilir (daha az küçültme). 224 px'ten küçükse (GenImage'de BigGAN)
  büyütülmez, kenarlar yansıtılarak doldurulur. Orta parça yalnızca ek bilgidir.
- Val bölmesi filtrelenmez: CLIP ile aynı 1.414 görsel kullanılır.

Sınır: bu işlem yalnızca BİZİM eklediğimiz ölçeklemeyi sınıftan bağımsız yapar. Görsellerin önceki ölçekleme ve
sıkıştırma izleri, içerik farkları ve parçanın görselin ne kadarını kapsadığı sınıfla ilişkili kalabilir.

## Demo modeli önerisi: CLIP B/16 mı, yeni model mi?

Yalnızca OpenFake val kullanılır (`python -m src.select_model`). Öneri dosyaya yazılmadan yeni model üç test
setinde ÇALIŞTIRILMAZ. CLIP'in test sonuçları daha önce görüldüğü için kural önceden ve mekanik olarak sabitlendi:

1. **Ana ölçüt:** val dengeli doğruluk (eşik 0,5). Fark için sınıf içinde eşleştirilmiş bootstrap (10.000 tekrar,
   %95 güven aralığı). Aralık 0'ı içermiyorsa yüksek olan model önerilir.
2. **Denetim:** kısa kenara göre (64 px grup) eşleştirilmiş val alt kümesinde aynı fark. Burada sonuç
   ters yönde ve aralık 0'ı içermiyorsa 1. maddenin kazananı geçersizdir ve 3. maddeye geçilir.
3. **Belirsizse yöntemsel gerekçe:** yeni model önerilir. Ölçeklemesi sınıftan bağımsızdır; CLIP hattında ise
   her görsel 256 px'e, boyutuna (OpenFake'te dolaylı olarak sınıfına) bağlı bir oranla küçültülür. Ayrıca
   ResNet-18 demodaki Grad-CAM ile doğrudan uyumludur.

AUC, gerçek/yapay doğruluğu, log kaybı ve puanların kısa kenarla sınıf içi Spearman ilişkisi yalnızca ek bilgidir.
Val, yeni modelde en iyi epoch'u, CLIP'te C değerini seçmek için de kullanıldı; val sayıları biraz iyimser olabilir.

## Kilitli set (`data/raw/kilitli/{gercek,yapay}`)

- Eğitimde, ayarda ve model seçiminde kullanılmaz; hiçbir mevcut betik bu klasörü okumaz.
- Yalnızca en sonda, seçilen tek model için bir kez çalıştırılır. Model, ön işleme ve 0,5 eşiği o andan önce sabittir.
- Sonuç ne olursa olsun olduğu gibi raporlanır; sonrasında model veya eşik değiştirilmez.
