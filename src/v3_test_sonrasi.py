"""TEST SONRASI, KEŞİF AMAÇLI analiz (kilitli test 2 sonuçları görüldükten sonra, 2026-12-06).

Resmi sonuç değişmez (kilitli2_sonuc.md). Bu betik yalnızca betimler:
  1) puan dağılımları (kalibrasyon gerçekleri cihaz bazında, kilitli2 gerçekleri telefon bazında, yapaylar)
  2) kilitli2 eşik taraması
  3) EXIF / boyut özellikleri (kilitli1 ve kilitli2 gerçekleri + kalibrasyon Galaxy; kilitli1'de model ÇALIŞTIRILMAZ)
  4) birkaç örnekte 9 parça puanı + Grad-CAM (kilitli2 gerçekleri ve kalibrasyon Galaxy)

  python -m src.v3_test_sonrasi [--gradcam]
Çıktılar: results/v3/test_sonrasi/*
"""
import argparse
import csv
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageOps
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

from src.config import DATA_RAW, RESULTS, ROOT
from src.v3_data import read_manifest

Image.MAX_IMAGE_PIXELS = None
OUT = RESULTS / "v3" / "test_sonrasi"
ETIKET = "TEST SONRASI, KEŞİF AMAÇLI"
ESIK = 0.20197141662240028


def load_scores():
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    s = np.load(RESULTS / "v3" / "cal_clipft_l14_l4.npy").mean(1)
    for r, v in zip(cal, s):
        r["puan"] = float(v)
    k2 = list(csv.DictReader(open(RESULTS / "v3" / "kilitli2_puanlar.csv", encoding="utf-8")))
    sab = {d["dosya"]: d for d in json.load(open(RESULTS / "v3" / "kilitli2_gercek_sabitleme.json",
                                                   encoding="utf-8"))["dosyalar"]}
    for r in k2:
        r["puan"] = float(r["puan"])
        r["telefon"] = sab[r["dosya"]]["model"] if r["sinif"] == "gercek" else ""
    return cal, k2


def groups(cal, k2):
    g = {}
    for r in cal:
        if r["label"] == 0 and r["device"]:
            g.setdefault(f"Kal. gerçek: {r['device']}", []).append(r["puan"])
    g["Kal. yapay: Gemini/ChatGPT"] = [r["puan"] for r in cal if r["group"] in ("gemini", "chatgpt")]
    g["Kal. yapay: OpenFake"] = [r["puan"] for r in cal if r["group"] == "openfake_val_fake"]
    g["Kal. yapay: HF yeni üreticiler"] = [r["puan"] for r in cal if r["group"].startswith("hf_")]
    for r in k2:
        if r["sinif"] == "gercek":
            g.setdefault(f"Kilitli2 gerçek: {r['telefon']}", []).append(r["puan"])
    g["Kilitli2 yapay: Gemini"] = [r["puan"] for r in k2 if r["sinif"] == "yapay"]
    return {k: np.array(v) for k, v in g.items()}


def fig_dagilim(g):
    order = [k for k in g if k.startswith("Kal. gerçek")] + [k for k in g if k.startswith("Kilitli2 gerçek")] + \
            [k for k in g if "yapay" in k]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    for i, k in enumerate(order):
        v = g[k]
        col = "#2b6cb0" if "gerçek" in k else "#c53030"
        if k.startswith("Kilitli2"):
            col = "#1a365d" if "gerçek" in k else "#822727"
        ax.boxplot(v, positions=[i], vert=False, widths=0.6, showfliers=False,
                   medianprops=dict(color="black"), boxprops=dict(color=col), whiskerprops=dict(color=col),
                   capprops=dict(color=col))
        jit = np.random.default_rng(i).uniform(-0.2, 0.2, len(v))
        ax.scatter(v, i + jit, s=6 if len(v) > 200 else 12, alpha=0.35 if len(v) > 200 else 0.7, color=col)
    ax.axvline(ESIK, color="#555", ls="--", lw=1)
    ax.text(ESIK + 0.01, -0.45, "eşik 0,202", fontsize=8, color="#555")
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([f"{k} (n={len(g[k])})" for k in order], fontsize=8)
    ax.set_xlabel("Yapay puanı (clipft_l14_l4, 9 parça ortalaması)")
    ax.set_xlim(-0.02, 1.02)
    ax.set_title(f"Puan dağılımları — {ETIKET}", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "1_puan_dagilimi.png", dpi=160)
    plt.close(fig)


