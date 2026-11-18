#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""381 - fit the FIXED cross-episode prior a0 from the TRAIN pool. ZERO episodes.

Reads ONLY the four frozen-110 TRAIN result files produced by
run_v347_train.sh, and forms a0 by the rule frozen in
v347_cep_preregistration.json:

    a0 = normalize( mean_{e in TRAIN}( final_expert_weights[e] ) )

NO outcome peeking: the success / coverage / steps fields of TRAIN rows are
NEVER read for fitting, selection, weighting, filtering or exclusion.  All 80
TRAIN rows are used unconditionally.  No hyperparameter, no regularisation,
no temperature, no success-based selection.

The dispersion diagnostics below are DESCRIPTIVE, FALSIFIABLE and explicitly
NOT a stopping rule: they test whether episode-internal hedge weights carry
any cross-episode signal at all.  They cannot change C1-C5, the statistic or
the Tier.
"""
import os
import json
import glob
import hashlib
import itertools
import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v347_cep_prior.json")
REG = os.path.join(PDIR, "v347_cep_preregistration.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


reg = json.load(open(REG, encoding="utf-8"))
TRAIN = list(range(reg["seed_pools"]["TRAIN"]["first"],
                   reg["seed_pools"]["TRAIN"]["last"] + 1))
assert len(TRAIN) == reg["n_train_seeds"] == 80
assert "normalize( mean_" in reg["train_pool_discipline"]["aggregation_rule"]
assert reg["train_pool_discipline"]["new_hyperparameters"] == 0
assert reg["train_pool_discipline"]["train_outcome_peeking"] is False

files = sorted(glob.glob(os.path.join(PDIR, "v347_train_?.json")))
assert len(files) == 4, ("expected 4 TRAIN shards", files)

rows, seen = [], []
for p in files:
    d = json.load(open(p, encoding="utf-8"))
    assert d["script"] == "scripts/110_pusht_lbx.py", \
        ("TRAIN must run FROZEN 110, not the derived runner", p)
    assert d["version"] == "v3.21", ("TRAIN must be frozen 110", p)
    for r in d["rows"]:
        rows.append(r)
        seen.append(int(r["seed"]))

assert sorted(seen) == TRAIN, ("TRAIN seed set mismatch",
                              len(seen), sorted(set(TRAIN) - set(seen))[:10])
assert len(rows) == len(TRAIN) == 80

# ONLY this field is read from each TRAIN row.
W = []
for r in rows:
    w = r.get("final_expert_weights")
    assert isinstance(w, list) and len(w) == 6, \
        ("missing/malformed final_expert_weights", r["seed"])
    w = np.asarray(w, np.float64)
    assert np.all(w > 0), ("non-positive weight", r["seed"])
    W.append(w)
W = np.asarray(W, np.float64)
U = np.ones(6, np.float64) / 6.0

a0 = W.mean(axis=0)
a0 = a0 / a0.sum()
assert np.all(a0 > 0) and abs(a0.sum() - 1.0) < 1e-12

# ---- descriptive, FALSIFIABLE diagnostics ------------------------------
l1_from_uniform = np.abs(W - U).sum(axis=1)
pairwise = [float(np.abs(W[i] - W[j]).sum())
            for i, j in itertools.combinations(range(len(W)), 2)]
mean_pairwise = float(np.mean(pairwise))
mean_l1 = float(l1_from_uniform.mean())
dispersion_ratio = mean_pairwise / mean_l1 if mean_l1 > 1e-12 else None
a0_l1 = float(np.abs(a0 - U).sum())

diag = dict(
    n_train_episodes=len(rows),
    per_expert_mean=[round(float(x), 6) for x in W.mean(axis=0)],
    per_expert_std=[round(float(x), 6) for x in W.std(axis=0)],
    mean_l1_from_uniform=round(mean_l1, 6),
    frac_episodes_departed_uniform=round(
        float((l1_from_uniform >= 0.01).mean()), 6),
    mean_pairwise_l1=round(mean_pairwise, 6),
    dispersion_ratio=round(dispersion_ratio, 6)
    if dispersion_ratio is not None else None,
    a0_l1_from_uniform=round(a0_l1, 6),
    a0_max_deviation_from_uniform=round(float(np.max(np.abs(a0 - U))), 6),
    interpretation=(
        "dispersion_ratio < 1 means two DIFFERENT TRAIN episodes agree with "
        "each other more than each agrees with the uniform prior, i.e. the "
        "episode-internal hedge converges towards a shared direction and a "
        "cross-episode prior carries signal. dispersion_ratio >= 1 means "
        "the learned weights are episode-specific and a0 carries little "
        "transferable information. Either way a0 is used exactly as "
        "pre-registered; this diagnostic CANNOT change any criterion, "
        "statistic or Tier."),
    falsifiable_hypothesis=(
        "Episode-internal hedge weights contain information transferable "
        "across random initial states. Falsified (for this freeze) if "
        "dispersion_ratio >= 1 or a0_l1_from_uniform is negligibly small."),
    descriptive_only=True,
    not_a_stopping_rule=True,
    cannot_change_any_tier=True,
)
transferable = bool(dispersion_ratio is not None and
                    dispersion_ratio < 1.0 and a0_l1 >= 0.01)

cert = dict(
    version="v3.47",
    kind="CEP_FIXED_CROSS_EPISODE_PRIOR",
    episodes_run=0,
    episodes_run_by_this_script=0,
    script="scripts/381_v347_fit_prior.py",
    preregistration="06_pusht/v347_cep_preregistration.json",
    preregistration_content_self_sha256=reg["content_self_sha256"],
    aggregation_rule=reg["train_pool_discipline"]["aggregation_rule"],
    train_files=[dict(file=os.path.basename(p), sha256=sha(p),
                      n_rows=len(json.load(open(p, encoding="utf-8"))["rows"]))
                 for p in files],
    train_seed_pool=dict(first=TRAIN[0], last=TRAIN[-1], n=len(TRAIN)),
    train_outcomes_used_for_fitting=False,
    train_outcomes_used_for_selection_or_weighting=False,
    train_success_counts_in_main_effect=False,
    privileged_state_used=False,
    new_hyperparameters=0,
    a0=[round(float(x), 8) for x in a0],
    a0_sha256=hashlib.sha256(
        np.asarray(a0, np.float64).tobytes()).hexdigest(),
    a0_l1_from_uniform=round(a0_l1, 6),
    dispersion_diagnostic=diag,
    transferable_signal_present=transferable,
    frozen_before_any_cal_dev_blind_episode=True,
    honest_boundary=(
        "a0 is a FIXED closed-form aggregate of TRAIN rows, frozen BEFORE "
        "any CAL/DEV/BLIND episode. It is NOT confirmation-set tuning. This "
        "certificate proves NO effect, NO improvement and NO Tier."),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(cert, f, ensure_ascii=False, indent=2)

print("=== V347 CEP PRIOR FIT (ZERO EPISODES) ===")
print("TRAIN shards", len(files), "rows", len(rows))
print("a0", cert["a0"])
print("a0 L1 from uniform", cert["a0_l1_from_uniform"])
print("mean pairwise L1 %.6f | mean L1 from uniform %.6f | ratio %.6f" %
      (mean_pairwise, mean_l1, dispersion_ratio))
print("frac episodes departed uniform",
      diag["frac_episodes_departed_uniform"])
print("transferable signal present", transferable)
print("train outcomes used for fitting: False | new hyperparameters: 0")
print("->", OUT)
