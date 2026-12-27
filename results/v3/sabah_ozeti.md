# 3. aşama gece çalışması: sabah özeti (2026-12-04)

## Kısaca
- **Seçilen model: `clipft_l14_l4`.** CLIP ViT-L/14'ün son 4 bloğu ve sınıflandırma başı ince ayarlandı. Sınıftan bağımsız ölçek ve JPEG artırması kullanıldı; değerlendirmede 9 parçanın ortalaması alınıyor. Eşik kalibrasyonda seçildi: 0,202.
- **Telefon fotoğraflarına "yapay" deme oranı belirgin düştü:**
  - Galaxy A17 için %78 → %9,3 (demodaki 2. aşama modeline göre).
  - Üç kalibrasyon telefonunun cihaz-eşit ortalamasında %58 → %3,1.
- **Yapay yakalama ortalamada korundu: %87,5 → %88,0.**
  - Arttı: OpenFake %91 → %99 ve eğitimde hiç görülmeyen yeni üreticiler %72 → %94.
  - Düştü: Gemini/ChatGPT kalibrasyon görselleri %100 → %71 (24 görsel). Bu, sabah kararı için en önemli risk; ayrıntısı aşağıda.
- **Ana ölçüt** (kalibrasyon dengeli doğruluğu, çapraz katlı): 2. aşama demo hâli 0,648 → yalnız eşik ayarı 0,785 → seçilen model **0,921**. AUC (telefon gerçeği vs yapay) 0,727 → 0,991.
- **Kurallar:**
  - Kilitli test 1 ve kilitli test 2'de hiçbir model çalıştırılmadı.
  - Demo değiştirilmedi.
  - Her seçim yalnızca kalibrasyon verisiyle yapıldı.
  - Her adayda boyut/sıkıştırma kontrolü yapıldı.

## Ölçüt ve veri (protokol eki 2, model çıktısından önce yazıldı)
- **Ana ölçüt:** ½ · telefon gerçeklerinde gerçek-doğru oranı + ½ · yapay grupların ortalama yakalaması.
  - Gerçek-doğru oranında üç cihaz eşit ağırlıklı: Galaxy A17 54, Google Nexus 5 102, Nexus 5X 47.
  - Yapay gruplar: Gemini/ChatGPT 24, OpenFake val 795 ve eğitimde olmayan 20 üreticiden HF yapayları 1.773.
  - Eşik bu ölçütü en yükseltecek şekilde seçildi.
  - Karşılaştırma iyimser olmasın diye **çapraz katlı**: eşik verinin bir yarısında seçilip öbür yarısında ölçüldü.
- **Gürültü:** Ana ölçüt ±0,02 civarında oynuyor; Gemini grubu yalnızca 24 görsel. 0,01'den küçük farklarda daha basit model tercih edildi. Ayrıca eşleştirilmiş bootstrap yapıldı (200 tekrar): `bootstrap_adaylar.json`.
- **Eğitim verisi:**
  - OpenFake yerel 14.359 görsel.
  - OpenFake HF: Pexels ve DOCCI gerçekleri ile 56 üreticinin yapayları (3.749 görsel).
  - HDR+ telefon gerçekleri: 4 cihaz, 1.451 görsel.
  - Sınıflar dengelendi; eğitimde kullanılan 12.146 görsel.
- **Kalibrasyondaki HDR+ cihazları:** Özet kuralı HDR+ cihazlarının hiçbirini kalibrasyona düşürmedi. Bu yüzden kuraldaki sıraya göre en küçük iki cihaz kalibrasyona alındı (Nexus 5 ve 5X).

## Denenenlerin tablosu
`*_v2ref_v2onislem` satırları boyut/sıkıştırma kısayolu nedeniyle reddedildi (aşağıda). Sütunlar kalibrasyon setinde ölçüldü. "Gerçek-doğru" = gerçek fotoğrafa "gerçek" deme oranı (yüksek iyi); "yakalama" = yapaya "yapay" deme oranı. Eşik, her satırda o modelin kendi dengeli-en-iyi eşiği; 2. aşama demo satırında 0,5.

