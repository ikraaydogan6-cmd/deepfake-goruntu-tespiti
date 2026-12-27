"""Proje_Raporu.docx'e "13. Aşama 5" bölümünü ekler (Word COM kullanmaz; XML düzenler). MODEL ÇALIŞTIRMAZ.

  python -m src.v5_rapor_word sekil                       -> results/v5/sekil13_kilitli4_puan_dagilimi.png (kayıtlı puanlardan)
  python -m src.v5_rapor_word docx GIRDI CIKTI [--sayfalar a,b,...]
  python -m src.v5_rapor_word sayfalar PDF DOCX           -> içindekiler başlıklarının PDF'teki sayfaları

Rakamlar yalnızca results/v5 (ve karşılaştırma için results/v4) altındaki sonuç dosyalarından okunur.
Belge Word'de yeniden kaydedildiği için stil kimlikleri Türkçedir (Balk1, Balk2, ListeParagraf, ResimYazs, T1).
"""
import csv
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from src.config import RESULTS
from src.v3_rapor_word import CAP, CAP_TABLE, H1, H2, IMG, LI, P, TABLE, TOC, para_with, pct, tr
from src.v4_rapor_word import S

R5 = RESULTS / "v5"
J = lambda n: json.load(open(R5 / n, encoding="utf-8"))
binlik = lambda n: f"{n:,}".replace(",", ".")
L = lambda v: len(v) if isinstance(v, (list, dict)) else v
SEKIL = R5 / "sekil13_kilitli4_puan_dagilimi.png"
STIL = {'"Heading1"': '"Balk1"', '"Heading2"': '"Balk2"', '"ListParagraph"': '"ListeParagraf"',
        '"Caption"': '"ResimYazs"', '"TOC1"': '"T1"'}


def stil(x):
    for a, b in STIL.items():
        x = x.replace(f'w:pStyle w:val={a}', f'w:pStyle w:val={b}')
    return x


def ci(w, d=3):
    return f"[{tr(w[0], d)}; {tr(w[1], d)}]"


def sekil():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    K = J("kilitli4_sonuc.json")["kurallar"]
    rows = list(csv.DictReader(open(R5 / "kilitli4_puanlar.csv", encoding="utf-8")))
    lg = lambda p: np.log(np.clip(p, 1e-5, 1 - 1e-5) / (1 - np.clip(p, 1e-5, 1 - 1e-5)))
    fig, axs = plt.subplots(2, 1, figsize=(9, 6.2), sharex=True)
    bins = np.linspace(-8, 4, 49)
    for ax, m, ad in zip(axs, ("v5", "v4A"), ("v5 (v5_b8_ema_w_r336; birincil)", "v4 A (v4_l14_l4)")):
        for s, c, et in (("gercek", "#2f855a", "gerçek"), ("yapay", "#c53030", "yapay")):
            v = np.array([float(r[f"puan_{m}"]) for r in rows if r["sinif"] == s])
            ax.hist(lg(v), bins=bins, alpha=0.6, color=c, label=f"{et} (n={len(v)})")
        e = K[m]["esik"]
        ax.axvline(lg(e), color="k", lw=1.6, label=f"eşik {tr(e)}")
        if K[m]["alt"] < K[m]["ust"]:
            ax.axvspan(lg(K[m]["alt"]), lg(K[m]["ust"]), color="grey", alpha=0.25, label="belirsiz bant")
        ax.set_title(ad, fontsize=10, loc="left"); ax.set_ylabel("dosya sayısı"); ax.legend(fontsize=8, loc="upper left")
        ax.spines[["top", "right"]].set_visible(False)
    ticks = [0.001, 0.01, 0.05, 0.2, 0.5, 0.8, 0.95]
    axs[-1].set_xticks(lg(np.array(ticks))); axs[-1].set_xticklabels([str(t).replace(".", ",") for t in ticks])
    axs[-1].set_xlabel("yapay puanı (logit ekseni; olasılık değildir)")
    fig.tight_layout(); fig.savefig(SEKIL, dpi=150)
    print("yazıldı:", SEKIL)


