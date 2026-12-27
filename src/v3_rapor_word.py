"""Proje_Raporu.docx'e "11. Aşama 3" bölümünü ekler (Word COM kullanmaz; XML düzenler).

  python -m src.v3_rapor_word <acilmis_klasor> <cikti.docx> [--sayfalar s1,s2,...]
Rakamlar yalnızca results/v3 altındaki sonuç dosyalarından okunur.
"""
import argparse
import json
import re
import shutil
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image

from src.config import RESULTS

V3 = RESULTS / "v3"
TS = V3 / "test_sonrasi"


def tr(x, d=3):
    return f"{x:.{d}f}".replace(".", ",").replace("-", "−")


def pct(x, d=1):
    return "%" + f"{100 * x:.{d}f}".replace(".", ",")


# ---------------------------------------------------------------- XML yardımcıları
def runs(text, size=None, base_bold=False):
    out = []
    for i, seg in enumerate(text.split("**")):
        if not seg:
            continue
        b = base_bold or i % 2 == 1
        rpr = ""
        if b:
            rpr += "<w:b/><w:bCs/>"
        if size:
            rpr += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        out.append(f'<w:r>{"<w:rPr>" + rpr + "</w:rPr>" if rpr else ""}<w:t xml:space="preserve">{escape(seg)}</w:t></w:r>')
    return "".join(out)


def P(text):
    return f'<w:p><w:pPr><w:spacing w:after="120" w:line="276"/><w:jc w:val="both"/></w:pPr>{runs(text)}</w:p>'


def H1(text, bm, bid):
    return (f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:bookmarkStart w:name="{bm}" w:id="{bid}"/>'
            f'<w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r><w:bookmarkEnd w:id="{bid}"/></w:p>')


def H2(text):
    return f'<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'


def LI(text):
    return ('<w:p><w:pPr><w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="2"/></w:numPr>'
            f'<w:spacing w:after="60" w:line="264"/></w:pPr>{runs(text)}</w:p>')


def CAP(kind, seq, num, text):
    b = "<w:rPr><w:b/><w:bCs/></w:rPr>"
    return (f'<w:p><w:pPr><w:pStyle w:val="Caption"/><w:spacing w:after="180"/><w:jc w:val="center"/></w:pPr>'
            f'<w:r>{b}<w:t xml:space="preserve">{kind} </w:t></w:r><w:r>{b}<w:fldChar w:fldCharType="begin"/></w:r>'
            f'<w:r>{b}<w:instrText xml:space="preserve"> SEQ {seq} \\* ARABIC </w:instrText></w:r>'
            f'<w:r>{b}<w:fldChar w:fldCharType="separate"/></w:r><w:r>{b}<w:t>{num}</w:t></w:r>'
            f'<w:r>{b}<w:fldChar w:fldCharType="end"/></w:r><w:r>{b}<w:t xml:space="preserve">. </w:t></w:r>'
            f'{runs(text)}</w:p>')


def CAP_TABLE(seq_num, text):
    x = CAP("Tablo", "Tablo", seq_num, text)
    return x.replace('<w:pPr><w:pStyle w:val="Caption"/>', '<w:pPr><w:pStyle w:val="Caption"/><w:keepNext/>', 1)


def IMG(rid, path, pid, descr, width=5686425):
    w, h = Image.open(path).size
    cx, cy = width, round(width * h / w)
    return (f'<w:p><w:pPr><w:keepNext/><w:spacing w:after="60" w:before="120"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing>'
            f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:effectExtent t="0" r="0" b="0" l="0"/><wp:docPr id="{pid}" name="{path.name}" descr="{escape(descr)}" title="Şekil"/>'
            '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="0" name="" descr=""/>'
            '<pic:cNvPicPr><a:picLocks noChangeAspect="1" noChangeArrowheads="1"/></pic:cNvPicPr></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}" cstate="none"/><a:srcRect/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr bwMode="auto"><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')