| deneme | ana (dengeli, çapraz katlı) | dengeli (en iyi eşik) | AUC tel. vs yapay | gerçek-doğru (cihaz eşit) | gerçek-doğru Galaxy A17 | yakalama Gemini/ChatGPT | yakalama OpenFake val | yakalama yeni üretici (HF) | eski birincil (%10 YY) |
|---|---|---|---|---|---|---|---|---|---|
| v2 (2. aşama, demodaki hâli: kendi ön işlemi, eşik 0,5) | – | 0.648 | 0.727 | 0.421 | 0.222 | 1.000 | 0.909 | 0.716 | – |
| v2_yalniz_esik_ayari (kendi ön işlemi) | 0.785 | 0.799 | 0.727 | 0.934 | 0.852 | 0.917 | 0.652 | 0.428 | 0.679 |
| v2_3asama_onislemi | 0.674 | 0.702 | 0.718 | 0.901 | 0.907 | 0.375 | 0.694 | 0.437 | 0.503 |
| clip_b16 | 0.889 | 0.895 | 0.988 | 0.941 | 0.833 | 0.625 | 0.961 | 0.958 | 0.854 |
| clip_l14 | 0.896 | 0.908 | 0.994 | 0.960 | 0.889 | 0.625 | 0.971 | 0.971 | 0.878 |
| ens_clipb16_l14 | 0.901 | 0.905 | 0.995 | 0.916 | 0.778 | 0.708 | 0.990 | 0.983 | 0.894 |
| clip_l14_aile | 0.906 | 0.906 | 0.992 | 0.981 | 0.963 | 0.583 | 0.947 | 0.960 | 0.864 |
| clip_l14_aile_hdr3 | 0.895 | 0.903 | 0.993 | 0.975 | 0.944 | 0.583 | 0.955 | 0.956 | 0.867 |
| clip_l14_p9 | 0.902 | 0.913 | 0.992 | 0.875 | 0.685 | 0.875 | 0.995 | 0.981 | 0.892 |
| ens_l14_aile_p9 | 0.899 | 0.904 | 0.995 | 0.963 | 0.907 | 0.583 | 0.980 | 0.971 | 0.883 |
| ens_l14_p9 | 0.907 | 0.912 | 0.994 | 0.916 | 0.778 | 0.750 | 0.992 | 0.981 | 0.910 |
| clip_l14_both_aile | 0.906 | 0.923 | 0.995 | 0.907 | 0.759 | 0.833 | 0.999 | 0.987 | 0.940 |
| r18_v3 | 0.803 | 0.811 | 0.910 | 0.884 | 0.741 | 0.542 | 0.943 | 0.728 | 0.642 |
| ens_clip_l14_v2ref_v2onislem | 0.927 | 0.930 | 0.979 | 0.950 | 0.870 | 0.875 | 0.966 | 0.888 | 0.953 |
| ens_clip_l14_aile_v2ref_v2onislem | 0.939 | 0.940 | 0.974 | 0.953 | 0.889 | 0.917 | 0.970 | 0.891 | 0.947 |
| ens_clip_l14_both_aile_v2ref_v2onislem | 0.931 | 0.938 | 0.975 | 0.932 | 0.815 | 0.958 | 0.982 | 0.889 | 0.951 |
| ens_l14_p9_v2ref | 0.927 | 0.930 | 0.979 | 0.950 | 0.870 | 0.875 | 0.966 | 0.888 | 0.953 |
| ens_clip_l14_aile_v2ref_v3onislem | 0.870 | 0.890 | 0.988 | 0.950 | 0.870 | 0.583 | 0.970 | 0.939 | 0.872 |
| clipft_b16_l4 | 0.877 | 0.894 | 0.982 | 0.926 | 0.778 | 0.708 | 0.992 | 0.886 | 0.866 |
| clip_l14_336 | 0.893 | 0.901 | 0.989 | 0.947 | 0.889 | 0.625 | 0.974 | 0.967 | 0.865 |
| clip_l14_336_aile | 0.896 | 0.897 | 0.992 | 0.943 | 0.889 | 0.583 | 0.986 | 0.981 | 0.867 |
| dinov2_l | 0.815 | 0.813 | 0.958 | 0.909 | 0.870 | 0.375 | 0.902 | 0.878 | 0.721 |
| ens_clip_l14_aile_clipft_b16_l4 | 0.901 | 0.908 | 0.995 | 0.972 | 0.926 | 0.583 | 0.985 | 0.962 | 0.868 |
| dinov2_l_aile | 0.803 | 0.826 | 0.974 | 0.846 | 0.778 | 0.500 | 0.965 | 0.952 | 0.726 |
| ens_clip_l14_aile_r18_v3 | 0.867 | 0.876 | 0.984 | 0.881 | 0.722 | 0.667 | 0.994 | 0.954 | 0.842 |
| ens_clip_l14_both_aile_clipft_b16_l4 | 0.927 | 0.932 | 0.995 | 0.963 | 0.889 | 0.750 | 0.997 | 0.956 | 0.908 |
| clipft_l14_l4 | 0.921 | 0.924 | 0.991 | 0.969 | 0.907 | 0.708 | 0.994 | 0.937 | 0.887 |
| ens_clip_l14_both_aile_clipft_l14_l4 | 0.920 | 0.931 | 0.994 | 0.975 | 0.926 | 0.708 | 0.996 | 0.954 | 0.892 |
| ens_clip_l14_aile_clipft_l14_l4 | 0.918 | 0.920 | 0.996 | 0.984 | 0.963 | 0.625 | 0.987 | 0.954 | 0.897 |
| ens_clipft_l14_l4_clipft_b16_l4 | 0.918 | 0.927 | 0.991 | 0.981 | 0.944 | 0.708 | 0.991 | 0.918 | 0.889 |
| ens_clip_l14_both_aile_clipft_l14_l4_clipft_b16_l4 | 0.927 | 0.932 | 0.995 | 0.963 | 0.889 | 0.750 | 0.997 | 0.956 | 0.908 |
| clipft_l14_l6_e6 | 0.909 | 0.919 | 0.988 | 0.966 | 0.907 | 0.708 | 0.992 | 0.915 | 0.880 |
| clipft_l14_l4_s2 | 0.912 | 0.924 | 0.992 | 0.988 | 0.963 | 0.667 | 0.992 | 0.922 | 0.905 |
| ens_clipft_l14_l4_2tohum | 0.921 | 0.927 | 0.992 | 0.975 | 0.926 | 0.708 | 0.994 | 0.933 | 0.889 |
| clipft_l14_l4_google4 | 0.908 | 0.917 | 0.995 | 0.944 | 0.833 | 0.708 | 0.994 | 0.968 | 0.894 |