def tarama(k2):
    y = np.array([r["sinif"] == "yapay" for r in k2], int)
    s = np.array([r["puan"] for r in k2])
    ts = np.round(np.arange(0.05, 0.951, 0.01), 2)
    rows = []
    for t in ts:
        tnr = float(np.mean(s[y == 0] < t)); tpr = float(np.mean(s[y == 1] >= t))
        rows.append({"esik": float(t), "gercek_dogru": tnr, "yakalama": tpr, "dengeli": (tnr + tpr) / 2})
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(ts, [r["gercek_dogru"] for r in rows], label="gerçek doğruluğu", color="#2b6cb0")
    ax.plot(ts, [r["yakalama"] for r in rows], label="yapay yakalama", color="#c53030")
    ax.plot(ts, [r["dengeli"] for r in rows], label="dengeli doğruluk", color="black", lw=2)
    ax.axvline(ESIK, color="#555", ls="--", lw=1)
    ax.text(ESIK + 0.01, 0.05, "0,202 (resmi)", fontsize=8, color="#555")
    ax.set_xlabel("Eşik"); ax.set_ylabel("Oran"); ax.set_ylim(0, 1.02)
    ax.set_title(f"Kilitli test 2 eşik taraması — {ETIKET}", fontsize=10)
    ax.legend(fontsize=8, loc="lower left")
    fig.tight_layout(); fig.savefig(OUT / "2_kilitli2_esik_taramasi.png", dpi=160); plt.close(fig)
    best = max(rows, key=lambda r: (r["dengeli"], -abs(r["esik"] - 0.5)))
    return rows, best, float(roc_auc_score(y, s))


def exif_info(p):
    with Image.open(p) as im:
        ex = im.getexif()
        try:
            sub = ex.get_ifd(0x8769)
        except Exception:  # noqa: BLE001
            sub = {}
        w, h = im.size
        if ex.get(0x0112, 1) in (5, 6, 7, 8):
            w, h = h, w
        q = getattr(im, "quantization", None) or {}
    f = lambda v: float(v) if v not in (None, "") else None
    q0 = q.get(0)
    return {"marka": str(ex.get(0x010F, "")).strip(), "model": str(ex.get(0x0110, "")).strip(),
            "yazilim": str(ex.get(0x0131, "")).strip()[:30], "genislik": w, "yukseklik": h,
            "mp": round(w * h / 1e6, 1), "bayt_piksel": round(p.stat().st_size / (w * h), 3),
            "iso": f(sub.get(0x8827)), "pozlama_s": f(sub.get(0x829A)), "f_sayisi": f(sub.get(0x829D)),
            "odak_mm": f(sub.get(0x920A)), "jpeg_q_ort": round(float(np.mean(q0)), 2) if q0 else None}