def TABLE(headers, rows, widths, bold_rows=()):
    assert sum(widths) == 9070
    mar = ('<w:tcMar><w:top w:type="dxa" w:w="45"/><w:left w:type="dxa" w:w="70"/><w:bottom w:type="dxa" w:w="45"/>'
           '<w:right w:type="dxa" w:w="70"/></w:tcMar>')

    def cell(text, w, fill, bold, left, last):
        keep = "" if last else "<w:keepNext/>"
        return (f'<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{w}"/><w:shd w:fill="{fill}" w:val="clear"/>{mar}<w:vAlign w:val="center"/></w:tcPr>'
                f'<w:p><w:pPr>{keep}<w:jc w:val="{"left" if left else "center"}"/></w:pPr>{runs(text, 18, bold)}</w:p></w:tc>')
    x = ('<w:tbl><w:tblPr><w:tblW w:type="dxa" w:w="9070"/><w:tblBorders>'
         + "".join(f'<w:{s} w:val="single" w:color="BFBFBF" w:sz="4"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
         + '</w:tblBorders></w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + '</w:tblGrid>')
    x += '<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' + "".join(
        cell(h, w, "DCE6F2", True, i == 0, False) for i, (h, w) in enumerate(zip(headers, widths))) + '</w:tr>'
    for k, r in enumerate(rows):
        fill = "F3F7FC" if k in bold_rows else ("FFFFFF" if k % 2 == 0 else "FAFAFA")
        last = k == len(rows) - 1
        x += '<w:tr><w:trPr><w:cantSplit/></w:trPr>' + "".join(
            cell(c, w, fill, k in bold_rows, i == 0, last) for i, (c, w) in enumerate(zip(r, widths))) + '</w:tr>'
    return x + '</w:tbl>' + '<w:p><w:pPr><w:spacing w:after="120"/></w:pPr></w:p>'


def TOC(text, bm, page):
    return ('<w:p><w:pPr><w:pStyle w:val="TOC1"/><w:tabs><w:tab w:val="right" w:pos="9070" w:leader="dot"/></w:tabs></w:pPr>'
            f'<w:hyperlink w:history="1" w:anchor="{bm}"><w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r><w:r><w:tab/></w:r>'
            f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGEREF {bm} \\h </w:instrText></w:r>'
            f'<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>{page}</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>'
            '</w:hyperlink></w:p>')


def para_with(x, text):
    """'text' içeren paragrafın (başlangıç, bitiş) konumu; tek olmalı."""
    hits = [m for m in re.finditer(r"<w:p[ >].*?</w:p>", x, flags=re.S)
            if text in "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", m.group(0))).replace("&apos;", "'")]
    assert len(hits) == 1, (text, len(hits))
    return hits[0].start(), hits[0].end()


