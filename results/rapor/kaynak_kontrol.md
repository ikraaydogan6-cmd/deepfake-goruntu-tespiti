# Kaynakça doğrulaması (2026-12-06)

Yöntem: `src/v4_kaynak_kontrol.py`.

- **DOI'li kaynaklar:** `api.crossref.org/works/<DOI>` ile sorgulandı.
- **DOI'siz bildiriler:** Crossref bibliyografik aramayla bulundu.
- **arXiv kaynakları:** `export.arxiv.org/api/query` ile sorgulandı.
- **PMLR bildirileri:** proceedings.mlr.press sayfasından doğrulandı.
- **Veri setleri ve sayfalar:** HTTP durum kodu ya da Hugging Face API ile kontrol edildi.
- **GenImage'in yayın yeri:** OpenReview'dan doğrulandı.

Ham yanıtlar `results/rapor/kaynak_kontrol/` klasöründe. Kaynak [6]'nın Crossref yanıtı ayrıca `results/rapor/kaynak6_crossref.json` olarak kaydedildi (12.196 bayt, HTTP 200).

| No | Kontrol | Sonuç | Raporda yapılan değişiklik |
|---|---|---|---|
| 1 | Crossref DOI | Başlık, 7 yazar, c. 2, s. 11, ss. 665–673, 2020 eşleşiyor | yok |
| 2 | Crossref arama | DOI 10.1109/CVPR42600.2020.00872 bulundu. Crossref sayfaları 8692–8701; raporda 8695–8704 yazıyordu (CVF açık erişim sürümünün sayfaları) | Sayfalar Crossref'e göre düzeltildi, DOI eklendi |
| 3 | Crossref arama | ss. 24480–24489, 2023 eşleşiyor; DOI 10.1109/CVPR52729.2023.02345 | DOI eklendi |
| 4 | arXiv + OpenReview | Başlık ve ilk yazar (Mingjian Zhu) eşleşiyor. Yayın yeri: "NeurIPS 2023 Datasets and Benchmarks Poster" | yok |
| 5 | arXiv | Başlık ve 4 yazar eşleşiyor, 2024 | yok |
| 6 | Crossref DOI + arXiv | Yanıtta açıkça yazıyor: Annual Review of Vision Science, cilt 7, sayı 1, sayfa 571–604, 2021; 4 yazar eşleşiyor. arXiv:2102.09000 aynı başlık ve yazarlar | Cilt ve sayfa kaldı; sayı (s. 1) eklendi |
| 7 | arXiv | Başlık, 2 yazar, 2025 eşleşiyor | yok |
| 8 | Crossref DOI | IEEE Access c. 12, ss. 15642–15650, 2024; 2 yazar eşleşiyor | yok |
| 9 | Kaggle URL | HTTP 200 | yok |
| 10 | Kaggle URL | HTTP 200 | yok |
| 11 | arXiv | Başlık ve ilk yazar (Livernoche) eşleşiyor, 2025 | yok |
| 12 | HF API | ComplexDataLab/OpenFake var; lisans cc-by-nc-4.0 | yok |
| 13 | Kaggle URL | HTTP 200 | yok |
| 14 | arXiv + HF API | Başlık ve ilk yazar (Rajarshi Roy) eşleşiyor, 2026; HF veri seti var | yok |
| 15 | PMLR sayfası | ICML, PMLR 97, ss. 6105–6114 eşleşiyor (Crossref'te kaydı yok) | yok |
| 16 | Crossref arama | ss. 770–778, 2016; DOI 10.1109/CVPR.2016.90 | DOI eklendi |
| 17 | arXiv | Başlık ve 3 yazar eşleşiyor, 2021 | yok |
| 18 | PMLR sayfası | ICML, PMLR 139, ss. 8748–8763 eşleşiyor (Crossref aramasında çıkmadı) | yok |
| 19 | Crossref arama | ICCV 2017, ss. 618–626; DOI 10.1109/ICCV.2017.74 | DOI eklendi |
| 20 | URL | c2pa.org/specifications yalnızca yönlendirme yapıyor. Asıl sayfa spec.c2pa.org: "C2PA Implementation Guidance" 2.2 içinde parentOf, componentOf ve inputTo geçiyor | Sürüm (2.2), adres ve erişim tarihi eklendi |
| 21 | Crossref DOI | ACM TOG c. 35, s. 6, ss. 1–12, 2016; 8 yazar eşleşiyor | yok |
| 22 | arXiv | Başlık ve ilk 3 yazar eşleşiyor, 2023 | yok |

Semantic Scholar ve dblp otomatik istekleri reddetti (429 ve bot kontrolü). Bu yüzden onların yerine OpenReview ve PMLR kullanıldı.
