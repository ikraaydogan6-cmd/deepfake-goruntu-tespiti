# v4 model seçimi (yalnızca kalibrasyon)

| model | ana ölçüt (çapraz katlı dengeli doğruluk) | eşik | AUC | boyut kontrolü |
|---|---|---|---|---|
| v4_l14_l4 | 0.941 | 0.081 | 0.992 | geçti |
| v4_l14_l4_tel2 | 0.924 | 0.212 | 0.986 | bakılmadı |
| mevcut clipft_l14_l4 (karşılaştırma; iyimser) | 0.903 | 0.278 | 0.960 | – |

**Seçilen: v4_l14_l4**; eşik 0.081, bantlar 0.126 / 0.164


