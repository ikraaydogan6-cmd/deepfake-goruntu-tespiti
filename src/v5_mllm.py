"""5. aşama: MLLM-Generated Image Detection setinden (Zhang ve ark. 2026, Apache-2.0) EK yapay örnekler.

v4'te alınanlar (results/v4/mllm_secim.csv) yeniden alınmaz. Seçim sabit tohumla, içeriğe bakılmadan.
Plan (v5):
  eğitim     : Nano Banana 2 ve GPT Image 2 -> Texture +300, Structure +300
               Qwen Image 2.1               -> Texture 300, Structure 300 (yeni; v4'te yalnızca kalibrasyondaydı)
  kalibrasyon: FLUX.2                       -> Texture, Structure, Hybrid +100'er (eğitimde görülmeyen MLLM üreticisi)
Çıktı: data/raw/mllm2026/<üretici>/<kategori>/<dosya>, results/v5/mllm_v5_secim.csv
"""
import csv
import random
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from huggingface_hub import HfApi, hf_hub_download

ROOT = Path(__file__).resolve().parent.parent
REPO = "zr-zhang/MLLM-Generated-Image-Detection-Dataset"
OUT = ROOT / "data/raw/mllm2026"
PLAN = {}
for g in ("Nano Banana 2", "GPT Image 2", "Qwen Image 2.1"):
    for c in ("Texture Images", "Structure Images"):
        PLAN[(g, c)] = ("train", 300)
for c in ("Texture Images", "Structure Images", "Hybrid Images"):
    PLAN[("FLUX.2", c)] = ("cal", 100)


def get(f):
    for k in range(6):
        try:
            return f, hf_hub_download(REPO, f, repo_type="dataset", local_dir=OUT.parent / "_mllm_dl")
        except Exception:  # noqa: BLE001
            time.sleep(5 * (k + 1))
    return f, None


def main():
    old = {r["hf_yolu"] for r in csv.DictReader(open(ROOT / "results/v4/mllm_secim.csv", encoding="utf-8"))}
    log = ROOT / "results/v5/mllm_v5_secim.csv"
    have = {r["hf_yolu"] for r in csv.DictReader(open(log, encoding="utf-8"))} if log.exists() else set()
    files = HfApi().list_repo_files(REPO, repo_type="dataset")
    by = {}
    for f in files:
        p = f.split("/")
        if len(p) == 4 and p[0] == "images":
            by.setdefault((p[1], p[2]), []).append(f)
    sel = []
    for key, (split, n) in PLAN.items():
        pool = [f for f in sorted(by[key]) if f not in old]
        sel += [(f, split) for f in random.Random(f"mllm-v5-{key[0]}-{key[1]}").sample(pool, n)]
    todo = [(f, s) for f, s in sel if f not in have]
    print(len(sel), "seçildi,", len(todo), "indirilecek", flush=True)
    split_of = dict(sel)
    new = not log.exists()
    with open(log, "a", newline="", encoding="utf-8") as fo, ThreadPoolExecutor(4) as ex:
        w = csv.writer(fo)
        if new:
            w.writerow(["hf_yolu", "uretici", "kategori", "dosya", "bayt", "plan_bolme"])
        for i, (f, p) in enumerate(ex.map(get, [f for f, _ in todo]), 1):
            if p:
                _, g, c, name = f.split("/")
                dst = OUT / g.replace(" ", "_") / c.split()[0] / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                Path(p).replace(dst)
                w.writerow([f, g, c.split()[0], str(dst.relative_to(ROOT)).replace("\\", "/"), dst.stat().st_size,
                            split_of[f]])
                fo.flush()
            if i % 200 == 0:
                print(i, "/", len(todo), flush=True)
    print("bitti")


if __name__ == "__main__":
    main()
