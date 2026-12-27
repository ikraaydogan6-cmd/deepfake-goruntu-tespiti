"""Aday modellerin ana ölçüt farkları için eşleştirilmiş bootstrap (grup içinde yeniden örnekleme, sabit tohum).
Her bootstrap örneğinde, her model için çapraz katlı dengeli doğruluk yeniden hesaplanır.

  python -m src.v3_bootstrap clip_l14 clip_l14_aile ...
"""
import json
import sys

import numpy as np

from src.config import RESULTS, SEED
from src.v3_data import read_manifest
from src.v3_ensemble import load
from src.v3_eval import balanced


def main(names, B=200):
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    S = {n: load(n) for n in names}
    groups = np.array([r["group"] if r["group"] != "hdrplus_cal" else r["device"] for r in cal])
    rng = np.random.default_rng(SEED)
    idx_by = {g: np.where(groups == g)[0] for g in sorted(set(groups))}
    res = {n: [] for n in names}
    for b in range(B):
        idx = np.concatenate([rng.choice(v, len(v), replace=True) for v in idx_by.values()])
        rows = [dict(cal[i], id=f"{cal[i]['id']}_{k}") for k, i in enumerate(idx)]
        for n in names:
            res[n].append(balanced(rows, S[n][idx])["dengeli_dogruluk_caprazli"])
    out = {}
    ref = names[0]
    for n in names:
        a = np.array(res[n]); d = a - np.array(res[ref])
        out[n] = {"ort": float(a.mean()), "ci95": [float(np.quantile(a, .025)), float(np.quantile(a, .975))],
                  f"fark_{ref}": float(d.mean()), "fark_ci95": [float(np.quantile(d, .025)), float(np.quantile(d, .975))],
                  "fark>0_orani": float((d > 0).mean())}
        print(n.ljust(40), json.dumps({k: (round(v, 3) if isinstance(v, float) else [round(x, 3) for x in v])
                                       for k, v in out[n].items()}), flush=True)
    json.dump(out, open(RESULTS / "v3" / "bootstrap_adaylar.json", "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
