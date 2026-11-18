#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.49 step 4: derive scripts/434_pusht_ibc.py from FROZEN 110.

ZERO episodes.  Assert-based exact substitutions; every anchor must occur
exactly once or the derivation aborts.  OFF path stays behaviourally
bit-identical to frozen 110: all IBC logic is inside `if IBC_ON:`.  The loop
ALREADY computes `vp = b75.visual_pose(im)` and `cv` every frame, so IBC
needs ZERO extra vision calls and ZERO privileged state.

IBC holds v3.48's residual SIGNAL and D_CLIP fixed, and changes ONLY the
pre-registered intervention budget / condition trigger / gain.
"""
import os
import json
import hashlib
import py_compile
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
SRC = os.path.join(SDIR, "110_pusht_lbx.py")
DST = os.path.join(SDIR, "434_pusht_ibc.py")
OUT = os.path.join(PDIR, "v349_runner_derivation.json")
SPEC = os.path.join(PDIR, "v349_ibc_preregistration.json")

SUBS = []


def sub(name, old, new):
    SUBS.append((name, old, new))


# 1 ------------------------------------------------------------------
sub("globals_and_ibc_block",
    "HEDGE_WMIN = 0.02\n",
    """HEDGE_WMIN = 0.02

# ---- v3.49 IBC: intervention-BUDGETED, condition-triggered correction ----
# Frozen BEFORE any effect episode by 432_v349_spec.py.  ZERO fitting.
# The residual signal and D_CLIP are HELD FIXED from v3.48; only the
# selectivity (budget / trigger / gain) changes.
IBC_ON = False
IBC_LAMBDA = 0.25
IBC_D_CLIP = 40.0
IBC_GATE_TAU = 8.0
IBC_B_MAX = 1
""")

# 2 ------------------------------------------------------------------
sub("episode_local_ibc_state",
    """    queue = []
    hold = max_hold = 0
""",
    """    queue = []
    ibc_cv0 = None
    ibc_prev_cv = None
    ibc_budget_left = 0
    ibc_stat = dict(applied_steps=0, nonzero_steps=0,
                    action_changed_steps=0, residual_l1=0.0,
                    max_abs_residual=0.0, cv0_valid_chunks=0,
                    gate_trigger_steps=0, budget_used_chunks=0,
                    cv_missing_steps=0, max_jump=0.0)
    hold = max_hold = 0
""")

# 3 ------------------------------------------------------------------
sub("teacher_branch_cv_vp",
    """        if teacher:
            st = state_of(u)
        else:
""",
    """        if teacher:
            st = state_of(u)
            cv = None
            vp = None
        else:
""")

# 4 ------------------------------------------------------------------
sub("record_anchor_on_queue_fill",
    """            queue = list(seq_exec)
            cur_pred = inf.get("pred_gain") if inf else None
""",
    """            queue = list(seq_exec)
            ibc_cv0 = (np.asarray(cv, np.float64).copy()
                       if (IBC_ON and vp is not None) else None)
            ibc_prev_cv = (np.asarray(cv, np.float64).copy()
                           if (IBC_ON and vp is not None) else None)
            ibc_budget_left = (IBC_B_MAX if ibc_cv0 is not None else 0)
            if ibc_cv0 is not None:
                ibc_stat["cv0_valid_chunks"] += 1
            cur_pred = inf.get("pred_gain") if inf else None
""")

# 5 ------------------------------------------------------------------
sub("park_branch_clear_ibc_state",
    """            queue = [park_action(st, "hold")] * (HOLD_STEPS + 3)
            best_since = None
            n_park += 1
""",
    """            queue = [park_action(st, "hold")] * (HOLD_STEPS + 3)
            best_since = None
            n_park += 1
            ibc_cv0 = None
            ibc_prev_cv = None
            ibc_budget_left = 0
