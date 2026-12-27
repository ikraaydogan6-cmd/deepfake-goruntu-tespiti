# Kilitli test 4: sonuç

- Zaman: 2026-12-13T00:18:36
- Protokol: `protokol_v5.md` §9 + `protokol_v5_ek1.md` + `protokol_v5_ek2.md` + `protokol_v5_ek3.md`. Tek seferlik çalıştırma.
- Set: 117 gerçek, 76 yapay.

## 1. Genel

| model | eşik | dengeli doğruluk [%95 bootstrap] | gerçek doğruluğu [Wilson] | yakalama [Wilson] | AUC [%95] | dengeli (telefon/üretici eşit) |
|---|---|---|---|---|---|---|
| v5 (v5_b8_ema_w_r336; birincil) | 0,180 | **0,688** [0,625, 0,751] | 101/117 = 0,863 [0,789, 0,914] | 39/76 = 0,513 [0,403, 0,622] | 0,783 [0,718, 0,839] | 0,633 |
| v4 A (v4_l14_l4) | 0,081 | **0,698** [0,635, 0,757] | 94/117 = 0,803 [0,722, 0,865] | 45/76 = 0,592 [0,480, 0,696] | 0,749 [0,681, 0,815] | 0,578 |

## 2. Hedefler (önceden yazıldı)

| model | H1: gerçek doğruluğu ≥ 0,90 | H2: yakalama ≥ 0,85 |
|---|---|---|
| v5 (v5_b8_ema_w_r336; birincil) | 0,863 (sağlanmadı) | 0,513 (sağlanmadı) |
| v4 A (v4_l14_l4) | 0,803 (sağlanmadı) | 0,592 (sağlanmadı) |

## 3. Bant dağılımı

- v5 (v5_b8_ema_w_r336; birincil): gercek: gercek 110, belirsiz 3, yapay 4; yapay: gercek 50, belirsiz 3, yapay 23
- v4 A (v4_l14_l4): gercek: gercek 102, belirsiz 4, yapay 11; yapay: gercek 39, belirsiz 10, yapay 27

## Telefon / üretici bazında

| grup | n | v5 (v5_b8_ema_w_r336; birincil) | v4 A (v4_l14_l4) |
|---|---|---|---|
| Apple iPhone 13 | 7 | gerçek 0,714 [0,359, 0,918] | gerçek 0,571 [0,250, 0,842] |
| ChatGPT | 6 |  yakalama 0,333 [0,097, 0,700] |  yakalama 0,167 [0,030, 0,564] |
| Gemini | 70 |  yakalama 0,529 [0,413, 0,641] |  yakalama 0,629 [0,511, 0,732] |
| Samsung Galaxy A15 | 39 | gerçek 0,872 [0,733, 0,944] | gerçek 0,821 [0,673, 0,910] |
| Samsung Galaxy S23 Ultra | 38 | gerçek 0,816 [0,666, 0,908] | gerçek 0,763 [0,608, 0,870] |
| Samsung Galaxy S24+ | 33 | gerçek 0,939 [0,804, 0,983] | gerçek 0,879 [0,727, 0,952] |

## Kişi / grup bazında

| grup | n | v5 (v5_b8_ema_w_r336; birincil) | v4 A (v4_l14_l4) |
|---|---|---|---|
| chatgpt | EXIF yok | 6 |  yakalama 0,333 [0,097, 0,700] |  yakalama 0,167 [0,030, 0,564] |
| gemini | EXIF yok | 70 |  yakalama 0,529 [0,413, 0,641] |  yakalama 0,629 [0,511, 0,732] |
| klasor_a | Apple iPhone 13 | 7 | gerçek 0,714 [0,359, 0,918] | gerçek 0,571 [0,250, 0,842] |
| klasor_a | Samsung Galaxy A15 | 39 | gerçek 0,872 [0,733, 0,944] | gerçek 0,821 [0,673, 0,910] |
| klasor_a | Samsung Galaxy S23 Ultra | 38 | gerçek 0,816 [0,666, 0,908] | gerçek 0,763 [0,608, 0,870] |
| klasor_b | Samsung Galaxy S24+ | 33 | gerçek 0,939 [0,804, 0,983] | gerçek 0,879 [0,727, 0,952] |

## Telefon modeli eğitimde görüldü mü bazında

| grup | n | v5 (v5_b8_ema_w_r336; birincil) | v4 A (v4_l14_l4) |
|---|---|---|---|
| eğitimde görülmüş | 39 | gerçek 0,872 [0,733, 0,944] | gerçek 0,821 [0,673, 0,910] |
| görülmemiş | 78 | gerçek 0,859 [0,765, 0,919] | gerçek 0,795 [0,692, 0,870] |
| yapay | 76 |  yakalama 0,513 [0,403, 0,622] |  yakalama 0,592 [0,480, 0,696] |

## Görsel oranı (dosya boyutlarından) bazında

| grup | n | v5 (v5_b8_ema_w_r336; birincil) | v4 A (v4_l14_l4) |
|---|---|---|---|
| dikey 3:4 | 113 | gerçek 0,868 [0,767, 0,929] yakalama 0,444 [0,309, 0,588] | gerçek 0,794 [0,684, 0,873] yakalama 0,578 [0,433, 0,710] |
| dikey 9:16 | 60 | gerçek 0,838 [0,689, 0,923] yakalama 0,609 [0,408, 0,778] | gerçek 0,811 [0,658, 0,905] yakalama 0,609 [0,408, 0,778] |
| yatay 16:9 | 1 | gerçek 1,000 [0,207, 1,000] | gerçek 0,000 [0,000, 0,793] |
| yatay 4:3 | 19 | gerçek 0,909 [0,623, 0,984] yakalama 0,625 [0,306, 0,863] | gerçek 0,909 [0,623, 0,984] yakalama 0,625 [0,306, 0,863] |

## Eşli karşılaştırma: v5 ile v4 A (aynı dosyalar)

- gercek: v5 doğru / v4 A yanlış 12, tersi 5; McNemar kesin p = 0.143; fark 0,060
- yapay: v5 doğru / v4 A yanlış 8, tersi 14; McNemar kesin p = 0.286; fark -0,079
- Dengeli doğruluk farkı (v5 − v4 A): -0,010 [-0,075, 0,060] (telefon/üretici içinde bootstrap)

Test sonucu görüldükten sonra model, eşik ve bantlar değiştirilmez (protokol_v5 §9.2).

![puan dağılımı](kilitli4_puan_dagilimi.png)
