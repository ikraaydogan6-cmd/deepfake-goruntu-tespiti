"""Parça (patch) denemesi: görüntü KÜÇÜLTÜLMEDEN, orijinal dosyadan 224x224 parçalar kesilir.

- Eğitim: her epoch'ta her orijinalden bir rastgele parça.
- Val/test: 3x3 düzende 9 sabit parça. Ana skor 9 olasılığın ortalamasıdır (testlere bakılmadan sabitlendi);
  yalnız orta parçanın skoru ek bilgi olarak raporlanır.
- Kenarı 224'ten kısa görüntüler BÜYÜTÜLMEZ, kenarları yansıtılarak doldurulur (GenImage'de BigGAN, 128 px).
- Son deneme (--random-scale): oran sınıftan ve boyuttan bağımsız U(0,5; 1) ile çekilir, 224/oran px'lik kare
  224'e küçültülür. Kurallar: results/v2/protokol_son_deneme.md

Önce çalıştırın:  python -m src.build_sources
"""
import csv
import random

import numpy as np
import torch
from PIL import Image, ImageOps
from torch.utils.data import Dataset
from torchvision.transforms import v2 as T

from src.config import ROOT, SEED, V2_DIR, V2_INPUT_SIZE

CENTER = 4  # 3x3 düzende orta parçanın indeksi
SHORT512 = 512
CACHE512 = V2_DIR / "s512"  # kısa kenarı 512 yapılmış önbellek (python -m src.build_cache512)

SCALE_RANGE = (0.5, 1.0)
SCALE_MIN_SIDE = round(V2_INPUT_SIZE / SCALE_RANGE[0])  # 448: aralıktaki her oran, büyütme/dolgu olmadan mümkün
EVAL_CROP = round(V2_INPUT_SIZE / 0.75)                 # 299 px -> 224 px (aralığın ortası)


def attach_sources(rows):
    """Manifest satırlarına orijinal dosya yolunu ekler."""
    with open(V2_DIR / "sources.csv", encoding="utf-8") as f:
        src = {r["path"]: r["src"] for r in csv.DictReader(f)}
    for r in rows:
        r["src"] = src[r["path"]]
    return rows


def use_cache512(rows):
    """Satırların kaynağını 512 önbelleğine çevirir (yalnızca önbellek eksiksizse)."""
    if not (CACHE512 / "DONE.json").exists():
        raise SystemExit("512 önbelleği hazır değil: python -m src.build_cache512")
    for r in rows:
        r["src"] = (CACHE512 / r["path"]).relative_to(ROOT).as_posix()
    return rows


def open_original(path, size=V2_INPUT_SIZE):
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
    w, h = im.size
    if min(w, h) < size:
        pw, ph = max(0, size - w), max(0, size - h)
        pad = ((ph // 2, ph - ph // 2), (pw // 2, pw - pw // 2), (0, 0))
        im = Image.fromarray(np.pad(np.asarray(im), pad, mode="symmetric"))
    return im


def grid_boxes(w, h, size=V2_INPUT_SIZE, n=3):
    """Kenarlar dahil eşit aralıklı n x n parça kutusu."""
    def starts(length):
        return [round(k * (length - size) / (n - 1)) for k in range(n)]
    return [(x, y, x + size, y + size) for y in starts(h) for x in starts(w)]


def filter_for_scaling(rows):
    """Kısa kenarı SCALE_MIN_SIDE altındakileri atar ve sınıfları sabit tohumla yeniden dengeler."""
    rows = [r for r in rows if min(int(r["orig_w"]), int(r["orig_h"])) >= SCALE_MIN_SIDE]
    by = [[r for r in rows if r["label"] == lab] for lab in (0, 1)]
    n = min(map(len, by))
    return [r for b in by for r in random.Random(SEED).sample(b, n)]


class RandomScaleCrop:
    """PIL: oran ~ U(0,5; 1); 224/oran px'lik rastgele kareyi 224'e küçültür. Sınıfa ve boyuta bakmaz."""

    def __init__(self, size):
        self.size = size

    def __call__(self, im):
        k = round(self.size / torch.empty(1).uniform_(*SCALE_RANGE).item())
        w, h = im.size
        if k > min(w, h):
            raise ValueError(f"{im.size} görsel {k} px parça için küçük; önce filter_for_scaling kullanın")
        x, y = (int(torch.randint(0, v - k + 1, (1,))) for v in (w, h))
        return im.crop((x, y, x + k, y + k)).resize((self.size, self.size), Image.BICUBIC)


def build_patch_transform(mean, std, size=V2_INPUT_SIZE, random_scale=False):
    """data_v2.build_transform(train=True) ile aynı; yalnızca yeniden boyutlandıran RandomDownUp yok."""
    first = [RandomScaleCrop(size), T.ToImage()] if random_scale else [T.ToImage(), T.RandomCrop(size)]
    return T.Compose(first + [
        T.RandomHorizontalFlip(),
        T.RandomApply([T.ColorJitter(0.2, 0.2, 0.2)], p=0.5),
        T.RandomGrayscale(p=0.1),
        T.RandomApply([T.GaussianBlur(5, sigma=(0.1, 1.5))], p=0.1),
        T.RandomApply([T.JPEG(quality=(60, 95))], p=0.2),
        T.ToDtype(torch.float32, scale=True),
        T.Normalize(mean, std),
    ])


class PatchTrainDataset(Dataset):
    def __init__(self, rows, transform):
        self.rows, self.tf = rows, transform

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        return self.tf(open_original(ROOT / r["src"])), torch.tensor(r["label"], dtype=torch.float32)


class PatchEvalDataset(Dataset):
    """Her görüntü için uint8 (9, 3, 224, 224). crop > 224 ise parçalar o boyda kesilip 224'e küçültülür
    (kısa kenar yetmezse kısa kenar kadar kesilir; hiçbir zaman büyütülmez)."""

    def __init__(self, rows, crop=V2_INPUT_SIZE):
        self.rows, self.crop = rows, crop

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        im = open_original(ROOT / r["src"])
        k, size = min(self.crop, *im.size), (V2_INPUT_SIZE, V2_INPUT_SIZE)  # open_original: kenar >= 224
        crops = [im.crop(b) for b in grid_boxes(*im.size, size=k)]
        x = np.stack([np.asarray(c if c.size == size else c.resize(size, Image.BICUBIC)) for c in crops])
        return torch.from_numpy(x).permute(0, 3, 1, 2).contiguous(), torch.tensor(r["label"], dtype=torch.float32)


@torch.no_grad()
def predict_patches(model, loader, mean, std, dev="cuda", log_every=0):
    """(N, 9) parça başına FAKE olasılığı."""
    model.eval()
    m = torch.tensor(mean, device=dev).view(1, 3, 1, 1)
    s = torch.tensor(std, device=dev).view(1, 3, 1, 1)
    out = []
    for k, (x, _) in enumerate(loader, 1):
        n, p = x.shape[:2]
        x = (x.flatten(0, 1).to(dev).float() / 255 - m) / s
        with torch.autocast("cuda", dtype=torch.bfloat16):
            logit = model(x.contiguous(memory_format=torch.channels_last))
        out.append(torch.sigmoid(logit.float()).view(n, p).cpu())
        if log_every and k % log_every == 0:
            print(f"    {k}/{len(loader)} grup", flush=True)
    return torch.cat(out)
