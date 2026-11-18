#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""732 - v3.57 ZERO-POLICY-EPISODE premise measurement (Q1 + Q2).

Evaluates ONLY the thresholds frozen by 730.  No gate, threshold, signal,
sample or decision rule is changed here.  The result decides whether the
ACID direction-A hypothesis transfers to an exact-SFC planner; it does NOT
produce a Tier, an effect size, or any success-rate claim.

If Q1 OR Q2 fails, direction A is closed with a ZERO-EPISODE NEGATIVE
RELEASE: no runner, no blind preregistration, no seed, no policy episode.
"""
import os
import json
import math
import hashlib
import datetime

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v357_premise_measurement.json")
NPZ = os.path.join(PDIR, "v357_idm_dataset.npz")


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


SCOPE = J(os.path.join(PDIR, "v357_scope_preregistration.json"))
DATA = J(os.path.join(PDIR, "v357_idm_dataset.json"))
ORTHO = J(os.path.join(PDIR, "v357_orthogonality.json"))
assert SCOPE["status"] == "FROZEN BEFORE ANY v3.57 STATISTIC WAS COMPUTED"
assert ORTHO["orthogonal"] is True
assert DATA["dataset_sha256"] == sha(NPZ)
assert not os.path.isfile(os.path.join(PDIR, "v357_preregistration.json")), \
    "premise measurement must precede the blind preregistration"
assert not os.path.isfile(os.path.join(SDIR, "512_pusht_iac.py"))

G = SCOPE["premise_gates"]
Q1R, Q2R = G["Q1_idm_validity"], G["Q2_residual_informativeness"]
IDMR = SCOPE["idm_definition"]

Z = np.load(NPZ)
X, Y = Z["X"], Z["Y"]
tr, te = Z["tr_idx"], Z["te_idx"]
q2_d, q2_valid = Z["q2_d"], Z["q2_valid"]
q2_O, q2_A = Z["q2_O_pred"], Z["q2_A"]


def _rankdata(x):
    x = np.asarray(x, np.float64)
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(len(x), np.float64)
    i = 0
    while i < len(x):
        j = i + 1
        while j < len(x) and x[order[j]] == x[order[i]]:
            j += 1
        ranks[order[i:j]] = (i + j + 1) / 2.0
        i = j
    return ranks


def spearman(x, y):
    a, b = _rankdata(x), _rankdata(y)
    a = a - a.mean()
    b = b - b.mean()
    den = float(np.sqrt(float(a @ a) * float(b @ b)))
    return 0.0 if den < 1e-12 else float(a @ b / den)


def design(M):
    """16-D frozen input plus a standard ridge intercept column."""
    return np.concatenate([np.asarray(M, np.float64),
                           np.ones((len(M), 1), np.float64)], axis=1)


# ---- Q1: can an inverse-dynamics model be fit at all? --------------------
lam = float(IDMR["ridge_lambda_FROZEN"])
Dtr, Dte = design(X[tr]), design(X[te])
A = Dtr.T @ Dtr + lam * np.eye(Dtr.shape[1])
B = Dtr.T @ Y[tr]
W = np.linalg.solve(A, B)

pred_te = Dte @ W
base = Y[tr].mean(axis=0)
pred_base = np.tile(base, (len(te), 1))

mae_idm = float(np.mean(np.abs(pred_te - Y[te])))
mae_const = float(np.mean(np.abs(pred_base - Y[te])))
rel_improve = float(1.0 - mae_idm / mae_const) if mae_const > 0 else 0.0
flat_p, flat_y = pred_te.ravel(), Y[te].ravel()
pearson = float(np.corrcoef(flat_p, flat_y)[0, 1]) \
    if np.std(flat_p) > 1e-12 and np.std(flat_y) > 1e-12 else 0.0

n_held = int(len(te))
q1_mae_ok = bool(mae_idm <= (1.0 - float(Q1R["mae_relative_improvement_min"]))
                 * mae_const)
q1_corr_ok = bool(pearson >= float(Q1R["pearson_corr_min"]))
q1_n_ok = bool(n_held >= int(Q1R["held_out_transitions_min"]))
Q1 = bool(q1_mae_ok and q1_corr_ok and q1_n_ok)

# ---- Q2: does the consistency residual carry divergence information? ----
valid = np.asarray(q2_valid, bool) & np.isfinite(q2_d)
res, div = [], []
for i in np.flatnonzero(valid):
    O = np.asarray(q2_O[i], np.float64)       # (17, 8)
    Aseq = np.asarray(q2_A[i], np.float64)    # (16, 2), /512 scale
    Xin = np.concatenate([O[:-1], O[1:]], axis=1)   # (16, 16)
    ahat = design(Xin) @ W
    res.append(float(np.mean(np.linalg.norm(ahat - Aseq, axis=1))))
    div.append(float(q2_d[i]))
res = np.asarray(res, np.float64)
div = np.asarray(div, np.float64)
n_valid = int(len(res))

r_std = float(np.std(res)) if n_valid else 0.0
std_ok = bool(r_std >= float(Q2R["residual_std_floor"]))
rho = float(spearman(res, div)) if n_valid >= 3 else 0.0

# frozen two-sided permutation test
nperm = int(Q2R["n_permutations_FROZEN"])
prng = np.random.default_rng(int(Q2R["permutation_seed_FROZEN"]))
n_ge = 0
for _ in range(nperm):
    if abs(spearman(res, prng.permutation(div))) >= abs(rho) - 1e-15:
        n_ge += 1
perm_p = float((n_ge + 1) / (nperm + 1))

if n_valid:
    q25, q75 = float(np.percentile(res, 25)), float(np.percentile(res, 75))
    lo = div[res <= q25]
    hi = div[res >= q75]
    mean_d_low = float(lo.mean()) if len(lo) else 0.0
    mean_d_high = float(hi.mean()) if len(hi) else 0.0
    quartile_gap = float(mean_d_high - mean_d_low)
else:
    q25 = q75 = mean_d_low = mean_d_high = quartile_gap = 0.0

rho_ok = bool(rho >= float(Q2R["spearman_rho_min"]))
p_ok = bool(perm_p < float(Q2R["permutation_p_max"]))
quart_ok = bool(quartile_gap > 0.0)
n_ok = bool(n_valid >= int(Q2R["valid_pairs_min"]))
Q2 = bool(std_ok and rho_ok and p_ok and quart_ok and n_ok)

decision = ("ALL_PREMISE_PASS_PROCEED_TO_BLIND_PREREG" if (Q1 and Q2)
            else "PREMISE_FAILED_ZERO_EPISODE_NEGATIVE_NO_BLIND_TEST")

if not std_ok:
    structural = Q2R["structural_caveat"]
elif (Q1 and not Q2):
    structural = (
        "IDM is learnable, but the action-consistency residual does NOT "
        "track the true predicted-vs-realised coverage divergence. Because "
        "the planner rolls out on the SAME pymunk simulator used to build "
        "the IDM training data, the conditioning action is trivially "
        "recoverable and the residual is decoupled from state-estimation "
        "error. ACID's learned-world-model-hallucination premise therefore "
        "does NOT transfer to an exact-SFC planner.")
else:
    structural = "not applicable"

cert = {
    "certificate": "V357 ZERO-POLICY-EPISODE PREMISE MEASUREMENT",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "scope_rule_sha256": SCOPE["rule_sha256"],
    "orthogonality_sha256": sha(os.path.join(PDIR, "v357_orthogonality.json")),
    "dataset_sha256": DATA["dataset_sha256"],
    "frozen_gates": G,
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
    "n_static_renders": DATA["n_static_renders"],
    "n_exact_sfc_forward_probes": DATA["n_idm_transitions"]
                                  + DATA["n_q2_candidate_pairs"],
    "idm": {
        "model": IDMR["model_class"],
        "input_dim": 16,
        "intercept": (
            "standard ridge intercept column; does not change the frozen "
            "16-D concat(o_t,o_{t+1}) input definition"),
        "ridge_lambda": lam,
        "n_train": int(len(tr)), "n_held_out": n_held,
        "weight_sha256": hashlib.sha256(W.tobytes()).hexdigest(),
    },
    "Q1_idm_validity": {
        "pass_": Q1,
        "mae_idm": mae_idm, "mae_constant_baseline": mae_const,
        "relative_improvement": rel_improve,
        "pearson_corr": pearson,
        "n_held_out": n_held,
        "mae_ok": q1_mae_ok, "corr_ok": q1_corr_ok, "n_ok": q1_n_ok,
        "thresholds": Q1R,
    },
    "Q2_residual_informativeness": {
        "pass_": Q2,
        "n_valid_pairs": n_valid,
        "residual_std": r_std,
        "residual_mean": float(res.mean()) if n_valid else None,
        "residual_min": float(res.min()) if n_valid else None,
        "residual_max": float(res.max()) if n_valid else None,
        "divergence_mean": float(div.mean()) if n_valid else None,
        "spearman_rho": rho,
        "permutation_p_two_sided": perm_p,
        "n_permutations": nperm,
        "q25_residual": q25, "q75_residual": q75,
        "mean_divergence_low_residual": mean_d_low,
        "mean_divergence_high_residual": mean_d_high,
        "quartile_gap": quartile_gap,
        "std_ok": std_ok, "rho_ok": rho_ok, "p_ok": p_ok,
        "quartile_ok": quart_ok, "n_ok": n_ok,
        "thresholds": Q2R,
    },
    "structural_diagnosis": structural,
    "decision": decision,
    "failure_policy": G["failure_rule"],
    "honesty": (
        "A premise pass is NOT an effect improvement. Only a unique "
        "pre-registered blind test can decide a Tier, and it is NOT opened "
        "at all if Q1 or Q2 failed. A premise FAIL is a real, publishable "
        "mechanism-level result about the non-transferability of ACID to "
        "an exact-SFC planner; it is not packaged as success, and no "
        "historical Tier/delta/p/CI/seed is changed."),
    "history_untouched": {
        "v353": "TIER-3 NEGATIVE (4/5)",
        "v354": "TIER-1",
        "v355": "TIER-3 NEGATIVE (4/5)",
        "v356": "retrospective zero-episode meta-analysis, no Tier",
    },
}
cert["measurement_arrays_sha256"] = hashlib.sha256(
    np.concatenate([res, div]).tobytes()).hexdigest()

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(cert, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V357 PREMISE", decision)
print("Q1", Q1, "mae_idm=%.6f mae_const=%.6f rel=%.4f corr=%.4f n=%d" %
      (mae_idm, mae_const, rel_improve, pearson, n_held))
print("Q2", Q2, "n_valid=%d r_std=%.9g rho=%+.5f perm_p=%.5f "
      "quart_gap=%+.6f" % (n_valid, r_std, rho, perm_p, quartile_gap))
print("  std_ok=%s rho_ok=%s p_ok=%s quart_ok=%s n_ok=%s" %
      (std_ok, rho_ok, p_ok, quart_ok, n_ok))
print("structural:", structural[:180])
print("policy episodes 0")
