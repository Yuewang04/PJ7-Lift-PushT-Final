#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.48 step 4: derive scripts/404_pusht_clc.py from FROZEN 110.

ZERO episodes.  Assert-based exact substitutions; every anchor must occur
exactly once or the derivation aborts.  OFF path stays behaviourally
bit-identical to frozen 110: all CLC code is inside `if CLC_ON:`, and the
teacher branch (never used when CLC is on) only gains two harmless `None`
assignments.  The loop ALREADY computes `vp = b75.visual_pose(im)` and `cv`
every frame, so CLC needs ZERO extra vision calls and ZERO privileged state.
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
DST = os.path.join(SDIR, "404_pusht_clc.py")
OUT = os.path.join(PDIR, "v348_runner_derivation.json")
SPEC = os.path.join(PDIR, "v348_clc_preregistration.json")

SUBS = []


def sub(name, old, new):
    SUBS.append((name, old, new))


# 1 ------------------------------------------------------------------
sub("globals_and_clc_block",
    "HEDGE_WMIN = 0.02\n",
    """HEDGE_WMIN = 0.02

# ---- v3.48 CLC: intra-chunk observation-feedback residual ---------------
# Frozen BEFORE any effect episode by 402_v348_spec.py.  ZERO fitting.
CLC_ON = False
CLC_LAMBDA = 1.0
CLC_D_CLIP = 40.0
""")

