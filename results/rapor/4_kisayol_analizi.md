# Kısayol analizi özeti

**Kısayol nedir?** Modelin "yapay zekâ izini" öğrenmek yerine, eğitim verisinde sınıfla tesadüfen ilişkili kolay bir
ipucunu (ör. görsel boyutu) kullanmasıdır. Böyle bir model aynı kaynaktan testte başarılı görünür, başka kaynakta bozulabilir.

**Kısa sonuç:** OpenFake'te **boyut ipucu çok güçlüdür**. Parça-512 sonuçları **ölçekleme kısayoluyla büyük ölçüde uyumludur**,
ama bu **nedensel olarak kanıtlanmadı**. Sınıftan bağımsız küçültme gerçek telefon fotoğraflarındaki hatayı gidermedi.

## 1. CIFAKE: renk ve keskinlik
- **Renk (ölçüldü):** gri tonlamalı testte ResNet-18'in doğruluğu 4,8 puan düştü; renk artırmayla eğitilen modelde düşüş
  0,9 puan oldu. Yani ilk model renk bilgisine daha duyarlıydı. Bu, gerçek dünya sorununu çözmedi: renk artırmalı model
  CIFAKE testinde %98,3, kilitli testte %44,1 aldı.
- **"Net görsel = yapay" (hipotez):** hata örnekleri bununla uyumluydu, ayrı bir deneyle sınanmadı.

## 2. OpenFake: boyut ipucu (ölçüldü)
Görselin içeriğine **hiç bakmadan**, yalnızca boyut bilgisiyle OpenFake val'de sınıf tahmini:

| Kullanılan bilgi | Dengeli doğruluk | AUC |
|---|---|---|
| Yalnızca kısa kenar | %97,4 | 0,990 |
| Genişlik + yükseklik + oran | **%99,4** | **0,998** |
| 64 px kısa kenar gruplarıyla eşleştirildikten sonra, bütün boyut bilgileri | %97,6 | 0,990 |

- Eğitimde kısa kenar ortancası gerçeklerde 540, yapaylarda 768 pikseldi.
- Kısa kenarı 256 px'ten küçük görseller baştan çıkarılmıştı, çünkü neredeyse yalnızca gerçek sınıftaydı. Bu, boyut ipucunu gidermedi.
- Birebir boyut eşleştirmesinde yalnızca 140 eğitim ve 12 val görseli kaldı; eğitim için pratik değildi.
- **Sınır:** bu sonuç ipucunun **veride olduğunu** gösterir; modellerin onu kullandığını tek başına kanıtlamaz.
- Bulgunun önemi: JPEG raporunda ilk olarak sıkıştırmaya odaklanılmıştı; boyut farkının risk oluşturduğunu proje sahibi fark etti.

## 3. Parça-512: boyut ipucu ölçekleme izine dönüşmüş olabilir
Bütün görsellerin kısa kenarı 512 yapıldığında eğitimdeki gerçeklerin **%44,3'ü**, yapayların yalnızca **%4,3'ü büyütüldü**.
Olası kısayol: "büyütülmüş = gerçek, küçültülmüş = yapay". Yapay görselleri yakalama oranları:

| Üretici | 512'ye getirme ölçeği | Parça-512 | Rastgele küçültme † |
|---|---|---|---|
| BigGAN | 4× büyütme | %2,0 | %60,6 |
| VQDM | 2× büyütme | %9,6 | %58,6 |
| ADM | 2× büyütme | %13,4 | %58,5 |
| Glide | 2× büyütme | %50,8 | %67,2 |
| wukong | 1× | %83,3 | %89,2 |
| SD 1.5 | 1× | %93,0 | %95,0 |
| Midjourney | 0,5× küçültme | %89,9 | %90,2 |
| DALL·E 3 (telefon seti) | çoğu ~1,9× büyütme | 0/25 | 11/25 |
| Gemini (telefon seti) | 0,29× küçültme | 23/23 | 23/23 |
| *Gerçekleri doğru bilme, GenImage* | çoğunlukla ~1,06× büyütme | %55,2 | %41,2 |
| *Gerçekleri doğru bilme, telefon seti* | 0,17× küçültme | 16/54 | 12/54 |

Ölçek sütunu yalnızca Parça-512 için geçerlidir. † Test sonuçlarını gördükten sonra yapılan deneme; sonuçları keşif amaçlıdır.

- **Uyumlu:** büyütülen BigGAN, VQDM, ADM ve DALL·E 3 görselleri çok az yakalandı; büyütülmeyenler çok yakalandı.
  Güçlü biçimde küçültülen gerçek telefon fotoğraflarının çoğuna "yapay" dendi.
