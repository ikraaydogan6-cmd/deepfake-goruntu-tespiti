"""Rapor tabloları ve grafikleri. HİÇBİR MODEL ÇALIŞTIRILMAZ; yalnızca kayıtlı sonuç dosyaları okunur.

Kullanım:  python -m src.report
Çıktılar:  results/rapor/ (1_deney_ozeti.md/.csv, 2_kilitli_test_sonucu.png, 3_kilitli_puan_dagilimi.png,
           4_kisayol_analizi.md, 5_genimage_ureticiler.png, README.md)
"""
import csv
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

from src.config import RESULTS

V2, OUT = RESULTS / "v2", RESULTS / "rapor"
REAL, FAKE = "#257de0", "#f47230"          # gerçek / Gemini (renk körlüğü denetiminden geçti; ayrıca etiketli)
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
MODELS3 = ["patchscale_9", "clip_b16", "cifake"]
SHORT = {"patchscale_9": "ResNet-18 + rastgele küçültme", "clip_b16": "CLIP ViT-B/16", "cifake": "CIFAKE ResNet-18"}
ROLE = {"patchscale_9": "ANA SONUÇ", "clip_b16": "önceden ilan edilmiş ikincil analiz",
        "cifake": "önceden ilan edilmiş ikincil analiz"}


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def tr(v, d=1):
    return f"{v:.{d}f}".replace(".", ",")


pc = lambda v: "%" + tr(100 * v)
frac = lambda a: f"{a[0]}/{a[1]}"


# ---------------------------------------------------------------- 1) deney özeti
def experiments(w, lk, sel):
    """Her deney için bir satır: ad, veri, ölçüler (yoksa None)."""
    s1 = {k: load(RESULTS / f"metrics_{k}.json") for k in
          ("simple_cnn", "efficientnet_b0.ra_in1k", "resnet18.a1_in1k", "resnet18.a1_in1k_color")}
    val = {k: load(V2 / f"metrics_{f}.json")["best_val_acc"] for k, f in
           (("v2_resnet18", "resnet18.a1_in1k"), ("clip_b16", "clip_b16"),
            ("patch512_9", "resnet18.a1_in1k_patch512"), ("patchscale_9", "resnet18.a1_in1k_patchscale"))}
    rows = []

    def add(stage, name, data, note, m1=None, key=None):
        r = dict(no=len(rows) + 1, asama=stage, deney=name, egitim=data, not_=note,
                 cifake_acc=m1["test"]["accuracy"] if m1 else None, cifake_auc=m1["test"]["roc_auc"] if m1 else None,
                 cifake_gri=m1["test_grayscale"]["accuracy"] if m1 else None, val_acc=val.get(key))
        for s in ("openfake", "genimage", "phone"):
            x = w[key][f"test_{s}"] if key else None
            r[s], r[s + "_auc"] = (x["balanced_acc"], x["roc_auc"]) if x else (None, None)
        x = lk["models"].get(key)
        r["kilitli"], r["kilitli_auc"] = (x["balanced_acc"], x["auc"]) if x else (None, None)
        rows.append(r)

    add("1", "Basit CNN (32 px)", "CIFAKE", "Başlangıç modeli", s1["simple_cnn"])
    add("1", "EfficientNet-B0 (128 px)", "CIFAKE", "Önceden eğitilmiş", s1["efficientnet_b0.ra_in1k"])
    add("1", "ResNet-18 (128 px)", "CIFAKE", "CIFAKE testinde en yüksek", s1["resnet18.a1_in1k"])
    add("1", "ResNet-18 + renk artırma (128 px)", "CIFAKE", "İlk demo; kilitli testte ikincil analiz",
        s1["resnet18.a1_in1k_color"], "cifake")
    add("2", "ResNet-18 (256→224 px)", "OpenFake", "Yüksek çözünürlüklü veriyle ilk model", None, "v2_resnet18")
    add("2", "CLIP ViT-B/16 linear probe", "OpenFake", "Kodlayıcı donmuş; kilitli testte ikincil analiz", None, "clip_b16")
    add("2", "Parça-512 ResNet-18 (9 parça)", "OpenFake", "Kısa kenar 512; küçükler büyütüldü", None, "patch512_9")
    add("2", "**ResNet-18 + rastgele küçültme (9 parça) †**", "OpenFake (kısa kenar ≥ 448 px)",
        "Yalnızca val ve önceden yazılan kuralla seçildi; kilitli testte ana sonuç", None, "patchscale_9")
    return rows