# 2 ------------------------------------------------------------------
sub("episode_local_clc_state",
    """    queue = []
    hold = max_hold = 0
""",
    """    queue = []
    clc_cv0 = None
    clc_stat = dict(applied_steps=0, nonzero_steps=0,
                    action_changed_steps=0, residual_l1=0.0,
                    max_abs_residual=0.0, cv0_valid_chunks=0,
                    cv_missing_steps=0)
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
sub("record_cv0_on_queue_fill",
    """            queue = list(seq_exec)
            cur_pred = inf.get("pred_gain") if inf else None
""",
    """            queue = list(seq_exec)
            clc_cv0 = (np.asarray(cv, np.float64).copy()
                       if (CLC_ON and vp is not None) else None)
            if clc_cv0 is not None:
                clc_stat["cv0_valid_chunks"] += 1
            cur_pred = inf.get("pred_gain") if inf else None
""")

# 5 ------------------------------------------------------------------
sub("park_branch_clear_cv0",
    """            queue = [park_action(st, "hold")] * (HOLD_STEPS + 3)
            best_since = None
            n_park += 1
""",
    """            queue = [park_action(st, "hold")] * (HOLD_STEPS + 3)
            best_since = None
            n_park += 1
            clc_cv0 = None
""")

# 6 ------------------------------------------------------------------
sub("exec_line_with_correction",
    """        act = queue.pop(0) if queue else st[:2]
        obs, r, term, trunc, info = env.step(
""",
    """        was_queued = bool(queue)
        act = queue.pop(0) if queue else st[:2]
        if (CLC_ON and was_queued and clc_cv0 is not None
                and vp is not None and cv is not None):
            q0 = np.asarray(act, np.float64)
            d = np.clip(np.asarray(cv, np.float64) - clc_cv0,
                        -CLC_D_CLIP, CLC_D_CLIP)
            act_c = np.clip(q0 + CLC_LAMBDA * d, 0.0, 512.0)
            l1 = float(np.abs(act_c - q0).sum())
            clc_stat["applied_steps"] += 1
            clc_stat["residual_l1"] += l1
            clc_stat["max_abs_residual"] = max(
                clc_stat["max_abs_residual"], float(np.abs(d).max()))
            if l1 > 1e-9:
                clc_stat["nonzero_steps"] += 1
                clc_stat["action_changed_steps"] += 1
            act = act_c
        elif CLC_ON and was_queued:
            clc_stat["cv_missing_steps"] += 1
        obs, r, term, trunc, info = env.step(
""")

# 7 ------------------------------------------------------------------
sub("result_field",
    """    return dict(seed=int(seed), success=bool(success), steps=t + 1,
""",
    """    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                clc=dict(enabled=bool(CLC_ON),
                         lambda_=CLC_LAMBDA, d_clip=CLC_D_CLIP,
                         applied_steps=clc_stat["applied_steps"],
                         nonzero_steps=clc_stat["nonzero_steps"],
                         action_changed_steps=clc_stat["action_changed_steps"],
                         residual_l1=round(clc_stat["residual_l1"], 4),
                         max_abs_residual=round(
                             clc_stat["max_abs_residual"], 4),
                         cv0_valid_chunks=clc_stat["cv0_valid_chunks"],
                         cv_missing_steps=clc_stat["cv_missing_steps"]),
""")

# 8 ------------------------------------------------------------------
sub("cli_switch_and_global",
    """    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
""",
    """    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--clc", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    global CLC_ON
    assert not (args.clc and args.teacher), (
        "CLC is deployable-only and must not run with the privileged teacher")
    assert not (args.clc and args.random_weights), (
        "CLC is not defined for the random-weights control")
    CLC_ON = bool(args.clc)
""")

# 9 ------------------------------------------------------------------
sub("config_field",
    """                           lb_n2=args.lb_n2),
""",
    """                           lb_n2=args.lb_n2, clc=bool(CLC_ON)),
""")

# 10 -----------------------------------------------------------------
sub("metadata_version",
    """    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",
""",
    """    out = dict(version="v3.48-CLC", script="scripts/404_pusht_clc.py",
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
    assert "CLC_ON = False" in code
    assert "act_c = np.clip(q0 + CLC_LAMBDA * d, 0.0, 512.0)" in code
    assert "state_of(u)" not in code.split("if (CLC_ON")[1].split(
        "obs, r, term")[0], "privileged state leaked into CLC branch"
    assert "vp = b75.visual_pose(im)" in code
    assert code.count("b75.visual_pose(im)") == 1, "extra vision call added"
    assert "st, _cv, _cd, pc = estimate(im, agent, use_flip, prev)" in code, (
        "estimate() must remain untouched for OFF equivalence")

    with open(DST, "w", encoding="utf-8") as f:
        f.write(code)
    py_compile.compile(DST, doraise=True)
    derived_sha = hashlib.sha256(code.encode("utf-8")).hexdigest()

    spec = json.load(open(SPEC, encoding="utf-8"))
    assert spec["mechanism"]["frozen_constants"]["LAMBDA"] == 1.0
    assert spec["mechanism"]["frozen_constants"]["D_CLIP"] == 40.0
    assert spec["episodes_run"] == 0

    doc = {
        "certificate": "v3.48 CLC runner derivation from frozen 110",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "frozen_source": "scripts/110_pusht_lbx.py",
        "frozen_sha256": frozen_sha,
        "derived_source": "scripts/404_pusht_clc.py",
        "derived_sha256": derived_sha,
        "n_substitutions": len(applied),
        "substitutions": applied,
        "compile_ok": True,
        "off_arm_equivalence": (
            "All CLC logic is guarded by `if CLC_ON:`.  OFF-side textual "
            "changes are: two `None` assignments in the teacher branch "
            "(never executed in the deployable OFF arm) and one "
            "`was_queued = bool(queue)` read.  estimate(), candidate "
            "generation, phi_of, hedge_update, polish, lookahead, park/abort, "
            "queue fill and success judgement are byte-identical to frozen "
            "110.  PROBE bit-identity will verify behaviour on 5 seeds."),
        "zero_extra_vision_calls": True,
        "zero_privileged_state": True,
        "zero_training": True,
        "frozen_constants_match_preregistration": True,
        "criteria_tier_statistic_seed_honesty_unchanged": True,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V348 RUNNER DERIVATION ===")
    print("frozen sha256", frozen_sha)
    print("derived sha256", derived_sha)
    print("substitutions", len(applied), applied)
    print("compile OK ->", DST)
    print("OFF equivalence: CLC guarded, estimate untouched, "
          "zero extra vision calls")
    print("episodes_run 0 | ->", OUT)


if __name__ == "__main__":
    main()
