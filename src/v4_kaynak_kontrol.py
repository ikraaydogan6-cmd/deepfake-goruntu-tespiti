"""Rapor kaynaklarını dış kaynaklardan doğrular; ham yanıtları results/rapor/kaynak_kontrol/ altına kaydeder.

DOI'li kaynaklar: api.crossref.org/works/<doi>
DOI'siz bildiriler: Crossref bibliyografik arama (ilk 3 sonuç)
arXiv: export.arxiv.org/api/query?id_list=
Veri setleri/sayfalar: HF API, Kaggle sayfası, c2pa.org (HTTP durum kodu)
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "rapor" / "kaynak_kontrol"
UA = {"User-Agent": "kaynak-kontrol/1.0 (academic reference check)"}


def get(url, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
        except Exception as e:  # ağ hatası: tekrar dene
            err = repr(e)
            time.sleep(3 * (k + 1))
    return None, err.encode()


DOI = {1: "10.1038/s42256-020-00257-z", 6: "10.1146/annurev-vision-093019-115521",
       8: "10.1109/ACCESS.2024.3356122", 21: "10.1145/2980179.2980254"}
ARXIV = {4: "2306.08571", 5: "2403.17608", 6: "2102.09000", 7: "2509.21864", 11: "2509.09495",
         14: "2601.00553", 17: "2110.00476", 22: "2304.07193"}
SEARCH = {2: "CNN-generated images are surprisingly easy to spot... for now Wang Owens Efros",
          3: "Towards universal fake image detectors that generalize across generative models Ojha",
          15: "EfficientNet: Rethinking model scaling for convolutional neural networks Tan Le",
          16: "Deep residual learning for image recognition He Zhang Ren Sun",
          18: "Learning transferable visual models from natural language supervision Radford",
          19: "Grad-CAM: Visual explanations from deep networks via gradient-based localization Selvaraju"}
URL = {9: "https://www.kaggle.com/datasets/birdy654/cifake-real-and-ai-generated-synthetic-images",
       10: "https://www.kaggle.com/datasets/sanketghadge1/openfake-data-20k-img",
       12: "https://huggingface.co/api/datasets/ComplexDataLab/OpenFake",
       13: "https://www.kaggle.com/datasets/cartografia/unbiased-tiny-genimage",
       14: "https://huggingface.co/api/datasets/Rajarshi-Roy-research/Defactify_Image_Dataset",
       20: "https://c2pa.org/specifications/specifications/2.1/guidance/Guidance.html"}


def ozet_crossref(m):
    return {"baslik": (m.get("title") or [""])[0], "dergi": (m.get("container-title") or [""])[0],
            "cilt": m.get("volume"), "sayi": m.get("issue"), "sayfa": m.get("page"),
            "yil": (m.get("issued", {}).get("date-parts") or [[None]])[0][0], "doi": m.get("DOI"),
            "yazarlar": [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in m.get("author", [])]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rapor = {}
    for n, d in DOI.items():
        st, b = get("https://api.crossref.org/works/" + d)
        (OUT / f"k{n}_crossref.json").write_bytes(b)
        if n == 6:
            (ROOT / "results" / "rapor" / "kaynak6_crossref.json").write_bytes(b)
        r = {"yontem": "crossref_doi", "http": st, "bayt": len(b)}
        try:
            r.update(ozet_crossref(json.loads(b)["message"]))
        except Exception as e:
            r["hata"] = repr(e)
        rapor.setdefault(n, []).append(r)
        time.sleep(1)
    for n, q in SEARCH.items():
        st, b = get("https://api.crossref.org/works?rows=3&query.bibliographic=" + urllib.parse.quote(q))
        (OUT / f"k{n}_crossref_arama.json").write_bytes(b)
        r = {"yontem": "crossref_arama", "http": st, "bayt": len(b)}
        try:
            r["adaylar"] = [ozet_crossref(m) for m in json.loads(b)["message"]["items"]]
        except Exception as e:
            r["hata"] = repr(e)
        rapor.setdefault(n, []).append(r)
        time.sleep(1)
    for n, a in ARXIV.items():
        st, b = get("http://export.arxiv.org/api/query?id_list=" + a)
        (OUT / f"k{n}_arxiv.xml").write_bytes(b)
        import re
        t = b.decode("utf-8", "replace")
        ent = t.split("<entry>", 1)[1] if "<entry>" in t else ""
        r = {"yontem": "arxiv", "http": st, "bayt": len(b), "arxiv": a,
             "baslik": " ".join(re.findall(r"<title>(.*?)</title>", ent, re.S)[:1]).split() and
             " ".join(" ".join(re.findall(r"<title>(.*?)</title>", ent, re.S)[:1]).split()),
             "yayin": (re.findall(r"<published>(.*?)</published>", ent) or [None])[0],
             "yazarlar": re.findall(r"<name>(.*?)</name>", ent)[:8],
             "journal_ref": (re.findall(r"<arxiv:journal_ref[^>]*>(.*?)</arxiv:journal_ref>", ent, re.S) or [None])[0],
             "doi": (re.findall(r"<arxiv:doi[^>]*>(.*?)</arxiv:doi>", ent) or [None])[0]}
        rapor.setdefault(n, []).append(r)
        time.sleep(3)
    for n, u in URL.items():
        st, b = get(u)
        r = {"yontem": "url", "url": u, "http": st, "bayt": len(b)}
        if "huggingface.co/api" in u and st == 200:
            j = json.loads(b)
            r.update({"hf_id": j.get("id"), "lisans": (j.get("cardData") or {}).get("license")})
            (OUT / f"k{n}_hf.json").write_bytes(b)
        rapor.setdefault(n, []).append(r)
        time.sleep(1)
    (OUT / "kaynak_kontrol.json").write_text(json.dumps(dict(sorted(rapor.items())), ensure_ascii=False, indent=1),
                                            encoding="utf-8")
    print(json.dumps(dict(sorted(rapor.items())), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
