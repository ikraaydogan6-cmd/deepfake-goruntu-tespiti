# Kilitli test sabitleme kaydı (testten ÖNCE yazıldı)

Zaman: 2026-11-30T13:36:34+03:00. Bu kayıt yazılırken kilitli sette hiçbir model çalıştırılmamıştı.
Kullanıcı onayı: "Yeni modeli onaylıyorum, set tamam." (2026-11-30).
Bütün dosya, ağırlık ve kod özetleri: `kilitli_sabitleme.json` (SHA-256: `6590a218ece4f26d2ad191e52e2351798dfaba99cd2158b859714118e3cde9e7`).

## Ana analiz
Ana sonuç YALNIZCA seçilen modelden gelir: **ResNet-18 + rastgele küçültme (9 parça)**. Her görselde 3x3 = 9 parçanın olasılık
ortalaması alınır (299 px kesilir, 224 px'e küçültülür); olasılık >= 0,5 ise "yapay". Eşik değiştirilmez, orta parça raporlanmaz.

## Önceden ilan edilmiş ikincil analiz
**CIFAKE ResNet-18 (+renk)** ve **CLIP ViT-B/16 linear probe** aynı 102 görselde ve aynı 0,5 eşiğiyle ikincil karşılaştırma olarak
çalıştırılır. İkisi de kendi mevcut ön işlemesini kullanır (256 px önbellek; CIFAKE için 32 px). **Sonuçları model
seçimini değiştirmez** ve raporda bu adla geçer. Kullanıcı bu kararı testten önce verdi; `protokol_son_deneme.md`
içindeki "yalnızca tek model çalıştırılır" kuralının yerine geçer. O dosya olduğu gibi bırakıldı.

## Raporlanacaklar (hepsi, sonuç ne olursa olsun)
- Her model: gerçeklerde ve yapaylarda doğru/toplam (Wilson %95 aralığı); dengeli doğruluk ve AUC (bootstrap %95 aralığı:
  51 çift birlikte örneklenir, 10000 tekrar, seed 42, yüzdelik).
- Ana model ile her ikincil model arasındaki dengeli doğruluk farkı (aynı bootstrap). Çoklu karşılaştırma düzeltmesi yok.
- Yalnızca tanımlayıcı dökümler: EXIF modeline göre gerçekler, C2PA `inputTo` durumuna göre Gemini görselleri.

## Veri
102 dosya: 51 gerçek + 51 Gemini, çiftler `kilitli_eslesme.csv` dosyasından. Gruplar: Apple iPhone 15 14, Xiaomi 23117RA68G 8, Xiaomi Redmi Note 13 Pro 29, inputTo var 22, inputTo yok 29.
Birebir aynı dosya yok; telefon seti ve yedeğiyle ortak dosya yok (SHA-256).
C2PA `inputTo` kaydı olan Gemini dosyaları kullanıcı kararıyla sette tutuldu (README'deki sınırlılıklar).

## Tek çalıştırma kuralı
- `python -m src.locked_eval run` önce bütün özetleri denetler; fark varsa hiçbir modeli çalıştırmaz.
- Tahminler hep birlikte ve sonuç gösterilmeden kaydedilir; kayıtlı tahmin varken modeller yeniden çalıştırılmaz.
- Teknik hata tahminler kaydedilmeden önce olursa hiçbir sonuç görülmemiş demektir: hata raporlanır, kullanıcıya
  sorulmadan yeniden başlatılmaz. Tahminlerden sonra olursa yalnızca rapor kayıtlı tahminlerden yeniden yazılır.
- Testten sonra model, eşik, görsel listesi ve analiz planı değiştirilmez; yeni eğitim yapılmaz.

Sürümler: python 3.12.10, torch 2.14.1+cu130, torchvision 0.29.1+cu130, timm 1.0.31, numpy 2.5.4, pillow 13.0.0, sklearn 1.9.1
