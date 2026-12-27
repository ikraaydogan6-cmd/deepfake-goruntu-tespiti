"""Proje_Raporu.docx'e "12. Aşama 4" bölümünü ekler (Word COM kullanmaz; XML düzenler).

  python -m src.v4_rapor_word <girdi.docx> <cikti.docx> [--sayfalar s1,s2,...]
Rakamlar yalnızca results/v4 altındaki sonuç dosyalarından okunur.
"""
import argparse
import json
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from src.config import RESULTS
from src.v3_rapor_word import CAP, CAP_TABLE, H1, H2, IMG, LI, P, TABLE, TOC, para_with, pct, tr

R4 = RESULTS / "v4"
J = lambda n: json.load(open(R4 / n, encoding="utf-8"))
binlik = lambda n: f"{n:,}".replace(",", ".")

BIR = ["sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
ON = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]


def _son_kelime(sayi):
    """Sayı metninin (ör. '%72,9', '0,164', '258') okunuşundaki son kelime."""
    d = re.sub(r"[^\d,]", "", sayi).rstrip(",")
    d = d.split(",")[-1] if "," in d else d.replace(".", "")
    d = d.lstrip("0") or "0"
    if d[-1] != "0":
        return BIR[int(d[-1])]
    if len(d) >= 2 and d[-2] != "0":
        return ON[int(d[-2])]
    if len(d) >= 3 and d[-3] != "0":
        return "yüz"
    return "bin" if len(d) >= 4 else "sıfır"


def ek(sayi, tur):
    """Türkçe ek: tur = 'dir' (-dir/-tır), 'i' (iyelik), 'ine' (iyelik+yönelme), 'ini' (iyelik+belirtme)."""
    w = _son_kelime(sayi)
    v = [c for c in w if c in "aeıioöuü"][-1]
    sesli_son = w[-1] in "aeıioöuü"
    d4 = {"a": "ı", "ı": "ı", "e": "i", "i": "i", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}[v]
    d2 = "a" if v in "aıou" else "e"
    if tur == "dir":
        return "'" + ("t" if w[-1] in "çfhkpsşt" else "d") + d4 + "r"
    pos = ("s" if sesli_son else "") + d4
    if tur == "i":
        return "'" + pos
    if tur == "ine":
        return "'" + pos + "n" + d2
    if tur == "ini":
        return "'" + pos + "n" + d4
    raise ValueError(tur)


def S(sayi, tur):
    return sayi + ek(sayi, tur)


