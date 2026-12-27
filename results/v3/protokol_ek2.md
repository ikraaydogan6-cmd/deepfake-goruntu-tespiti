# Protokol eki 2 (2026-12-03 23:55, hiçbir 3. aşama model çıktısına bakılmadan önce)

Ana protokol (`protokol.md`) ve ek 1 (`protokol_ek1.md`) geçerli; aşağıdakiler ek/değişikliktir.

## 1. HDR+ kalibrasyon cihazları
`device_split` özet kuralı HDR+'ın 6 cihazından hiçbirini kalibrasyona düşürmedi (ilk baytlar: Nexus 5 139,
Nexus 5X 143, Pixel 169, Pixel XL 198, Nexus 6 228, Nexus 6P 245; eşik < 64). Kalibrasyonda yalnızca 54 Galaxy A17
gerçeği kalırdı. Bu yüzden aynı özet sıralamasıyla **en küçük ilk bayta sahip iki cihaz (Nexus 5: 102, Nexus 5X: 47)
kalibrasyona** alınır; kalan dört cihaz (1.451 görsel) eğitimdedir. Seçim kurala dayalıdır, sonuçlara değil.

## 2. Ana ölçüt (kullanıcının 2026-12-03 gece talimatı)
**Kalibrasyon dengeli doğruluğu** = ½ · (telefon gerçeklerinde gerçek-doğru oranı, her cihaz eşit ağırlıklı:
Galaxy A17, Nexus 5, Nexus 5X) + ½ · (yapay grup yakalamalarının ortalaması: gemini_chatgpt, openfake_val_fake,
hf_cal_fake).
- Eşik: bu dengeli doğruluğu en yükselten eşik (kalibrasyonda seçilir).
- Aynı veride hem eşik seçip hem ölçmenin iyimserliğine karşı **model karşılaştırması çapraz katlı değerle** yapılır:
  satırlar kimlik özetine göre iki yarıya ayrılır, eşik bir yarıda seçilir, öbür yarıda ölçülür, iki yön ortalanır.
- İzlenenler: AUC (telefon gerçeği vs yapay), gerçek-doğru oranı (cihaz bazında ve yalnız Galaxy A17),
  eski birincil ölçüt (%10 yanlış-yapay eşiğinde ortalama yakalama), boyut analizi.
- Eşitlik/yakınlık (çapraz katlı farkı < 0,01) durumunda daha basit/küçük model tercih edilir.

## 3. Kilitli setler
Kilitli test 1 ve kilitli test 2 bu gece hiçbir adımda açılmaz/okunmaz (Gemini istek listesi için kilitli2 gerçek
fotoğraflarına içerik açıklaması amacıyla bakmak kullanıcının açık talebidir; hiçbir model bu fotoğraflarda çalıştırılmaz).
