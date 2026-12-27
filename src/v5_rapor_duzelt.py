"""Rapor düzeltmeleri (kullanıcı talimatı, 8 Aralık). MODEL ÇALIŞTIRMAZ; Word COM KULLANMAZ (XML doğrudan).

  python -m src.v5_rapor_duzelt sekil                 -> results/v5/sekil12_kilitli3_puan_dagilimi.png
                                                         (kilitli3_puanlar.csv'deki kayıtlı puanlardan)
  python -m src.v5_rapor_duzelt docx GIRDI CIKTI [--sayfalar a,b,...]
      1) Şekil 12 görseli yenisiyle değiştirilir (eksen: "yapay puanı (olasılık değildir)")
      2) "12. Aşama 4" başlığı yeni sayfadan başlar (pageBreakBefore)
      3) --sayfalar verilirse içindekiler sayfa numaraları sırayla yazılır
  python -m src.v5_rapor_duzelt sayfalar PDF DOCX     -> içindekiler başlıklarının PDF'teki sayfaları (virgüllü)
"""
import csv
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from src.config import RESULTS

R4, R5 = RESULTS / "v4", RESULTS / "v5"
SEKIL = R5 / "sekil12_kilitli3_puan_dagilimi.png"


def sekil():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from src.v4_kilitli3_test import KURALLAR, MODELLER
    rows = []
    for r in csv.DictReader(open(R4 / "kilitli3_puanlar.csv", encoding="utf-8")):
        rows.append({"telefon": r["telefon"], "v4_l14_l4": float(r["puan_A"]), "mevcut": float(r["puan_mevcut"]),
                     "v4_l14_l4_tel2": float(r["puan_B"])})
    assert len(rows) == 354
    fig, axs = plt.subplots(3, 1, figsize=(9, 8.5), sharex=True)
    lg = lambda p: np.log(np.clip(p, 1e-5, 1 - 1e-5) / (1 - np.clip(p, 1e-5, 1 - 1e-5)))
    renk = {"iPhone 17": "#4C72B0", "Redmi Note 13 Pro 5G (2312DRA50G)": "#DD8452", "Redmi Note 8": "#55A868"}
    bas = {"v4_l14_l4": "A v4_l14_l4 (birincil)", "mevcut": "mevcut clipft_l14_l4",
           "v4_l14_l4_tel2": "B v4_l14_l4_tel2 (betimleyici)"}
    bins = np.linspace(-12, 8, 61)
    for ax, m in zip(axs, MODELLER):
        ax.hist([lg(np.array([r[m] for r in rows if r["telefon"] == tel])) for tel in renk], bins=bins, stacked=True,
                color=list(renk.values()), label=[f"{tel} (n={sum(r['telefon'] == tel for r in rows)})" for tel in renk])
        for k, (mm, t, alt, ust) in KURALLAR.items():
            if mm != m:
                continue
            ek = "ek4 tek eşik" if (m == "mevcut" and alt is not None) else "tek eşik"
            ax.axvline(lg(t), color="k", lw=1.6, ls="--" if ek == "ek4 tek eşik" else "-", label=f"{ek} {t:.3f}")
            if alt is not None:
                ax.axvspan(lg(alt), lg(ust), color="grey", alpha=0.25, label=f"belirsiz bant {alt:.3f}–{ust:.3f}")
        ax.set_title(bas[m], fontsize=10, loc="left")
        ax.set_ylabel("fotoğraf sayısı")
        ax.legend(fontsize=7, loc="upper left")
        ax.spines[["top", "right"]].set_visible(False)
    ticks = [1e-4, 1e-3, 0.01, 0.05, 0.2, 0.5, 0.8, 0.95, 0.99]
    axs[-1].set_xticks(lg(np.array(ticks))); axs[-1].set_xticklabels([str(t) for t in ticks])
    axs[-1].set_xlabel("yapay puanı (olasılık değildir; logit ekseni). Eşiğin solu = 'gerçek' (doğru karar)")
    fig.suptitle("Kilitli test 3: 354 gerçek fotoğrafın puan dağılımı", fontsize=11)
    fig.tight_layout()
    fig.savefig(SEKIL, dpi=130)
    print("yazıldı:", SEKIL)


def docx(girdi, cikti, sayfalar=""):
    u = Path(tempfile.mkdtemp())
    zipfile.ZipFile(girdi).extractall(u)
    d = u / "word" / "document.xml"
    x = d.read_text(encoding="utf-8")
    rels = (u / "word" / "_rels" / "document.xml.rels").read_text(encoding="utf-8")
    # 1) Şekil 12: "12. Aşama 4" bölümündeki tek görsel
    b = x.find('w:name="_Toc15"')
    emb = re.findall(r'r:embed="(rId\d+)"', x[b:])
    assert len(emb) == 1, emb
    hedef = re.search(r'Id="%s"[^>]*Target="media/([^"]+)"' % emb[0], rels).group(1)
    shutil.copy(SEKIL, u / "word" / "media" / hedef)
    # 2) 12. bölüm yeni sayfadan
    i = x.rfind("<w:p ", 0, b)
    j = x.find("</w:pPr>", i)
    par = x[i:j]
    assert "Aşama 4" in x[b:b + 300] and "<w:pStyle" in par
    if "pageBreakBefore" not in par:
        x = x[:j] + "<w:pageBreakBefore/>" + x[j:]
    # 3) içindekiler sayfa numaraları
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


def toc_basliklari(docx_yol):
    x = zipfile.ZipFile(docx_yol).read("word/document.xml").decode("utf-8")
    out = []
    for m in re.finditer(r'<w:p\b(?:(?!</w:p>).)*?PAGEREF (_Toc\d+)(?:(?!</w:p>).)*?</w:p>', x, flags=re.S):
        metin = "".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", m.group(0)))
        metin = re.sub(r"\d+$", "", metin).strip()
        out.append((m.group(1), metin))
    return out


def sayfalar(pdf, docx_yol):
    import fitz
    doc = fitz.open(pdf)
    txt = [re.sub(r"\s+", " ", p.get_text()) for p in doc]
    basl = toc_basliklari(docx_yol)
    # içindekiler sayfalarını atla: son başlık metninin geçtiği ilk sayfa içindekilerdir
    res = []
    for _, metin in basl:
        # içindekiler satırı başlıktan sonra nokta çizgisi taşır; gövdedeki başlık taşımaz
        pat = re.compile(re.escape(metin[:40]) + r"(?!.{0,40}?\.{5})")
        k = next(k for k in range(1, len(txt)) if pat.search(txt[k]))
        res.append(str(k + 1))
    return ",".join(res)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "sekil":
        sekil()
    elif c == "docx":
        s = sys.argv[sys.argv.index("--sayfalar") + 1] if "--sayfalar" in sys.argv else ""
        docx(sys.argv[2], sys.argv[3], s)
    elif c == "sayfalar":
        print(sayfalar(sys.argv[2], sys.argv[3]))
