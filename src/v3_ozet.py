"""results/v3/deneme_*.json -> kısa tablo (Markdown), denemeler.md ve sabah özeti için."""
import json

from src.config import RESULTS


def rep_of(d):
    if "kalibrasyon" in d:
        return d["kalibrasyon"]
    return d.get("v3_onislem")


def row(name, d):
    r = rep_of(d)
    if not r or "dengeli" not in r:
        return None
    b = r["dengeli"]
    cg = b["cihaz_gercek_dogru"]
    y = b["yakalama"]
    return (f"| {name} | {r['ana']:.3f} | {b['dengeli_dogruluk']:.3f} | {r['auc_telefon_vs_yapay']:.3f} | "
            f"{b['gercek_dogru_cihaz_esit']:.3f} | {cg.get('Samsung Galaxy A17', float('nan')):.3f} | "
            f"{y.get('gemini_chatgpt', float('nan')):.3f} | {y.get('openfake_val_fake', float('nan')):.3f} | "
            f"{y.get('hf_cal_fake', float('nan')):.3f} | {r['birincil']:.3f} |")


HEAD = ("| deneme | ana (dengeli, çapraz katlı) | dengeli (en iyi eşik) | AUC tel. vs yapay | gerçek-doğru (cihaz eşit) | "
        "gerçek-doğru Galaxy A17 | yakalama Gemini/ChatGPT | yakalama OpenFake val | yakalama yeni üretici (HF) | "
        "eski birincil (%10 YY) |\n|" + "---|" * 10)


def fixed_row(name, r):
    b = r["dengeli_bu_esikte"]
    y = {g: r["gruplar"] for g in ()}
    gr = r["gruplar"]
    ga = 1 - gr["galaxy_a17"]["yapay_dedi"]
    return (f"| {name} | – | {b['dengeli_dogruluk']:.3f} | {r['auc_telefon_vs_yapay']:.3f} | {b['gercek_dogru_cihaz_esit']:.3f} | "
            f"{ga:.3f} | {r['yakalama']['gemini_chatgpt']:.3f} | {r['yakalama']['openfake_val_fake']:.3f} | "
            f"{r['yakalama']['hf_cal_fake']:.3f} | – |")


def table():
    out = [HEAD]
    ref = RESULTS / "v3" / "deneme_v2_patchscale_referans.json"
    if ref.exists():
        d = json.load(open(ref, encoding="utf-8"))
        out.append(fixed_row("v2 (2. aşama, demodaki hâli: kendi ön işlemi, eşik 0,5)", d["v2_onislem_esik_0.5"]))
        r = d["v2_onislem_yalniz_esik_ayari"]
        out.append(row("v2_yalniz_esik_ayari (kendi ön işlemi)", {"kalibrasyon": r}))
    for p in sorted((RESULTS / "v3").glob("deneme_*.json"), key=lambda p: p.stat().st_mtime):
        d = json.load(open(p, encoding="utf-8"))
        if p == ref:
            d = {"kalibrasyon": d["v3_onislem"]}
            x = row("v2_3asama_onislemi", d)
        else:
            x = row(p.stem[7:], d)
        if x:
            out.append(x)
    return "\n".join(out)


if __name__ == "__main__":
    print(table())
