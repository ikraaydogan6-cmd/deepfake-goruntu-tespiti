# Devam notu: 11 Aralık 2026, 13:45 (bilgisayar yeniden başlatılıyor)

## Nerede kaldı

- **Çalışan aday:** `v5_b8_ema_w_s2`, yani tohum 2. Sabah devam hatası yüzünden 08:22'de baştan başlatıldı.
- **Kontrol noktası:** `results/models/v5_v5_b8_ema_w_s2_last.pt`; epoch 5, adım 200 / 373. Kayıt kontrol edildi.
  - Biten epoch'lar: 1–4.
  - Şimdiye kadarki en iyi epoch: 4 (ana 0,9152).
- **Açılışta:** Epoch 5'in 201. adımından, **düzeltilmiş** devam koduyla sürer. Logda "devam: epoch 5, adım 200 (veri üreteci yeniden tohumlandı)" satırı görünmeli.
  - Epoch 5'in kalan 173 adımı yeni bir karıştırmayla yapılır. Bazı örnekler bu epoch'ta iki kez görülür, bazıları hiç görülmez.
  - Bu küçük ve yansız bir farktır, `denemeler_v5.md` dosyasına yazıldı.
- **Durdurma:** Süreçler epoch 5'in değerlendirmesi sırasında kapatıldı. Kontrol noktası atomik yazıldığı için bozulma riski yok.
  - DURAKLAT dosyası yok.
  - Başlangıç kısayolu yerinde.

## Açılınca kontrol et

1. Kuyruğun tek kopya çalıştığını doğrula.
2. Devam satırını gör.
3. İzlemeyi (Monitor) yeniden kur.
4. **Değerlendirme süresine bak:**
   - Bugün epoch sonu değerlendirmesi ~66 dk sürdü; önceki bütün adaylarda ~19 dk sürüyordu.
   - GPU değerlendirme sırasında çoğunlukla boş bekliyordu (%0 kullanım, 210 MHz), yani veri okuma ve çözme darboğaz.
   - Yavaşlama sabahki kuru çalıştırmadan (RAM dolması, sayfa dosyası 29 GB) sonra başladı.
   - Yeniden başlatmanın bunu düzeltmesi bekleniyor. Düzelmezse nedeni araştır.
5. `BENDEN_ISTENENLER.md`: madde 1 (bildirim denemesi) yanıt bekliyor; madde 2 yeniden başlatma.

## Biten adaylar (kalibrasyon ana ölçütü)

| aday | ana | hedef marjı | not |
|---|---|---|---|
| v4A_referans | 0,911 | −0,023 | karşılaştırma |
| v5_base | 0,898 | −0,051 | |
| v5_b8 | 0,916 | −0,013 | |
| v5_b8_ema | 0,924 | −0,001 | |
| v5_b8_ema_w | 0,926 | +0,0003 | aday 1–4'ün en iyisi |
| v5_b8_ema_w_s1 | 0,927 | +0,005 | tohum 1 |

## Kalanlar

1. `v5_b8_ema_w_s2`: epoch 5'in kalanı ve 6–8.
2. Topluluk E3.
3. `v5_b8_ema_w_nolr` (ablasyon).
4. 336 bellek denemesi, ardından `v5_b8_ema_w_r336`. Kodu hazır ve kuru çalıştırıldı.
5. Seçim: `v5_kural.json`.

## Kilitli test 4

- **Gerçekler:** 117 gerçek fotoğraf sabitlendi.
- **İstek planı:** `protokol_v5_ek2.md` (hash'li).
- **Yapay görseller:** Kullanıcı `data/raw/kilitli4/yapay/gemini` ve `.../chatgpt` klasörlerine koyacak. "Görseller hazır" denince envanteri çıkar, sorunluları bildir, `sabitle --ek` çalıştır.
- **Model ne zaman çalışır:** Yalnızca seçimden ve ek3'ten sonra, bir kez.