def exif_tablo(cal, k2):
    rows = []
    for p in sorted((DATA_RAW / "kilitli" / "gercek").iterdir()):
        rows.append({"set": "kilitli1", "dosya": p.name, "puan": None, **exif_info(p)})
    for r in k2:
        if r["sinif"] == "gercek":
            rows.append({"set": "kilitli2", "dosya": r["dosya"], "puan": r["puan"],
                         **exif_info(DATA_RAW / "kilitli2" / "gercek" / r["dosya"])})
    for r in cal:
        if r["group"] == "galaxy_a17":
            rows.append({"set": "kal_galaxy", "dosya": r["id"], "puan": r["puan"], **exif_info(ROOT / r["src"])})
    with open(OUT / "3_exif_boyut.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    ozet = {}
    for st in ("kilitli1", "kilitli2", "kal_galaxy"):
        rr = [r for r in rows if r["set"] == st]
        by = {}
        for r in rr:
            by.setdefault(f"{r['marka']} {r['model']}".strip() or "(EXIF yok)", []).append(r)
        for dev, lst in by.items():
            med = lambda k: (float(np.median([x[k] for x in lst if x[k] is not None]))
                             if any(x[k] is not None for x in lst) else None)
            ozet[f"{st} | {dev}"] = {"n": len(lst), "mp_ortanca": med("mp"), "iso_ortanca": med("iso"),
                                     "pozlama_ortanca_s": med("pozlama_s"), "bayt_piksel_ortanca": med("bayt_piksel"),
                                     "jpeg_q_ort_ortanca": med("jpeg_q_ort"), "puan_ortanca": med("puan"),
                                     "boyutlar": sorted({f"{x['genislik']}x{x['yukseklik']}" for x in lst})[:6],
                                     "yazilim": sorted({x["yazilim"] for x in lst})[:3]}
    kor = {}
    k2r = [r for r in rows if r["set"] == "kilitli2"]
    for k in ("iso", "pozlama_s", "mp", "bayt_piksel", "odak_mm"):
        xs = [(r[k], r["puan"]) for r in k2r if r[k] is not None]
        if len(xs) > 5 and len({x for x, _ in xs}) > 1:
            rho, p = spearmanr(*zip(*xs))
            kor[k] = {"spearman": float(rho), "p": float(p), "n": len(xs)}
    return ozet, kor


def gradcam(cal, k2):
    import timm
    import torch
    from src.config import MODELS
    from src.v3_data import EVAL_Q, EVAL_S, grid_boxes, jpeg, resize_short
    from src.v3_kontrol import to_cache
    dev = "cuda"
    m = timm.create_model("vit_large_patch14_clip_224.openai", pretrained=False, num_classes=1)
    m.load_state_dict(torch.load(MODELS / "v3_clipft_l14_l4_best.pt", map_location="cpu"))
    m = m.to(dev).eval()
    M = torch.tensor(m.pretrained_cfg["mean"], device=dev).view(1, 3, 1, 1)
    S = torch.tensor(m.pretrained_cfg["std"], device=dev).view(1, 3, 1, 1)
    acts = {}
    blk = m.blocks[-2]  # son bloğun yama çıktıları CLS başına etki etmez; bir önceki blok
    blk.register_forward_hook(lambda mod, i, o: acts.__setitem__("a", o))
    real = sorted([r for r in k2 if r["sinif"] == "gercek"], key=lambda r: r["puan"])
    secim = [("kilitli2 gerçek, en yüksek", DATA_RAW / "kilitli2" / "gercek" / r["dosya"], r["puan"]) for r in real[-3:]]
    secim += [("kilitli2 gerçek, en düşük", DATA_RAW / "kilitli2" / "gercek" / r["dosya"], r["puan"]) for r in real[:1]]
    ga = sorted([r for r in cal if r["group"] == "galaxy_a17"], key=lambda r: r["puan"])
    secim += [("kal. Galaxy gerçek, ortanca", ROOT / ga[len(ga) // 2]["src"], ga[len(ga) // 2]["puan"])]
    fig, axes = plt.subplots(len(secim), 2, figsize=(7.2, 3.0 * len(secim)))
    bilgi = []
    for (ad, p, pu), ax in zip(secim, axes):
        with Image.open(p) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
        e = jpeg(resize_short(to_cache(im), EVAL_S), EVAL_Q)
        boxes = grid_boxes(*e.size, size=224)
        x = torch.from_numpy(np.stack([np.asarray(e.crop(b)) for b in boxes])).permute(0, 3, 1, 2).to(dev).float()
        x = ((x / 255) - M) / S
        x.requires_grad_(False)
        m.zero_grad()
        lg = m(x).squeeze(1)
        a = acts["a"]
        a.retain_grad()
        lg.sum().backward()
        g = a.grad[:, m.num_prefix_tokens:]
        A = a[:, m.num_prefix_tokens:]
        w = g.mean(1, keepdim=True)
        cam = torch.relu((w * A).sum(-1)).view(len(boxes), 16, 16).detach().cpu().numpy()
        cam = cam / (cam.reshape(len(boxes), -1).max(1)[:, None, None] + 1e-9) * torch.sigmoid(lg.float()).detach().cpu().numpy()[:, None, None]
        ps = torch.sigmoid(lg.float()).detach().cpu().numpy()
        heat = np.zeros((e.size[1], e.size[0])); cnt = np.zeros_like(heat)
        for c, b in zip(cam, boxes):
            c = np.asarray(Image.fromarray((c * 255).astype(np.uint8)).resize((224, 224),
                                                                                                  Image.BILINEAR))
            heat[b[1]:b[3], b[0]:b[2]] += c; cnt[b[1]:b[3], b[0]:b[2]] += 1
        heat = heat / np.maximum(cnt, 1)
        ax[0].imshow(e); ax[0].set_title(f"{ad}\npuan {pu:.3f}", fontsize=8); ax[0].axis("off")
        for (b, v) in zip(boxes, ps):
            ax[0].text((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, f"{v:.2f}", color="yellow", fontsize=7, ha="center",
                       bbox=dict(facecolor="black", alpha=0.4, pad=1, lw=0))
        ax[1].imshow(e); ax[1].imshow(heat, cmap="jet", alpha=0.45, vmin=0, vmax=255); ax[1].axis("off")
        ax[1].set_title("Grad-CAM (sondan 2. blok, 9 parça)", fontsize=8)
        bilgi.append({"ornek": ad, "dosya": p.name, "puan": pu, "parca_puanlari": [round(float(v), 3) for v in ps]})
    fig.suptitle(f"Parça puanları ve Grad-CAM — {ETIKET}", fontsize=10, y=0.999)
    fig.tight_layout(); fig.savefig(OUT / "4_gradcam.png", dpi=130); plt.close(fig)
    return bilgi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gradcam", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cal, k2 = load_scores()
    g = groups(cal, k2)
    fig_dagilim(g)
    rows, best, auc = tarama(k2)
    ozet, kor = exif_tablo(cal, k2)
    res = {"etiket": ETIKET, "dagilim": {k: {"n": len(v), "ortanca": float(np.median(v)),
                                            "esik_ustu_oran": float(np.mean(v >= ESIK)),
                                            "c10": float(np.percentile(v, 10)), "c90": float(np.percentile(v, 90))}
                                        for k, v in g.items()},
           "kilitli2_tarama_en_iyi": best, "kilitli2_auc": auc, "kilitli2_tarama": rows,
           "exif_ozet": ozet, "kilitli2_puan_exif_spearman": kor}
    if a.gradcam:
        res["gradcam"] = gradcam(cal, k2)
    json.dump(res, open(OUT / "test_sonrasi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: res[k] for k in ("dagilim", "kilitli2_tarama_en_iyi", "exif_ozet",
                                          "kilitli2_puan_exif_spearman")}, ensure_ascii=False, indent=1))
    if "gradcam" in res:
        print(json.dumps(res["gradcam"], ensure_ascii=False))


if __name__ == "__main__":
    main()
