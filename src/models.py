"""Model tanımları: kendi temel CNN'imiz + timm'den önceden eğitilmiş modeller."""
import timm
import torch.nn as nn

# Kendi veri setimizin istatistikleri (explore_data.py)
CIFAKE_MEAN, CIFAKE_STD = (0.4727, 0.4625, 0.4169), (0.2371, 0.2372, 0.2670)


def conv_block(c_in, c_out):
    """Conv-BN-ReLU x2 + MaxPool: uzamsal boyutu yarıya indirir."""
    return nn.Sequential(
        nn.Conv2d(c_in, c_out, 3, padding=1, bias=False), nn.BatchNorm2d(c_out), nn.ReLU(inplace=True),
        nn.Conv2d(c_out, c_out, 3, padding=1, bias=False), nn.BatchNorm2d(c_out), nn.ReLU(inplace=True),
        nn.MaxPool2d(2),
    )


class SimpleCNN(nn.Module):
    """32x32 girdi için temel (baseline) CNN. Çıkış: tek logit (FAKE olma skoru)."""

    def __init__(self, dropout=0.3):
        super().__init__()
        self.features = nn.Sequential(
            conv_block(3, 32),    # 32 -> 16
            conv_block(32, 64),   # 16 -> 8
            conv_block(64, 128),  # 8  -> 4
        )
        self.head = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(dropout),
            nn.Linear(128 * 4 * 4, 256), nn.ReLU(inplace=True),
            nn.Dropout(dropout),
            nn.Linear(256, 1),
        )

    def forward(self, x):
        return self.head(self.features(x)).squeeze(1)


class TimmBinary(nn.Module):
    """timm modelini tek logit çıkışlı ikili sınıflandırıcıya sarar."""

    def __init__(self, name, pretrained=True):
        super().__init__()
        self.net = timm.create_model(name, pretrained=pretrained, num_classes=1, drop_rate=0.2)

    def forward(self, x):
        return self.net(x).squeeze(1)


def get_model(name: str, pretrained: bool = True):
    """(model, ayarlar) döndürür. ayarlar: girdi boyutu ve normalizasyon değerleri."""
    if name == "simple_cnn":
        return SimpleCNN(), {"img_size": 32, "mean": CIFAKE_MEAN, "std": CIFAKE_STD}
    model = TimmBinary(name, pretrained)
    dc = model.net.pretrained_cfg  # önceden eğitimde kullanılan ImageNet normalizasyonu
    return model, {"img_size": 128, "mean": tuple(dc["mean"]), "std": tuple(dc["std"])}
