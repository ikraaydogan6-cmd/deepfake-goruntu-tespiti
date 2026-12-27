# Kilitli son test sonucu

Plan testten önce sabitlendi: `kilitli_sabitleme.md` (json SHA-256: `6590a218ece4f26d2ad191e52e2351798dfaba99cd2158b859714118e3cde9e7`). 51 eşleştirilmiş çift, eşik 0,5, köşeli parantezde %95 güven aralığı.

## Ana sonuç

| Model | Gerçek doğru | Yapay yakalama | Dengeli doğruluk | AUC |
|---|---|---|---|---|
| ResNet-18 + rastgele küçültme (9 parça) | 9/51 [%9.6–%30.3] | 51/51 [%93.0–%100.0] | %58.8 [%53.9–%64.7] | 0.931 [0.882–0.971] |

## Önceden ilan edilmiş ikincil analiz (model seçimini değiştirmez)

| Model | Gerçek doğru | Yapay yakalama | Dengeli doğruluk | AUC |
|---|---|---|---|---|
| CIFAKE ResNet-18 (+renk) | 14/51 [%17.1–%40.9] | 31/51 [%47.1–%73.0] | %44.1 [%36.3–%52.0] | 0.459 [0.375–0.544] |
| CLIP ViT-B/16 linear probe | 19/51 [%25.3–%51.0] | 44/51 [%74.3–%93.2] | %61.8 [%53.9–%69.6] | 0.694 [0.606–0.779] |

Dengeli doğruluk farkı (ana model − ikincil model), puan:

- CIFAKE ResNet-18 (+renk): +14.7 [+4.9 … +24.5]
- CLIP ViT-B/16 linear probe: -2.9 [-11.8 … +6.9]

## Tanımlayıcı dökümler (doğru/toplam; küçük gruplar, sonuç çıkarmak için değil)

| Model | Gerçek: Apple iPhone 15 | Gerçek: Xiaomi 23117RA68G | Gerçek: Xiaomi Redmi Note 13 Pro | Gemini: inputTo var | Gemini: inputTo yok |
|---|---|---|---|---|---|
| ResNet-18 + rastgele küçültme (9 parça) | 2/14 | 1/8 | 6/29 | 22/22 | 29/29 |
| CIFAKE ResNet-18 (+renk) | 6/14 | 1/8 | 7/29 | 14/22 | 17/29 |
| CLIP ViT-B/16 linear probe | 5/14 | 2/8 | 12/29 | 18/22 | 26/29 |

Gerçek/yapay oranlarında Wilson, dengeli doğruluk, AUC ve farklarda çiftlerin birlikte örneklendiği bootstrap (10.000 tekrar, yüzdelik) aralığı kullanıldı. Aynı telefonlardan ve kişilerden gelen fotoğraflar birbirinden bağımsız olmayabilir; aralıklar belirsizliği olduğundan az gösterebilir. En az 2 telefon modeli ve tek üretici (Gemini) vardır; sonuç genellenemez.