Kısa yorum (ayrıntı `denemeler.md` ve `deneme_<ad>.json`):
- **Yalnızca eşik ayarı (2. aşama modeli):** 0,648 → 0,785. Galaxy hataları %78'den %15'e indi, ama yeni üreticileri yakalama %43'e düştü.
- **ResNet-18 yeniden eğitimi** (HDR+, HF çok üreticili, sınıftan bağımsız ölçek + JPEG): 0,803. CLIP tabanlıların gerisinde.
- **CLIP doğrusal problar:**
  - B/16 0,889 ve L/14 0,896 (336 px sürümü de 0,893).
  - 9 parça özellikleri Gemini'yi daha iyi yakaladı ama Galaxy'de daha çok hata yaptı. Bütün görselle birleşimi 0,906.
  - Kaynak ailelerine eşit ağırlık 0,906; HDR+ ×3 fayda sağlamadı.
- **DINOv2 L/14:** 0,80–0,82. Zayıf.
- **CLIP ince ayar:** B/16 0,877, **L/14 son 4 blok 0,921** (en iyi tek model), L/14 son 6 blok ve 6 epoch 0,909 (aşırı uyum).
  - Aynı ayar başka tohumla 0,912 aldı: tohum oynaması yaklaşık ±0,01, beklenen değer ~0,915. İki tohumun birleşimi 0,921, yani fayda yok.
  - Google ailesi yapayları ×4: 0,908, Gemini iyileşmedi.
- **Birleşimler (ensemble):**
  - CLIP probu ile ince ayarlı B/16: 0,927.
  - CLIP probu ile ince ayarlı L/14: 0,920.
  - ResNet eklemek zarar verdi: 0,867.
- **Reddedilen yüksek skor:** CLIP ile 2. aşama modelinin birleşimi ana ölçütte **0,939** aldı. Ama boyut kontrolünde Galaxy orijinalleri 1024 px PNG'ye küçültülünce yanlış-yapay oranı %11'den %28'e çıktı; JPEG 75 ile %2'ye indi. 2. aşama modelinin Gemini–Galaxy ayrımı (AUC 0,95), sınıftan bağımsız ön işlemle 0,70'e düşüyor. Yani gücünün bir kısmı özgün çözünürlük ve sıkıştırma ipucundan geliyor. **Kural gereği seçilmedi.**

## Neden `clipft_l14_l4`?
1. **En iyi tek model** (0,921). Daha karmaşık birleşimlerle farkı 0,01'in altında (en iyisi 0,927), bootstrap güven aralıkları da örtüşüyor. Ek 2 gereği daha basit model seçildi.
2. **Boyut ve sıkıştırma kısayolu yok.** Galaxy A17 orijinalleri kısa kenar 1536/1024/768'e küçültülüp JPEG 75/90 veya PNG olarak yeniden kaydedildi:
   - Ortalama skor farkı en fazla 0,018.
   - Yanlış-yapay oranı %9 → %9–13 arasında kaldı.
   - Telefon gerçeklerinde MP dilimlerine göre fark yok.
3. **Galaxy A17'ye genelleme.** Eğitimdeki telefon kaynağı yalnızca Google HDR+ (dört eski Nexus/Pixel cihazı); gerisi web gerçekleri (OpenFake, Pexels, DOCCI). Galaxy A17 eğitimde hiç yok, buna rağmen gerçek-doğru oranı 0,907.
4. **Eğitimde görmediği üreticiler:** 20 yeni üreticinin (nano-banana-pro, gpt-image-1.5/2, midjourney-7, sora-2, veo-3 vb.) çoğunda yakalama %95–100.

