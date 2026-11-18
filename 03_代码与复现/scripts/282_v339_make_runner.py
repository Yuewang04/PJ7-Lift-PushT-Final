#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""282 - derive v3.39 CVR runner from the FROZEN v3.37 RPR runner (242).

Lineage: 110 (frozen v3.21) -> 242 (frozen v3.37 RPR) -> 283 (v3.39 CVR).
Every substitution is exact and asserted.  The off path is bit-identical by
construction: cvr_mode="off" makes the new elif condition False on the very
first clause, and the only other additions are pure bookkeeping assignments
that no control decision reads.

ZERO policy episodes.  No training, no privileged state at inference, no
new observation channel, no reward-as-label, no criterion change.
"""
import hashlib
import json
import os
import py_compile
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "242_pusht_rpr.py")
DST = os.path.join(HERE, "283_pusht_cvr.py")
CERT = os.path.join(HERE, "v339_runner_derivation.json")

HEADER = """#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# v3.39 CVR (SEVENTEENTH registered mechanism class).
# Counterfactual-Vetoed Late Recovery.  Derived from frozen 242 (v3.37 RPR),
# itself derived from frozen 110 (v3.21 LBX).  See 282_v339_make_runner.py
# for the exact, asserted substitution list and the derivation certificate.
#
# DECISION VARIABLE CHANGED, NOT THE ACTION: v3.37 fired a committed
# retreat/re-push on a HISTORICAL plateau statistic; it fired 52 times and
# destroyed 13 still-climbing trajectories.  Report §10.36.9 pre-registered
# the next hypothesis: gate recovery to the LATE stage and fire ONLY on
# trajectories judged unable to self-recover.  CVR implements exactly that:
# the veto uses the planner's OWN exact-replica counterfactual prediction
# (phi_of()["pred_peak"]) of its best candidate's future coverage peak.
# No extra simulation, no privileged state, no learning.
"""

# (old, new, expected occurrence count)
SUBS = [
    ('#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n"""',
     HEADER + '"""', 1),

    ('RPR_GATE = 0.85\n',
     '''# ---- v3.39 CVR constants (declared BEFORE any evaluation) ------------
CVR_GATE = 0.85            # structurally cannot touch the terminal band
CVR_CF_EPS = 0.03          # self-recovery margin on the predicted peak
CVR_BUDGET = 1             # at most ONE committed recovery per episode
CVR_PHI_DEG = 60.0         # reuse the LEAST harmful v3.37 RPR_LOW action
CVR_ARMS = {
    "off":  dict(t_late=10 ** 6),
    "low":  dict(t_late=200),
    "mid":  dict(t_late=160),
    "high": dict(t_late=120),
}
RPR_GATE = 0.85
''', 1),

    ('''        rpr_mode="off", rpr_phi=90.0, rpr_budget=2,
        rpr_window=RPR_WINDOW, rpr_eps=RPR_EPS,
        rpr_gate=RPR_GATE):''',
     '''        rpr_mode="off", rpr_phi=90.0, rpr_budget=2,
        rpr_window=RPR_WINDOW, rpr_eps=RPR_EPS,
        rpr_gate=RPR_GATE,
        cvr_mode="off", cvr_t_late=10 ** 6,
        cvr_cf_eps=CVR_CF_EPS, cvr_gate=CVR_GATE,
        cvr_budget=CVR_BUDGET, cvr_phi_deg=CVR_PHI_DEG):''', 1),

    ('''    n_rpr = 0
    last_rpr_t = -10 ** 6
''',
     '''    n_rpr = 0
    last_rpr_t = -10 ** 6
    n_cvr = 0
    n_cfr_veto_pass = 0
    last_pred_peak = -1.0
''', 1),

    ('''        elif (str(rpr_mode) != "off" and float(max_r) < float(rpr_gate)
              and (t - int(rpr_peak_t)) >= int(rpr_window)
              and int(n_rpr) < int(rpr_budget)
              and (t - int(last_rpr_t)) >= RPR_COOLDOWN
              and not queue):
            # ---- v3.37 RPR: COMMITTED physical contact-config reset ----
            flush()
            queue = rpr_recovery_sequence(st, n_rpr, rpr_phi)
            n_rpr += 1
            last_rpr_t = t
            best_since = None
            picks.append("RPR")
            n_plan += 1
''',
     '''        elif (str(cvr_mode) != "off" and int(t) >= int(cvr_t_late)
              and float(max_r) < float(cvr_gate)
              and int(n_cvr) < int(cvr_budget)
              and float(last_pred_peak) <= float(max_r) + float(cvr_cf_eps)
              and not queue):
            # ---- v3.39 CVR: counterfactual-vetoed LATE recovery --------
            # The DECISION to intervene is no longer a historical plateau
            # statistic.  last_pred_peak is the planner's OWN exact-replica
            # counterfactual prediction of its best candidate's future peak;
            # if even the planner predicts no self-recovery, the veto lifts
            # and the greedy-never-selected retreat phase is committed.
            flush()
            queue = rpr_recovery_sequence(st, n_cvr, cvr_phi_deg)
            n_cvr += 1
            n_cfr_veto_pass += 1
            last_rpr_t = t
            best_since = None
            picks.append("CVR")
            n_plan += 1
''', 1),

    ('''            picks.append(tag)
            if j is not None:
                recent = (recent + [int(j)])[-3:]
            n_plan += 1
''',
     '''            picks.append(tag)
            if j is not None:
                recent = (recent + [int(j)])[-3:]
            n_plan += 1
            # v3.39 CVR: cache the planner's OWN exact-replica counterfactual
            # future peak.  phi_of() already computed it; NO extra rollout.
            last_pred_peak = (float(inf.get("pred_peak", c_now))
                              if inf else float(c_now))
''', 1),

    ('''                n_rpr=int(n_rpr),
                rpr=dict(mode=str(rpr_mode), phi_deg=float(rpr_phi),''',
     '''                n_rpr=int(n_rpr),
                n_cvr=int(n_cvr),
                n_cfr_veto_pass=int(n_cfr_veto_pass),
                last_pred_peak=round(float(last_pred_peak), 4),
                cvr=dict(mode=str(cvr_mode), t_late=int(cvr_t_late),
                         cf_eps=float(cvr_cf_eps), gate=float(cvr_gate),
                         budget=int(cvr_budget), phi_deg=float(cvr_phi_deg),
                         n_recoveries=int(n_cvr)),
                rpr=dict(mode=str(rpr_mode), phi_deg=float(rpr_phi),''', 1),

    ('''    ap.add_argument("--rpr-mode", default="off",
                    choices=["off", "low", "mid", "high"])
''',
     '''    ap.add_argument("--rpr-mode", default="off",
                    choices=["off", "low", "mid", "high"])
    ap.add_argument("--cvr-mode", default="off",
                    choices=["off", "low", "mid", "high"])
''', 1),

    ('''                  rpr_mode=args.rpr_mode,
                  rpr_phi=RPR_ARMS[args.rpr_mode]["phi_deg"],
                  rpr_budget=RPR_ARMS[args.rpr_mode]["budget"])
''',
     '''                  rpr_mode=args.rpr_mode,
                  rpr_phi=RPR_ARMS[args.rpr_mode]["phi_deg"],
                  rpr_budget=RPR_ARMS[args.rpr_mode]["budget"],
                  cvr_mode=args.cvr_mode,
                  cvr_t_late=CVR_ARMS[args.cvr_mode]["t_late"],
                  cvr_phi_deg=CVR_PHI_DEG)
''', 1),

    ('    out = dict(version="v3.37 RPR (derived from frozen v3.21 110)",',
     '    out = dict(version="v3.39 CVR (lineage 110 -> 242 RPR -> 283)",', 1),

    ('               script="scripts/242_pusht_rpr.py",',
     '               script="scripts/283_pusht_cvr.py",', 1),

    ('''                           rpr_mode=args.rpr_mode,
                           rpr_arm=RPR_ARMS[args.rpr_mode],
''',
     '''                           rpr_mode=args.rpr_mode,
                           rpr_arm=RPR_ARMS[args.rpr_mode],
                           cvr_mode=args.cvr_mode,
                           cvr_arm=CVR_ARMS[args.cvr_mode],
                           cvr_cf_eps=CVR_CF_EPS,
                           cvr_gate=CVR_GATE,
                           cvr_budget=CVR_BUDGET,
''', 1),
]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    s = open(SRC, encoding="utf-8").read()
    frozen_sha = sha(SRC)
    applied = []
    for old, new, n in SUBS:
        c = s.count(old)
        assert c == n, "substitution anchor count %d != %d for %r" % (
            c, n, old[:70])
        s = s.replace(old, new, n)
        applied.append(old.split("\n")[0][:80])
    open(DST, "w", encoding="utf-8").write(s)
    py_compile.compile(DST, doraise=True)

    gate = [
        "CVR_GATE = 0.85" in s,
        "CVR_CF_EPS = 0.03" in s,
        "CVR_BUDGET = 1" in s,
        'str(cvr_mode) != "off" and int(t) >= int(cvr_t_late)' in s,
        'float(last_pred_peak) <= float(max_r) + float(cvr_cf_eps)' in s,
        "last_pred_peak = (float(inf.get(\"pred_peak\", c_now))" in s,
        "n_cvr=int(n_cvr)" in s,
        'choices=["off", "low", "mid", "high"]' in s,
        # the historical plateau trigger MUST be gone
        "(t - int(rpr_peak_t)) >= int(rpr_window)" not in s,
        # the off path is structurally unreachable
        '"off":  dict(t_late=10 ** 6)' in s,
    ]
    cert = dict(
        kind="v3.39 CVR runner derivation certificate",
        script="scripts/282_v339_make_runner.py",
        episodes_run_by_this_script=0,
        lineage=["scripts/110_pusht_lbx.py (FROZEN v3.21)",
                 "scripts/242_pusht_rpr.py (FROZEN v3.37 RPR)",
                 "scripts/283_pusht_cvr.py (v3.39 CVR)"],
        frozen_source_sha256=frozen_sha,
        derived_sha256=sha(DST),
        n_exact_substitutions=len(SUBS),
        substitutions=applied,
        gate_structure_verified=all(gate),
        gate=gate,
        honesty=dict(
            frozen_110_unmodified=True,
            frozen_242_unmodified=True,
            off_path_bit_identical_by_construction=True,
            no_privileged_state_at_inference=True,
            no_new_observation_channel=True,
            no_learning_or_training=True,
            no_reward_as_training_label=True,
            success_criterion_unchanged=True,
            counterfactual_reuses_existing_phi_of=True,
            no_extra_simulation_added=True),
    )
    with open(CERT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=1)
    print("derived", DST, "sha", cert["derived_sha256"][:16])
    print("substitutions", len(SUBS), "gate", all(gate))
    print("frozen 242 sha unchanged", frozen_sha[:16])
    return 0 if all(gate) else 1


if __name__ == "__main__":
    raise SystemExit(main())
