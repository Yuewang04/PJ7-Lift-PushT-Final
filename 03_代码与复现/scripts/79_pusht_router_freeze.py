"""79 · Fit and FREEZE the initial-state router (v3.12). Zero episodes.

Pre-declared, deliberately simple model (no feature weighting, no tuning on
any confirmation seed):

  For a query reset-frame descriptor z, find its k nearest DEV descriptors
  (standardised Euclidean distance).  Predict the policy with the HIGHER
  neighbour success rate; ties go to the policy with the higher DEV global
  success rate.  k is chosen once by leave-one-out on the DEV block
  15000..15039 from the pre-declared grid {3,5,7,9,11,15}; the LOO score is
  exploratory evidence ONLY and is never reported as a confirmatory result.

The frozen router is a JSON containing k, the standardisation constants, the
DEV descriptors/labels and the tie-break rule.  81 imports `Router` from this
file and applies it verbatim on holdout-6.
"""
import os
import json
import argparse

import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
DEV_JSON = os.path.join(PDIR, "v312_router_dev.json")
OUT = os.path.join(PDIR, "v312_router_frozen.json")
K_GRID = [3, 5, 7, 9, 11, 15]
NAMES = ("OCVC_10_DRBH", "DCF_VV")


class Router:
    def __init__(self, cfg):
        self.k = int(cfg["k"])
        self.mu = np.asarray(cfg["mu"], np.float64)
        self.sd = np.asarray(cfg["sd"], np.float64)
        self.X = np.asarray(cfg["X_dev"], np.float64)
        self.X = (self.X - self.mu) / self.sd
        self.yo = np.asarray(cfg["labels"]["OCVC_10_DRBH"], np.float64)
        self.yd = np.asarray(cfg["labels"]["DCF_VV"], np.float64)
        self.tie = cfg["tie_break"]

    def _score(self, z, exclude=None):
        q = (np.asarray(z, np.float64) - self.mu) / self.sd
        d = np.linalg.norm(self.X - q, axis=1)
        if exclude is not None:
            d[exclude] = np.inf
        idx = np.argsort(d)[:self.k]
        return float(self.yo[idx].mean()), float(self.yd[idx].mean())

    def predict(self, feature, exclude=None):
        so, sd_ = self._score(feature, exclude=exclude)
        if so > sd_:
            return NAMES[0]
        if sd_ > so:
            return NAMES[1]
        return self.tie


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()
    assert not os.path.isfile(args.out), \
        "frozen router already exists; NEVER overwrite a frozen model"
    d = json.load(open(DEV_JSON, encoding="utf-8"))
    F = np.asarray(d["features"], np.float64)
    yo = np.asarray(d["labels"]["OCVC_10_DRBH"], np.float64)
    yd = np.asarray(d["labels"]["DCF_VV"], np.float64)
    assert F.shape[0] == len(yo) == len(yd) == d["n"]
    mu, sd = F.mean(0), F.std(0)
    sd[sd < 1e-6] = 1.0
    tie = NAMES[0] if yo.sum() >= yd.sum() else NAMES[1]

    loo = {}
    for k in K_GRID:
        cfg = dict(k=k, mu=mu.tolist(), sd=sd.tolist(),
                   X_dev=F.tolist(), labels={"OCVC_10_DRBH": yo.tolist(),
                                             "DCF_VV": yd.tolist()},
                   tie_break=tie)
        r = Router(cfg)
        hits = 0
        for i in range(len(F)):
            pick = r.predict(F[i], exclude=i)
            y = yo if pick == NAMES[0] else yd
            hits += int(y[i] > 0)
        loo[str(k)] = dict(n_success=hits, success_rate=hits / len(F))
        print(f"[freeze] k={k:2d} LOO {hits}/{len(F)} "
              f"= {hits/len(F):.3f}", flush=True)
    # pre-declared: largest LOO score, smallest k on ties
    best_k = min(K_GRID, key=lambda k: (-loo[str(k)]["n_success"], k))
    cfg = dict(
        version="v3.12", script="scripts/79_pusht_router_freeze.py",
        kind="frozen initial-state router, fitted on DEV only",
        model="kNN on 8-D reset-frame descriptor; higher neighbour success "
              "rate wins; tie by DEV global success rate",
        k=int(best_k), k_grid=K_GRID,
        k_selection_rule="largest DEV leave-one-out success count; "
                         "smallest k breaks ties. Applied ONCE, here.",
        mu=mu.tolist(), sd=sd.tolist(), X_dev=F.tolist(),
        labels={"OCVC_10_DRBH": yo.tolist(), "DCF_VV": yd.tolist()},
        tie_break=tie,
        dev_seeds=d["dev_seeds"], n_dev=d["n"],
        dev_global_success=dict(OCVC_10_DRBH=int(yo.sum()),
                                DCF_VV=int(yd.sum())),
        dev_oracle_union=d["post_hoc_dev_oracle_union"],
        loo_by_k=loo,
        loo_selected=loo[str(best_k)],
        honesty="DEV leave-one-out is EXPLORATORY. The ONLY confirmatory "
                "evidence is the single blind holdout-6 run in 81. "
                "No confirmation seed was used to fit or select k.")
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    print(f"[freeze] k={best_k} tie={tie} -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
