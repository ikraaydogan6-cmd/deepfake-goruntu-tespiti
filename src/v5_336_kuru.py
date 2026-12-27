"""336 giriş adımı için kuru çalıştırma (CPU; eğitimi etkilemez; kilitli setlere DOKUNMAZ).

  python -m src.v5_336_kuru <geçici_klasör>

Denenenler:
 1) v5_fark kaydı / v5_model yüklemesi 336 mimarisinde (sahte, rastgele bozulmuş ağırlıklarla) birebir aynı çıktı veriyor mu.
 2) Eğitim içi değerlendirme (EvalPatchDSR, önbellekten) ile seçim/kilitli test/demo puanlayıcısının (orijinal dosyadan)
    ürettiği 9 parça 224 ve 336'da aynı mı (kalibrasyondan 4 görsel).
 3) v5_sec.scorer 336 sahte modelle çalışıyor mu; puan EvalPatchDSR + aynı modelle hesaplanan puana eşit mi.
 4) Eğitim veri kümesi (TrainDS5) 336'da doğru boyutta parça üretiyor mu.
 5) app/app_v5.py --kuru, sahte bir kural dosyasıyla (336, iki üyeli topluluk) çalışıyor mu.
 6) v5_sec.sec'in kural dosyasına yazacağı çözünürlük alanları.
Sahte dosyalar yalnızca verilen geçici klasöre yazılır.
"""
import json
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
import timm
import torch
from PIL import Image, ImageOps

from src.config import ROOT
from src.v3_data import EVAL_Q, jpeg, resize_short
from src.v3_kontrol import patches9, to_cache
from src.v5_coz import AYAR, EvalPatchDSR, fark_kaydet, v5_model
from src.v5_data import read_manifest

torch.set_num_threads(4)
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
sonuc = {}


def sahte_model(res, tohum):
    A = AYAR[res]
    m = timm.create_model(A["arch"], pretrained=True, num_classes=1)
    for q in m.parameters():
        q.requires_grad = False
    egit = list(m.blocks[-8:].parameters()) + list(m.norm.parameters()) + list(m.head.parameters())
    g = torch.Generator().manual_seed(tohum)
    with torch.no_grad():
        for q in egit:
            q.requires_grad = True
            q.add_(torch.randn(q.shape, generator=g) * 0.01)
    return m.eval()


# 1) kaydet / yükle
m1 = sahte_model(336, 1)
f1 = OUT / "v5_kuru336a_best.pt"
fark_kaydet(m1, m1.state_dict(), AYAR[336]["arch"], f1)
m1b = v5_model(f1, AYAR[336]["arch"]).eval()
x = torch.randn(2, 3, 336, 336)
with torch.no_grad():
    d = float((m1(x) - m1b(x)).abs().max())
sonuc["1_kaydet_yukle_max_fark"] = d
sonuc["1_dosya_mb"] = round(f1.stat().st_size / 2**20)
print("1) yükleme farkı", d, "dosya", sonuc["1_dosya_mb"], "MB", flush=True)
assert d < 1e-5

# 2) parça eşitliği: eğitim içi değerlendirme (önbellek) == puanlayıcı (orijinal dosya)
cal = [r for r in read_manifest() if r["split"] == "cal"]
ornek = random.Random(0).sample(cal, 4)
for res in (224, 336):
    A = AYAR[res]
    ds = EvalPatchDSR(ornek, res)
    farklar = []
    for i, r in enumerate(ornek):
        a = ds[i][0].numpy().transpose(0, 2, 3, 1)
        with Image.open(ROOT / r["src"]) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
        b = patches9(jpeg(resize_short(to_cache(im), A["eval_s"]), EVAL_Q), A["crop"], out=A["crop"])
        assert a.shape == b.shape == (9, A["crop"], A["crop"], 3), (a.shape, b.shape)
        farklar.append(float(np.abs(a.astype(int) - b.astype(int)).mean()))
    sonuc[f"2_parca_ort_mutlak_fark_{res}"] = farklar
    print(f"2) {res}: parça farkı (0–255, görsel başına ort.)", [round(v, 3) for v in farklar], flush=True)

# 3) scorer (seçim, boyut kontrolü, kilitli test 4 ve demo bununla puanlar)
import src.v5_sec as S
S.MODELS = OUT
S.uyeler = lambda ad: ["kuru336a"]
S.cozunurluk = lambda u: 336
f = S.scorer("kuru336a", cihaz="cpu")
M, Sd = (t.cpu() for t in S.norm(m1b.pretrained_cfg))
p_sc, p_ds = [], []
ds = EvalPatchDSR(ornek[:2], 336)
for i, r in enumerate(ornek[:2]):
    with Image.open(ROOT / r["src"]) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
    p_sc.append(f(im))
    xx = (ds[i][0].float() / 255 - M) / Sd
    with torch.no_grad(), torch.autocast("cpu", dtype=torch.bfloat16):
        p_ds.append(float(torch.sigmoid(m1b(xx).float()).mean()))
sonuc["3_scorer_vs_eval"] = [p_sc, p_ds]
print("3) scorer", np.round(p_sc, 4), "eğitim-içi yol", np.round(p_ds, 4), flush=True)
assert max(abs(a - b) for a, b in zip(p_sc, p_ds)) <= 0.02

# 4) eğitim veri kümesi
from src.v5_train import TrainDS5
tr = [r for r in read_manifest() if r["split"] == "train"][:3]
t = TrainDS5(tr, p_lowres=0.3, out=336, crop=336, train_s=AYAR[336]["train_s"])
shp = [tuple(t[i][0].shape) for i in range(3)]
sonuc["4_train_parca"] = shp
print("4) TrainDS5 336:", shp, flush=True)
assert all(s[-2:] == (336, 336) for s in shp)

# 5) demo: iki üyeli sahte topluluk, 336
m2 = sahte_model(336, 2)
f2 = OUT / "v5_kuru336b_best.pt"
fark_kaydet(m2, m2.state_dict(), AYAR[336]["arch"], f2)
del m2
kural = {"model": "kuru336", "dosyalar": [str(f1), str(f2)], "birlestirme": "puan ortalaması", "cozunurluk": 336,
         "arch": AYAR[336]["arch"], "parca": 336, "deger_kisa_kenar": 672, "esik": 0.5, "bant_alt": 0.4, "bant_ust": 0.6}
kp = OUT / "kuru_kural.json"
json.dump(kural, open(kp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
img = ROOT / "app" / "examples_v2" / sorted(p.name for p in (ROOT / "app" / "examples_v2").iterdir())[0]
r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "app" / "app_v5.py"), "--kural", str(kp), "--cihaz", "cpu",
                    "--kuru", str(img)], capture_output=True, text=True, cwd=ROOT)
cikti = [l for l in r.stdout.splitlines() if l.startswith(("Model yüklendi", "puan"))]
sonuc["5_demo"] = cikti
print("5) demo:", *cikti, sep="\n   ", flush=True)
assert r.returncode == 0 and len(cikti) == 2, r.stderr[-800:]

# 6) kural alanları
src = (ROOT / "src" / "v5_sec.py").read_text(encoding="utf-8")
sonuc["6_kural_alanlari"] = all(k in src for k in ('"cozunurluk": res', '"arch": AYAR[res]["arch"]'))
print("6) v5_sec kural dosyasına çözünürlük yazıyor:", sonuc["6_kural_alanlari"])
json.dump(sonuc, open(OUT / "sonuc.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("KURU ÇALIŞTIRMA TAMAM")
