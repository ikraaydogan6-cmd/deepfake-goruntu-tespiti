# Rapor dosyaları

| Dosya | İçerik |
|---|---|
| `1_deney_ozeti.md` | CIFAKE'ten kilitli teste kadar tüm deneylerin özet tablosu |
| `1_deney_ozeti.csv` | Ana tablonun Excel sürümü |
| `2_kilitli_test_sonucu.png` | Kilitli test: doğru/toplam ve dengeli doğruluk grafiği |
| `3_kilitli_puan_dagilimi.png` | Kilitli test: gerçek ve Gemini puanlarının dağılımı |
| `4_kisayol_analizi.md` | Kısayol analizinin özeti; ölçülenler ve kanıtlanmayanlar |
| `5_genimage_ureticiler.png` | GenImage'de üretici başına sonuçlar (Word raporundaki okunaklı sürüm) |
| `Proje_Raporu.docx` | Proje raporu (Word); bu komutla üretilmez ve üzerine yazılmaz |

Word raporu dışındakilerin hepsi `python -m src.report` ile kayıtlı sonuçlardan üretilir; hiçbir model çalıştırılmaz.

## Grafik altı yazıları

**Kilitli test sonucu.** 51 gerçek telefon fotoğrafı ve 51 eşleştirilmiş Gemini görseli; sabit 0,5 eşiği, bir kez çalıştırıldı.
Ana model (ResNet-18 + rastgele küçültme) Gemini görsellerinin 51/51'ini, gerçek fotoğrafların 9/51'ini doğru
bildi (dengeli doğruluk %58,8, AUC 0,931). CLIP ve CIFAKE önceden ilan edilmiş ikincil analizdir ve
model seçimini değiştirmez. Çizgiler %95 güven aralığıdır.

**Puan dağılımı.** Her nokta bir görseldir. Ana modelde ortanca yapay puanı gerçeklerde 0,60, Gemini görsellerinde
0,90. Gemini puanları genelde daha yüksek, ama gerçeklerin çoğu da 0,5 eşiğini aşıyor. Puanlar kesinlik oranı
değildir; eşik bu sete göre ayarlanmadı ve ayarlanmayacak.
