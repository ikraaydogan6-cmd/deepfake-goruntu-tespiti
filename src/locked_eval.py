"""Kilitli son test: sabitle -> bir kez çalıştır.

  python -m src.locked_eval selftest   kilitli sete DOKUNMAZ: eski telefon setinde kayıtlı tahminleri yeniden üretir
  python -m src.locked_eval freeze     planı, dosya listesini ve SHA-256 özetlerini yazar (model çalıştırmaz)
  python -m src.locked_eval run        özetleri doğrular, modelleri BİR KEZ çalıştırır, raporu yazar

Ana model: ResNet-18 + rastgele küçültme (9 parça ortalaması). İkincil (önceden ilan edilmiş): CIFAKE, CLIP B/16.
Çıktılar: results/v2/kilitli_sabitleme.json / .md, kilitli_BASLADI.json, kilitli_tahminler.csv, kilitli_sonuc.json / .md
"""
import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"  # ağırlıklar yerel önbellekten; test sırasında indirme yok

import numpy as np
import timm
import torch
from PIL import Image
from sklearn.metrics import roc_auc_score
from torch.utils.data import DataLoader
from torchvision.transforms import v2 as T

from src.clip_probe import BACKBONES
from src.config import DATA_PROCESSED, DATA_RAW, MODELS, RESULTS, ROOT, SEED
from src.data_v2 import ImageDataset, build_transform, read_manifest
from src.evaluate_v2 import load_models
from src.models import TimmBinary
from src.patches import EVAL_CROP, PatchEvalDataset, attach_sources, predict_patches
from src.prepare_v2 import process

OUT = RESULTS / "v2"
LOCK = DATA_RAW / "kilitli"
PAIRS = OUT / "kilitli_eslesme.csv"
FREEZE, STARTED = OUT / "kilitli_sabitleme.json", OUT / "kilitli_BASLADI.json"
PREDS, RESULT = OUT / "kilitli_tahminler.csv", OUT / "kilitli_sonuc.json"
CACHE = DATA_PROCESSED / "kilitli_256"
THR, N_BOOT = 0.5, 10_000
PRIMARY, SECONDARY = "patchscale_9", ["cifake", "clip_b16"]
NAMES = {"patchscale_9": "ResNet-18 + rastgele küçültme (9 parça)", "cifake": "CIFAKE ResNet-18 (+renk)",
         "clip_b16": "CLIP ViT-B/16 linear probe"}
WEIGHTS = {"patchscale_9": MODELS / "v2_resnet18.a1_in1k_patchscale_best.pt",
           "cifake": MODELS / "resnet18.a1_in1k_color_best.pt", "clip_b16": MODELS / "v2_clip_b16.npz"}
CODE = ["locked_eval", "patches", "data_v2", "evaluate_v2", "clip_probe", "prepare_v2", "models", "train", "config"]
rel = lambda p: Path(p).resolve().relative_to(ROOT).as_posix()


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def clip_backbone_file():
    """timm'in kullandığı CLIP ağırlık dosyası (yerel Hugging Face önbelleği)."""
    from huggingface_hub import try_to_load_from_cache
    cfg = timm.get_pretrained_cfg(BACKBONES["b16"])
    for name in ("model.safetensors", "open_clip_model.safetensors", "open_clip_pytorch_model.bin", "pytorch_model.bin"):
        f = try_to_load_from_cache(cfg.hf_hub_id if "/" in (cfg.hf_hub_id or "") else f"timm/{BACKBONES['b16']}", name)
        if isinstance(f, str):
            return Path(f)
    raise SystemExit("CLIP ağırlık dosyası yerel önbellekte bulunamadı")


def versions():
    import PIL
    import sklearn
    import torchvision
    return {"python": sys.version.split()[0], "torch": torch.__version__, "torchvision": torchvision.__version__,
            "timm": timm.__version__, "numpy": np.__version__, "pillow": PIL.__version__, "sklearn": sklearn.__version__}


# ---------------------------------------------------------------- tahmin

