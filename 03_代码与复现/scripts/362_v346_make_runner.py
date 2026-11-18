#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""362 - derive scripts/370_pusht_tbf.py from FROZEN 110 via 10 asserted
substitutions. ZERO environment episodes.

OFF arm (--tbf absent) is BIT-IDENTICAL in control to the frozen runner:
  tbf_alt is None, tbf_b is 1.0, no extra rollout, no belief vote,
  only one extra INERT result field is appended.

ON arm (--tbf): every candidate is rolled out on BOTH physical pi-hypothesis
states, scored with a Beta(1,1) posterior-weighted value, and the posterior
is accumulated across executed chunks from measured coverage gain only.
"""
import os
import json
import hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
FROZEN = os.path.join(SDIR, "110_pusht_lbx.py")
OUTPY = os.path.join(SDIR, "370_pusht_tbf.py")
OUTCERT = os.path.join(PDIR, "v346_runner_derivation.json")


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


src = open(FROZEN, encoding="utf-8").read()
frozen_sha = sha_bytes(src.encode("utf-8"))

SUBS = []

# ---------------------------------------------------------------- S1
SUBS.append(("globals_and_tbf_block", """wrap = ace.wrap
BIAS = ace.BIAS


def baseline(g, rotgain=True, aa=True, cliff=True):""",
             """wrap = ace.wrap
BIAS = ace.BIAS

# ---- v3.46 TBF: temporal belief over the two physical pi hypotheses ----
# ZERO new hyperparameters.  Belief prior is Beta(1,1); the ONLY update
# signal is the already-observable predicted-vs-measured coverage gain.
TBF_ON = False
TBF_BELIEF = dict(n_main=0, n_alt=0)
TBF_STAT = dict(plans=0, plans_with_dual=0, dual_rollouts=0,
                belief_updates=0, votes_main=0, votes_alt=0,
                belief_nonprior_plans=0)


def tbf_reset():
    \"\"\"Per-episode reset.  Without this, counters leak across episodes.\"\"\"
    TBF_BELIEF["n_main"] = 0
    TBF_BELIEF["n_alt"] = 0
    for _k in TBF_STAT:
        TBF_STAT[_k] = 0


def tbf_belief():
    \"\"\"Beta(1,1) posterior mean.  No tunable parameter.\"\"\"
    return (TBF_BELIEF["n_main"] + 1.0) / (
        TBF_BELIEF["n_main"] + TBF_BELIEF["n_alt"] + 2.0)