# ---------------------------------------------------------------- içerik
def section(rid10, rid11):
    k2 = json.load(open(V3 / "kilitli2_sonuc.json", encoding="utf-8"))
    ts = json.load(open(TS / "test_sonrasi.json", encoding="utf-8"))
    bant = json.load(open(TS / "ek4_bantlar.json", encoding="utf-8"))
    kont = json.load(open(V3 / "kilitli2_yapay_kontrol.json", encoding="utf-8"))
    dn = lambda n: json.load(open(V3 / f"deneme_{n}.json", encoding="utf-8"))["kalibrasyon"]
    g, w, bs, kk = k2["genel"], k2["wilson"], k2["bootstrap_95"], k2["karisiklik"]
    alt = k2["alt_gruplar"]
    dg = ts["dagilim"]
    ex = ts["exif_ozet"]
    sp = ts["kilitli2_puan_exif_spearman"]
    best = ts["kilitli2_tarama_en_iyi"]
    sel = dn("clipft_l14_l4")
    global EGITIM_N
    EGITIM_N = json.load(open(V3 / "deneme_clipft_l14_l4.json", encoding="utf-8"))["egitim_n"]
    n_buyuk = sum(1 for t in kont["tablo"] if t["gemini_buyutme"])
    n_kucuk = 52 - n_buyuk

    def mrow(name, n):
        k = dn(n)
        d = k["dengeli"]
        return [name, tr(k["ana"]), tr(k["auc_telefon_vs_yapay"]),
                tr(d["cihaz_gercek_dogru"]["Samsung Galaxy A17"]), tr(d["yakalama"]["gemini_chatgpt"])]

    ref = json.load(open(V3 / "deneme_v2_patchscale_referans.json", encoding="utf-8"))

    def v2row(name, key):
        k = ref[key]
        if "dengeli" in k:
            return [name, tr(k["ana"]), tr(k["auc_telefon_vs_yapay"]),
                    tr(k["dengeli"]["cihaz_gercek_dogru"]["Samsung Galaxy A17"]), tr(k["dengeli"]["yakalama"]["gemini_chatgpt"])]
        return [name, f"– (dengeli {tr(k['dengeli_bu_esikte']['dengeli_dogruluk'])})", tr(k["auc_telefon_vs_yapay"]),
                tr(1 - k["cihaz_yanlis_yapay"]["Samsung Galaxy A17"]), tr(k["yakalama"]["gemini_chatgpt"])]

    X = []
    X.append(H1("11. Aşama 3: İyileştirme ve Kilitli Test 2", "_Toc14", 14))
    X.append(P("Bu bölüm, raporun ilk sürümünden sonra yürütülen iyileştirme aşamasını kapsar. Bölüm 1–10'daki 2. aşama "
               "sonuçları değiştirilmemiştir. Kilitli test 2'nin sonucu görüldükten sonra yapılan bütün analizler "
               "**“test sonrası, keşif amaçlı”** olarak etiketlenmiştir."))
    X.append(H2("11.1. Amaç"))
    X.append(P("2. aşamada seçilen model kilitli testte Gemini görsellerinin tamamını yakalamış, ancak gerçek telefon "
               "fotoğraflarının yalnızca 9/51'ini doğru tanımıştı. 3. aşamanın amacı, gerçek telefon fotoğraflarına "
               "yanlışlıkla “yapay” deme oranını düşürürken yapay görselleri yakalama başarısını korumaktır. İlk kilitli "
               "setin sonucu bilindiği için yeni model bu sette çalıştırılmamış; bağımsız değerlendirme için yeni bir "
               "kilitli set (kilitli test 2) oluşturulmuştur."))
    X.append(H2("11.2. Veri ve değerlendirme protokolü"))
    X.append(P("Eğitim verisi OpenFake'in yerel alt kümesi (14.359 görsel), OpenFake'in Hugging Face sürümünden Pexels ve "
               "DOCCI gerçekleri ile 56 üreticinin yapayları (3.749 görsel) [12] ve dört cihazdan HDR+ telefon "
               "fotoğrafları (1.451 görsel) [21] ile oluşturulmuştur. Sınıflar dengelendikten sonra eğitimde "
               + f"{EGITIM_N:,}".replace(",", ".") + " görsel kullanılmıştır."))
    X.append(P("Model ve eşik seçimi yalnızca bir kalibrasyon setinde yapılmıştır. Kalibrasyonun gerçek kısmı üç telefondan "
               "gelir: önceki telefon setindeki Samsung Galaxy A17 fotoğrafları (54) ile HDR+ veri kümesinin Nexus 5 (102) "
               "ve Nexus 5X (47) fotoğrafları. Yapay kısımda Gemini/ChatGPT (24), OpenFake doğrulama (795) ve eğitimde "
               "bulunmayan 20 üreticiden 1.773 görsel vardır. Kilitli test 1 ve kilitli test 2 hiçbir eğitim, ayar veya "
               "seçim adımında kullanılmamıştır."))
    X.append(P("Protokol ve ekleri modeller çalıştırılmadan önce yazılmış ve SHA-256 özetleriyle sabitlenmiştir. Ana "
               "ölçüt, kalibrasyondaki dengeli doğruluktur: telefon gerçeklerinde cihazlara eşit ağırlık verilen gerçek "
               "doğruluğu ile üç yapay grubun ortalama yakalama oranının ortalaması. Eşik bu ölçütü en yüksek yapan değer "
               "olarak seçilmiş, iyimserliği azaltmak için ölçüt iki katlı çapraz düzenle hesaplanmıştır. İki model "
               "arasındaki fark 0,01'den küçükse daha basit model tercih edilmiştir. Bölüm 6'daki boyut ipucu nedeniyle "
               "her denemede sınıftan bağımsız rastgele küçültme ve JPEG sıkıştırması uygulanmış; aday modellerde Galaxy "
               "orijinalleri farklı boyut ve sıkıştırmalarla yeniden kaydedilerek puanların değişip değişmediği "
               "denetlenmiştir."))
    X.append(H2("11.3. Denenen modeller ve seçim"))
    X.append(P("Tarafımızca yaklaşık 30 deneme yapılmış ve hepsi kayıt altına alınmıştır. Başlıca sonuçlar Tablo 8'de "
               "verilmiştir. CLIP [18] ve DINOv2 [22] omurgaları üzerinde doğrusal sınıflandırıcılar, ResNet-18 ve CLIP "
               "ince ayarı denenmiştir."))
    X.append(CAP_TABLE(8, "3. aşama kalibrasyon sonuçları (ana ölçüt: çapraz katlı dengeli doğruluk; diğer sütunlar "
                          "modelin kendi en iyi eşiğinde)"))
    rows = [
        v2row("2. aşama modeli, demodaki hâli (eşik 0,5)", "v2_onislem_esik_0.5"),
        v2row("2. aşama modeli, yalnız eşik ayarı", "v2_onislem_yalniz_esik_ayari"),
        mrow("ResNet-18, 3. aşama verisi", "r18_v3"),
        mrow("DINOv2 ViT-L/14, doğrusal sınıflandırıcı", "dinov2_l"),
        mrow("CLIP ViT-B/16, doğrusal sınıflandırıcı", "clip_b16"),
        mrow("CLIP ViT-L/14, doğrusal sınıflandırıcı", "clip_l14"),
        mrow("CLIP ViT-B/16, ince ayar", "clipft_b16_l4"),
        mrow("CLIP ViT-L/14, son 4 blok ince ayar (seçilen)", "clipft_l14_l4"),
        mrow("En iyi birleşim (CLIP + ince ayarlı B/16)", "ens_clip_l14_both_aile_clipft_b16_l4"),
        mrow("CLIP + 2. aşama modeli (reddedildi)", "ens_clip_l14_aile_v2ref_v2onislem"),
    ]
    selk = [i for i, r in enumerate(rows) if "seçilen" in r[0]]
    X.append(TABLE(["Model", "Ana ölçüt", "AUC (telefon gerçeği / yapay)", "Galaxy A17 gerçek doğru", "Gemini/ChatGPT yakalama"],
                   rows, [3470, 1300, 1500, 1400, 1400], bold_rows=selk))
    X.append(P(f"Seçilen model, CLIP ViT-L/14'ün son dört bloğu ve sınıflandırma başı ince ayarlanarak elde edilmiştir "
               f"(ana ölçüt {tr(sel['ana'])}, eşik {tr(sel['dengeli']['esik'])}). Daha karmaşık birleşimler bu modelden en "
               "fazla 0,006 puan daha iyi olduğundan kural gereği tek model seçilmiştir. CLIP ile 2. aşama modelinin birleşimi en "
               "yüksek ana ölçütü (0,939) vermiş, ancak boyut denetiminde Galaxy fotoğrafları 1024 piksele küçültülüp PNG "
               "olarak kaydedildiğinde yanlış “yapay” oranı %11'den %28'e çıkmıştır. Bu birleşim boyut ve sıkıştırma "
               "ipucuna duyarlı olduğu için seçilmemiştir. Seçilen modelde aynı denetimde ortalama puan değişimi en fazla "
               "0,018'dir."))
    X.append(P("Seçilen modelin kalibrasyondaki zayıf yönü Gemini/ChatGPT görselleridir: 24 görselin 17'si yakalanmış, 7'si "
               "0,05'in altında puan almıştır. Eğitimdeki Google üreticilerinin görsellerini dört kat tekrarlayan bir deneme "
               "bu oranı değiştirmemiştir."))
    X.append(H2("11.4. Kilitli test 2: tasarım ve ön kayıt"))
    X.append(P("Kilitli test 2'nin gerçek kısmı, 1 Kasım 2026'da tek bir etkinlikte iki Xiaomi telefonla (2303CRA44A: 47, "
               "23117RA68G: 5) çekilmiş 52 fotoğraftan oluşur. Bu telefon modelleri hiçbir eğitim veya seçim adımında "
               "kullanılmamıştır. Fotoğraflar dosya kontrolünden geçirildikten sonra, hiçbir model çalıştırılmadan "
               "SHA-256 özetleriyle sabitlenmiştir."))
    X.append(P("Her gerçek fotoğraf için küçük önizlemelere bakılarak kişi adı ve tanınabilir ayrıntı içermeyen bir Gemini "
               "isteği hazırlanmış; 52 Gemini görseli tarafımızca üretilmiştir. Görsellerin 26'sı bilgisayardan indirilmiş "
               "(EXIF yok), 26'sı telefon uygulamasıyla kaydedilmiştir (EXIF var). Test öncesinde model çalıştırılmadan şu "
               "kontroller yapılmıştır: eksik veya fazla dosya, istekle yön uyumu, SHA-256 ve algısal özetlerle kopya ve "
               "gerçek–yapay çakışması (önceki 170.710 dosya dâhil), EXIF ve C2PA kayıtları. Herhangi bir kontrol başarısız "
               "olursa testin çalıştırılmaması önceden kararlaştırılmıştır."))
    X.append(P("**C2PA ve inputTo süreci.** İlk kontrolde beş Gemini görselinin C2PA kaydında, oluşturma adımına girdi olarak "
               "verilmiş JPEG görselleri gösteren inputTo ilişkisi bulunmuştur [20]. Kayıt, girdilerin ne olduğunu "
               "göstermediği için kural gereği test çalıştırılmamıştır. Bu beş görsel tarafımızca yeni Gemini sohbetlerinde, "
               "hiçbir görsel yüklenmeden yeniden üretilmiş ve eski dosyalar silinmiştir. Yeni dosyaların istek "
               "numaralarıyla eşleştirmesi içerik, yön ve indirme sırasına göre yapılmış ve tarafımızca onaylanmıştır. "
               "Yeniden yapılan kontrollerin tamamı temiz çıkmıştır. Bu uygulama, inputTo kaydı taşıyan dosyaların sette "
               "tutulduğu ilk kilitli testten (Bölüm 9) farklıdır."))
    X.append(P(f"Kontrollerde bir boyut bulgusu da elde edilmiştir: yaklaşık 4 MP olan {n_buyuk} Gemini dosyasının hepsinde "
               f"C2PA kaydında “Resized by Google Generative AI” eylemi vardır; yaklaşık 1 MP olan {n_kucuk} dosyanın hiçbirinde "
               "yoktur. Boyut kayıt yolundan bağımsızdır: bilgisayar indirmelerinin 25'i, telefon kayıtlarının 6'sı yaklaşık "
               "4 MP'dir. Gerçek fotoğrafların hepsi 8 MP ve üzerindedir."))
    X.append(P("Analiz planı, testten önce protokol eki 3 olarak yazılıp SHA-256 özetiyle kaydedilmiştir. Birincil analiz "
               f"değiştirilmemiştir: seçilen model, eşik {tr(sel['dengeli']['esik'])}, dengeli doğruluk ve AUC; oranlar için "
               "Wilson, dengeli doğruluk ve AUC için 2.000 tekrarlı bootstrap güven aralıkları. Kayıt yolu ve çözünürlük "
               "grupları yalnızca betimleyici alt grup analizi olarak tanımlanmıştır. Yapay klasörü de sabitlenmiş ve test "
               "4 Aralık 2026'da **bir kez** çalıştırılmıştır."))
    X.append(H2("11.5. Kilitli test 2 sonuçları"))
    X.append(CAP_TABLE(9, "Kilitli test 2 sonuçları (52 gerçek, 52 Gemini; eşik 0,202; köşeli parantezde %95 GA)"))
    X.append(TABLE(["Ölçüt", "Değer", "%95 GA"], [
        ["Dengeli doğruluk", tr(g["dengeli"]), f"[{tr(bs['dengeli'][0])}–{tr(bs['dengeli'][1])}] (bootstrap)"],
        ["Gerçek doğru", f"{kk['gercek->gercek']}/52 ({pct(g['gercek_dogru'])})",
         f"[{pct(w['gercek_dogru'][0])}–{pct(w['gercek_dogru'][1])}] (Wilson)"],
        ["Yapay yakalama", f"{kk['yapay->yapay']}/52 ({pct(g['yakalama'])})",
         f"[{pct(w['yakalama'][0])}–{pct(w['yakalama'][1])}] (Wilson)"],
        ["AUC", tr(g["auc"]), f"[{tr(bs['auc'][0])}–{tr(bs['auc'][1])}] (bootstrap)"],
    ], [3070, 2600, 3400]))
    a = alt
    X.append(P(f"Model 52 Gemini görselinin tamamını yakalamış, ancak 52 gerçek fotoğrafın {kk['gercek->yapay']}'ine “yapay” "
               f"demiştir. Dengeli doğruluk {tr(g['dengeli'])} ile 2. aşamanın kilitli testindeki değere (%58,8) yakındır. "
               f"Buna karşın AUC {tr(g['auc'])}'dir ve eşleştirilmiş çiftlerin {pct(k2['eslesmis_cift_yapay_buyuk']['oran'])}'sinde "
               "yapay görselin puanı gerçek eşininkinden yüksektir. Yani model görselleri büyük ölçüde doğru sıralamakta, "
               "ancak kalibrasyonda seçilen eşik bu telefonlara taşınmamaktadır. Kalibrasyonda gerçek doğruluğu cihazlara "
               f"eşit ağırlıkla {tr(sel['dengeli']['gercek_dogru_cihaz_esit'])} iken burada {tr(g['gercek_dogru'])}'tir."))
    X.append(P("Betimleyici alt gruplarda yakalama oranı her grupta %100'dür. Yapayların gerçeklere karşı AUC değeri bilgisayar "
               f"indirmelerinde {tr(a['kayit_yolu']['bilgisayar (EXIF yok)']['auc_tum_gerceklere_karsi'])}, telefon "
               f"kayıtlarında {tr(a['kayit_yolu']['telefon (EXIF)']['auc_tum_gerceklere_karsi'])}; yaklaşık 1 MP görsellerde "
               f"{tr(a['cozunurluk']['~1 MP']['auc_tum_gerceklere_karsi'])}, yaklaşık 4 MP görsellerde "
               f"{tr(a['cozunurluk']['~4 MP']['auc_tum_gerceklere_karsi'])}'dir. Gerçeklerde 2303CRA44A fotoğraflarının "
               f"{a['gercek_model']['2303CRA44A']['dogru']}/47'si, 23117RA68G fotoğraflarının "
               f"{a['gercek_model']['23117RA68G']['dogru']}/5'i doğru tanınmıştır. Alt gruplar küçük olduğundan bu farklar "
               "yorumlanmamıştır."))
    X.append(H2("11.6. Test sonrası analiz (keşif amaçlı)"))
    X.append(P("Bu alt bölümdeki bütün analizler kilitli test 2'nin sonucu görüldükten sonra yapılmıştır; resmi sonucu "
               "değiştirmez ve bağımsız kanıt değildir."))
    X.append(IMG(rid10, TS / "1_puan_dagilimi.png", 110, "Kalibrasyon ve kilitli test 2 gruplarının yapay puanı dağılımları"))
    X.append(CAP("Şekil", "Sekil", 10, "Kalibrasyon ve kilitli test 2 puan dağılımları (test sonrası, keşif amaçlı). "
                 "Kesikli çizgi 0,202 eşiğidir."))
    md = lambda k: tr(dg[k]["ortanca"])
    X.append(P(f"Şekil 10'da kalibrasyondaki HDR+ gerçeklerinin puanları neredeyse sıfırdır (ortanca Nexus 5 için "
               f"{md('Kal. gerçek: Google Nexus 5')}, Nexus 5X için {md('Kal. gerçek: Google Nexus 5X')}). Galaxy A17'de ortanca "
               f"{md('Kal. gerçek: Samsung Galaxy A17')}, kilitli test 2'deki 2303CRA44A fotoğraflarında ise "
               f"{md('Kilitli2 gerçek: 2303CRA44A')}'dir. Kilitli test 2'nin Gemini görsellerinin ortancası "
               f"{md('Kilitli2 yapay: Gemini')}, kalibrasyondaki Gemini/ChatGPT görsellerinin ortancası "
               f"{md('Kal. yapay: Gemini/ChatGPT')}'tür. Kalibrasyondaki 203 telefon gerçeğinin 149'u HDR+ veri kümesinden "
               "gelmektedir ve bu veri kümesinin diğer cihazları eğitimde yer almıştır. Eğitimle ilişkisi olmayan tek "
               "kalibrasyon telefonu Galaxy A17'dir. Bu nedenle kalibrasyonun gerçek kısmı yeni telefonlara göre kolay kalmış "
               "ve seçilen eşik düşük olmuştur."))
    X.append(IMG(rid11, TS / "2_kilitli2_esik_taramasi.png", 111, "Kilitli test 2'de eşiğe göre gerçek doğruluğu, yakalama ve dengeli doğruluk"))
    X.append(CAP("Şekil", "Sekil", 11, "Kilitli test 2'de eşik taraması (test sonrası, keşif amaçlı; örneklem içi)"))
    X.append(P(f"Şekil 11'deki taramada dengeli doğruluk eşik 0,46–0,50 aralığında en yüksek değerine ({tr(best['dengeli'])}) "
               f"ulaşmaktadır; eşik {tr(best['esik'], 2)} için gerçek doğruluğu {tr(best['gercek_dogru'])}, yakalama "
               f"{tr(best['yakalama'])}'tür. Bu değerler aynı veride seçildiği için iyimserdir."))
    i2 = ex["kilitli2 | Xiaomi 2303CRA44A"]
    X.append(P("EXIF ve boyut incelemesinde kilitli test 1'de model çalıştırılmamış, yalnızca dosya özelliklerine "
               f"bakılmıştır. Kilitli test 2'deki 2303CRA44A fotoğraflarının ortanca ISO değeri {i2['iso_ortanca']:.0f}'dır; bu "
               f"değer Galaxy kalibrasyon fotoğraflarında {ex['kal_galaxy | samsung Galaxy A17 5G']['iso_ortanca']:.0f}, kilitli "
               f"test 1'deki Xiaomi fotoğraflarında {ex['kilitli1 | Xiaomi Redmi Note 13 Pro']['iso_ortanca']:.0f}'dir. Piksel "
               f"başına dosya boyutu da daha düşüktür ({tr(i2['bayt_piksel_ortanca'], 2)}; Galaxy'de "
               f"{tr(ex['kal_galaxy | samsung Galaxy A17 5G']['bayt_piksel_ortanca'], 2)}). Bu, loş iç mekânda güçlü gürültü "
               "azaltmayla uyumludur. Ancak kilitli test 2 içinde puanla ISO arasındaki Spearman korelasyonu "
               f"{tr(sp['iso']['spearman'], 2)} (p = {tr(sp['iso']['p'], 2)}), piksel başına boyutla "
               f"{tr(sp['bayt_piksel']['spearman'], 2)}'tir (p = {tr(sp['bayt_piksel']['p'], 2)}); tek bir EXIF değişkeni "
               "yüksek puanları açıklamamaktadır."))
    X.append(P("Beş örnekte 9 parça puanları ve Grad-CAM [19] haritaları incelenmiştir. Haritalar dağınıktır ve belirli bir "
               "nesneye odaklanmamaktadır. Parça puanları yakın plan, kalabalık ve loş iç mekân parçalarında yüksek "
               "(0,7–0,99), geniş açılı tavan görüntüsünde düşüktür (0,01–0,31). Kilitli test 2'de 3264×2448 boyutundaki iki "
               "fotoğrafın ikisi de doğru tanınmıştır. Bulgular telefonun görüntü işleme zinciri ile sahne içeriğinin birlikte "
               "etkili olabileceğini düşündürmektedir; örnek sayısı az olduğundan nedensel bir sonuç çıkarılmamıştır. Grad-CAM "
               "şekli tanınabilir kişiler içerdiği için rapora eklenmemiş, proje klasöründe saklanmıştır."))
    X.append(H2("11.7. Test sonrası karar kuralı ve kilitli test 3"))
    X.append(P("Kilitli test 2'nin resmi sonucu değişmeden kalmak üzere, kalibrasyon ve kilitli test 2 verisi birlikte "
               "kullanılarak yeni bir karar kuralı belirlenmiş ve protokol eki 4 olarak SHA-256 özetiyle kaydedilmiştir. "
               "Kural üç banttan oluşur: puan 0,33'ün altındaysa “gerçek”, 0,33–0,56 arasındaysa “belirsiz”, 0,56 ve "
               "üzerindeyse “yapay”. Üst sınır, her gerçek kaynağında (HDR+, Galaxy A17, Xiaomi) yanlış “yapay” oranını "
               "%5'in altında tutan en küçük eşiktir. Alt sınır, yapay gruplarının ortalama kaçırma oranını %10'un altında "
               "tutan en büyük eşiktir. İki sınıflı özet ölçütler için tek eşik 0,455'tir."))
    B = bant["gruplar"]
    order = ["Galaxy A17 kalibrasyon gerçek", "HDR+ kalibrasyon gerçek (Nexus 5/5X)", "Kilitli2 gerçek (Xiaomi)",
             "Kalibrasyon Gemini/ChatGPT", "Kilitli2 yapay (Gemini)", "OpenFake val yapay", "HF yeni üretici yapay"]
    names = {"Galaxy A17 kalibrasyon gerçek": "Kal. gerçek: Galaxy A17", "HDR+ kalibrasyon gerçek (Nexus 5/5X)": "Kal. gerçek: HDR+",
             "Kilitli2 gerçek (Xiaomi)": "Kilitli 2 gerçek (Xiaomi)", "Kalibrasyon Gemini/ChatGPT": "Kal. yapay: Gemini/ChatGPT",
             "Kilitli2 yapay (Gemini)": "Kilitli 2 yapay (Gemini)", "OpenFake val yapay": "Kal. yapay: OpenFake",
             "HF yeni üretici yapay": "Kal. yapay: HF yeni üreticiler"}
    X.append(CAP_TABLE(10, "Protokol eki 4'teki üç bantlı kuralın gruplara göre dağılımı (test sonrası, keşif amaçlı; "
                          "örneklem içi)"))
    X.append(TABLE(["Grup", "n", "Gerçek (<0,33)", "Belirsiz", "Yapay (≥0,56)"],
                   [[names[k], str(B[k]["n"]), str(B[k]["gercek"]), str(B[k]["belirsiz"]), str(B[k]["yapay"])] for k in order],
                   [3270, 900, 1700, 1500, 1700]))
    cf = bant["capraz_tahmin_kilitli2_tek_esik"]
    X.append(P("Tablo 10'daki değerler kuralın seçildiği veride hesaplandığından bağımsız değildir. Kilitli test 2'nin çiftleri "
               "ikiye bölünüp kural bir yarıda seçilip öbür yarıda ölçüldüğünde tek eşikli dengeli doğruluk "
               f"{tr(cf['dengeli'])} olmuştur. Aynı etkinlikten geldiği için bu tahmin de iyimserdir. Kalibrasyondaki "
               f"Gemini/ChatGPT görsellerinin {B['Kalibrasyon Gemini/ChatGPT']['gercek']}/24'ü “gerçek” bandına düştüğünden, "
               "“gerçek” kararı Gemini görsellerine karşı güvenilir değildir. Demo bu kurala geçirilmiş; arayüzde puan, bant "
               "ve kilitli test 2 sonuçları ile kuralın test sonrası belirlendiği bilgisi gösterilmektedir."))
    X.append(P("Kuralın ilk bağımsız sınaması, farklı kişilerden toplanacak fotoğraflarla oluşturulacak kilitli test 3 "
               "olacaktır. Bu setin değerlendirme planı (eski 0,202 eşiği ile yeni kuralın yan yana raporlanması; yalnızca "
               "gerçek fotoğraf varsa yalnızca gerçek doğruluğu ve Wilson aralığı; cihaz bazında betimleyici tablo) set "
               "alınmadan önce protokol eki 4'te kaydedilmiştir. Bu rapor yazıldığında set henüz alınmamıştı."))
    X.append(H2("11.8. Sınırlılıklar ve gelecek çalışmalar"))
    for t in [
        "**Örneklem:** Kilitli test 2'nin gerçekleri tek bir etkinlikten ve iki telefon modelinden gelir; fotoğraflar "
        "bağımsız değildir ve güven aralıkları belirsizliği olduğundan az gösterebilir. Yapaylar yalnızca Gemini'dendir.",
        "**Sınıflar arası boyut farkı:** Gerçekler 8 MP ve üzeri, Gemini görselleri 1–4 MP'dir. Ön işlem sınıftan "
        "bağımsız olsa da kaynak çözünürlüğün etkisi tamamen dışlanamaz.",
        "**Kalibrasyon seti:** Gerçek kısmın çoğu eğitimdeki HDR+ veri kümesiyle aynı kaynaktandır; yeni telefonları temsil "
        "etmemiştir. Gelecekte kalibrasyon için eğitimle ilişkisiz, farklı marka ve ortamlardan telefon fotoğrafları "
        "gerekir.",
        "**Test sonrası kural:** Protokol eki 4'teki kural kilitli test 2 verisiyle seçildiği için bu setteki başarısı "
        "bağımsız kanıt değildir; ilk bağımsız sınama kilitli test 3 olacaktır.",
        "**Gemini:** Kalibrasyondaki Gemini/ChatGPT görsellerinin bir kısmı çok düşük puan almıştır. Eğitime, kilitli "
        "setlerden ayrı üretilmiş ve telefon fotoğrafına benzeyen Gemini görselleri eklenmesi denenebilir.",
        "**Açıklanabilirlik:** Grad-CAM haritaları bu modelde bilgilendirici olmamıştır; yüksek puanların nedeni "
        "(gürültü azaltma, sahne, ışık) her seferinde yalnızca bir etkeni değiştiren deneylerle sınanmalıdır.",
    ]:
        X.append(LI(t))
    return "".join(X)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("klasor")
    ap.add_argument("cikti")
    ap.add_argument("--sayfalar", default="", help="İçindekiler için başlık sayfaları (sırayla, virgülle)")
    a = ap.parse_args()
    u = Path(a.klasor)
    doc = u / "word" / "document.xml"
    x = doc.read_text(encoding="utf-8")
    assert "11. Aşama 3" not in x, "bölüm zaten ekli"

    # görseller
    rels = (u / "word" / "_rels" / "document.xml.rels").read_text(encoding="utf-8")
    nums = [int(n) for n in re.findall(r'Id="rId(\d+)"', rels)]
    media = u / "word" / "media"
    imgs = [int(n) for n in re.findall(r"image(\d+)\.", " ".join(p.name for p in media.iterdir()))]
    rids = []
    for k, src in enumerate([TS / "1_puan_dagilimi.png", TS / "2_kilitli2_esik_taramasi.png"]):
        rid, im = f"rId{max(nums) + 1 + k}", f"image{max(imgs) + 1 + k}.png"
        shutil.copy(src, media / im)
        rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/'
                            f'officeDocument/2006/relationships/image" Target="media/{im}"/></Relationships>')
        rids.append(rid)
    (u / "word" / "_rels" / "document.xml.rels").write_text(rels, encoding="utf-8")

    # 1) yeni bölüm: Yapay Zekâ Kullanım Beyanı başlığından önce
    hits = [m for m in re.finditer(r'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:bookmarkStart w:name="_Toc13"', x)]
    assert len(hits) == 1
    x = x[:hits[0].start()] + section(*rids) + x[hits[0].start():]

    # 2) içindekiler: "10. Sonuç..." satırından sonra
    m = re.search(r'<w:p><w:pPr><w:pStyle w:val="TOC1"/>(?:(?!</w:p>).)*?w:anchor="_Toc11".*?</w:p>', x, flags=re.S)
    x = x[:m.end()] + TOC("11. Aşama 3: İyileştirme ve Kilitli Test 2", "_Toc14", "16") + x[m.end():]

    # 3) özet: anahtar kelimelerden önce bir paragraf
    s, _ = para_with(x, "Anahtar kelimeler:")
    x = x[:s] + P("Raporun ilk sürümünden sonra yürütülen 3. aşamada (Bölüm 11) CLIP ViT-L/14 tabanlı yeni bir model, "
                  "yalnızca kalibrasyon verisiyle seçilmiştir. Planı önceden kaydedilen kilitli test 2'de bu model 52 Gemini "
                  "görselinin tamamını yakalamış, ancak iki yeni telefonla çekilen 52 gerçek fotoğrafın yalnızca 7'sini doğru "
                  "tanımıştır (dengeli doğruluk %56,7; AUC 0,937). Yüksek AUC'ye karşın kalibrasyonda seçilen eşik yeni "
                  "telefonlara taşınmamıştır. Test sonrasında belirlenen üç bantlı karar kuralı henüz bağımsız olarak "
                  "sınanmamıştır.") + x[s:]

    # 4) Bölüm 10'daki 3. aşama paragrafı
    s, e = para_with(x, "3. aşama (iyileştirme). Proje için ayrıca planlanacak")
    old = x[s:e]
    new = re.sub(r"Proje için ayrıca planlanacak bir iyileştirme aşaması öngörülmektedir\. Kapsamı henüz belirlenmediğinden "
                 r"bu raporda bu aşamaya ait bir sonuç yoktur\. Olası çalışma konuları şunlardır:",
                 "Raporun ilk sürümünde öngörülen iyileştirme aşaması yürütülmüş ve Bölüm 11'de raporlanmıştır. İlk "
                 "sürümde belirlenen çalışma konuları şunlardı:", old)
    assert new != old
    x = x[:s] + new + x[e:]

    # 5) yapay zekâ beyanı
    s, e = para_with(x, "Bu projede kod geliştirme ve rapor taslağının hazırlanmasında Claude")
    add = (" 3. aşamada deneyler, kontroller ve test betikleri Claude tarafından yazılmış ve çalıştırılmış; Gemini istekleri ve "
           "bu bölümün taslağı Claude tarafından hazırlanmış, kilitli test 2'nin eşleştirme tablosu claude.ai yardımıyla "
           "oluşturulmuştur. Gemini görsellerinin üretilmesi, eşleştirmenin onayı, kilitli testin çalıştırılması kararı ve "
           "test sonrası adımların kapsamı tarafımızca belirlenmiştir.")
    seg = x[s:e]
    i = seg.rfind("</w:t></w:r></w:p>")
    x = x[:s] + seg[:i] + escape(add) + seg[i:] + x[e:]

    # 6) kaynakça
    s, e = para_with(x, "[20] C2PA")
    ref = x[s:e]
    new_refs = ""
    for t in ["[21] S. W. Hasinoff, D. Sharlet, R. Geiss, A. Adams, J. T. Barron, F. Kainz, J. Chen ve M. Levoy, “Burst "
              "photography for high dynamic range and low-light imaging on mobile cameras,” ACM Transactions on Graphics, "
              "c. 35, s. 6, ss. 1–12, 2016. DOI: 10.1145/2980179.2980254",
              "[22] M. Oquab, T. Darcet, T. Moutakanni ve ark., “DINOv2: Learning robust visual features without supervision,” "
              "arXiv:2304.07193, 2023."]:
        new_refs += re.sub(r'(<w:t xml:space="preserve">)[^<]*(</w:t>)', lambda m: m.group(1) + escape(t) + m.group(2), ref, count=1)
    x = x[:e] + new_refs + x[e:]

    # 7) içindekiler sayfa numaraları (Edge önizlemesinden)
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
    print("yazıldı:", out)


if __name__ == "__main__":
    main()