- **Tam uymayan:** Glide de 2× büyütüldü, ama %50,8 oranında yakalandı.
- **Kanıt değil:** üretici, içerik ve sıkıştırma da birlikte değişiyor.

## 4. Ölçeği değiştirme denemesi (yalnızca OpenFake val)
Aynı 800 val görseli (400 gerçek + 400 yapay, kısa kenar ≥ 336 px) farklı ölçeklerde, **eğitimi tamamlanmamış** (7/10 epoch)
orijinal çözünürlüklü parça modeline verildi:

| Ölçek | AUC | Gerçek doğru | Yapay yakalama |
|---|---|---|---|
| Orijinal | 0,985 | %90,0 | %95,5 |
| Kısa kenar 512 | 0,966 | %87,2 | %91,0 |
| 0,67× | 0,961 | %84,2 | %91,8 |

Ölçek değişince sonuç bir miktar kötüleşti, ama AUC 0,96'nın üzerinde kaldı. Yani model ölçekten etkileniyor; bu sonuç modelin yalnızca
ölçeğe baktığını desteklemiyor. **Sınırlar:** bu val verisi modelin en iyi epoch'unu seçmek için de kullanıldı; deneme Parça-512 veya
seçilen modelle yapılmadı. Sayılar geçici bir betiğin çalışma kaydındandır, `results/v2` içinde ayrı sonuç dosyası yoktur.

## 5. Sınıftan bağımsız rastgele küçültme (seçilen model) †
- **Yöntem:** iki sınıfa da aynı aralıktan (0,5–1,0) rastgele küçültme uygulandı; eğitimde büyütme ve dolgu yapılmadı.
- **Parça-512'ye göre:** BigGAN, VQDM ve ADM'de yakalama arttı, ama GenImage gerçeklerini doğru bilme %55,2 →
  %41,2 oldu. Bu üç üreticide AUC 0,51–0,54'te kaldı: model onları gerçeklerden hâlâ ayıramıyor.
  Artışta modelin daha sık "yapay" demesinin de payı var.
- **Boyutla ilişki sıfır değil:** val'de puan ile kısa kenarın sınıf içi Spearman ilişkisi gerçeklerde
  0,35, yapaylarda -0,13
  (CLIP: 0,28 ve 0,11). İçerik farkından da gelebilir.
- **Tek neden ayrılamaz:** küçültmeyle birlikte eğitim verisi (sınıf başına 5.665 → 4.053) ve testteki kesim de değişti.

## 6. Kilitli test neyi gösterdi?
Seçilen model Gemini görsellerinin 51/51'ini, gerçek fotoğrafların yalnızca 9/51'ini doğru bildi
(dengeli doğruluk %58,8, AUC 0,931). Puan sıralaması iyi, ama gerçeklerin çoğu da sabit 0,5 eşiğini aştı.
- Bu sonuç bir **genelleme sorunu** gösterir; nedeninin boyut veya ölçek kısayolu olduğunu **kanıtlamaz**.
- Kilitli sette boyut ve sıkıştırma sınıfla ilişkilidir (gerçekler yaklaşık 9–24 MP, iPhone'lar HEIC → JPEG; Gemini 4,3 MP).
  Bu yüzden yüksek AUC de modelin yapay zekâ izini tanıdığını tek başına kanıtlamaz.

## Ne biliyoruz, ne bilmiyoruz?
| İddia | Durum |
|---|---|
| OpenFake'te sınıf, görsele bakmadan boyuttan neredeyse tamamen tahmin edilebiliyor | **Ölçüldü** (%99,4) |
| 512'ye getirme iki sınıfı farklı oranda büyüttü | **Ölçüldü** (%44,3 ve %4,3) |
| Yarım parça modeli ölçek değişiminden etkileniyor | **Ölçüldü** (sınırlı deneme, bölüm 4) |
| Parça-512, "büyütülmüş = gerçek" kısayolunu kullandı | **Uyumlu, kanıtlanmadı** (Glide tam uymuyor) |
| Sınıftan bağımsız küçültme bütün kısayolları giderdi | **Gösterilmedi** |
| Kilitli testteki hatanın nedeni boyut veya ölçek kısayolu | **Bilinmiyor** |

Nedeni ayırmak için her boyutta iki sınıfı da içeren, farklı kaynaklardan dengeli veri ve aynı görselde yalnızca tek bir
etkeni değiştiren deneyler gerekir. Bu aşamada yeni eğitim yapılmadı; bu, gelecek çalışma önerisidir.

Kaynaklar: `results/v2/boyut_yanlilik.md`, `jpeg_yanlilik.md`, `gercek_dunya.md`, `model_secimi.md`, `kilitli_sonuc.md`
ve `results/karsilastirma.md`. AUC 0,51–0,54 değerleri README'de ("Son deneme") kayıtlıdır.