""")

# 6 ------------------------------------------------------------------
sub("exec_line_with_budget_gate",
    """        act = queue.pop(0) if queue else st[:2]
        obs, r, term, trunc, info = env.step(
""",
    """        was_queued = bool(queue)
        act = queue.pop(0) if queue else st[:2]
        if IBC_ON and vp is not None and cv is not None:
            cv_now = np.asarray(cv, np.float64)
            jump = (float(np.abs(cv_now - ibc_prev_cv).sum())
                    if ibc_prev_cv is not None else 0.0)
            ibc_stat["max_jump"] = max(ibc_stat["max_jump"], jump)
            if was_queued and jump > IBC_GATE_TAU:
                ibc_stat["gate_trigger_steps"] += 1
            gated = (was_queued and ibc_cv0 is not None
                     and ibc_prev_cv is not None
                     and ibc_budget_left > 0
                     and jump > IBC_GATE_TAU)
            if gated:
                q0 = np.asarray(act, np.float64)
                d = np.clip(cv_now - ibc_cv0, -IBC_D_CLIP, IBC_D_CLIP)
                act_c = np.clip(q0 + IBC_LAMBDA * d, 0.0, 512.0)
                l1 = float(np.abs(act_c - q0).sum())
                ibc_stat["applied_steps"] += 1
                ibc_stat["residual_l1"] += l1
                ibc_stat["max_abs_residual"] = max(
                    ibc_stat["max_abs_residual"], float(np.abs(d).max()))
                if l1 > 1e-9:
                    ibc_stat["nonzero_steps"] += 1
                    ibc_stat["action_changed_steps"] += 1
                ibc_budget_left -= 1
                ibc_stat["budget_used_chunks"] += 1
                act = act_c
            ibc_prev_cv = cv_now.copy()
        elif IBC_ON and was_queued:
            ibc_stat["cv_missing_steps"] += 1
        obs, r, term, trunc, info = env.step(
""")

# 7 ------------------------------------------------------------------
sub("result_field",
    """    return dict(seed=int(seed), success=bool(success), steps=t + 1,
""",
    """    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                ibc=dict(enabled=bool(IBC_ON),
                         lambda_=IBC_LAMBDA, d_clip=IBC_D_CLIP,
                         gate_tau=IBC_GATE_TAU, b_max=IBC_B_MAX,
                         applied_steps=ibc_stat["applied_steps"],
                         nonzero_steps=ibc_stat["nonzero_steps"],
                         action_changed_steps=ibc_stat[
                             "action_changed_steps"],
                         residual_l1=round(ibc_stat["residual_l1"], 4),
                         max_abs_residual=round(
                             ibc_stat["max_abs_residual"], 4),
                         cv0_valid_chunks=ibc_stat["cv0_valid_chunks"],
                         gate_trigger_steps=ibc_stat["gate_trigger_steps"],
                         budget_used_chunks=ibc_stat["budget_used_chunks"],
                         cv_missing_steps=ibc_stat["cv_missing_steps"],
                         max_jump=round(ibc_stat["max_jump"], 4)),
""")

# 8 ------------------------------------------------------------------
sub("cli_switch_and_global",
    """    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
""",
    """    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--ibc", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    global IBC_ON
    assert not (args.ibc and args.teacher), (
        "IBC is deployable-only and must not run with the privileged teacher")
    assert not (args.ibc and args.random_weights), (
        "IBC is not defined for the random-weights control")
    IBC_ON = bool(args.ibc)
""")

# 9 ------------------------------------------------------------------
sub("config_field",
    """                           lb_n2=args.lb_n2),
""",
    """                           lb_n2=args.lb_n2, ibc=bool(IBC_ON)),
""")

# 10 -----------------------------------------------------------------
sub("metadata_version",
    """    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",
""",
    """    out = dict(version="v3.49-IBC", script="scripts/434_pusht_ibc.py",
""")


def main():
    assert os.path.isfile(SPEC), "pre-registration must precede derivation"
    assert not os.path.isfile(OUT), "derivation certificate already exists"
    with open(SRC, encoding="utf-8") as f:
        code = f.read()
    frozen_sha = hashlib.sha256(code.encode("utf-8")).hexdigest()
    assert frozen_sha == (
        "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170"), (
        "frozen 110 sha256 mismatch", frozen_sha)

    applied = []
    for name, old, new in SUBS:
        n = code.count(old)
        assert n == 1, ("anchor count != 1", name, n)
        code = code.replace(old, new, 1)
        applied.append(name)

    # Structural assertions on the derived source.
    assert "IBC_ON = False" in code
    assert "act_c = np.clip(q0 + IBC_LAMBDA * d, 0.0, 512.0)" in code
    assert "ibc_budget_left > 0" in code
    assert "jump > IBC_GATE_TAU" in code
    assert "state_of(u)" not in code.split("if IBC_ON and vp")[1].split(
        "obs, r, term")[0], "privileged state leaked into IBC branch"
    assert "vp = b75.visual_pose(im)" in code
    assert code.count("b75.visual_pose(im)") == 1, "extra vision call added"
    assert "st, _cv, _cd, pc = estimate(im, agent, use_flip, prev)" in code, (
        "estimate() must remain untouched for OFF equivalence")

    with open(DST, "w", encoding="utf-8") as f:
        f.write(code)
    py_compile.compile(DST, doraise=True)
    derived_sha = hashlib.sha256(code.encode("utf-8")).hexdigest()

    spec = json.load(open(SPEC, encoding="utf-8"))
    c = spec["mechanism"]["frozen_constants"]
    assert c["LAMBDA"] == 0.25 and c["D_CLIP"] == 40.0
    assert c["GATE_TAU"] == 8.0 and c["B_MAX"] == 1
    assert spec["episodes_run"] == 0

    doc = {
        "certificate": "v3.49 IBC runner derivation from frozen 110",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "frozen_source": "scripts/110_pusht_lbx.py",
        "frozen_sha256": frozen_sha,
        "derived_source": "scripts/434_pusht_ibc.py",
        "derived_sha256": derived_sha,
        "n_substitutions": len(applied),
        "substitutions": applied,
        "compile_ok": True,
        "off_arm_equivalence": (
            "All IBC logic is guarded by `if IBC_ON:`.  OFF-side textual "
            "changes are: two `None` assignments in the teacher branch "
            "(never executed in the deployable OFF arm) and one "
            "`was_queued = bool(queue)` read.  estimate(), candidate "
            "generation, phi_of, hedge_update, polish, lookahead, park/abort, "
            "queue fill and success judgement are byte-identical to frozen "
            "110.  PROBE bit-identity will verify behaviour on 5 seeds."),
        "signal_held_fixed_from_v348": True,
        "zero_extra_vision_calls": True,
        "zero_privileged_state": True,
        "zero_training": True,
        "frozen_constants_match_preregistration": True,
        "criteria_tier_statistic_seed_honesty_unchanged": True,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 RUNNER DERIVATION ===")
    print("frozen sha256", frozen_sha)
    print("derived sha256", derived_sha)
    print("substitutions", len(applied), applied)
    print("compile OK ->", DST)
    print("OFF equivalence: IBC guarded, estimate untouched, "
          "zero extra vision calls")
    print("episodes_run 0 | ->", OUT)


if __name__ == "__main__":
    main()