@torch.no_grad()
def predict_all(files, cache):
    """files: proje köküne göre yollar. Her model için yapay olasılığı (N,) döndürür; mevcut hatlar aynen kullanılır."""
    cache.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, f in enumerate(files):  # CIFAKE ve CLIP: prepare_v2 ile aynı 256 px önbellek
        dst = cache / f"{i:06d}.jpg"
        w, h, fmt = process((ROOT / f, dst))
        if w is None:
            raise RuntimeError(f"{f}: {fmt}")
        rows.append({"src": f, "path": str(dst), "label": 0})  # etiket tahminde kullanılmaz
    out = {}

    f1 = load_models()["cifake"]
    p = []
    for x, _ in DataLoader(ImageDataset(rows, T.ToImage()), 64, num_workers=0):
        with torch.autocast("cuda", dtype=torch.bfloat16):
            p.append(f1(x.cuda()).float().cpu())
    out["cifake"] = torch.cat(p).numpy()

    m = timm.create_model(BACKBONES["b16"], pretrained=True, num_classes=0).half().cuda().eval()
    tf = build_transform(False, tuple(m.pretrained_cfg["mean"]), tuple(m.pretrained_cfg["std"]))
    x = np.concatenate([m(b.cuda().half()).cpu().numpy().astype(np.float16)
                        for b, _ in DataLoader(ImageDataset(rows, tf), 32, num_workers=0)]).astype(np.float32)
    z = np.load(WEIGHTS["clip_b16"])
    out["clip_b16"] = 1 / (1 + np.exp(-np.clip(x @ z["w"] + z["b"], -60, 60)))
    del m
    torch.cuda.empty_cache()

    m = TimmBinary("resnet18.a1_in1k", pretrained=False)
    m.load_state_dict(torch.load(WEIGHTS[PRIMARY], map_location="cpu", weights_only=True))
    m = m.cuda().to(memory_format=torch.channels_last)
    c = m.net.pretrained_cfg
    dl = DataLoader(PatchEvalDataset(rows, EVAL_CROP), 8, num_workers=0)
    out[PRIMARY] = predict_patches(m, dl, c["mean"], c["std"]).mean(1).numpy()  # yalnızca 9 parça ortalaması
    for k, v in out.items():
        if len(v) != len(files) or not np.isfinite(v).all():
            raise RuntimeError(f"{k}: geçersiz tahmin")
    return out


# ---------------------------------------------------------------- analiz

def wilson(k, n, z=1.959964):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]


def analyse(pr, pf, phones, has_input):
    """pr/pf: {model: (n_çift,)} gerçek ve Gemini eşinin puanları (aynı sıra = aynı çift)."""
    n = len(phones)
    idx = np.random.default_rng(SEED).integers(0, n, (N_BOOT, n))  # çiftler birlikte örneklenir
    y = np.r_[np.zeros(n), np.ones(n)]
    res, boot = {"n_pairs": n, "models": {}, "differences": {}}, {}
    ci = lambda v: [float(q) for q in np.percentile(v, [2.5, 97.5])]
    for k in [PRIMARY] + SECONDARY:
        okr, okf = pr[k] < THR, pf[k] >= THR
        boot[k] = (okr[idx].mean(1) + okf[idx].mean(1)) / 2
        aucs = [roc_auc_score(y, np.r_[pr[k][i], pf[k][i]]) for i in idx]
        g = lambda ok, lab: {v: [int(ok[lab == v].sum()), int((lab == v).sum())] for v in sorted(set(lab.tolist()))}
        res["models"][k] = {
            "role": "ana" if k == PRIMARY else "önceden ilan edilmiş ikincil analiz",
            "real": [int(okr.sum()), n], "real_ci": wilson(int(okr.sum()), n),
            "fake": [int(okf.sum()), n], "fake_ci": wilson(int(okf.sum()), n),
            "balanced_acc": float((okr.mean() + okf.mean()) / 2), "balanced_acc_ci": ci(boot[k]),
            "auc": float(roc_auc_score(y, np.r_[pr[k], pf[k]])), "auc_ci": ci(aucs),
            "real_by_phone": g(okr, phones), "fake_by_input": g(okf, has_input)}
    for k in SECONDARY:
        d = res["models"][PRIMARY]["balanced_acc"] - res["models"][k]["balanced_acc"]
        res["differences"][k] = {"balanced_acc_diff": d, "ci": ci(boot[PRIMARY] - boot[k])}
    return res