## 2. aşamaya göre iyileşme (kalibrasyon seti)

| | 2. aşama, demodaki hâli (eşik 0,5) | 2. aşama, yalnız eşik ayarı | **3. aşama seçilen (eşik 0,202)** |
|---|---|---|---|
| Ana ölçüt (dengeli, çapraz katlı) | – (dengeli 0,648) | 0,785 | **0,921** |
| Galaxy A17 gerçeklerine "yapay" | %77,8 | %14,8 | **%9,3** |
| HDR+ kalibrasyon gerçeklerine "yapay" | %48,3 | %2–3 | **%0** |
| Gemini/ChatGPT yakalama (24) | %100 | %91,7 | **%70,8** |
| OpenFake val yakalama (795) | %90,9 | %65,2 | **%99,4** |
| Yeni üretici (HF) yakalama (1.773) | %71,6 | %42,8 | **%93,7** |
| AUC telefon gerçeği vs yapay | 0,727 | 0,727 | **0,991** |

Bootstrap'a göre seçilen model, eşik ayarlı 2. aşamadan ana ölçütte +0,12 iyi; %95 güven aralığı alt sınırı ≥ +0,07.

## Riskler ve dürüst notlar
- **Gemini düşüşü:**
  - 24 Gemini/ChatGPT kalibrasyon görselinin 7'sine model "kesin gerçek" diyor (skor < 0,05); eşiği düşürmek bunu çözmüyor.
  - Kilitli test 2'nin yapayları Gemini olacak. Bu yüzden orada yakalama %70 civarında kalabilir; gerçeklerde ise yanlış alarm belirgin şekilde azalmalı.
  - Gece son deneme olarak hedefli bir eğitim yapıldı: eğitimdeki Google ailesi yapayları (nano-banana-2, Imagen 3/4) ×4 tekrarlandı (`clipft_l14_l4_google4`). Sonuç 0,908 oldu, Gemini yakalaması değişmedi (0,67–0,71); **bu yol işe yaramadı**. Bu açığı kapatmak için büyük olasılıkla eğitimde daha çok, telefon fotoğrafına benzeyen Gemini görseli gerekiyor; bunlar kilitli setlerden ayrı, yeni üretilmeli.
- **Web fotoğrafları:** Model "telefon kamerası fotoğrafı mı" sorusuna da yaslanıyor. Telefon çıkışı olmayan web gerçeklerinin (OpenFake val gerçekleri) %43'üne "yapay" diyor. Ana ölçüt telefon gerçeklerine göre tanımlı olduğu için seçimi değiştirmedi, ama demoda "yalnızca telefon fotoğrafları için" uyarısı yerinde olur.
- **Az örnek:**
  - Kalibrasyon telefon gerçekleri yalnızca 3 cihazdan geliyor; Galaxy fotoğrafları da tek kullanıcıdan.
  - Kilitli test 2'nin 52 gerçeği tek etkinlikten ve 2 Xiaomi modelinden; etkin örnek sayısı düşük.
- **Hız:** Seçilen model 300M parametreli ViT-L ve 9 parça değerlendiriyor. Demoda GPU ile hızlı, CPU'da görsel başına birkaç saniye sürebilir.

## Sabah için hazır olanlar / onayınızı bekleyenler
1. `results/v3/gemini_istekleri.md`: kilitli test 2'nin 52 gerçek fotoğrafı için Gemini'ye yapıştırılacak Türkçe istekler.
   - Konu, yön (dikey/yatay/kare) ve ortam yazıldı; ad ve tanınabilir ayrıntı yok.
   - Fotoğraflara yalnızca küçük önizlemelerle bakıldı; hiçbir model çalıştırılmadı.
2. **Kilitli test 2 çalıştırılmadı.** Onay verip Gemini görsellerini koyduğunuzda seçilen model ve eşik 0,202 ile bir kez çalıştırılacak. Model ve eşik dondurulacak: `results/models/v3_clipft_l14_l4_best.pt`.
3. **Demo değiştirilmedi.**

## Dosyalar
- Protokol: `protokol.md`, `protokol_ek1.md`, `protokol_ek2.md` (SHA-256'ları `protokol.sha256` içinde).
- Deneme kaydı: `denemeler.md`; her deneme için `deneme_<ad>.json`; tablo `deneme_tablosu.md`.
- Kontroller: `kontrol_boyut_<ad>.json` (boyut/sıkıştırma), `bootstrap_adaylar.json`.
- Kod: `src/v3_{data,eval,train,clip,ensemble,kontrol,bootstrap,ozet,baseline}.py`.
