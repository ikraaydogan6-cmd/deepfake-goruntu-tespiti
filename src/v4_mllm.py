"""Zhang ve ark. (2026, arXiv:2608.01258) MLLM-Generated Image Detection veri setinden (Apache-2.0) dengeli alt küme.

Yalnızca YAPAY görseller alınır. Setin 'Real' klasörü (ortalama ~0,1 MB küçük JPEG) yapaylarla (1-2,4 MB PNG)
boyut/biçim bakımından çok farklı olduğu için kısayol riski taşır; alınmaz.
Plan (sabit tohum 0, içeriğe bakılmadan):
  eğitim     : Nano Banana 2 ve GPT Image 2 -> Texture 300 + Structure 300
  kalibrasyon: Nano Banana 2 ve GPT Image 2 -> Hybrid 300 (görülmüş üretici, görülmemiş kategori)
               Qwen Image 2.1 ve FLUX.2      -> her kategoriden 100 (eğitimde görülmemiş üreticiler)
Çıktı: data/raw/mllm2026/<üretici>/<kategori>/<dosya>, results/v4/mllm_secim.csv
"""
import csv, random, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download

ROOT = Path(__file__).resolve().parent.parent
REPO = "zr-zhang/MLLM-Generated-Image-Detection-Dataset"
OUT = ROOT / "data/raw/mllm2026"
PLAN = {("Nano Banana 2", "Texture Images"): ("train", 300), ("Nano Banana 2", "Structure Images"): ("train", 300),
        ("GPT Image 2", "Texture Images"): ("train", 300), ("GPT Image 2", "Structure Images"): ("train", 300),
        ("Nano Banana 2", "Hybrid Images"): ("cal", 300), ("GPT Image 2", "Hybrid Images"): ("cal", 300)}
for g in ("Qwen Image 2.1", "FLUX.2"):
    for c in ("Texture Images", "Structure Images", "Hybrid Images"):
        PLAN[(g, c)] = ("cal", 100)


def get(f):
    for k in range(5):
        try:
            p = hf_hub_download(REPO, f, repo_type="dataset", local_dir=OUT.parent / "_mllm_dl")
            return f, p
        except Exception as e:
            time.sleep(5 * (k + 1)); err = repr(e)[:150]
    return f, None


def main():
    files = HfApi().list_repo_files(REPO, repo_type="dataset")
    by = {}
    for f in files:
        p = f.split("/")
        if len(p) == 4 and p[0] == "images":
            by.setdefault((p[1], p[2]), []).append(f)
    sel = []
    for key, (split, n) in PLAN.items():
        sel += [(f, split) for f in random.Random(f"mllm-{key[0]}-{key[1]}-0").sample(sorted(by[key]), n)]
    rows = []
    with ThreadPoolExecutor(4) as ex:
        for i, (f, p) in enumerate(ex.map(get, [f for f, _ in sel]), 1):
            if p:
                _, g, c, name = f.split("/")
                dst = OUT / g.replace(" ", "_") / c.split()[0] / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                Path(p).replace(dst)
                rows.append([f, g, c.split()[0], str(dst.relative_to(ROOT)).replace("\\", "/"), dst.stat().st_size])
            else:
                rows.append([f, "", "", "", 0])
            if i % 200 == 0:
                print(i, "/", len(sel), flush=True)
    split_of = dict(sel)
    with open(ROOT / "results/v4/mllm_secim.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo); w.writerow(["hf_yolu", "uretici", "kategori", "dosya", "bayt", "plan_bolme"])
        for r in rows:
            w.writerow(r + [split_of[r[0]]])
    print("bitti", sum(r[4] > 0 for r in rows), "/", len(rows))


if __name__ == "__main__":
    main()