def to_markdown(res, freeze_sha):
    pc = lambda v: f"%{100 * v:.1f}"
    frac = lambda a: f"{a[0]}/{a[1]}"
    M = res["models"]
    md = ["# Kilitli son test sonucu\n",
          f"Plan testten önce sabitlendi: `kilitli_sabitleme.md` (json SHA-256: `{freeze_sha}`). "
          f"{res['n_pairs']} eşleştirilmiş çift, eşik 0,5, köşeli parantezde %95 güven aralığı.\n"]
    for title, keys in (("## Ana sonuç", [PRIMARY]), ("## Önceden ilan edilmiş ikincil analiz (model seçimini değiştirmez)", SECONDARY)):
        md += [title + "\n", "| Model | Gerçek doğru | Yapay yakalama | Dengeli doğruluk | AUC |", "|---|---|---|---|---|"]
        for k in keys:
            m = M[k]
            rng = lambda c: f"[{pc(c[0])}–{pc(c[1])}]"
            md.append(f"| {NAMES[k]} | {frac(m['real'])} {rng(m['real_ci'])} | {frac(m['fake'])} {rng(m['fake_ci'])} | "
                      f"{pc(m['balanced_acc'])} {rng(m['balanced_acc_ci'])} | {m['auc']:.3f} "
                      f"[{m['auc_ci'][0]:.3f}–{m['auc_ci'][1]:.3f}] |")
        md.append("")
    md += ["Dengeli doğruluk farkı (ana model − ikincil model), puan:\n"]
    for k, d in res["differences"].items():
        md.append(f"- {NAMES[k]}: {100 * d['balanced_acc_diff']:+.1f} [{100 * d['ci'][0]:+.1f} … {100 * d['ci'][1]:+.1f}]")
    phones, inputs = list(M[PRIMARY]["real_by_phone"]), list(M[PRIMARY]["fake_by_input"])
    md += ["\n## Tanımlayıcı dökümler (doğru/toplam; küçük gruplar, sonuç çıkarmak için değil)\n",
           "| Model | " + " | ".join("Gerçek: " + p for p in phones) + " | " + " | ".join("Gemini: " + i for i in inputs) + " |",
           "|" + "---|" * (1 + len(phones) + len(inputs))]
    for k in [PRIMARY] + SECONDARY:
        md.append(f"| {NAMES[k]} | " + " | ".join(frac(M[k]["real_by_phone"][p]) for p in phones) + " | "
                  + " | ".join(frac(M[k]["fake_by_input"][i]) for i in inputs) + " |")
    md += ["\nGerçek/yapay oranlarında Wilson, dengeli doğruluk, AUC ve farklarda çiftlerin birlikte örneklendiği bootstrap "
           "(10.000 tekrar, yüzdelik) aralığı kullanıldı. Aynı telefonlardan ve kişilerden gelen fotoğraflar birbirinden "
           "bağımsız olmayabilir; aralıklar belirsizliği olduğundan az gösterebilir. En az 2 telefon modeli ve tek "
           "üretici (Gemini) vardır; sonuç genellenemez."]
    return "\n".join(md) + "\n"


# ---------------------------------------------------------------- komutlar

def selftest():
    """Kilitli sete dokunmadan: telefon setindeki kayıtlı tahminlerle karşılaştır + analiz kodunu yapay veriyle dene."""
    rows = attach_sources(read_manifest({"test_phone"}))
    tmp = Path(tempfile.mkdtemp(prefix="selftest_"))
    try:
        out = predict_all([r["src"] for r in rows], tmp)
        for k, p in out.items():
            old = np.load(OUT / f"probs_{k}_test_phone.npy")
            same = ((p >= THR) == (old >= THR)).all()
            print(f"{k:13s} n={len(p)} en büyük fark {np.abs(p - old).max():.2e} | kararlar aynı: {bool(same)}")
            if not same or np.abs(p - old).max() > 1e-3:
                raise SystemExit("SELFTEST BAŞARISIZ")
    finally:
        shutil.rmtree(tmp)
    rng = np.random.default_rng(0)
    pr = {k: rng.beta(2, 3, 51) for k in NAMES}
    pf = {k: rng.beta(3, 2, 51) for k in NAMES}
    res = analyse(pr, pf, np.array(["A"] * 20 + ["B"] * 31), np.array(["x"] * 29 + ["y"] * 22))
    json.dumps(res)
    md = to_markdown(res, "deneme")
    print("analiz kodu (rastgele puanlarla) çalıştı, satır:", len(md.splitlines()))
    print("SELFTEST TAMAM")



