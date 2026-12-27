# Demo modeli önerisi (yalnızca OpenFake val)

Kural eğitimden önce yazıldı: `protokol_son_deneme.md`. Telefon, GenImage ve OpenFake test kullanılmadı.

n = 1414; kısa kenara göre (64 px) eşleştirilmiş alt küme n = 328. Eşik 0,5.

| Ölçü | CLIP ViT-B/16 linear probe | ResNet-18 + rastgele küçültme |
|---|---|---|
| **Dengeli doğruluk (ana)** | %85.7 | %90.9 |
| Gerçek doğru | %88.9 | %90.8 |
| Yapay yakalama | %82.6 | %90.9 |
| AUC | 0.937 | 0.968 |
| Log kaybı (düşük iyi) | 0.329 | 0.289 |
| Boyutu eşli dengeli doğruluk (denetim) | %87.2 | %90.5 |
| Boyutu eşli AUC | 0.945 | 0.977 |
| Puan–kısa kenar Spearman, gerçekler | 0.281 | 0.352 |
| Puan–kısa kenar Spearman, yapaylar | 0.105 | -0.135 |

Fark (yeni − CLIP), tüm val: +5.1 puan (%95 GA +3.1 … +7.2)

Fark (yeni − CLIP), boyutu eşli alt küme: +3.4 puan (%95 GA -0.9 … +7.9)

**Öneri: ResNet-18 + rastgele küçültme** (1. madde: val farkının güven aralığı 0'ı içermiyor).

Not: val, en iyi epoch'u (ResNet) ve C değerini (CLIP) seçmek için de kullanıldı; sayılar biraz iyimser olabilir. 64 px'lik eşleştirme boyut ipucunu tam gidermez. Val, eğitimle aynı kaynaktandır; bu öneri gerçek dünya başarısını kanıtlamaz.