def section(rid):
    oz, cak, sec = J("bolme_ozeti_v5.json"), J("cakisma_kontrolu_v5.json"), J("secim_v5.json")
    kur, k4, siz, env = J("v5_kural.json"), J("kilitli4_sonuc.json"), J("kilitli4_sizinti.json"), J("kilitli4_envanter.json")
    boy = J(f"kontrol_boyut_v5_{kur['model']}.json")
    sec_d = J(f"deneme_{kur['model']}.json")
    bg = oz["bolme_grup"]
    n = lambda *ks: sum(bg.get(k, 0) for k in ks)
    on = lambda bas: sum(v for k, v in bg.items() if k.startswith(bas))
    G, H = k4["genel"], k4["hedefler"]
    g5, g4 = G["v5"], G["v4A"]
    es = k4["eslesik"]
    kal = sec_d["kalibrasyon"]
    tk = kal["telefon_kaydi_yakalama"]
    X = []
    X.append(H1("13. Aşama 5: İnternet Verisiyle Yeniden Eğitim ve Kilitli Test 4", "_Toc16", 160))
    X.append(P("Bu bölüm, 4. aşamadan sonra yürütülen ikinci yeniden eğitim aşamasını ve kilitli test 4'ün sonuçlarını kapsar. "
               "Bölüm 1–12'deki sonuçlar değiştirilmemiştir. Aşamanın planı (veri, cihaz bölmesi, kalibrasyon ölçütü, adaylar, "
               "seçim kuralı ve kilitli test 4'ün analiz planı) eğitimden önce protokol_v5 olarak; takvimin kaldırılması ek 1, "
               "kilitli test 4'ün gerçek fotoğrafları ve istek planı ek 2, yapay görsellerle ilgili sapmalar ve C2PA kararı ek 3 "
               "olarak, her biri testten önce SHA-256 özetiyle kaydedilmiştir."))
    X.append(H2("13.1. Amaç"))
    X.append(P("Kilitli test 3'te eşik yeni telefonlara tam taşınmamış ve yakalama oranı ölçülememişti. Bu aşamanın iki hedefi "
               "önceden yazılmıştır: **H1:** günümüz telefonlarıyla çekilmiş gerçek fotoğraflarda gerçek doğruluğu ≥ 0,90; "
               "**H2:** yeni Gemini/ChatGPT görsellerinde yakalama ≥ 0,85. İkisi de yalnızca kilitli test 4'te, bir kez ölçülür. "
               "Kilitli test 2 ve 3'ün gerçek fotoğrafları kullanıcı kararıyla bu aşamada eğitim ve kalibrasyon verisi olarak "
               "kullanılmıştır; kilitli test 2'nin 52 Gemini görseli ise ek 1 ile yalnızca kalibrasyona alınmıştır. Bu yüzden "
               "kilitli test 2 ve 3 artık bağımsız test değildir; Bölüm 11 ve 12'deki sonuçları yalnızca kendi aşamalarının "
               "sonucudur. Kilitli test 1 hiçbir adımda kullanılmamıştır."))
    X.append(H2("13.2. Veri setleri ve lisansları"))
    X.append(P("4. aşamanın verisi aynı bölmeyle korunmuş, aşağıdaki kaynaklar eklenmiştir. Veri 8 Aralık'ta dondurulmuş; "
               f"kopya kontrolünden sonra manifestte {binlik(oz['toplam'])} satır kalmıştır (eğitim {binlik(on('train'))}, "
               f"kalibrasyon {binlik(on('cal'))}). Kimin hazırladığı belli olmayan küçük Hugging Face setleri "
               f"(bitmind/nano-banana, {n('cal | ek_bitmind_nano_banana')} görsel) eğitime, eşiğe ve seçime girmemiş, yalnızca "
               "ek değerlendirme satırı olarak raporlanmıştır."))
    wl = list(csv.DictReader(open(R5 / "wikimedia_v5_lisans.csv", encoding="utf-8")))
    from collections import Counter
    lc = Counter(r["lisans"] for r in wl)
    X.append(stil(CAP_TABLE(15, "Aşama 5'te eklenen ya da genişletilen veri (manifestteki satır sayıları)")))
    X.append(TABLE(
        ["Kaynak", "Lisans", "Eğitim", "Kalibrasyon"],
        [["Wikimedia Commons [26]: 2022 ve sonrası günümüz telefonlarıyla çekilmiş özgün fotoğraflar",
          f"Dosya başına; {len(wl)} kaydın {S(str(lc.get('CC BY-SA 4.0', 0)), 'i')} CC BY-SA 4.0, {S(str(lc.get('CC0', 0)), 'i')} CC0, "
          f"{S(str(lc.get('CC BY 4.0', 0)), 'i')} CC BY 4.0", str(n("train | wiki5")), str(n("cal | wiki5_cal"))],
         ["Kilitli test 2'nin gerçekleri (proje kapsamında toplandı)", "Proje içi", "–", str(n("cal | kilitli2_gercek_cal"))],
         ["Kilitli test 3'ün gerçekleri (iPhone 17 eğitimde; Xiaomi ve Redmi kalibrasyonda)", "Proje içi",
          str(n("train | kilitli3_gercek")), str(n("cal | kilitli3_gercek_cal"))],
         ["Kilitli test 2'nin Gemini görselleri (ek 1; yalnızca kalibrasyon)", "Proje içi", "–", "52"],
         ["MLLM görsel tespiti seti [25]: Nano Banana 2, GPT Image 2, Qwen Image 2.1, FLUX.2", "Apache-2.0",
          str(on("train | mllm_")), str(on("cal | mllm_"))],
         ["Community Forensics, ticari alt küme [24]: 11 üretici", "CC BY 4.0", str(on("train | cf_")), "–"],
         ["Telefon kaydı benzetimi (MLLM NB2 / GPT Image 2 kalibrasyon kopyaları ve 60 gerçek: 2× büyütme + JPEG 87)",
          "Kaynağıyla aynı", "–", f"{n('cal | sim_tel_nb2') + n('cal | sim_tel_gpt2')} + {n('cal | sim_tel_gercek')}"]],
        [3650, 2420, 1300, 1700]))
    X.append(H2("13.3. Cihaz ve üretici bölmesi"))
    nc = Counter(r["bolme"] for r in csv.DictReader(open(R5 / "cihaz_tablosu.csv", encoding="utf-8")))
    X.append(P("Gerçek fotoğraflar yine telefon **modeline** göre bölünmüştür. Cihaz tablosu model çıktısı görülmeden önce "
               f"yazılmış; {nc['train'] + nc['cal']} cihazın {S(str(nc['train']), 'i')} eğitimde, {S(str(nc['cal']), 'i')} kalibrasyondadır ve iki "
               "taraf arasında ortak cihaz yoktur. Çıkış yılı 2022 ve sonrası olan modeller “günümüz” sayılmıştır "
               f"(eğitimde {len(oz['gunumuz_cihaz']['train'])} model ve {oz['gunumuz_gercek_n']['train']} fotoğraf, kalibrasyonda "
               f"{len(oz['gunumuz_cihaz']['cal'])} model ve {oz['gunumuz_gercek_n']['cal']} fotoğraf). Kilitli test 3'teki en zayıf "
               "telefon olan iPhone 17 eğitime, kilitli test 2 ve 3'ün Xiaomi/Redmi modelleri kalibrasyona sabit olarak "
               "atanmıştır. Kilitli test 4'ün telefonları önceden bilinmediğinden testte “eğitimde görülmüş / görülmemiş” "
               "ayrımı ayrıca raporlanmıştır."))
    X.append(P("Eşik t*, kalibrasyonda iki hedefin aynı anda en iyi sağlandığı noktadır: min(R_M(t) − 0,90; C_GC(t) − 0,85) "
               "en büyük yapılır. R_M günümüz telefonlarının (cihaz başına eşit ağırlıklı) gerçek doğruluğu, C_GC Gemini/ChatGPT "
               "ailesindeki birimlerin (telefon setindeki 24 görsel, kilitli test 2'nin 52 Gemini görseli, telefon kaydı "
               "benzetimleri, MLLM NB2 ve GPT Image 2 Hybrid, HF gpt-image-2, nano-banana-pro ve gpt-image-1.5) ortalama "
               "yakalamasıdır. Ana ölçüt, gerçek tarafta günümüz telefonları ve eski telefonlar, yapay tarafta Gemini/ChatGPT "
               "ailesi, eğitimde görülmemiş üreticiler ve OpenFake doğrulama yapaylarından oluşan, birim dışarıda bırakmalı "
               "dengeli doğruluktur."))
    X.append(H2("13.4. Kopya ve sızıntı kontrolleri"))
    X.append(P(f"Yeni indirilen {binlik(L(cak['yeni_dosya']))} dosya SHA-256 ile data/raw altının tamamıyla, algısal özetle (dHash ya "
               "da pHash ≤ 6) kilitli test 1–3 ile ve kendi içinde karşılaştırılmıştır. "
               f"{L(cak['sha_eslesme'])} birebir kopya, kilitli setlere algısal olarak yakın {L(cak['kilitli_algisal_cakisma'])} dosya ve "
               f"yeni setlerin kendi içindeki {L(cak['yeni_ici_algisal_cift'])} algısal çiftin ikincisi çıkarılmış; toplam "
               f"{L(cak['haric_tutulan'])} dosya dışarıda bırakılmıştır."))
    yg, yy = siz["yapay_gercek_dagilim"], siz["yapay_yapay_dagilim"]
    X.append(P("Kilitli test 4'te model çalıştırılmadan aynı kontroller yapılmıştır. İki Drive klasöründen inen 122 gerçek "
               "fotoğraftan 5'i dışlanmıştır: WhatsApp adı taşıyan 2 dosya, Samsung'un yapay zekâ düzenleme kaydını (C2PA) "
               f"taşıyan 1 fotoğraf ve 2 algısal kopya. Kalan {env['dahil_gercek']} fotoğraf ile kullanıcının ürettiği "
               f"{env['dahil_yapay']} yapay görsel, {binlik(env['karsilastirilan_ozet'])} özetle (kilitli test 1–3, telefon setleri ve "
               "v5'in bütün eğitim ve kalibrasyon dosyaları) karşılaştırılmış; çakışma bulunmamıştır. Yapayların kilitli test 4 "
               "gerçeklerinden türetilip türetilmediği ayrıca, kırpma ve aynaya dayanıklı dHash/pHash ve 32×32 korelasyonla "
               "denetlenmiştir. Yapaylar arasında şüpheli çift çıkmamış (en küçük dHash "
               f"{yy['min_d']}, pHash {yy['min_p']}), yapay ile gerçek arasında gevşek eşiği (≤ 10 bit ya da korelasyon ≥ 0,90) "
               f"aşan {len(siz['yapay_gercek_eslesme'])} çift gözle incelenmiş ve hiçbirinin türetme olmadığı görülmüştür "
               "(ayçiçeği tarlası ile dağ manzarası, deniz feneri ile Kız Kulesi gibi yalnızca tema ya da kompozisyon benzerliği). "
               "Hiçbir yapay görsel çıkarılmamıştır."))
    X.append(H2("13.5. C2PA kaydı ve dışlama kararı"))
    c2 = siz["c2pa_ozet"]
    X.append(P("C2PA [20] kayıtlarının tam bayt taraması 76 yapay görselin hepsinde içerik kimliği ve “trainedAlgorithmicMedia” "
               f"kaynak türü bulmuştur. {c2['parentOf']} Gemini görselinde “parentOf” ilişkili bir bileşen (ingredient) kaydı vardır. "
               "Bu kayıtlar önce girdi görselli üretim işareti olarak yorumlanmış, inceleme sonrasında bu karar testten önce geri "
               "alınmıştır: bütün bileşen bağlantıları dosyanın kendi içindeki önceki manifeste gitmekte (dış bağlantı "
               f"{c2['ingredient_dis_baglanti']}), bütün manifestleri Google imzalamakta ve eylemler Gemini'nin olağan zincirini "
               "(oluşturma → görünmez SynthID [29] filigranı ekleme; telefonda ayrıca açma, büyütme ve dönüştürme) "
               "göstermektedir. Girdi görselinin işareti olan “inputTo” ilişkisi ve kamera kaynağını gösteren “digitalCapture” "
               f"türü hiçbir dosyada yoktur. Kilitli test 2'nin 52 Gemini görseli de "
               "aynı yapıyı taşımaktadır. Bu yüzden ek 3'te “parentOf ya da bileşen kaydı tek başına dışlama nedeni değildir; "
               "inputTo ya da dosya dışı bir bileşen dışlama nedenidir” kuralı kaydedilmiştir."))
    X.append(H2("13.6. Eğitim, adaylar ve seçim"))
    X.append(P("Ortak tarif 4. aşamadaki A modelinin tarifidir (CLIP ViT-L/14 [18], sınıflar dengeli, kısa kenar ≥ 512). Bütün "
               "adaylara sınıftan bağımsız bir “düşük çözünürlük zinciri” artırması eklenmiştir: %30 olasılıkla görsel 0,4–0,8 "
               "oranında küçültülür, JPEG 75–95 ile kaydedilir ve eski boyuta büyütülür. Amaç, telefona kaydedilmiş ve büyütülmüş "
               "Gemini/ChatGPT görsellerinin biçimini iki sınıfta da göstermektir. Önceden sıralanan adaylar şunlardır: base (son "
               "4 blok); b8 (son 8 blok ve katman bazlı öğrenme oranı düşüşü 0,85 [27]); b8_ema (öğrenme oranı 1,5·10⁻⁵, 8 epoch, "
               "ağırlıkların üstel ortalaması 0,999 [28], ağırlık sönümü 0,1); _w (günümüz telefon gerçekleri ×3, güncel üretici "
               "yapayları ×2); iki ek tohum ve üçünün puan ortalaması olan E3 topluluğu; düşük çözünürlük artırmasının kapalı "
               "olduğu ablasyon (_nolr); 336 giriş (_r336). Seçim kuralı: ana ölçütü en yüksek aday; fark 0,005'ten küçükse "
               "hedef marjı büyük olan, sonra tek model, sonra az bloklu olan; seçilen aday boyut kontrolünden geçmelidir."))
    rows = []
    ad = {"v5_base": "base (son 4 blok)", "v5_b8": "b8 (son 8 blok, katman düşüşü)", "v5_b8_ema": "b8_ema (EMA, 8 epoch)",
          "v5_b8_ema_w": "b8_ema_w (ağırlıklandırma; tohum 0)", "v5_b8_ema_w_s1": "b8_ema_w, tohum 1",
          "v5_b8_ema_w_s2": "b8_ema_w, tohum 2", "E3_v5_b8_ema_w": "E3 topluluğu (3 tohum)",
          "v5_b8_ema_w_nolr": "b8_ema_w_nolr (ablasyon)", "v5_b8_ema_w_r336": "b8_ema_w_r336 (336 giriş; seçilen)"}
    for a in ["v5_base", "v5_b8", "v5_b8_ema", "v5_b8_ema_w", "v5_b8_ema_w_s1", "v5_b8_ema_w_s2", "E3_v5_b8_ema_w",
              "v5_b8_ema_w_nolr", "v5_b8_ema_w_r336"]:
        t = sec["tablo"][a]
        ep = "–" if a.startswith("E3") else str(J(f"deneme_{a}.json")["en_iyi_epoch"])
        rows.append([ad[a], ep, tr(t["ana"]), ("+" if t["hedef_marji"] >= 0 else "") + tr(t["hedef_marji"]),
                     tr(t["modern_gercek"]), tr(t["guncel_yakalama"]), tr(t["auc"])])
    X.append(stil(CAP_TABLE(16, "Aşama 5 kalibrasyon sonuçları (52 Gemini görseli dahil; t* eşiğinde)")))
    X.append(TABLE(["Aday", "En iyi epoch", "Ana ölçüt", "Hedef marjı", "Günümüz gerçek", "Gemini/ChatGPT yakalama", "AUC"],
                   rows, [2870, 800, 1000, 1000, 1100, 1300, 1000], bold_rows=(8,)))
    mx = max(v["ort_mutlak_fark"] for k_, d in boy.items() if isinstance(d, dict) and "varyantlar" in d
             for v in d["varyantlar"].values())
    X.append(P(f"Ana ölçütü en yüksek aday 336 girişli model olmuştur ({tr(sec['tablo'][kur['model']]['ana'])}; en yakın aday "
               f"E3 topluluğu {tr(sec['tablo']['E3_v5_b8_ema_w']['ana'])}). Model boyut kontrolünden geçmiştir: Galaxy A17, VISION "
               "ve günümüz telefonu kalibrasyon fotoğraflarının yeniden sıkıştırılmış, küçültülmüş, PNG'ye çevrilmiş ve 2 kat "
               f"büyütülmüş kopyalarında ortalama mutlak puan farkı en çok {tr(mx)} olmuştur. Eşik {tr(kur['esik'], 2)}, belirsiz bant "
               f"{tr(kur['bant_alt'], 3)}–{S(tr(kur['bant_ust'], 3), 'dir')}. Aynı tarifin üç tohumu arasında ana ölçüt "
               f"{tr(sec['tablo']['v5_b8_ema_w_s2']['ana'])}–{tr(sec['tablo']['v5_b8_ema_w_s1']['ana'])} aralığında değişmiştir; "
               "adaylar arasındaki farkların çoğu bu oynamadan küçüktür. Düşük çözünürlük artırmasını kapatmak sonucu belirgin "
               f"değiştirmemiştir ({tr(sec['tablo']['v5_b8_ema_w_nolr']['ana'])}). Tohum 2 koşusunda kesintiden devam ederken veri "
               "sırasının ilk epoch'u tekrarladığı bir hata bulunmuş, düzeltilmiş ve koşu baştan yeniden yapılmıştır. "
               "Seçilen modelin kalibrasyondaki telefon kaydı alt kümelerinde yakalaması daha düşüktür: telefon setindeki 24 "
               f"Gemini/ChatGPT görselinde {tr(tk['gercek_24'])}, kilitli test 2'nin 52 Gemini görselinde {S(tr(tk['kilitli2_52']), 'dir')}."))
    X.append(H2("13.7. Kilitli test 4: tasarım"))
    X.append(P(f"Set {g5['n_gercek']} gerçek fotoğraf (Galaxy A15 39, Galaxy S23 Ultra 38, Galaxy S24+ 33, iPhone 13 7; iki "
               f"kişi klasörü) ve {g5['n_yapay']} yapay görselden (Gemini 70, ChatGPT 6) oluşur. Yapay görseller, gerçek "
               "fotoğrafların önizlemelerine bakılarak yazılan 80 istekle kullanıcı tarafından tek tek, girdi görseli "
               "yüklenmeden üretilmiştir. Plan tek numaralı istekleri Gemini'ye, çiftleri ChatGPT'ye vermeyi öngörüyordu; ChatGPT "
               "kotası dolduğu için üreticiler dengesiz kalmış ve dosya adlarına istek numarası yazılmamıştır. Bu nedenle ek 3 ile, "
               "test öncesinde, istek bazında eşleşme ve üretici karşılaştırması yapılmamasına, analizin “yapay” sınıfı üzerinden, "
               "üretici klasörünün yalnızca betimleyici alt grup olarak verilmesine karar verilmiştir. Kullanıcının bildirdiği 73 "
               "Gemini görselinden klasörde 70'i bulunmuştur. Test, protokol ve 193 dosyanın özetleri doğrulandıktan ve ön işlemin "
               "kalibrasyonla aynı puanları verdiği denetlendikten sonra (en büyük fark 0,003) bir kez çalıştırılmıştır. v5 "
               "birincil model, 4. aşamanın A modeli (v4 A) karşılaştırma modelidir."))
    X.append(H2("13.8. Kilitli test 4: sonuçlar"))
    rows = []
    for m, lab in (("v5", f"v5 ({kur['model']}), eşik {tr(kur['esik'], 2)}"), ("v4A", "v4 A (v4_l14_l4), eşik 0,081")):
        o = G[m]
        rows.append([lab, f"{o['gercek_dogru']['k']}/{o['n_gercek']} = {tr(o['gercek_dogru']['oran'])} {ci(o['gercek_dogru']['wilson'])}",
                     f"{o['yakalama']['k']}/{o['n_yapay']} = {tr(o['yakalama']['oran'])} {ci(o['yakalama']['wilson'])}",
                     f"{tr(o['dengeli'])} {ci(o['dengeli_bootstrap_95'])}", f"{tr(o['auc'])} {ci(o['auc_bootstrap_95'])}"])
    X.append(stil(CAP_TABLE(17, "Kilitli test 4: genel sonuçlar (köşeli parantezde %95 aralık: oranlar için Wilson, dengeli "
                                "doğruluk ve AUC için telefon/üretici içinde bootstrap)")))
    X.append(TABLE(["Model ve kural", "Gerçek doğruluğu (H1 ≥ 0,90)", "Yakalama (H2 ≥ 0,85)", "Dengeli doğruluk", "AUC"],
                   rows, [2170, 1900, 1900, 1550, 1550], bold_rows=(0,)))
    T = k4["telefon_uretici"]
    order = ["Samsung Galaxy S24+", "Samsung Galaxy A15", "Samsung Galaxy S23 Ultra", "Apple iPhone 13", "Gemini", "ChatGPT"]
    rows = []
    for t in order:
        d = T[t]
        k = "gercek_dogru" if "gercek_dogru" in d["v5"] else "yakalama"
        nn = d["v5"]["n_gercek"] + d["v5"]["n_yapay"]
        rows.append([t + (" (betimleyici)" if t == "ChatGPT" else ""), str(nn),
                     "gerçek doğruluğu" if k == "gercek_dogru" else "yakalama"] +
                    [f"{tr(d[m][k]['oran'])} {ci(d[m][k]['wilson'], 2)}" for m in ("v5", "v4A")])
    X.append(stil(CAP_TABLE(18, "Kilitli test 4: telefon ve üretici bazında sonuçlar (%95 Wilson aralığı)")))
    X.append(TABLE(["Telefon / üretici", "n", "Ölçü", "v5", "v4 A"], rows, [2570, 600, 1700, 2100, 2100]))
    b5 = g5["bant"]
    X.append(P(f"v5, gerçek fotoğrafların {S(str(g5['gercek_dogru']['k']), 'ine')} ({pct(g5['gercek_dogru']['oran'])}) “gerçek” "
               f"demiş, yapay görsellerin ise yalnızca {S(str(g5['yakalama']['k']), 'ini')} ({pct(g5['yakalama']['oran'])}) "
               f"yakalamıştır. Dengeli doğruluk {S(tr(g5['dengeli']), 'dir')}. Önceden yazılan iki hedef de sağlanmamıştır. v4 A "
               f"aynı sette gerçeklerin {S(pct(g4['gercek_dogru']['oran']), 'ine')} “gerçek” demiş, yapayların "
               f"{S(pct(g4['yakalama']['oran']), 'ini')} yakalamıştır (dengeli {tr(g4['dengeli'])}). Eşli karşılaştırmada v5 "
               f"gerçeklerde {es['gercek']['v5_dogru_v4A_yanlis']} fotoğrafı daha doğru, {es['gercek']['v5_yanlis_v4A_dogru']} "
               f"fotoğrafı daha yanlış (McNemar kesin p = {tr(es['gercek']['mcnemar_kesin_p'], 3)}), yapaylarda "
               f"{es['yapay']['v5_dogru_v4A_yanlis']} görseli daha doğru, {es['yapay']['v5_yanlis_v4A_dogru']} görseli daha yanlış "
               f"(p = {tr(es['yapay']['mcnemar_kesin_p'], 3)}) sınıflandırmıştır. Dengeli doğruluk farkı "
               f"{tr(es['dengeli_fark']['fark'])}, %95 aralığı {ci(es['dengeli_fark']['bootstrap_95'])}; iki model arasında anlamlı bir "
               f"fark yoktur. Üç bantla v5 gerçeklerin {S(str(b5['gercek']['yapay']), 'ine')} “yapay”, yapayların {S(str(b5['yapay']['gercek']), 'ine')} "
               "“gerçek” demiştir. Telefon modeli eğitimde görülmüş (Galaxy A15) ve görülmemiş telefonlarda gerçek doğruluğu "
               f"benzerdir ({tr(k4['gorulme']['eğitimde görülmüş']['v5']['gercek_dogru']['oran'])} ve "
               f"{tr(k4['gorulme']['görülmemiş']['v5']['gercek_dogru']['oran'])})."))
    X.append(stil(IMG(rid, SEKIL, 131, "Kilitli test 4'teki 117 gerçek ve 76 yapay görselin v5 ve v4 A puan dağılımı")))
    X.append(stil(CAP("Şekil", "Sekil", 13, "Kilitli test 4: gerçek ve yapay görsellerin puan dağılımı (logit ekseni). Dikey "
                      "çizgiler tek eşikleri, gri alanlar belirsiz bantları gösterir.")))
    X.append(H2("13.9. Yorum"))
    X.append(P("Gerçek tarafında v5, kilitli test 3'teki düşüşü tekrarlamamış ve v4 A'dan biraz daha iyi sonuç vermiştir; ancak "
               f"kalibrasyondaki günümüz telefonu doğruluğuna ({tr(kal['modern_gercek'])}) ve 0,90 hedefine ulaşamamıştır. Asıl "
               f"başarısızlık yapay taraftadır: kalibrasyonda {tr(kal['guncel_yakalama'])} olan Gemini/ChatGPT yakalaması testte "
               f"{tr(g5['yakalama']['oran'])} düzeyine düşmüştür. AUC'nin de kalibrasyondaki {tr(kal['auc'])} değerinden "
               f"{tr(g5['auc'])} düzeyine inmesi, sorunun yalnızca eşikte değil, modelin bu yeni görselleri gerçeklerden ayırma "
               "gücünde olduğunu gösterir; test sonrasında yapılan açıklayıcı bir eşik taramasında iki hedefi birlikte sağlayan bir "
               "eşik yoktur. Bunun bir uyarı işareti kalibrasyonda vardı: telefonla kaydedilmiş Gemini/ChatGPT alt kümelerinde "
               "yakalama ortalamanın belirgin biçimde altındaydı ve Gemini/ChatGPT ailesinin ortalamasını web kaynaklı alt gruplar "
               "yükseltiyordu. Kilitli test 4'ün yapayları, gerçek fotoğraflara benzeyen gündelik sahneler (yemek, manzara, iç "
               "mekân) için yazılmış isteklerle telefonda üretilmiştir; bu, kalibrasyondaki yapaylardan daha zor ve gerçeklere daha "
               "yakın bir dağılımdır. Aynı kalibrasyon setinde dokuz aday karşılaştırıldığı için seçilen modelin kalibrasyon değeri "
               "de bir ölçüde iyimserdir. Önceden kaydedilen kural gereği test sonucuna göre model, eşik ve bantlar "
               "değiştirilmemiştir; demo, kilitli test 4'ün gerçek rakamlarıyla güncellenmiştir."))
    X.append(H2("13.10. Sınırlılıklar"))
    for t in [
        "**Üretici dengesizliği:** Yapay görsellerin 70'i Gemini, 6'sı ChatGPT'dir. ChatGPT sonucu yalnızca betimleyicidir; "
        "yakalama oranı fiilen Gemini'nin yakalama oranıdır. Kullanıcının bildirdiği 73 Gemini görselinin 70'i klasörde "
        "bulunmuştur.",
        "**Küçültme oranı:** Ön işlem bütün görselleri aynı kısa kenara indirip JPEG 90 ile yeniden sıkıştırdığından biçim "
        "farkı (PNG, JPEG, HEIF) büyük ölçüde silinir. Ancak gerçekler yaklaşık 3,4–4,6 kat, Gemini görselleri 2,3–2,6 kat, "
        "ChatGPT görselleri 1,4–1,6 kat küçültülür; bu farkın etkisi ayrıca sınanmamıştır.",
        "**Tek seferlik ve küçük test:** Test bir kez çalıştırılmıştır; 117 gerçek fotoğraf dört telefondan ve iki kişi "
        "klasöründen, 76 yapay görsel tek kişinin isteklerinden gelir. Fotoğraflar bağımsız olmadığından aralıklar belirsizliği "
        "olduğundan az gösterebilir; iPhone 13 sonucu 7 fotoğrafa dayanır.",
        "**Kullanılmış testler:** Kilitli test 2 ve 3'ün gerçekleri ile kilitli test 2'nin Gemini görselleri bu aşamada "
        "eğitim ya da kalibrasyonda kullanılmıştır; bu setler artık bağımsız test değildir.",
        "**Gelecek çalışmalar:** Kalibrasyona, testtekine benzer biçimde telefonda üretilmiş ve gündelik sahneleri gösteren "
        "yapay görseller eklemek; telefon kaydı alt kümelerini ana ölçütte ayrı ve ağır bir birim olarak tutmak; yeni bir "
        "kilitli testi farklı kişilerden ve dengeli üreticilerden toplamak.",
    ]:
        X.append(stil(LI(t)))
    return stil("".join(X))