def freeze():
    for f in (FREEZE, STARTED, PREDS, RESULT):
        if f.exists():
            raise SystemExit(f"{f.name} zaten var; sabitleme yinelenemez.")
    pairs = list(csv.DictReader(open(PAIRS, encoding="utf-8-sig")))
    entries = []
    for d, col, lab in (("gercek", "gercek_dosya", 0), ("yapay", "gemini_dosya", 1)):
        names = [r[col] for r in pairs]
        disk = {p.name for p in (LOCK / d).iterdir()}
        if len(pairs) != 51 or len(set(names)) != 51 or set(names) != disk:
            raise SystemExit(f"{d}: tablo ile klasör uyuşmuyor")
        for i, nm in enumerate(names):
            p = LOCK / d / nm
            e = {"pair": i, "file": rel(p), "label": lab, "sha256": sha(p)}
            if lab == 0:
                with Image.open(p) as im:
                    x = im.getexif()
                e["group"] = " ".join(str(x.get(t, "")).strip("\x00 ") for t in (271, 272))
            else:
                e["group"] = "inputTo var" if b"inputTo" in p.read_bytes() else "inputTo yok"
            entries.append(e)
    if len({e["sha256"] for e in entries}) != 102:
        raise SystemExit("Birebir aynı dosya var")
    old = {sha(p) for d in (DATA_RAW / "telefon", DATA_RAW / "telefon_yedek") for p in d.rglob("*") if p.is_file()}
    if old & {e["sha256"] for e in entries}:
        raise SystemExit("Telefon setiyle ortak dosya var")
    cb = clip_backbone_file()
    fr = {"frozen_at": datetime.now().astimezone().isoformat(timespec="seconds"),
          "user_approval": "Yeni modeli onaylıyorum, set tamam. (2026-11-30)",
          "primary": PRIMARY, "secondary_predeclared": SECONDARY, "threshold": THR, "n_boot": N_BOOT, "seed": SEED,
          "eval_crop": EVAL_CROP, "patches": "3x3 = 9, olasılık ortalaması",
          "weights": {k: {"file": rel(f), "sha256": sha(f)} for k, f in WEIGHTS.items()},
          "clip_backbone": {"name": BACKBONES["b16"], "file": cb.name, "sha256": sha(cb)},
          "code": {f"src/{c}.py": sha(ROOT / "src" / f"{c}.py") for c in CODE},
          "pairs_csv": {"file": rel(PAIRS), "sha256": sha(PAIRS)}, "versions": versions(), "files": entries}
    FREEZE.write_text(json.dumps(fr, indent=2, ensure_ascii=False), encoding="utf-8")
    groups = Counter((e["label"], e["group"]) for e in entries)
    md = f"""# Kilitli test sabitleme kaydı (testten ÖNCE yazıldı)

Zaman: {fr['frozen_at']}. Bu kayıt yazılırken kilitli sette hiçbir model çalıştırılmamıştı.
Kullanıcı onayı: "{fr['user_approval'].split(' (')[0]}" (2026-11-30).
Bütün dosya, ağırlık ve kod özetleri: `kilitli_sabitleme.json` (SHA-256: `{sha(FREEZE)}`).

## Ana analiz
Ana sonuç YALNIZCA seçilen modelden gelir: **{NAMES[PRIMARY]}**. Her görselde 3x3 = 9 parçanın olasılık
ortalaması alınır (299 px kesilir, 224 px'e küçültülür); olasılık >= 0,5 ise "yapay". Eşik değiştirilmez, orta parça raporlanmaz.

## Önceden ilan edilmiş ikincil analiz
**{NAMES['cifake']}** ve **{NAMES['clip_b16']}** aynı 102 görselde ve aynı 0,5 eşiğiyle ikincil karşılaştırma olarak
çalıştırılır. İkisi de kendi mevcut ön işlemesini kullanır (256 px önbellek; CIFAKE için 32 px). **Sonuçları model
seçimini değiştirmez** ve raporda bu adla geçer. Kullanıcı bu kararı testten önce verdi; `protokol_son_deneme.md`
içindeki "yalnızca tek model çalıştırılır" kuralının yerine geçer. O dosya olduğu gibi bırakıldı.

## Raporlanacaklar (hepsi, sonuç ne olursa olsun)
- Her model: gerçeklerde ve yapaylarda doğru/toplam (Wilson %95 aralığı); dengeli doğruluk ve AUC (bootstrap %95 aralığı:
  51 çift birlikte örneklenir, {N_BOOT} tekrar, seed {SEED}, yüzdelik).
- Ana model ile her ikincil model arasındaki dengeli doğruluk farkı (aynı bootstrap). Çoklu karşılaştırma düzeltmesi yok.
- Yalnızca tanımlayıcı dökümler: EXIF modeline göre gerçekler, C2PA `inputTo` durumuna göre Gemini görselleri.

## Veri
{len(entries)} dosya: 51 gerçek + 51 Gemini, çiftler `kilitli_eslesme.csv` dosyasından. Gruplar: {', '.join(f"{g} {n}" for (_, g), n in sorted(groups.items()))}.
Birebir aynı dosya yok; telefon seti ve yedeğiyle ortak dosya yok (SHA-256).
C2PA `inputTo` kaydı olan Gemini dosyaları kullanıcı kararıyla sette tutuldu (README'deki sınırlılıklar).

## Tek çalıştırma kuralı
- `python -m src.locked_eval run` önce bütün özetleri denetler; fark varsa hiçbir modeli çalıştırmaz.
- Tahminler hep birlikte ve sonuç gösterilmeden kaydedilir; kayıtlı tahmin varken modeller yeniden çalıştırılmaz.
- Teknik hata tahminler kaydedilmeden önce olursa hiçbir sonuç görülmemiş demektir: hata raporlanır, kullanıcıya
  sorulmadan yeniden başlatılmaz. Tahminlerden sonra olursa yalnızca rapor kayıtlı tahminlerden yeniden yazılır.
- Testten sonra model, eşik, görsel listesi ve analiz planı değiştirilmez; yeni eğitim yapılmaz.

Sürümler: {', '.join(f'{k} {v}' for k, v in fr['versions'].items())}
"""
    FREEZE.with_suffix(".md").write_text(md, encoding="utf-8")
    print(md)


