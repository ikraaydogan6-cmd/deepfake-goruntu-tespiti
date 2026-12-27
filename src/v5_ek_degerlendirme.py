"""5. aşama: kökeni/belgesi sınırlı iki HF setinden YALNIZCA EK DEĞERLENDİRME örnekleri (eğitime ve seçime girmez).

  bitmind/nano-banana (MIT; Gemini 2.5 Flash Image; istem/üretim bilgisi yok) -> ilk parquet'ten sabit tohumla 300
  Scam-AI/gpt-image-2 (CC BY-NC-SA 4.0; sosyal medyadan toplanmış JPEG'ler gibi görünüyor) -> sabit tohumla 300
Çıktı: data/raw/ek_deg/<set>/..., results/v5/ek_degerlendirme_secim.csv
"""
import csv, io, random, time
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/raw/ek_deg"
TMP = ROOT / "data/raw/_tmp_ekdeg"


def main():
    rows = []
    # 1) bitmind/nano-banana
    p = hf_hub_download("bitmind/nano-banana", "data/train-00000-of-00031.parquet", repo_type="dataset", local_dir=TMP)
    t = pq.read_table(p, columns=["id", "image", "format", "width", "height"]).to_pylist()
    for i in sorted(random.Random("ekdeg-bitmind").sample(range(len(t)), min(300, len(t)))):
        r = t[i]; ext = ".png" if r["format"] == "PNG" else ".jpg"
        q = OUT / "bitmind_nano_banana" / f"{r['id']}{ext}"; q.parent.mkdir(parents=True, exist_ok=True)
        q.write_bytes(r["image"]["bytes"])
        rows.append(["bitmind/nano-banana", r["id"], str(q.relative_to(ROOT)).replace("\\", "/"), "MIT"])
    del t
    Path(p).unlink()
    # 2) Scam-AI/gpt-image-2
    files = [f for f in HfApi().list_repo_files("Scam-AI/gpt-image-2", repo_type="dataset") if f.startswith("images/")]
    for f in sorted(random.Random("ekdeg-scamai").sample(sorted(files), 300)):
        for k in range(5):
            try:
                lp = hf_hub_download("Scam-AI/gpt-image-2", f, repo_type="dataset", local_dir=TMP); break
            except Exception:  # noqa: BLE001
                time.sleep(5 * (k + 1)); lp = None
        if lp:
            q = OUT / "scamai_gpt_image_2" / Path(f).name; q.parent.mkdir(parents=True, exist_ok=True)
            Path(lp).replace(q)
            rows.append(["Scam-AI/gpt-image-2", f, str(q.relative_to(ROOT)).replace("\\", "/"), "CC BY-NC-SA 4.0"])
    with open(ROOT / "results/v5/ek_degerlendirme_secim.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo); w.writerow(["set", "kaynak_kimlik", "dosya", "lisans"]); w.writerows(rows)
    print("bitti", len(rows))


if __name__ == "__main__":
    main()