REFS = [
    "[27] H. Bao, L. Dong, S. Piao ve F. Wei, “BEiT: BERT pre-training of image transformers,” ICLR 2022. arXiv:2106.08254",
    "[28] B. T. Polyak ve A. B. Juditsky, “Acceleration of stochastic approximation by averaging,” SIAM Journal on Control "
    "and Optimization, c. 30, s. 4, ss. 838–855, 1992. DOI: 10.1137/0330046",
    "[29] S. Gowal ve ark., “SynthID-Image: Image watermarking at internet scale,” arXiv:2510.09263, 2025.",
]


def ref_para(x, text):
    """Kaynakça satırı: var olan [26] paragrafının biçimiyle."""
    s, e = para_with(x, "[26] Wikimedia Commons")
    m = re.match(r"(<w:p\b[^>]*>\s*<w:pPr>.*?</w:pPr>)", x[s:e], flags=re.S)
    from xml.sax.saxutils import escape
    return (m.group(1) + '<w:r><w:rPr><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>')


def docx(girdi, cikti, sayfalar=""):
    u = Path(tempfile.mkdtemp())
    zipfile.ZipFile(girdi).extractall(u)
    d = u / "word" / "document.xml"
    x = d.read_text(encoding="utf-8")
    assert "13. Aşama 5" not in x, "bölüm zaten ekli"
    relp = u / "word" / "_rels" / "document.xml.rels"
    rels = relp.read_text(encoding="utf-8")
    nums = [int(k) for k in re.findall(r'Id="rId(\d+)"', rels)]
    media = u / "word" / "media"
    imgs = [int(k) for k in re.findall(r"image(\d+)\.", " ".join(p.name for p in media.iterdir()))]
    rid, im = f"rId{max(nums) + 1}", f"image{max(imgs) + 1}.png"
    shutil.copy(SEKIL, media / im)
    relp.write_text(rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/'
                                 f'officeDocument/2006/relationships/image" Target="media/{im}"/></Relationships>'), encoding="utf-8")
    ct = (u / "[Content_Types].xml").read_text(encoding="utf-8")
    assert 'Extension="png"' in ct

    # 1) bölüm: "Yapay Zekâ Kullanım Beyanı" başlığından önce, yeni sayfadan
    hits = list(re.finditer(r'<w:p\b[^>]*><w:pPr><w:pStyle w:val="Balk1"/></w:pPr><w:bookmarkStart w:id="\d+" w:name="_Toc13"/>', x))
    assert len(hits) == 1, len(hits)
    sec = section(rid).replace('<w:pPr><w:pStyle w:val="Balk1"/></w:pPr>', '<w:pPr><w:pStyle w:val="Balk1"/><w:pageBreakBefore/></w:pPr>', 1)
    x = x[:hits[0].start()] + sec + x[hits[0].start():]

    # 2) içindekiler: 12. bölüm satırından sonra
    m = re.search(r'<w:p\b(?:(?!</w:p>).)*?w:anchor="_Toc15"(?:(?!</w:p>).)*?</w:p>', x, flags=re.S)
    x = x[:m.end()] + stil(TOC("13. Aşama 5: İnternet Verisiyle Yeniden Eğitim ve Kilitli Test 4", "_Toc16", "29")) + x[m.end():]

    k4 = J("kilitli4_sonuc.json")
    g5, g4 = k4["genel"]["v5"], k4["genel"]["v4A"]
    # 3) özet: 4. aşama paragrafı + 5. aşama paragrafı
    s, e = para_with(x, "4. aşamada (Bölüm 12) model, VISION")
    old = x[s:e]
    new = old.replace("yakalama oranı bağımsız olarak ölçülememiştir.", "yakalama oranı bu testte ölçülememiştir.")
    x = x[:s] + new + x[e:]
    s, _ = para_with(x, "Anahtar kelimeler:")
    x = x[:s] + P("5. aşamada (Bölüm 13) model, günümüz telefonlarından Wikimedia fotoğrafları, kilitli test 2 ve 3'ün gerçekleri "
                  "ve güncel üreticilerin görselleriyle yeniden eğitilmiş; dokuz aday arasından 336 girişli bir CLIP ViT-L/14 "
                  "modeli kalibrasyonla seçilmiştir. Dört telefonla çekilmiş 117 gerçek fotoğraf ve kullanıcının ürettiği 76 "
                  f"Gemini/ChatGPT görselinden oluşan kilitli test 4'te model gerçeklerin {S(pct(g5['gercek_dogru']['oran']), 'ine')} "
                  f"“gerçek” demiş, yapayların ise yalnızca {S(pct(g5['yakalama']['oran']), 'ini')} yakalamıştır (dengeli doğruluk "
                  f"{tr(g5['dengeli'])}, AUC {tr(g5['auc'])}). Önceden yazılan hedefler (≥ 0,90 ve ≥ 0,85) sağlanmamış; önceki "
                  f"modelle (dengeli doğruluk {tr(g4['dengeli'])}) arasında anlamlı fark bulunmamıştır. Kalibrasyondaki başarı, "
                  "telefonda üretilmiş yeni yapay görsellere taşınmamıştır.") + x[s:]

    # 4) Bölüm 10 (sonuç): 4. aşama paragrafından sonra
    s, e = para_with(x, "4. aşama (yeniden eğitim). İnternet veri setleriyle")
    x = x[:e] + P("**5. aşama (ikinci yeniden eğitim).** Günümüz telefonları ve güncel üreticilere yönelik yeniden eğitilen model "
                  "kalibrasyonda iki hedefi de geçmiş, kilitli test 4'te ise geçememiştir: gerçek fotoğrafların "
                  f"{S(pct(g5['gercek_dogru']['oran']), 'ini')} doğru tanımış, yeni Gemini/ChatGPT görsellerinin yalnızca "
                  f"{S(pct(g5['yakalama']['oran']), 'ini')} yakalamıştır. Bu sonuç, projenin ana bulgusunu yapay taraf için de "
                  "doğrulamaktadır: kalibrasyon setinde ölçülen başarı, testteki görsellere benzemeyen bir dağılımdan geldiğinde "
                  "gerçek dünyaya taşınmaz. Bir sonraki adım, kalibrasyonu testtekine benzer biçimde telefonda üretilmiş, gündelik "
                  "sahneli yapay görsellerle güçlendirmek ve yeni bir kilitli testi farklı kişilerden toplamaktır (Bölüm 13.10).") + x[e:]

    # 5) yapay zekâ kullanım beyanı
    s, e = para_with(x, "Arkadaş setinin toplanması, yeniden eğitim kararı")
    x = x[:e] + P("5. aşamada veri setlerinin araştırılması ve indirilmesi, kopya, sızıntı ve C2PA kontrolleri, eğitim kuyruğu, "
                  "kilitli test 4 betikleri, kilitli test 4'ün 80 isteği (görsel oranları claude.ai yardımıyla eklenmiştir), demo "
                  "güncellemesi ve bu bölümün taslağı Claude tarafından hazırlanmış ve çalıştırılmıştır. Kilitli test 2 ve 3'ün "
                  "eğitimde kullanılması, kilitli test 4'ün gerçek fotoğraflarının toplanması ve yapay görsellerin üretilmesi, C2PA "
                  "kararı ve kilitli test 4'ün çalıştırılması kararı tarafımızca verilmiştir.") + x[e:]

    # 6) kaynakça
    s, e = para_with(x, "[26] Wikimedia Commons")
    x = x[:e] + "".join(ref_para(x, r) for r in REFS) + x[e:]

    # 7) içindekiler sayfa numaraları
    if sayfalar:
        pages = sayfalar.split(",")
        tocs = list(re.finditer(r'<w:p\b(?:(?!</w:p>).)*?PAGEREF _Toc\d+(?:(?!</w:p>).)*?</w:p>', x, flags=re.S))
        assert len(tocs) == len(pages), (len(tocs), len(pages))
        for m_, pg in reversed(list(zip(tocs, pages))):
            t = re.sub(r'(<w:fldChar w:fldCharType="separate"/></w:r><w:r>(?:<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)?<w:t>)'
                       r'[^<]*(</w:t>)', lambda mm: mm.group(1) + pg + mm.group(2), m_.group(0), count=1)
            x = x[:m_.start()] + t + x[m_.end():]
    d.write_text(x, encoding="utf-8")
    out = Path(cikti)
    out.unlink(missing_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(u.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(u).as_posix())
    shutil.rmtree(u, ignore_errors=True)
    print("yazıldı:", out)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "sekil":
        sekil()
    elif c == "docx":
        s = sys.argv[sys.argv.index("--sayfalar") + 1] if "--sayfalar" in sys.argv else ""
        docx(sys.argv[2], sys.argv[3], s)
    elif c == "sayfalar":
        from src.v5_rapor_duzelt import sayfalar as sf
        print(sf(sys.argv[2], sys.argv[3]))
