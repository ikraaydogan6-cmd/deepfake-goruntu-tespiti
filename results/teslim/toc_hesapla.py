"""Proje_Dosyasi.pdf içinde başlıkların sayfalarını bulur -> toc_sayfalar.json (sayfa numarası = PDF sayfası)."""
import json, re, sys
import pymupdf
d = pymupdf.open("results/teslim/Proje_Dosyasi.pdf")
src = open("results/teslim/proje_dosyasi_olustur.js", encoding="utf-8").read()
blok = src[src.index("const TOC_GIR"):src.index("const icindekiler")]
basliklar = re.findall(r'\["([^"]+)", [01]\]', blok)
sayfa = {}
for b in basliklar:
    for i in range(2, len(d)):  # kapak (1) ve içindekiler (2) atlanır
        satirlar = [s.strip() for s in d[i].get_text().splitlines()]
        if b in satirlar:
            sayfa[b] = i + 1
            break
eksik = [b for b in basliklar if b not in sayfa]
json.dump(sayfa, open("results/teslim/toc_sayfalar.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(d), "sayfa;", "eksik:", eksik)
print(sayfa)