def section(rid):
    oz, sec, k3 = J("bolme_ozeti.json"), J("secim.json"), J("kilitli3_sonuc.json")
    boy, cak = J("boyut_dagilimi.json"), J("cakisma_kontrolu.json")
    A, B = J("deneme_v4_l14_l4.json"), J("deneme_v4_l14_l4_tel2.json")
    M = J("deneme_mevcut_clipft_l14_l4.json")
    kur = J("v4_kural.json")
    bg = oz["bolme_grup"]
    n = lambda *ks: sum(bg.get(k, 0) for k in ks)
    G = k3["genel"]
    KA, K2, K4, KB = "A (v4_l14_l4)", "mevcut, eşik 0,202", "mevcut, ek4 (0,455; 0,33/0,56)", "B (v4_l14_l4_tel2; betimleyici)"
    es = k3["eslesik"]
    eAM, eAM4, eAB = es[f"{KA} vs {K2}"], es[f"{KA} vs {K4}"], es[f"{KA} vs {KB}"]
    ci = lambda w: f"[{tr(w[0])}; {tr(w[1])}]"
    X = []
    X.append(H1("12. Aşama 4: İnternet Verisiyle Yeniden Eğitim ve Kilitli Test 3", "_Toc15", 15))
    X.append(P("Bu bölüm, 3. aşamadan sonra yürütülen yeniden eğitim aşamasını ve kilitli test 3'ün sonuçlarını kapsar. "
               "Bölüm 1–11'deki sonuçlar değiştirilmemiştir; kilitli test 2'nin resmi sonucu (eşik 0,202, dengeli doğruluk "
               "%56,7) geçerliliğini korur. Aşamanın planı (veri bölmesi, kalibrasyon ölçütü, adaylar, seçim kuralı ve kilitli "
               "test 3'ün değerlendirme planı) eğitimden önce protokol_v4 olarak, B modelinin betimleyici olarak eklenmesi ise "
               "kilitli test 3'ten önce ek 1 olarak SHA-256 özetleriyle kaydedilmiştir."))
    X.append(H2("12.1. Amaç"))
    X.append(P("Kilitli test 2'de model görselleri büyük ölçüde doğru sıralamış (AUC 0,937), ancak kalibrasyonda seçilen eşik "
               "yeni telefonlara taşınmamıştı. 3. aşamanın kalibrasyon setinde gerçek fotoğrafların çoğu eğitimdeki HDR+ "
               "veri kümesiyle aynı kaynaktandı. Bu aşamanın amacı, modeli ve eşiği çok sayıda farklı telefonla eğitip "
               "seçmek ve eşiği yalnızca **eğitimde görülmemiş telefonlar** ile **eğitimde görülmemiş üreticiler** üzerinde "
               "belirlemektir. Model ailesi ve eğitim tarifi değiştirilmemiş, yalnızca veri ve değerlendirme düzeni "
               "yenilenmiştir."))
    X.append(H2("12.2. Veri setleri"))
    X.append(P("3. aşamanın verisine (OpenFake, HDR+, Galaxy A17 ve telefon seti) aşağıdaki internet veri setleri "
               "eklenmiştir. Diskte yer sınırlı olduğundan her setten dengeli alt kümeler, sabit tohumla ve içeriğe bakılmadan "
               "seçilmiştir. Kimin hazırladığı belli olmayan küçük Hugging Face setleri eğitime alınmamıştır."))
    X.append(CAP_TABLE(11, "Aşama 4'te eklenen veri setleri (sayılar kopya kontrolünden sonra manifestteki satırlardır)"))
    X.append(TABLE(
        ["Veri seti", "Lisans", "Alınan", "Eğitim", "Kalibrasyon"],
        [["VISION [23]: 35 cihaz (2013–2016)", "CC BY-SA 4.0",
          "Cihaz başına 30 özgün + 15 WhatsApp + 15 Facebook sürümü", str(n("train | vision")),
          f"{n('cal | vision_cal')} özgün + {n('cal | vision_cal_wa')} WA + {n('cal | vision_cal_fb')} FB"],
         ["Community Forensics, ticari alt küme [24]", "CC BY 4.0", "11 ticari üretici × 300",
          str(sum(v for k, v in bg.items() if k.startswith("train | cf_"))), "–"],
         ["MLLM görsel tespiti seti [25]: FLUX.2, GPT Image 2, Nano Banana 2, Qwen Image 2.1", "Apache-2.0",
          "Yalnızca yapaylar, 2.400",
          str(sum(v for k, v in bg.items() if k.startswith("train | mllm_"))),
          str(sum(v for k, v in bg.items() if k.startswith("cal | mllm_")))],
         ["Wikimedia Commons [26]: “Taken with …” telefon kategorileri (2018+)", "Dosya başına CC0 / CC BY / CC BY-SA",
          "313 (indirme hızı sınırı nedeniyle veri dondurulduğu anda inenler)", str(n("train | wiki_phone")),
          str(n("cal | wiki_phone_cal"))]],
        [2600, 1250, 2420, 1000, 1800]))
    X.append(P("MLLM setinin gerçek görselleri ortalama 0,1 MB'lık küçük JPEG'ler, yapayları ise 1–2,4 MB'lık PNG'lerdir. Bu "
               "fark sınıfla ilişkili bir boyut ve biçim kısayolu oluşturacağından setten yalnızca yapaylar alınmıştır. "
               "VISION'ın WhatsApp ve Facebook sürümleri eğitime alınmamıştır: yapaylarda karşılıkları olmadığından "
               "“sosyal medya izi = gerçek” kısayoluna yol açabilirlerdi. Bu sürümler yalnızca kalibrasyonda ayrı alt grup "
               "olarak ölçülmüştür."))
    X.append(H2("12.3. Cihaz ve üretici bölmesi"))
    X.append(P("Gerçek fotoğraflar telefon **modeline** göre bölünmüştür. VISION'da model adının SHA-256 özetine göre "
               "yaklaşık %37'si, Wikimedia'da cihaz özetine göre yaklaşık %25'i kalibrasyona ayrılmış; HDR+'ta Nexus 5 ve 5X "
               "kalibrasyonda, diğer cihazlar eğitimde kalmıştır. Galaxy A17 fotoğrafları yalnızca kalibrasyondadır. Sonuçta "
               f"eğitimde {len(oz['cihazlar']['train'])}, kalibrasyonda {len(oz['cihazlar']['cal'])} cihaz bulunmakta ve iki "
               "taraf arasında ortak cihaz bulunmamaktadır. Kilitli testlerdeki ve arkadaş setindeki telefon modelleri "
               "(iPhone 15 ve 17, Redmi Note 8, 12S ve 13 Pro ile dört Xiaomi model kodu) hem eğitimden hem kalibrasyondan "
               "çıkarılmıştır."))
    X.append(P("Yapay tarafta eğitimde OpenFake, Community Forensics'in 11 ticari üreticisi ve MLLM setinin Nano Banana 2 ile "
               "GPT Image 2 görsellerinin iki kategorisi bulunur. Kalibrasyondaki yapaylar üç eşit ağırlıklı gruptur: "
               "(i) eğitimde görülmemiş üreticiler (OpenFake'in Hugging Face kalibrasyon üreticileri, Qwen Image 2.1 ve "
               "FLUX.2), (ii) güncel aile (telefon setindeki Gemini/ChatGPT görselleri, GPT Image 2 ve Nano Banana 2'nin "
               "görülmemiş kategorisi, gpt-image-2 ve nano-banana-pro) ve (iii) OpenFake doğrulama yapayları. Gerçek tarafta "
               "dört kaynak (VISION, Wikimedia, Galaxy A17, HDR+) eşit, kaynak içinde her cihaz eşit ağırlıklıdır. HDR+ "
               "kalibrasyonu böylece tek başına belirleyici olmaz. Ana ölçüt, gerçeklerin cihaz yarılarına bölündüğü "
               "çapraz katlı dengeli doğruluktur: eşik bir yarıda seçilip öbür yarıda ölçülür."))
    X.append(H2("12.4. Kopya ve sızıntı kontrolleri"))
    X.append(P(f"Yeni indirilen {binlik(cak['yeni_dosya'])} dosya SHA-256 ile data/raw altındaki bütün dosyalarla, algısal özetle "
               "(dHash/pHash, ≤ 6 bit) kilitli test 1, kilitli test 2 ve arkadaş setiyle, ayrıca kendi içinde karşılaştırılmıştır. "
               "Kilitli setlerle birebir aynı dosya bulunmamıştır. Kilitli test 1'deki tek bir Gemini görseline yalnızca dHash "
               f"ile yakın düşen {len(cak['kilitli_algisal_cakisma'])} dosyanın pHash uzaklığı 26–34'tür; gerçek kopya "
               "olmadıkları hâlde kural gereği çıkarılmışlardır. Community Forensics içindeki "
               f"{len(cak['sha_eslesme'])} birebir kopya ile yeni setlerin kendi içindeki {len(cak['yeni_ici_algisal_cift'])} "
               f"algısal çiftin ikincisi de çıkarılmış; manifestten toplam {oz['haric_cihaz_satir']['(kopya/çakışma)']} satır "
               "düşmüştür."))
    X.append(P("Arkadaş setinde (kilitli test 3) aynı kontroller model çalıştırılmadan yapılmıştır. Drive klasöründeki 451 "
               "dosyanın 26'sı yapay görseldi; ancak bunların 21'i kilitli test 2'nin kendi Gemini görselleriyle birebir aynı, "
               "5'i ise kilitli test 2 sırasında inputTo kaydı nedeniyle silinip yeniden üretilen görsellerin eski "
               "sürümleriydi. Ayrıca 40 gerçek fotoğraf kilitli test 1 ile birebir aynıydı. Bu 66 dosya, ilgisiz içerik "
               "(ekran, kitap sayfası, çizim; 12), algısal kopya (9), WhatsApp (2), kamera EXIF'i olmayan dosya (6) ve Apple'ın "
               "yapay zekâ düzenleme izini (XMP compositeWithTrainedAlgorithmicMedia) taşıyan 2 fotoğrafla birlikte dışarıda "
               "bırakılmıştır. Kalan 354 gerçek fotoğraf SHA-256 ile sabitlenmiştir: iPhone 17 (246), Xiaomi 2312DRA50G / "
               "Redmi Note 13 Pro 5G (93) ve Redmi Note 8 (15). Set yeni yapay görsel içermediğinden kilitli test 3 yalnızca "
               "gerçek fotoğraflardan oluşur."))
    X.append(H2("12.5. Boyut kısayoluna karşı önlemler"))
    tg, ty = boy["train_gercek"], boy["train_yapay"]
    X.append(P("Eğitimden önce sınıfların özgün kısa kenar dağılımları karşılaştırılmıştır. Eğitimdeki gerçeklerin ortanca kısa "
               f"kenarı {tg['kisa_kenar_yuzdelik_5_25_50_75_95'][2]:.0f} piksel, yapayların "
               f"{ty['kisa_kenar_yuzdelik_5_25_50_75_95'][2]:.0f} pikseldir; ancak telefon gerçekleri (VISION, Wikimedia, "
               "HDR+) 1.500–3.000 piksel, yapaylar çoğunlukla 768–1.024 pikseldir. Gerçeklerin tamamı JPEG, yapayların "
               f"{S(pct(ty['uzanti'].get('.png', 0) / ty['n'], 0), 'i')} PNG'dir. “Büyük ve JPEG = gerçek” kısayoluna karşı, "
               "3. aşamadaki gibi sınıftan bağımsız önlemler kullanılmıştır: her görsel kısa kenarı en çok 768 piksel olacak "
               "biçimde küçültülüp JPEG 97 ile önbelleğe alınır; eğitimde kısa kenar U(336, 512) aralığında rastgele "
               "ölçeklenir ve JPEG 70–96 ile yeniden sıkıştırılır; kısa kenarı 512'nin altındaki görseller iki sınıftan da "
               "eğitime alınmaz. Seçilen modelin bu kısayolu kullanıp kullanmadığı boyut kontrolüyle ölçülmüştür (12.6)."))
    X.append(H2("12.6. Eğitim ve model seçimi"))
    X.append(P(f"İki aday önceden belirlenmiştir. A (v4_l14_l4), 3. aşamada seçilen tarifin aynısıdır: CLIP ViT-L/14'ün [18] son "
               f"4 bloğu ve sınıflandırma başı, 4 epoch, yığın 48, öğrenme oranı 3·10⁻⁵. B (v4_l14_l4_tel2) aynı tarifte "
               "eğitimdeki telefon gerçeklerini dengelemeden önce iki kez tekrarlar. Sınıflar dengelendikten sonra eğitim "
               f"{binlik(A['egitim_n'])} görselden oluşmuştur. Seçim kuralı: ana ölçütü en yüksek aday; fark 0,01'den küçükse A; "
               "seçilen aday ayrıca boyut kontrolünden geçmelidir."))
    rowsM = []
    for ad, d in (("A: v4_l14_l4 (seçilen)", A), ("B: v4_l14_l4_tel2", B), ("Mevcut: clipft_l14_l4 (iyimser)", M)):
        k = d["kalibrasyon"]
        g, y = k["gercek_kaynak_dogru"], k["yapay_grup_yakalama"]
        rowsM.append([ad, tr(k["ana"]), tr(k["auc_gercek_vs_yapay"]), tr(k["esik"]),
                      " / ".join(tr(g[s], 2) for s in ("vision", "wikimedia", "galaxy_a17", "hdrplus_cal")),
                      " / ".join(tr(y[s], 2) for s in ("gorulmemis", "guncel_aile", "openfake"))])
    X.append(CAP_TABLE(12, "Aşama 4 kalibrasyon sonuçları (eğitimde görülmemiş telefon ve üreticiler)"))
    X.append(TABLE(["Model", "Ana ölçüt", "AUC", "Eşik", "Gerçek doğruluğu: VISION / Wiki / Galaxy / HDR+",
                    "Yakalama: görülmemiş / güncel aile / OpenFake"], rowsM, [2150, 900, 750, 750, 2360, 2160], bold_rows=(0,)))
    bk = J("kontrol_boyut_v4_l14_l4.json")
    mx = max(v["ort_mutlak_fark"] for ad in ("galaxy_a17", "vision_cal") for v in bk[ad]["varyantlar"].values())
    X.append(P(f"A'nın ana ölçütü ({tr(sec['ana']['v4_l14_l4'])}) B'ninkinden ({tr(sec['ana']['v4_l14_l4_tel2'])}) yüksek "
               f"olduğundan A seçilmiştir. A, boyut kontrolünden geçmiştir: Galaxy A17 ve VISION kalibrasyon "
               "fotoğraflarının küçültülmüş ve yeniden sıkıştırılmış kopyalarında ortalama mutlak puan farkı en çok "
               f"{tr(mx)} olmuş, yanlış “yapay” oranı artmamıştır. Eşik {tr(kur['esik'])}, belirsiz bant "
               f"{tr(kur['bant_alt'])}–{S(tr(kur['bant_ust']), 'dir')}. En büyük kazanç güncel üreticilerde görülmüştür (yakalama "
               f"{tr(M['kalibrasyon']['yapay_grup_yakalama']['guncel_aile'], 2)} → "
               f"{tr(A['kalibrasyon']['yapay_grup_yakalama']['guncel_aile'], 2)}). Mevcut modelin değeri iyimserdir: bu "
               "kalibrasyonun bir kısmı onun 3. aşamadaki seçiminde kullanılmıştı. A'nın en iyi epoch'u 1'dir; eşiği düşük "
               "ve bandı dardır, yani gerçeklerin puanları sıfıra çok yakın toplanmaktadır. Bu durumun yeni telefonlarda "
               "risk taşıdığı test öncesinde not edilmiş ve B, ek 1 ile yalnızca betimleyici olarak teste eklenmiştir. "
               "Ayrıca A, ölçüte girmeyen OpenFake doğrulama gerçeklerinin (küçük web görselleri) yaklaşık yarısına "
               "“yapay” demektedir."))
    X.append(H2("12.7. Kilitli test 3 sonuçları"))
    X.append(P("Kilitli test 3, 354 gerçek fotoğraf üzerinde, üç model aynı çalıştırmada birer kez çalıştırılarak yapılmıştır. "
               "Çalıştırmadan önce protokol özetleri ve 354 dosyanın SHA-256 özeti doğrulanmış, ön işlemin kalibrasyonla aynı "
               "puanları verdiği 8 kalibrasyon görselinde denetlenmiştir (en büyük fark 0,006). Set yalnızca gerçek "
               "fotoğraflardan oluştuğu için ölçüt gerçek doğruluğudur; AUC ve dengeli doğruluk hesaplanamaz."))
    rows = []
    for k, lab in ((KA, "A, eşik 0,081 (birincil)"), (K2, "Mevcut, eşik 0,202 (kilitli test 2 kuralı)"),
                   (K4, "Mevcut, ek4 kuralı (0,455; bant 0,33/0,56)"), (KB, "B, eşik 0,212 (betimleyici)")):
        o = G[k]
        b = " / ".join(str(o["bant"][x]["n"]) for x in ("gercek", "belirsiz", "yapay")) if "bant" in o else "–"
        rows.append([lab, f"{o['dogru']}/354 = {tr(o['oran'])}", ci(o["wilson"]), b])
    X.append(CAP_TABLE(13, "Kilitli test 3: gerçek doğruluğu ve üç bant dağılımı (354 gerçek fotoğraf)"))
    X.append(TABLE(["Model ve kural", "Gerçek doğruluğu", "%95 Wilson aralığı", "Bant: gerçek / belirsiz / yapay"],
                   rows, [3470, 1900, 1800, 1900], bold_rows=(0,)))
    T = k3["telefon"]
    order = ["iPhone 17", "Redmi Note 13 Pro 5G (2312DRA50G)", "Redmi Note 8"]
    X.append(CAP_TABLE(14, "Kilitli test 3: telefon bazında gerçek doğruluğu (köşeli parantezde %95 Wilson aralığı)"))
    X.append(TABLE(["Telefon", "n", "A (0,081)", "Mevcut (0,202)", "Mevcut (0,455)", "B (0,212)"],
                   [[t, str(T[t][KA]["n"])] + [f"{tr(T[t][k]['oran'], 2)} {ci(T[t][k]['wilson'])}"
                                               for k in (KA, K2, K4, KB)] for t in order],
                   [2300, 500, 1570, 1570, 1560, 1570]))
    X.append(P(f"Birincil analizde A, 354 gerçek fotoğrafın {S(str(G[KA]['dogru']), 'ine')} ({pct(G[KA]['oran'])}) “gerçek” demiştir. "
               f"Bu oran mevcut modelin eski 0,202 eşiğindeki oranla aynı düzeydedir (fark {tr(eAM['fark'])}, McNemar kesin "
               f"p = {tr(eAM['mcnemar_kesin_p'], 2)}, telefon içi bootstrap aralığı {ci(eAM['fark_bootstrap_95'])}). Mevcut "
               f"modelin ek4 kuralı (0,455) gerçeklerin {S(pct(G[K4]['oran']), 'ine')} “gerçek” demiştir; A ile fark "
               f"{S(tr(eAM4['fark']), 'dir')} ({ci(eAM4['fark_bootstrap_95'])}). Betimleyici B'nin oranı {S(pct(G[KB]['oran']), 'dir')} "
               f"(A ile fark {tr(eAB['fark'])}, p = {tr(eAB['mcnemar_kesin_p'], 3)}). Üç bantla A, gerçeklerin "
               f"{S(pct(G[KA]['bant']['yapay']['oran']), 'ine')} “yapay”, {S(pct(G[KA]['bant']['belirsiz']['oran']), 'ine')} “belirsiz” "
               f"demiştir; ek4 kuralında bu oranlar {pct(G[K4]['bant']['yapay']['oran'])} ve "
               f"{S(pct(G[K4]['bant']['belirsiz']['oran']), 'dir')}. En düşük oranlar iPhone 17'de görülmüştür."))
    X.append(P("Bu sonuçlar iki biçimde okunmalıdır. Birincisi, yeni model kilitli test 2'deki çöküşü (52 gerçekten 7'si) "
               "tekrarlamamış, ancak eşik yeni telefonlara yine tam taşınmamıştır: kalibrasyonda telefon kaynaklarındaki "
               "gerçeklerin %1–10'una “yapay” diyen A, kilitli test 3'te %27'sine demiştir. İkincisi, set yapay görsel "
               "içermediğinden eşiği yüksek olan kurallar bu testte doğal olarak avantajlıdır; yapay görselleri yakalama "
               "oranı ölçülmemiştir. Kalibrasyonda mevcut modelin 0,455 eşiğindeki güncel aile yakalaması "
               f"{tr(M['kalibrasyon']['sabit_esiklerde']['0.455']['yapay']['guncel_aile'], 2)}, A'nın kendi eşiğindeki "
               f"{S(tr(A['kalibrasyon']['yapay_grup_yakalama']['guncel_aile'], 2), 'dir')}. Bu nedenle hangi kuralın genel olarak "
               "daha iyi olduğu bu testle belirlenemez. Önceden kaydedilen kural gereği test sonucuna göre hiçbir eşik veya "
               "model değiştirilmemiştir; demo, protokolde seçilen A modeline ve kuralına geçirilmiş, arayüzdeki uyarılar "
               "kilitli test 2 ve 3'ün gerçek rakamlarıyla güncellenmiştir."))
    X.append(IMG(rid, R4 / "kilitli3_puan_dagilimi.png", 112, "Kilitli test 3'teki 354 gerçek fotoğrafın üç modeldeki puan dağılımı"))
    X.append(CAP("Şekil", "Sekil", 12, "Kilitli test 3: 354 gerçek fotoğrafın puan dağılımı (logit ekseni; telefona göre "
                 "yığılmış). Dikey çizgiler tek eşikleri, gri alanlar belirsiz bantları gösterir."))
    X.append(H2("12.8. Sınırlılıklar"))
    for t in [
        "**Yalnızca gerçek:** Kilitli test 3'te yapay görsel yoktur; arkadaş setindeki yapayların hepsi kilitli test 2'nin "
        "kopyası çıkmıştır. Yakalama oranı ve iki sınıflı ölçütler bağımsız olarak ölçülememiştir.",
        "**Az sayıda telefon ve kişi:** Set 3 telefon modelinden ve büyük olasılıkla 2–3 kişiden gelir; iPhone 17 "
        "fotoğrafları setin yaklaşık %70'ini oluşturur. Fotoğraflar bağımsız olmadığından güven aralıkları belirsizliği "
        "olduğundan az gösterebilir; Redmi Note 8 sonucu yalnızca 15 fotoğrafa dayanır.",
        "**Kalibrasyon telefonları:** VISION cihazları 2013–2016 yıllarından, Wikimedia örneği küçüktür (313 dosya). "
        "Kalibrasyon güncel telefonların görüntü işleme zincirini tam temsil etmemiş olabilir; düşük eşiğin kilitli "
        "test 3'e taşınmaması bununla uyumludur.",
        "**Kalibrasyonun bağımsızlığı:** Mevcut modelin kalibrasyon sonucu iyimserdir; bu kalibrasyonun bir kısmı onun "
        "seçiminde kullanılmıştı.",
        "**Gelecek çalışmalar:** Güncel telefonlardan çok kişiden toplanmış gerçeklerle eşik belirlemek; kilitli test 3 "
        "için bağımsız yapay görseller toplamak; tek eşik yerine telefon zincirine dayanıklı bir puan kalibrasyonu "
        "denemek.",
    ]:
        X.append(LI(t))
    return "".join(X)