def baseline(g, rotgain=True, aa=True, cliff=True):"""))

# ---------------------------------------------------------------- S2
SUBS.append(("episode_reset", """    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)""",
             """    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)
    tbf_reset()"""))

# ---------------------------------------------------------------- S3
SUBS.append(("state_init", """    prev = None
    curve, picks, pairs = [], [], []
    cur_pred = cur_start = None
    cur_phi = cur_B = None
    cur_rs = []""",
             """    prev = None
    cv = cd = None
    curve, picks, pairs = [], [], []
    cur_pred = cur_start = None
    cur_pred_alt = None
    cur_phi = cur_B = None
    cur_rs = []"""))

# ---------------------------------------------------------------- S4
SUBS.append(("flush_belief_vote", """    def flush():
        nonlocal cur_pred, cur_start, cur_rs, cur_phi, cur_B, a, n_hedge
        if cur_pred is not None and cur_start is not None and cur_rs \\
                and cur_phi is not None:
            pairs.append((float(cur_pred),
                          round(float(np.max(cur_rs) - cur_start), 4)))
            if hedge_on and cur_B is not None:
                pr = real_phi(cur_rs, cur_start, cur_phi)
                a, L = hedge_update(a, cur_phi, pr, cur_B, vs,
                                    eta=eta, alpha=alpha, clip=loss_clip)
                loss_trace.append(L)
                weight_trace.append([round(float(x), 4) for x in a])
                n_hedge += 1
        cur_pred, cur_start, cur_rs = None, None, []
        cur_phi, cur_B = None, None""",
             """    def flush():
        nonlocal cur_pred, cur_start, cur_rs, cur_phi, cur_B, a, n_hedge
        nonlocal cur_pred_alt
        if cur_pred is not None and cur_start is not None and cur_rs \\
                and cur_phi is not None:
            pairs.append((float(cur_pred),
                          round(float(np.max(cur_rs) - cur_start), 4)))
            # ---- v3.46 TBF: ONE measured-feedback posterior vote --------
            # Compare MAIN vs ALT predictions of the SAME executed chunk
            # against the OBSERVED coverage gain.  Ties are discarded.
            # No threshold, no temperature, no learned weight.
            if TBF_ON and cur_pred is not None \\
                    and cur_pred_alt is not None:
                rg = round(float(np.max(cur_rs) - cur_start), 4)
                e_m = abs(float(cur_pred) - rg)
                e_a = abs(float(cur_pred_alt) - rg)
                if abs(e_m - e_a) > 1e-9:
                    if e_m < e_a:
                        TBF_BELIEF["n_main"] += 1
                        TBF_STAT["votes_main"] += 1
                    else:
                        TBF_BELIEF["n_alt"] += 1
                        TBF_STAT["votes_alt"] += 1
                    TBF_STAT["belief_updates"] += 1
            if hedge_on and cur_B is not None:
                pr = real_phi(cur_rs, cur_start, cur_phi)
                a, L = hedge_update(a, cur_phi, pr, cur_B, vs,
                                    eta=eta, alpha=alpha, clip=loss_clip)
                loss_trace.append(L)
                weight_trace.append([round(float(x), 4) for x in a])
                n_hedge += 1
        cur_pred, cur_start, cur_rs = None, None, []
        cur_pred_alt = None
        cur_phi, cur_B = None, None"""))

# ---------------------------------------------------------------- S5
SUBS.append(("dual_hypothesis_scoring", """            err0 = pose_err(st)
            scored = []
            for tag, seq, j in cands_a:
                phi, inf = phi_of(s, st, seq, c_now, err0, exec_steps,
                                  full_horizon)
                sc = -1e9 if phi is None else float(np.dot(W, phi))
                if div and j is not None and j in recent:
                    sc -= 0.06
                scored.append((sc, tag, seq, j, inf, phi))
            scored.sort(key=lambda x: -x[0])""",
             """            err0 = pose_err(st)
            # ---- v3.46 TBF: build the OTHER physical pi hypothesis -------
            # alt_state is the FROZEN 97_pusht_ace helper, already used for
            # post-hoc TD disambiguation.  It reads NO privileged state.
            # In teacher mode cv/cd are undefined -> TBF stays inactive.
            tbf_alt = (ace.alt_state(st, cv, cd, flip)
                       if (TBF_ON and cv is not None) else None)
            tbf_b = (tbf_belief() if tbf_alt is not None else 1.0)
            tbf_err_alt = (pose_err(tbf_alt)
                           if tbf_alt is not None else err0)
            scored = []
            for tag, seq, j in cands_a:
                phi, inf = phi_of(s, st, seq, c_now, err0, exec_steps,
                                  full_horizon)
                sc = -1e9 if phi is None else float(np.dot(W, phi))
                if tbf_alt is not None:
                    phi_a, _ia = phi_of(s, tbf_alt, seq, c_now,
                                        tbf_err_alt, exec_steps,
                                        full_horizon)
                    v_a = (-1e9 if phi_a is None
                           else float(np.dot(W, phi_a)))
                    sc = tbf_b * sc + (1.0 - tbf_b) * v_a
                    TBF_STAT["dual_rollouts"] += 1
                if div and j is not None and j in recent:
                    sc -= 0.06
                scored.append((sc, tag, seq, j, inf, phi))
            if tbf_alt is not None:
                TBF_STAT["plans"] += 1
                TBF_STAT["plans_with_dual"] += 1
                if abs(tbf_b - 0.5) > 1e-9:
                    TBF_STAT["belief_nonprior_plans"] += 1
            scored.sort(key=lambda x: -x[0])"""))

# ---------------------------------------------------------------- S6
SUBS.append(("chosen_seq_alt_prediction", """            cur_pred = inf.get("pred_gain") if inf else None
            cur_start, cur_rs = c_now, []""",
             """            cur_pred = inf.get("pred_gain") if inf else None
            # v3.46 TBF: ALT prediction of the FINAL chosen seq, recomputed
            # here so a polish substitution stays physically consistent.
            cur_pred_alt = None
            if tbf_alt is not None:
                _pa, _ia = phi_of(s, tbf_alt, seq, c_now, tbf_err_alt,
                                  exec_steps, full_horizon)
                cur_pred_alt = _ia.get("pred_gain") if _ia else None
            cur_start, cur_rs = c_now, []"""))

# ---------------------------------------------------------------- S7
SUBS.append(("result_field", """                gain_prediction=dict(n_segments=len(pairs),
                                     pearson_r=round(corr, 4)
                                     if corr is not None else None),
                cov_curve=curve)""",
             """                gain_prediction=dict(n_segments=len(pairs),
                                     pearson_r=round(corr, 4)
                                     if corr is not None else None),
                tbf=dict(enabled=bool(TBF_ON),
                         plans=int(TBF_STAT["plans"]),
                         plans_with_dual=int(TBF_STAT["plans_with_dual"]),
                         dual_rollouts=int(TBF_STAT["dual_rollouts"]),
                         belief_updates=int(TBF_STAT["belief_updates"]),
                         votes_main=int(TBF_STAT["votes_main"]),
                         votes_alt=int(TBF_STAT["votes_alt"]),
                         belief_nonprior_plans=int(
                             TBF_STAT["belief_nonprior_plans"]),
                         final_belief=round(
                             float(tbf_belief() if TBF_ON else 0.5), 6)),
                cov_curve=curve)"""))

# ---------------------------------------------------------------- S8
SUBS.append(("metadata_version",
             '''    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",''',
             '''    out = dict(version="v3.46-TBF", script="scripts/370_pusht_tbf.py",'''))

# ---------------------------------------------------------------- S9
SUBS.append(("cli_switch", """    ap.add_argument("--out", default=None)
    args = ap.parse_args()""",
             """    ap.add_argument("--out", default=None)
    ap.add_argument("--tbf", action="store_true")
    args = ap.parse_args()
    globals()["TBF_ON"] = bool(args.tbf)"""))

# ---------------------------------------------------------------- S10
SUBS.append(("config_field", """                           lb_n2=args.lb_n2),""",
             """                           lb_n2=args.lb_n2, tbf=bool(args.tbf)),"""))

applied = []
for name, old, new in SUBS:
    n = src.count(old)
    assert n == 1, "anchor %s matched %d times (want exactly 1)" % (name, n)
    src = src.replace(old, new, 1)
    applied.append(name)

# Syntax check without importing gym_pusht.
compile(src, OUTPY, "exec")
with open(OUTPY, "w", encoding="utf-8") as f:
    f.write(src)
derived_sha = sha_bytes(src.encode("utf-8"))

cert = dict(
    version="v3.46", kind="ASSERTION_BASED_RUNNER_DERIVATION",
    episodes_run=0,
    script="scripts/362_v346_make_runner.py",
    frozen_source="scripts/110_pusht_lbx.py",
    frozen_sha256=frozen_sha,
    derived_file="scripts/370_pusht_tbf.py",
    derived_sha256=derived_sha,
    n_substitutions=len(SUBS),
    substitutions=applied,
    off_arm_guarantee=(
        "TBF_ON=False -> tbf_alt=None, tbf_b=1.0, no second rollout, "
        "no belief vote; control path identical to frozen 110, only one "
        "extra INERT result field 'tbf' is appended"),
    on_arm=("--tbf: dual exact rollouts on st and alt_state(...), "
            "posterior-weighted score, Beta(1,1) belief accumulated "
            "across executed chunks"),
    zero_new_hyperparameters=True,
    privileged_state_read=False,
    syntax_compile_ok=True,
)
with open(OUTCERT, "w", encoding="utf-8") as f:
    json.dump(cert, f, ensure_ascii=False, indent=2, sort_keys=True)

print("=== V346 RUNNER DERIVATION (zero episode) ===")
print("frozen sha256", frozen_sha)
print("derived sha256", derived_sha)
print("substitutions", len(SUBS), applied)
print("compile OK ->", OUTPY)
print("wrote", OUTCERT)