def write_experiments(rows, lk, sel):
    cell = lambda r, k: "–" if r[k] is None else f"{pc(r[k])} ({tr(r[k + '_auc'], 2)})"
    md = ["# Deneylerin özet tablosu\n",
          "`python -m src.report` ile kayıtlı sonuç dosyalarından üretildi; hiçbir model yeniden çalıştırılmadı.\n",
          "## Bütün deneyler\n",
          "CIFAKE testi ve OpenFake val: **doğruluk**. Diğer setler: **dengeli doğruluk**, parantezde **AUC**. Eşik 0,5. "
          "CIFAKE testinde sınıflar eşit olduğu için doğruluk = dengeli doğruluk. – : bu sette değerlendirilmedi.\n",
          "| No | Aşama | Model | Eğitim verisi | CIFAKE testi | OpenFake val | OpenFake testi (aynı kaynak*) | "
          "GenImage (farklı kaynak) | Telefon: 54 gerçek + 23 Gemini | Kilitli test: 51 + 51 | Not |",
          "|" + "---|" * 11]
    for r in rows:
        c1 = "–" if r["cifake_acc"] is None else pc(r["cifake_acc"])
        v = "–" if r["val_acc"] is None else pc(r["val_acc"])
        md.append(f"| {r['no']} | {r['asama']} | {r['deney']} | {r['egitim']} | {c1} | {v} | {cell(r, 'openfake')} | "
                  f"{cell(r, 'genimage')} | {cell(r, 'phone')} | {cell(r, 'kilitli')} | {r['not_']} |")
    md += ["\n\\* OpenFake, 5–8 numaralı modellerin eğitim kaynağıdır; 4 numaralı CIFAKE modeli için farklı kaynaktır.",
           "\n† **Test sonuçlarını gördükten sonra yapılan deneme:** önceki modellerin OpenFake, GenImage ve telefon "
           "sonuçları görüldükten sonra tasarlandı; bu üç setteki sonuçları keşif amaçlıdır. Kilitli set eğitimde ve model "
           "seçiminde kullanılmadı; test planı önceden sabitlendi ve test bir kez çalıştırıldı.",
           "\nVal, en iyi epoch'u (ResNet) ve C değerini (CLIP) seçmek için kullanıldı; val sayıları biraz iyimser olabilir. "
           "Telefon setinde DALL·E 3 ve ChatGPT görselleri ana sonuca dahil değildir.\n",
           "## 1. aşama ayrıntısı (CIFAKE testi: 10.000 gerçek + 10.000 yapay)\n",
           "| Model | Doğruluk | AUC | Gri tonlamalı görselde doğruluk | Fark (puan) |", "|---|---|---|---|---|"]
    for r in rows[:4]:
        md.append(f"| {r['deney']} | {pc(r['cifake_acc'])} | {tr(r['cifake_auc'], 4)} | {pc(r['cifake_gri'])} | "
                  f"{tr(100 * (r['cifake_gri'] - r['cifake_acc']))} |")
    sm, d = sel["models"], sel["diff_full"]
    md += ["\n## Model seçimi (yalnızca OpenFake val, 1.414 görsel)\n",
           "| Model | Dengeli doğruluk | AUC |", "|---|---|---|",
           f"| CLIP ViT-B/16 | {pc(sm['clip']['balanced_acc'])} | {tr(sm['clip']['auc'], 3)} |",
           f"| **ResNet-18 + rastgele küçültme (seçildi)** | {pc(sm['scale']['balanced_acc'])} | {tr(sm['scale']['auc'], 3)} |",
           f"\nFark +{tr(100 * d[0])} puan (%95 GA +{tr(100 * d[1])} … +{tr(100 * d[2])}). Kural eğitimden önce yazıldı, "
           "seçim yeni model test setlerinde çalıştırılmadan önce kaydedildi.\n",
           "## Kilitli test (bir kez çalıştırıldı, 30 Kasım 2026)\n",
           "| Model | Rol | Gerçek doğru | Gemini doğru | Dengeli doğruluk [%95 GA] | AUC [%95 GA] |", "|---|---|---|---|---|---|"]
    for k in MODELS3:
        m = lk["models"][k]
        b, a = m["balanced_acc_ci"], m["auc_ci"]
        md.append(f"| {SHORT[k]} | {ROLE[k]} | {frac(m['real'])} | {frac(m['fake'])} | {pc(m['balanced_acc'])} "
                  f"[{pc(b[0])}–{pc(b[1])}] | {tr(m['auc'], 3)} [{tr(a[0], 3)}–{tr(a[1], 3)}] |")
    md += ["\nDengeli doğrulukta ana modelin farkı: " + "; ".join(
        f"{SHORT[k]} modeline göre {'+' if x['balanced_acc_diff'] > 0 else '−'}{tr(abs(100 * x['balanced_acc_diff']))} puan "
        f"(%95 GA {tr(100 * x['ci'][0])} … {tr(100 * x['ci'][1])})" for k, x in lk["differences"].items())
        + ". CLIP ile farkın aralığı 0'ı içerir: hangisinin daha iyi olduğu söylenemez, eşit oldukları da söylenemez. "
          "İkincil analiz model seçimini değiştirmez.",
        "\n## Tamamlanmayan denemeler (tabloya alınmadı)\n",
        "- **Orijinal çözünürlüklü parça ResNet-18 (`_patch`):** 10 epoch'un 7'sinden sonra durduruldu (o ana kadarki en iyi val "
        "doğruluğu %93,35, eğitim çıktısından). Eğitim tamamlanmadığı için sonuç sayılmaz, test setlerinde değerlendirilmedi.",
        "- **CLIP ViT-L/14:** düşük bellek nedeniyle, ağırlıklar tam inmeden durdu. Yerine ViT-B/16 kullanıldı; L/14 sonucu yok.",
        "\n## Okurken dikkat\n",
        "- **Aynı kaynakta başarı ≠ gerçek dünyada başarı:** seçilen model OpenFake val'de "
        f"{pc(sm['scale']['balanced_acc'])}, kilitli testte {pc(lk['models']['patchscale_9']['balanced_acc'])} dengeli doğruluk aldı.",
        "- Setlerin kaynağı, boyutu, sıkıştırması ve içeriği farklıdır; sütunlar arası farkın tek bir nedeni olduğu söylenemez.",
        "- Parça modellerinde yalnızca önceden belirlenen 9 parça ortalaması verildi. Orta parça sonuçları (ek bilgi) "
        "`results/v2/gercek_dunya.md` dosyasındadır."]
    (OUT / "1_deney_ozeti.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    with open(OUT / "1_deney_ozeti.csv", "w", encoding="utf-8-sig", newline="") as f:  # Excel (Türkçe) için ; ve ondalık virgül
        wr = csv.writer(f, delimiter=";")
        wr.writerow(["No", "Aşama", "Model", "Eğitim verisi", "CIFAKE testi doğruluk %", "CIFAKE testi AUC", "OpenFake val doğruluk %"]
                    + [f"{n} {m}" for n in ("OpenFake testi", "GenImage", "Telefon (54+23)", "Kilitli test (51+51)")
                       for m in ("dengeli doğruluk %", "AUC")] + ["Not"])
        n = lambda v, pct: "" if v is None else tr(100 * v, 2) if pct else tr(v, 4)
        for r in rows:
            wr.writerow([r["no"], r["asama"], r["deney"].replace("**", ""), r["egitim"], n(r["cifake_acc"], 1),
                         n(r["cifake_auc"], 0), n(r["val_acc"], 1)]
                        + [n(r[k], p) for s in ("openfake", "genimage", "phone", "kilitli") for k, p in ((s, 1), (s + "_auc", 0))]
                        + [r["not_"] + (" († test sonuçlarını gördükten sonra yapılan deneme)" if "†" in r["deney"] else "")])


# ---------------------------------------------------------------- 2-3) grafikler
def style(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#bdbdbd")
    ax.tick_params(colors=MUTED, length=0)
    ax.set_axisbelow(True)


def chart_result(lk):
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.9), gridspec_kw={"width_ratios": [1.45, 1], "wspace": 0.08})
    y = np.arange(len(MODELS3))[::-1] * 1.0
    for key, off, col in (("real", 0.17, REAL), ("fake", -0.17, FAKE)):
        for yy, k in zip(y, MODELS3):
            m = lk["models"][k]
            v, (lo, hi) = 100 * m[key][0] / m[key][1], (100 * c for c in m[key + "_ci"])
            a.barh(yy + off, v, 0.3, color=col, zorder=2)
            a.plot([lo, hi], [yy + off] * 2, color=INK, lw=1.2, zorder=3)
            a.text(hi + 1.5, yy + off, frac(m[key]), va="center", fontsize=10, color=INK,
                   fontweight="bold" if k == MODELS3[0] else "normal")
    a.set_yticks(y, [f"{SHORT[k]}\n({ROLE[k]})" for k in MODELS3], fontsize=9.5)
    a.tick_params(axis="y", labelcolor=INK)
    a.set_xlim(0, 112); a.set_xticks(range(0, 101, 25), [f"%{t}" for t in range(0, 101, 25)])
    a.set_title("Doğru bilinen görseller (doğru/toplam)", loc="left", fontsize=11, color=INK)
    for yy, k in zip(y, MODELS3):
        m = lk["models"][k]
        v, (lo, hi) = 100 * m["balanced_acc"], (100 * c for c in m["balanced_acc_ci"])
        b.plot([lo, hi], [yy] * 2, color=MUTED, lw=2, solid_capstyle="round", zorder=2)
        b.plot(v, yy, "o", ms=10, color=INK, mec="white", mew=2, zorder=3)
        b.text(v, yy + 0.16, f"{pc(m['balanced_acc'])}  (AUC {tr(m['auc'], 3)})", ha="center", va="bottom", fontsize=10,
               color=INK, fontweight="bold" if k == MODELS3[0] else "normal")
    b.axvline(50, color="#9a9a9a", lw=1, zorder=1)
    b.text(50.6, -0.46, "rastgele tahmin: %50", fontsize=8.5, color=MUTED, va="center")
    b.set_yticks([]); b.set_xlim(30, 80); b.set_xticks(range(30, 81, 10), [f"%{t}" for t in range(30, 81, 10)])
    b.set_title("Dengeli doğruluk (eksen %30'dan başlar)", loc="left", fontsize=11, color=INK)
    for ax in (a, b):
        style(ax); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_ylim(-0.6, 2.6)
    fig.suptitle("Kilitli test: bütün Gemini görselleri yakalandı, ama gerçeklerin 42/51'ine “yapay” dendi (ana model)",
                 x=0.01, y=1.06, ha="left", fontsize=13, fontweight="bold", color=INK)
    fig.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=REAL, label="Gerçek fotoğraf (51)"),
                        plt.Rectangle((0, 0), 1, 1, color=FAKE, label="Gemini görseli (51)"),
                        Line2D([], [], color=INK, lw=1.5, label="%95 güven aralığı")],
               loc="upper left", bbox_to_anchor=(0.005, 1.025), ncol=3, frameon=False, fontsize=9.5)
    fig.text(0.01, -0.04, "51 eşleştirilmiş çift, sabit 0,5 eşiği, bir kez çalıştırıldı. Aralıklar: oranlarda Wilson, dengeli "
             "doğrulukta çift bazlı bootstrap.\nEn az 2 telefon modeli ve tek üretici (Gemini); sonuç genellenemez.",
             fontsize=8.5, color=MUTED, va="top")
    fig.savefig(OUT / "2_kilitli_test_sonucu.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def chart_scores(lk, preds):
    fig, axes = plt.subplots(3, 1, figsize=(10.5, 8.6), sharex=True, gridspec_kw={"hspace": 0.5})
    rng = np.random.default_rng(0)  # yalnızca noktaların dikey dağılımı için
    med = {}
    for ax, k in zip(axes, MODELS3):
        m = lk["models"][k]
        ax.axvspan(0.5, 1, color="#f6f6f6", zorder=0)
        ax.axvline(0.5, color=INK, lw=1.2, zorder=1)
        for lab, yy, col, key in (("0", 1, REAL, "real"), ("1", 0, FAKE, "fake")):
            p = np.array([float(r[k]) for r in preds if r["label"] == lab])
            ok = int((p < 0.5).sum() if lab == "0" else (p >= 0.5).sum())
            assert [ok, len(p)] == m[key], "tahmin dosyası ile sonuç uyuşmuyor"
            ax.scatter(p, yy + rng.uniform(-0.24, 0.24, len(p)), s=42, color=col, edgecolor="white", lw=0.8, zorder=3)
            med[k, key] = float(np.median(p))
            ax.plot([med[k, key]] * 2, [yy - 0.36, yy + 0.36], color=INK, lw=2.5, zorder=4)
            ax.text(1.02, yy, f"{ok}/{len(p)} doğru\nortanca {tr(med[k, key], 2)}", va="center", fontsize=9.5, color=INK,
                    transform=ax.get_yaxis_transform())
        ax.set_yticks([1, 0], ["Gerçek", "Gemini"], fontsize=10.5)
        ax.set_ylim(-0.5, 1.75); ax.set_xlim(-0.01, 1.01)
        style(ax); ax.tick_params(axis="y", labelcolor=INK); ax.grid(axis="x", color=GRID, lw=0.8)
        ax.set_xticks(np.arange(0, 1.01, 0.1), [tr(t) for t in np.arange(0, 1.01, 0.1)])
        ax.set_title(f"{SHORT[k]} – {ROLE[k]} (AUC {tr(m['auc'], 3)})", loc="left", fontsize=11, color=INK,
                     fontweight="bold" if k == MODELS3[0] else "normal")
    axes[0].text(0.49, 1.72, "← “gerçek” der", ha="right", va="top", fontsize=9, color=MUTED)
    axes[0].text(0.51, 1.72, "“yapay” der →", ha="left", va="top", fontsize=9, color=MUTED)
    axes[-1].set_xlabel("Modelin yapay puanı (kesinlik oranı değildir)", color=INK)
    fig.suptitle("Kilitli test: gerçek fotoğrafların ve Gemini görsellerinin puanları", x=0.06, y=0.985, ha="left",
                 fontsize=13, fontweight="bold", color=INK)
    fig.legend(handles=[Line2D([], [], marker="o", ls="", color=REAL, ms=7, label="Gerçek fotoğraf (51)"),
                        Line2D([], [], marker="o", ls="", color=FAKE, ms=7, label="Gemini görseli (51)"),
                        Line2D([], [], color=INK, lw=2.5, label="Ortanca (kısa kalın çizgi)"),
                        Line2D([], [], color=INK, lw=1.2, label="Sabit eşik: 0,5 (ince çizgi)")],
               loc="upper left", bbox_to_anchor=(0.05, 0.965), ncol=4, frameon=False, fontsize=9)
    fig.text(0.06, 0.015, "Her nokta bir görsel; noktaların dikey yeri yalnızca üst üste binmeyi azaltır. Eşik bu sete göre "
             "ayarlanmadı ve ayarlanmayacak.\nModellerin puan ölçekleri kalibre değildir; modeller arasında doğrudan karşılaştırılamaz.",
             fontsize=8.5, color=MUTED, va="top")
    fig.savefig(OUT / "3_kilitli_puan_dagilimi.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return med


def chart_generators(w):
    """GenImage: grup başına doğru bilinme oranı (ana modeller; orta parça yok)."""
    keys = ["cifake", "v2_resnet18", "clip_b16", "patch512_9", "patchscale_9"]
    names = ["CIFAKE ResNet-18", "ResNet-18 (256→224)", "CLIP ViT-B/16", "Parça-512 (9 parça)", "Rastgele küçültme † (9 parça)"]
    cols = [("gercek", "Gerçek"), ("BigGAN", "BigGAN"), ("VQDM", "VQDM"), ("ADM", "ADM"), ("glide", "Glide"),
            ("wukong", "wukong"), ("stable_diffusion_v_1_5", "SD 1.5"), ("Midjourney", "Midjourney")]
    a = np.array([[100 * w[k]["test_genimage"]["per_generator"][c] for c, _ in cols] for k in keys])
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("mavi", ["#f3f8fe", "#9cc4f3", "#257de0", "#0f4a90"])
    fig, ax = plt.subplots(figsize=(10.5, 3.9))
    ax.pcolormesh(a, cmap=cmap, vmin=0, vmax=100, edgecolors="white", linewidth=2)
    for i in range(a.shape[0]):
        for j in range(a.shape[1]):
            ax.text(j + 0.5, i + 0.5, tr(a[i, j]), ha="center", va="center", fontsize=10.5,
                    color="white" if a[i, j] > 60 else INK)
    ax.axvline(1, color=INK, lw=1.5)
    ax.invert_yaxis()
    ax.set_xticks(np.arange(len(cols)) + 0.5, [c for _, c in cols], fontsize=10)
    ax.set_yticks(np.arange(len(keys)) + 0.5, names, fontsize=10)
    ax.xaxis.tick_top(); ax.tick_params(length=0, labelcolor=INK)
    for sp in ax.spines.values():
        sp.set_visible(False)
    fig.suptitle("GenImage: doğru bilinme oranı (%)", x=0.01, y=1.06, ha="left", fontsize=13, fontweight="bold", color=INK)
    fig.text(0.01, 0.0, "“Gerçek” sütunu gerçek fotoğrafları doğru bilme, diğerleri yapay görselleri yakalama oranıdır. Sabit eşik 0,5.\n"
             "† Test sonuçlarını gördükten sonra yapılan deneme.", fontsize=8.5, color=MUTED, va="top")
    fig.savefig(OUT / "5_genimage_ureticiler.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- 4) kısayol analizi
def write_shortcuts(w, lk, sel, rows):
    g = {k: w[k]["test_genimage"]["per_generator"] for k in ("patch512_9", "patchscale_9")}
    phone = {k: w[k]["test_phone"]["per_generator_n"] for k in g}
    base, color = rows[2], rows[3]
    sc = sel["models"]
    pm = lk["models"]["patchscale_9"]
    drop = lambda r: tr(abs(100 * (r["cifake_gri"] - r["cifake_acc"])))
    md = f"""# Kısayol analizi özeti

**Kısayol nedir?** Modelin "yapay zekâ izini" öğrenmek yerine, eğitim verisinde sınıfla tesadüfen ilişkili kolay bir
ipucunu (ör. görsel boyutu) kullanmasıdır. Böyle bir model aynı kaynaktan testte başarılı görünür, başka kaynakta bozulabilir.

**Kısa sonuç:** OpenFake'te **boyut ipucu çok güçlüdür**. Parça-512 sonuçları **ölçekleme kısayoluyla büyük ölçüde uyumludur**,
ama bu **nedensel olarak kanıtlanmadı**. Sınıftan bağımsız küçültme gerçek telefon fotoğraflarındaki hatayı gidermedi.

## 1. CIFAKE: renk ve keskinlik
- **Renk (ölçüldü):** gri tonlamalı testte ResNet-18'in doğruluğu {drop(base)} puan düştü; renk artırmayla eğitilen modelde düşüş
  {drop(color)} puan oldu. Yani ilk model renk bilgisine daha duyarlıydı. Bu, gerçek dünya sorununu çözmedi: renk artırmalı model
  CIFAKE testinde {pc(color['cifake_acc'])}, kilitli testte {pc(color['kilitli'])} aldı.
- **"Net görsel = yapay" (hipotez):** hata örnekleri bununla uyumluydu, ayrı bir deneyle sınanmadı.

## 2. OpenFake: boyut ipucu (ölçüldü)
Görselin içeriğine **hiç bakmadan**, yalnızca boyut bilgisiyle OpenFake val'de sınıf tahmini:

| Kullanılan bilgi | Dengeli doğruluk | AUC |
|---|---|---|
| Yalnızca kısa kenar | %97,4 | 0,990 |
| Genişlik + yükseklik + oran | **%99,4** | **0,998** |
| 64 px kısa kenar gruplarıyla eşleştirildikten sonra, bütün boyut bilgileri | %97,6 | 0,990 |

- Eğitimde kısa kenar ortancası gerçeklerde 540, yapaylarda 768 pikseldi.
- Kısa kenarı 256 px'ten küçük görseller baştan çıkarılmıştı, çünkü neredeyse yalnızca gerçek sınıftaydı. Bu, boyut ipucunu gidermedi.
- Birebir boyut eşleştirmesinde yalnızca 140 eğitim ve 12 val görseli kaldı; eğitim için pratik değildi.
- **Sınır:** bu sonuç ipucunun **veride olduğunu** gösterir; modellerin onu kullandığını tek başına kanıtlamaz.
- Bulgunun önemi: JPEG raporunda ilk olarak sıkıştırmaya odaklanılmıştı; boyut farkının risk oluşturduğunu proje sahibi fark etti.

## 3. Parça-512: boyut ipucu ölçekleme izine dönüşmüş olabilir
Bütün görsellerin kısa kenarı 512 yapıldığında eğitimdeki gerçeklerin **%44,3'ü**, yapayların yalnızca **%4,3'ü büyütüldü**.
Olası kısayol: "büyütülmüş = gerçek, küçültülmüş = yapay". Yapay görselleri yakalama oranları:

| Üretici | 512'ye getirme ölçeği | Parça-512 | Rastgele küçültme † |
|---|---|---|---|
"""
    for name, label, scale in (("BigGAN", "BigGAN", "4× büyütme"), ("VQDM", "VQDM", "2× büyütme"), ("ADM", "ADM", "2× büyütme"),
                               ("glide", "Glide", "2× büyütme"), ("wukong", "wukong", "1×"),
                               ("stable_diffusion_v_1_5", "SD 1.5", "1×"), ("Midjourney", "Midjourney", "0,5× küçültme")):
        md += f"| {label} | {scale} | {pc(g['patch512_9'][name])} | {pc(g['patchscale_9'][name])} |\n"
    for name, label, scale in (("dalle3", "DALL·E 3 (telefon seti)", "çoğu ~1,9× büyütme"), ("gemini", "Gemini (telefon seti)", "0,29× küçültme")):
        md += f"| {label} | {scale} | {frac(phone['patch512_9'][name])} | {frac(phone['patchscale_9'][name])} |\n"
    md += f"""| *Gerçekleri doğru bilme, GenImage* | çoğunlukla ~1,06× büyütme | {pc(g['patch512_9']['gercek'])} | {pc(g['patchscale_9']['gercek'])} |
| *Gerçekleri doğru bilme, telefon seti* | 0,17× küçültme | {frac(phone['patch512_9']['gercek'])} | {frac(phone['patchscale_9']['gercek'])} |

Ölçek sütunu yalnızca Parça-512 için geçerlidir. † Test sonuçlarını gördükten sonra yapılan deneme; sonuçları keşif amaçlıdır.

- **Uyumlu:** büyütülen BigGAN, VQDM, ADM ve DALL·E 3 görselleri çok az yakalandı; büyütülmeyenler çok yakalandı.
  Güçlü biçimde küçültülen gerçek telefon fotoğraflarının çoğuna "yapay" dendi.
- **Tam uymayan:** Glide de 2× büyütüldü, ama {pc(g['patch512_9']['glide'])} oranında yakalandı.
- **Kanıt değil:** üretici, içerik ve sıkıştırma da birlikte değişiyor.

## 4. Ölçeği değiştirme denemesi (yalnızca OpenFake val)
Aynı 800 val görseli (400 gerçek + 400 yapay, kısa kenar ≥ 336 px) farklı ölçeklerde, **eğitimi tamamlanmamış** (7/10 epoch)
orijinal çözünürlüklü parça modeline verildi:

| Ölçek | AUC | Gerçek doğru | Yapay yakalama |
|---|---|---|---|
| Orijinal | 0,985 | %90,0 | %95,5 |
| Kısa kenar 512 | 0,966 | %87,2 | %91,0 |
| 0,67× | 0,961 | %84,2 | %91,8 |

Ölçek değişince sonuç bir miktar kötüleşti, ama AUC 0,96'nın üzerinde kaldı. Yani model ölçekten etkileniyor; bu sonuç modelin yalnızca
ölçeğe baktığını desteklemiyor. **Sınırlar:** bu val verisi modelin en iyi epoch'unu seçmek için de kullanıldı; deneme Parça-512 veya
seçilen modelle yapılmadı. Sayılar geçici bir betiğin çalışma kaydındandır, `results/v2` içinde ayrı sonuç dosyası yoktur.

## 5. Sınıftan bağımsız rastgele küçültme (seçilen model) †
- **Yöntem:** iki sınıfa da aynı aralıktan (0,5–1,0) rastgele küçültme uygulandı; eğitimde büyütme ve dolgu yapılmadı.
- **Parça-512'ye göre:** BigGAN, VQDM ve ADM'de yakalama arttı, ama GenImage gerçeklerini doğru bilme {pc(g['patch512_9']['gercek'])} →
  {pc(g['patchscale_9']['gercek'])} oldu. Bu üç üreticide AUC 0,51–0,54'te kaldı: model onları gerçeklerden hâlâ ayıramıyor.
  Artışta modelin daha sık "yapay" demesinin de payı var.
- **Boyutla ilişki sıfır değil:** val'de puan ile kısa kenarın sınıf içi Spearman ilişkisi gerçeklerde
  {tr(sc['scale']['spearman_short_real'], 2)}, yapaylarda {tr(sc['scale']['spearman_short_fake'], 2)}
  (CLIP: {tr(sc['clip']['spearman_short_real'], 2)} ve {tr(sc['clip']['spearman_short_fake'], 2)}). İçerik farkından da gelebilir.
- **Tek neden ayrılamaz:** küçültmeyle birlikte eğitim verisi (sınıf başına 5.665 → 4.053) ve testteki kesim de değişti.

## 6. Kilitli test neyi gösterdi?
Seçilen model Gemini görsellerinin {frac(pm['fake'])}'ini, gerçek fotoğrafların yalnızca {frac(pm['real'])}'ini doğru bildi
(dengeli doğruluk {pc(pm['balanced_acc'])}, AUC {tr(pm['auc'], 3)}). Puan sıralaması iyi, ama gerçeklerin çoğu da sabit 0,5 eşiğini aştı.
- Bu sonuç bir **genelleme sorunu** gösterir; nedeninin boyut veya ölçek kısayolu olduğunu **kanıtlamaz**.
- Kilitli sette boyut ve sıkıştırma sınıfla ilişkilidir (gerçekler yaklaşık 9–24 MP, iPhone'lar HEIC → JPEG; Gemini 4,3 MP).
  Bu yüzden yüksek AUC de modelin yapay zekâ izini tanıdığını tek başına kanıtlamaz.

## Ne biliyoruz, ne bilmiyoruz?
| İddia | Durum |
|---|---|
| OpenFake'te sınıf, görsele bakmadan boyuttan neredeyse tamamen tahmin edilebiliyor | **Ölçüldü** (%99,4) |
| 512'ye getirme iki sınıfı farklı oranda büyüttü | **Ölçüldü** (%44,3 ve %4,3) |
| Yarım parça modeli ölçek değişiminden etkileniyor | **Ölçüldü** (sınırlı deneme, bölüm 4) |
| Parça-512, "büyütülmüş = gerçek" kısayolunu kullandı | **Uyumlu, kanıtlanmadı** (Glide tam uymuyor) |
| Sınıftan bağımsız küçültme bütün kısayolları giderdi | **Gösterilmedi** |
| Kilitli testteki hatanın nedeni boyut veya ölçek kısayolu | **Bilinmiyor** |

Nedeni ayırmak için her boyutta iki sınıfı da içeren, farklı kaynaklardan dengeli veri ve aynı görselde yalnızca tek bir
etkeni değiştiren deneyler gerekir. Bu aşamada yeni eğitim yapılmadı; bu, gelecek çalışma önerisidir.

Kaynaklar: `results/v2/boyut_yanlilik.md`, `jpeg_yanlilik.md`, `gercek_dunya.md`, `model_secimi.md`, `kilitli_sonuc.md`
ve `results/karsilastirma.md`. AUC 0,51–0,54 değerleri README'de ("Son deneme") kayıtlıdır.
"""
    (OUT / "4_kisayol_analizi.md").write_text(md, encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    w, lk, sel = load(V2 / "gercek_dunya.json"), load(V2 / "kilitli_sonuc.json"), load(V2 / "model_secimi.json")
    with open(V2 / "kilitli_tahminler.csv", encoding="utf-8") as f:
        preds = list(csv.DictReader(f))
    rows = experiments(w, lk, sel)
    write_experiments(rows, lk, sel)
    chart_result(lk)
    med = chart_scores(lk, preds)
    write_shortcuts(w, lk, sel, rows)
    chart_generators(w)
    M, P = lk["models"], "patchscale_9"
    (OUT / "README.md").write_text(f"""# Rapor dosyaları

| Dosya | İçerik |
|---|---|
| `1_deney_ozeti.md` | CIFAKE'ten kilitli teste kadar tüm deneylerin özet tablosu |
| `1_deney_ozeti.csv` | Ana tablonun Excel sürümü |
| `2_kilitli_test_sonucu.png` | Kilitli test: doğru/toplam ve dengeli doğruluk grafiği |
| `3_kilitli_puan_dagilimi.png` | Kilitli test: gerçek ve Gemini puanlarının dağılımı |
| `4_kisayol_analizi.md` | Kısayol analizinin özeti; ölçülenler ve kanıtlanmayanlar |
| `5_genimage_ureticiler.png` | GenImage'de üretici başına sonuçlar (Word raporundaki okunaklı sürüm) |
| `Proje_Raporu.docx` | Proje raporu (Word); bu komutla üretilmez ve üzerine yazılmaz |

Word raporu dışındakilerin hepsi `python -m src.report` ile kayıtlı sonuçlardan üretilir; hiçbir model çalıştırılmaz.

## Grafik altı yazıları

**Kilitli test sonucu.** 51 gerçek telefon fotoğrafı ve 51 eşleştirilmiş Gemini görseli; sabit 0,5 eşiği, bir kez çalıştırıldı.
Ana model (ResNet-18 + rastgele küçültme) Gemini görsellerinin {frac(M[P]['fake'])}'ini, gerçek fotoğrafların {frac(M[P]['real'])}'ini doğru
bildi (dengeli doğruluk {pc(M[P]['balanced_acc'])}, AUC {tr(M[P]['auc'], 3)}). CLIP ve CIFAKE önceden ilan edilmiş ikincil analizdir ve
model seçimini değiştirmez. Çizgiler %95 güven aralığıdır.

**Puan dağılımı.** Her nokta bir görseldir. Ana modelde ortanca yapay puanı gerçeklerde {tr(med[P, 'real'], 2)}, Gemini görsellerinde
{tr(med[P, 'fake'], 2)}. Gemini puanları genelde daha yüksek, ama gerçeklerin çoğu da 0,5 eşiğini aşıyor. Puanlar kesinlik oranı
değildir; eşik bu sete göre ayarlanmadı ve ayarlanmayacak.
""", encoding="utf-8")
    print("v2_resnet18 OpenFake dengeli:", repr(w["v2_resnet18"]["test_openfake"]["balanced_acc"]))
    print("ortancalar:", med)
    print("yazıldı:", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