REFS = [
    "[23] D. Shullani, M. Fontani, M. Iuliani, O. Al Shaya ve A. Piva, “VISION: a video and image dataset for source "
    "identification,” EURASIP Journal on Information Security, c. 2017, makale no. 15, 2017. DOI: 10.1186/s13635-017-0067-2",
    "[24] J. Park ve A. Owens, “Community Forensics: Using thousands of generators to train fake image detectors,” "
    "IEEE/CVF CVPR, ss. 8245–8257, 2025. DOI: 10.1109/CVPR52734.2025.00772",
    "[25] Z. Zhang, Y. Yu, D. Guan, C. Tian, D. Zhang ve Q. Zhu, “A benchmark dataset for MLLM-generated image detection: "
    "GPT Image2 & Nano Banana2,” arXiv:2608.01258, 2026.",
    "[26] Wikimedia Commons, “Taken with …” kamera kategorileri, commons.wikimedia.org (dosya başına lisans ve yazar bilgisi "
    "projede kayıtlı; erişim: Aralık 2026).",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("girdi")
    ap.add_argument("cikti")
    ap.add_argument("--sayfalar", default="")
    a = ap.parse_args()
    u = Path(tempfile.mkdtemp())
    zipfile.ZipFile(a.girdi).extractall(u)
    doc = u / "word" / "document.xml"
    x = doc.read_text(encoding="utf-8")
    assert "12. Aşama 4" not in x, "bölüm zaten ekli"

    rels = (u / "word" / "_rels" / "document.xml.rels").read_text(encoding="utf-8")
    nums = [int(k) for k in re.findall(r'Id="rId(\d+)"', rels)]
    media = u / "word" / "media"
    imgs = [int(k) for k in re.findall(r"image(\d+)\.", " ".join(p.name for p in media.iterdir()))]
    rid, im = f"rId{max(nums) + 1}", f"image{max(imgs) + 1}.png"
    shutil.copy(R4 / "kilitli3_puan_dagilimi.png", media / im)
    rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/'
                        f'officeDocument/2006/relationships/image" Target="media/{im}"/></Relationships>')
    (u / "word" / "_rels" / "document.xml.rels").write_text(rels, encoding="utf-8")

    # 1) yeni bölüm: Yapay Zekâ Kullanım Beyanı başlığından önce
    hits = list(re.finditer(r'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:bookmarkStart w:name="_Toc13"', x))
    assert len(hits) == 1
    x = x[:hits[0].start()] + section(rid) + x[hits[0].start():]

    # 2) içindekiler: 11. bölüm satırından sonra
    m = re.search(r'<w:p><w:pPr><w:pStyle w:val="TOC1"/>(?:(?!</w:p>).)*?w:anchor="_Toc14".*?</w:p>', x, flags=re.S)
    x = x[:m.end()] + TOC("12. Aşama 4: İnternet Verisiyle Yeniden Eğitim ve Kilitli Test 3", "_Toc15", "22") + x[m.end():]

    k3 = J("kilitli3_sonuc.json")["genel"]
    gA, g2 = k3["A (v4_l14_l4)"], k3["mevcut, eşik 0,202"]
    # 3) özet: 3. aşama paragrafının ardından
    s, e = para_with(x, "Raporun ilk sürümünden sonra yürütülen 3. aşamada (Bölüm 11)")
    old = x[s:e]
    new = old.replace("Test sonrasında belirlenen üç bantlı karar kuralı henüz bağımsız olarak sınanmamıştır.",
                      "Test sonrasında belirlenen üç bantlı karar kuralı kilitli test 3'te sınanmıştır (Bölüm 12).")
    assert new != old
    x = x[:s] + new + x[e:]
    s, _ = para_with(x, "Anahtar kelimeler:")
    x = x[:s] + P("4. aşamada (Bölüm 12) model, VISION, Community Forensics, güncel üreticilerin görselleri ve Wikimedia "
                  "telefon fotoğraflarıyla yeniden eğitilmiş; eşik yalnızca eğitimde görülmemiş telefonlar ve üreticiler "
                  "üzerinde seçilmiştir. Kalibrasyonda dengeli doğruluk 0,903'ten 0,941'e çıkmıştır. Üç yeni telefonla çekilen "
                  f"354 gerçek fotoğraftan oluşan kilitli test 3'te yeni model fotoğrafların {S(pct(gA['oran']), 'ine')} “gerçek” "
                  f"demiştir; bu oran önceki modelin eski eşiğindeki oranla ({pct(g2['oran'])}) aynı düzeydedir. Eşik yeni "
                  "telefonlara hâlâ tam taşınmamaktadır; setin yapay görsel içermemesi nedeniyle yakalama oranı bağımsız "
                  "olarak ölçülememiştir.") + x[s:]

    # 4) 11.7'deki “henüz alınmamıştı” cümlesi
    s, e = para_with(x, "Bu rapor yazıldığında set henüz alınmamıştı.")
    seg = x[s:e]
    seg2 = seg.replace("Bu rapor yazıldığında set henüz alınmamıştı.",
                       "Set daha sonra alınmış; değerlendirmesi, ek kurallarıyla birlikte Bölüm 12'de raporlanmıştır.")
    assert seg2 != seg
    x = x[:s] + seg2 + x[e:]

    # 5) Bölüm 10 (sonuç): kilitli set paragrafından sonra 4. aşama paragrafı
    s, e = para_with(x, "Mevcut kilitli setin sonuçları artık bilinmektedir.")
    x = x[:e] + P("**4. aşama (yeniden eğitim).** İnternet veri setleriyle yeniden eğitilen model kalibrasyonda daha iyi "
                  "sonuç vermiş, kilitli test 3'te gerçek fotoğrafların "
                  f"{S(pct(gA['oran']), 'ini')} doğru tanımıştır. Kilitli test 2'deki çöküş tekrarlanmamış, ancak kalibrasyonda "
                  "seçilen düşük eşik yeni telefonlara tam taşınmamıştır. Projenin temel sonucu değişmemiştir: yapay görsel "
                  "tespitinde asıl güçlük, modelin görselleri sıralaması değil, yeni telefonların görüntü işleme zincirine "
                  "dayanıklı bir karar eşiği belirlemektir. Bunun için güncel telefonlardan, çok sayıda kişiden toplanmış "
                  "gerçek fotoğraflar ve bağımsız yapay görsellerle yeni bir kilitli test gerekir (Bölüm 12.8).") + x[e:]

    # 6) yapay zekâ beyanı
    s, e = para_with(x, "Bu projede kod geliştirme ve rapor taslağının hazırlanmasında Claude")
    add = (" 4. aşamada veri setlerinin araştırılması ve indirilmesi, kopya ve sızıntı kontrolleri, eğitim, kilitli test 3 "
           "betikleri ile bu bölümün ve demo uyarılarının taslağı Claude tarafından hazırlanmış ve çalıştırılmıştır. "
           "Arkadaş setinin toplanması, yeniden eğitim kararı, B modelinin betimleyici olarak eklenmesi ve kilitli test 3'ün "
           "çalıştırılması kararı tarafımızca verilmiştir.")
    seg = x[s:e]
    i = seg.rfind("</w:t></w:r></w:p>")
    x = x[:s] + seg[:i] + escape(add) + seg[i:] + x[e:]

    # 7) kaynakça
    s, e = para_with(x, "[22] M. Oquab")
    ref = x[s:e]
    new_refs = "".join(re.sub(r'(<w:t xml:space="preserve">)[^<]*(</w:t>)', lambda mm: mm.group(1) + escape(t) + mm.group(2),
                              ref, count=1) for t in REFS)
    x = x[:e] + new_refs + x[e:]

    if a.sayfalar:
        pages = a.sayfalar.split(",")
        tocs = list(re.finditer(r'<w:p><w:pPr><w:pStyle w:val="TOC1"/>.*?</w:p>', x, flags=re.S))
        assert len(tocs) == len(pages), (len(tocs), len(pages))
        for m_, pg in reversed(list(zip(tocs, pages))):
            t = re.sub(r'(PAGEREF _Toc\d+ \\h </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>)'
                       r'[^<]*(</w:t>)', lambda mm: mm.group(1) + pg + mm.group(2), m_.group(0))
            x = x[:m_.start()] + t + x[m_.end():]
    doc.write_text(x, encoding="utf-8")
    out = Path(a.cikti)
    out.unlink(missing_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(u.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(u).as_posix())
    shutil.rmtree(u, ignore_errors=True)
    print("yazıldı:", out)


if __name__ == "__main__":
    main()
