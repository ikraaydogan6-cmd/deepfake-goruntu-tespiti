"""UnivFD doğrulamasındaki aynı 400 gerçek + 400 yapay v4 kalibrasyon örneğinde (sabit tohum) bizim A modelinin ve
UnivFD'nin (bizim ön işlem) kayıtlı puanları. Model ÇALIŞTIRMAZ; univfd_dogrulama.json'a "ayni_ornek" ekler.
  python -m src.v5_univfd_ayni_ornek
"""
import json
import random

import numpy as np
from sklearn.metrics import roc_auc_score

from src.config import RESULTS
from src.v4_data import read_manifest

R5 = RESULTS / "v5"


def main():
    cal0 = [r for r in read_manifest(with_cache=False) if r["split"] == "cal"]
    rr = random.Random("univfd-cal")
    g = rr.sample([r for r in cal0 if r["label"] == 0], 400)
    y = rr.sample([r for r in cal0 if r["label"] == 1], 400)
    cal = [r for r in read_manifest() if r["split"] == "cal"]
    idx = {r["id"]: i for i, r in enumerate(cal)}
    ig, iy = [idx[r["id"]] for r in g], [idx[r["id"]] for r in y]
    lab = np.r_[np.zeros(400), np.ones(400)]
    out = {}
    for ad, npy, t in (("v4A_esik_0.0814", RESULTS / "v4" / "cal_v4_l14_l4.npy", 0.0813845),
                       ("univfd_bizim_onislem_0.5", R5 / "cal_univfd_v4kal.npy", 0.5)):
        s = np.load(npy).mean(1)
        sg, sy = s[ig], s[iy]
        out[ad] = {"auc": float(roc_auc_score(lab, np.r_[sg, sy])), "gercek_dogru": float((sg < t).mean()),
                   "yakalama": float((sy >= t).mean()), "dengeli": float(0.5 * ((sg < t).mean() + (sy >= t).mean()))}
    j = json.load(open(R5 / "univfd_dogrulama.json", encoding="utf-8"))
    for ad in ("resmi_centercrop224", "resize224_centercrop"):
        v = j[ad]["v4_kal_400_400"]
        out[f"univfd_{ad}_0.5"] = {"auc": v["auc"], "gercek_dogru": v["gercek_dogru_0.5"], "yakalama": v["yakalama_0.5"],
                                   "dengeli": 0.5 * (v["gercek_dogru_0.5"] + v["yakalama_0.5"])}
    j["ayni_ornek"] = out
    json.dump(j, open(R5 / "univfd_dogrulama.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
