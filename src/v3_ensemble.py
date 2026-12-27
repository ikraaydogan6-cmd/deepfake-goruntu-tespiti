"""3. aşama: kalibrasyon puanlarının birleşimi (logit ortalaması). Ağırlık yalnızca kalibrasyon ana ölçütüyle seçilir.

  python -m src.v3_ensemble --name ens_x --parts r18_a clip_l14
Girdi: results/v3/cal_<ad>.npy (CNN için N x 9 parça olasılığı -> ortalama; CLIP için N olasılık).
"""
import argparse
import itertools

import numpy as np

from src.config import RESULTS
from src.v3_data import read_manifest
from src.v3_eval import calib_report, log_trial


def load(name):
    p = np.load(RESULTS / "v3" / f"cal_{name}.npy")
    return p.mean(1) if p.ndim == 2 else p


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--parts", nargs="+", required=True)
    a = ap.parse_args()
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    L = [logit(load(n)) for n in a.parts]
    # her parçanın logitini telefon gerçeklerindeki ölçeğe göre standartlaştır (sınıftan bağımsız, yalnızca kalibrasyon)
    L = [(x - np.median(x)) / (np.std(x) + 1e-9) for x in L]
    grid = [w for w in itertools.product(*[np.linspace(0, 1, 5)] * len(L)) if abs(sum(w) - 1) < 1e-9 and max(w) < 1]
    res = []
    for w in grid:
        z = sum(wi * x for wi, x in zip(w, L))
        rep = calib_report(cal, 1 / (1 + np.exp(-z)))
        res.append((rep["ana"], w, rep, z))
        print(w, round(rep["ana"], 4), round(rep["auc_telefon_vs_yapay"], 4), flush=True)
    best = max(res, key=lambda t: t[0])
    np.save(RESULTS / "v3" / f"cal_{a.name}.npy", 1 / (1 + np.exp(-best[3])))
    log_trial(a.name, {"ad": a.name, "parcalar": a.parts, "agirlik": list(best[1]), "kalibrasyon": best[2],
                       "izgara": {str(w): r for r, w, _, _ in res}})
    print("seçilen", best[1], "ana", round(best[0], 4))


if __name__ == "__main__":
    main()