def verify():
    fr = json.loads(FREEZE.read_text(encoding="utf-8"))
    bad = [e["file"] for e in fr["files"] if not (ROOT / e["file"]).exists() or sha(ROOT / e["file"]) != e["sha256"]]
    for d in ("gercek", "yapay"):
        have = {rel(p) for p in (LOCK / d).iterdir()}
        bad += sorted(have - {e["file"] for e in fr["files"]})
    bad += [w["file"] for w in [*fr["weights"].values(), fr["pairs_csv"]] if sha(ROOT / w["file"]) != w["sha256"]]
    bad += [f for f, h in fr["code"].items() if sha(ROOT / f) != h]
    if sha(clip_backbone_file()) != fr["clip_backbone"]["sha256"]:
        bad.append("CLIP ağırlıkları")
    if versions() != fr["versions"]:
        bad.append("paket sürümleri")
    if (PRIMARY, SECONDARY, THR, N_BOOT, SEED, EVAL_CROP) != (
            fr["primary"], fr["secondary_predeclared"], fr["threshold"], fr["n_boot"], fr["seed"], fr["eval_crop"]):
        bad.append("plan ayarları")
    if bad:
        raise SystemExit("SABİTLEME UYUŞMUYOR, test çalıştırılmadı:\n" + "\n".join(bad))
    print("Sabitleme doğrulandı: 102 görsel, ağırlıklar, kod, tablo ve sürümler değişmemiş.", flush=True)
    return fr


def run():
    fr = verify()
    fs, files = sha(FREEZE), [e["file"] for e in fr["files"]]
    if not PREDS.exists():
        try:
            with open(STARTED, "x", encoding="utf-8") as f:
                json.dump({"started_at": datetime.now().astimezone().isoformat(timespec="seconds"), "freeze_sha256": fs}, f)
        except FileExistsError:
            raise SystemExit("Test daha önce başlatılmış ama tahmin kaydedilmemiş. Yeniden başlatmak için kullanıcı kararı gerekir.")
        out = predict_all(files, CACHE)
        tmp = PREDS.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["pair", "file", "label", "group", *NAMES])
            for i, e in enumerate(fr["files"]):
                w.writerow([e["pair"], e["file"], e["label"], e["group"], *(repr(float(out[k][i])) for k in NAMES)])
        tmp.replace(PREDS)
    elif RESULT.exists():
        raise SystemExit("Test zaten tamamlandı; yeniden çalıştırılmaz. Bkz. kilitli_sonuc.md")
    rows = list(csv.DictReader(open(PREDS, encoding="utf-8")))
    assert [r["file"] for r in rows] == files
    R, F = ([r for r in rows if r["label"] == v] for v in "01")
    assert [r["pair"] for r in R] == [r["pair"] for r in F]
    col = lambda rs, k: np.array([float(r[k]) for r in rs])
    res = analyse({k: col(R, k) for k in NAMES}, {k: col(F, k) for k in NAMES},
                  np.array([r["group"] for r in R]), np.array([r["group"] for r in F]))
    res.update(freeze_sha256=fs, predictions_sha256=sha(PREDS),
               finished_at=datetime.now().astimezone().isoformat(timespec="seconds"))
    md = to_markdown(res, fs)
    RESULT.with_suffix(".md").write_text(md, encoding="utf-8")
    RESULT.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(md)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["selftest", "freeze", "run"])
    {"selftest": selftest, "freeze": freeze, "run": run}[ap.parse_args().cmd]()
