"""v4 model seçimi (protokol_v4 §7). Yalnızca kalibrasyon sonuçlarına bakar.

  python -m src.v4_sec -> results/v4/secim.json, results/v4/secim.md, results/v4/v4_kural.json
Kural:
  1. Ana ölçütü (çapraz katlı dengeli doğruluk) en yüksek aday. Fark < 0,01 ise A (v4_l14_l4; v3 tarifinin aynısı).
  2. Seçilen aday boyut kontrolünden geçmeli (her varyantta ort. mutlak fark <= 0,05 ve yanlış 'yapay' artışı <= 10 puan).
     Geçmezse öbür aday denenir; o da geçmezse A seçilir ve uyarı yazılır.
  3. Eşik ve bantlar seçilen modelin kendi kalibrasyon raporundan (v4_eval) alınır.
"""
import json

from src.config import RESULTS
from src.v4_boyut_kontrol import run as boyut_run

R4 = RESULTS / "v4"
A, B = "v4_l14_l4", "v4_l14_l4_tel2"


def main():
    d = {n: json.load(open(R4 / f"deneme_{n}.json", encoding="utf-8")) for n in (A, B)}
    ana = {n: d[n]["kalibrasyon"]["ana"] for n in d}
    sira = [B, A] if ana[B] - ana[A] >= 0.01 else [A, B]
    kontrol, secilen, uyari = {}, None, ""
    for n in sira:
        kontrol[n] = boyut_run(n, d[n]["kalibrasyon"]["esik"])
        if kontrol[n]["gecti"]:
            secilen = n
            break
    if secilen is None:
        secilen, uyari = A, "İki aday da boyut kontrolünden geçmedi; kural gereği A seçildi."
    rep = d[secilen]["kalibrasyon"]
    mev = json.load(open(R4 / "deneme_mevcut_clipft_l14_l4.json", encoding="utf-8"))["kalibrasyon"]
    kural = {"model": secilen, "dosya": f"results/models/v4_{secilen}_best.pt", "esik": rep["esik"],
             "bant_alt": rep["bantlar"]["alt"], "bant_ust": rep["bantlar"]["ust"], "bant_yok": rep["bantlar"]["bant_yok"]}
    json.dump(kural, open(R4 / "v4_kural.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    out = {"ana": ana, "siralama": sira, "boyut_kontrol_gecti": {n: k["gecti"] for n, k in kontrol.items()},
           "secilen": secilen, "uyari": uyari, "kural": kural, "mevcut_model_ana": mev["ana"],
           "mevcut_model_sabit_esik": mev.get("sabit_esiklerde")}
    json.dump(out, open(R4 / "secim.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    L = ["# v4 model seçimi (yalnızca kalibrasyon)", "",
         "| model | ana ölçüt (çapraz katlı dengeli doğruluk) | eşik | AUC | boyut kontrolü |", "|---|---|---|---|---|"]
    for n in (A, B):
        k = d[n]["kalibrasyon"]
        L.append(f"| {n} | {k['ana']:.3f} | {k['esik']:.3f} | {k['auc_gercek_vs_yapay']:.3f} | "
                 f"{('geçti' if kontrol[n]['gecti'] else 'geçmedi') if n in kontrol else 'bakılmadı'} |")
    L.append(f"| mevcut clipft_l14_l4 (karşılaştırma; iyimser) | {mev['ana']:.3f} | {mev['esik']:.3f} | "
             f"{mev['auc_gercek_vs_yapay']:.3f} | – |")
    L += ["", f"**Seçilen: {secilen}**; eşik {kural['esik']:.3f}, bantlar {kural['bant_alt']:.3f} / {kural['bant_ust']:.3f}"
          + (" (bant yok: alt ≥ üst)" if kural["bant_yok"] else ""), "", uyari]
    (R4 / "secim.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L), flush=True)


if __name__ == "__main__":
    main()
