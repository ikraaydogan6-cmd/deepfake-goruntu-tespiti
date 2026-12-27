"""2. aşama: diskten okuyan Dataset ve dönüşümler (veri RAM'e toplu yüklenmez)."""
import csv
import random

import torch
from PIL import Image
from torch.utils.data import Dataset
from torchvision.transforms import v2 as T

from src.config import SEED, V2_CACHE_SIZE, V2_DIR, V2_INPUT_SIZE

IMAGENET_MEAN, IMAGENET_STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


OPENFAKE_MIN_SIDE = 256  # bunun altındaki OpenFake görüntüleri önbelleğe alınırken BÜYÜTÜLMÜŞTÜR


def read_manifest(splits=None, balance_train=True):
    """Manifest'i okur.
    - OpenFake'te kısa kenarı 256'dan küçük görüntüler atılır: bunlar neredeyse yalnızca gerçek sınıfta
      (gerçeklerin ~%22'si, yapayların %0'ı) ve büyütülünce bulanıklaşır -> "bulanık = gerçek" kısayolu.
    - train bölmesi, fazla olan sınıftan sabit tohumla rastgele örneklenerek dengelenir."""
    rows = list(csv.DictReader(open(V2_DIR / "manifest.csv", encoding="utf-8")))
    if splits:
        rows = [r for r in rows if r["split"] in splits]
    rows = [r for r in rows if r["source"] != "openfake"
            or min(int(r["orig_w"]), int(r["orig_h"])) >= OPENFAKE_MIN_SIDE]
    for r in rows:
        r["label"] = int(r["label"])
    if balance_train and any(r["split"] == "train" for r in rows):
        tr = [r for r in rows if r["split"] == "train"]
        by = {0: [r for r in tr if r["label"] == 0], 1: [r for r in tr if r["label"] == 1]}
        n = min(len(by[0]), len(by[1]))
        keep = {id(r) for lab in (0, 1) for r in random.Random(SEED).sample(by[lab], n)}
        rows = [r for r in rows if r["split"] != "train" or id(r) in keep]
    return rows


class RandomDownUp(torch.nn.Module):
    """Görüntüyü rastgele bir oranda küçültüp geri büyütür (iki sınıfta da rastgele bulanıklık).
    Amaç: keskinlik/çözünürlük farkını güvenilmez bir ipucu yapmak."""

    def __init__(self, p=0.3, scale=(0.4, 0.9)):
        super().__init__()
        self.p, self.scale = p, scale

    def forward(self, x):
        if torch.rand(1).item() >= self.p:
            return x
        h, w = x.shape[-2:]
        s = random.uniform(*self.scale)
        x = T.functional.resize(x, [max(16, int(h * s)), max(16, int(w * s))], antialias=True)
        return T.functional.resize(x, [h, w], antialias=True)


def build_transform(train: bool, mean=IMAGENET_MEAN, std=IMAGENET_STD, size=V2_INPUT_SIZE):
    """Eğitim: rastgele kırpma + çevirme + renk/gri + bulanıklık + JPEG yeniden sıkıştırma.
    Son ikisi, üretici izlerine aşırı bağımlılığı azaltıp başka üreticilere genellemeye yardım eder
    (Wang ve ark., 2020, 'CNN-generated images are surprisingly easy to spot... for now')."""
    if train:
        ops = [
            T.ToImage(),
            RandomDownUp(p=0.3),
            T.RandomCrop(size),
            T.RandomHorizontalFlip(),
            T.RandomApply([T.ColorJitter(0.2, 0.2, 0.2)], p=0.5),
            T.RandomGrayscale(p=0.1),
            T.RandomApply([T.GaussianBlur(5, sigma=(0.1, 1.5))], p=0.1),
            T.RandomApply([T.JPEG(quality=(60, 95))], p=0.2),
        ]
    else:
        ops = [T.ToImage(), T.CenterCrop(size)]
    return T.Compose(ops + [T.ToDtype(torch.float32, scale=True), T.Normalize(mean, std)])


def load_rgb(path):
    """Görüntüyü 256x256'ya getirir (önbellek dışındaki görüntüler, ör. demo yüklemesi için)."""
    from PIL import ImageOps
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    return ImageOps.fit(im, (V2_CACHE_SIZE, V2_CACHE_SIZE), method=Image.BICUBIC)


class ImageDataset(Dataset):
    def __init__(self, rows, transform):
        self.rows, self.tf = rows, transform

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        with Image.open(V2_DIR / r["path"]) as im:
            x = self.tf(im.convert("RGB"))
        return x, torch.tensor(r["label"], dtype=torch.float32)
