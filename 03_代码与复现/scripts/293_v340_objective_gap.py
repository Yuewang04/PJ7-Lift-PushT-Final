#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""293 - v3.40 POC ZERO-EPISODE objective-gap diagnosis.

MUST run BEFORE any v3.40 CAL / DEV / blind episode exists.

Question (falsifiable, criteria frozen HERE before reading any curve):
  Does a successful PushT trajectory need to TEMPORARILY GIVE UP coverage,
  i.e. is a "useful intermediate motion" that lowers overlap real in this
  project's frozen deployable baseline?

Why this matters
----------------
External prospective evidence (Yicheng Pan, 5 Oct 2026, "Prediction, Action
Ranking, and Closed-Loop Control: A Replay-Verified Audit of Visual World
Models in PushT") changes ONLY the CEM planning objective from predicted
coverage to terminal pose cost

    d(p_hat, th_hat) = ||p_hat - p_goal||_2 + 20*|wrap(th_hat - th_goal)|

with coverage as a secondary tie-breaker, and reports 11/50 -> 33/50 on a
frozen local confirmation (exact two-sided McNemar p = 1.04904e-5).  The
stated mechanism is that a useful intermediate motion may temporarily reduce
overlap with the goal.

The frozen deployable runner scripts/110_pusht_lbx.py scores candidates with
    sc = W . phi
where phi[6] = -max(0, c_now - mn - 0.10) is a DRAWDOWN PENALTY and B[6]=0.80
is the LARGEST coefficient in the whole vector.  depth-2 lookahead is limited
to lb_B=2 first-layer candidates.  So a candidate that first gives up coverage
is heavily penalised in layer 1 and may never reach layer 2, even though the
code comment claims depth-2 can represent give-up-then-recover trajectories.

This script does NOT change any code, seed, rule, threshold or verdict.  It is
READ-ONLY on already published, frozen JSON artefacts.  Whatever it finds is
published verbatim and written into the v3.40 pre-registration motivation.

Falsification rule (frozen before reading curves)
------------------------------------------------
H_supported = (succ_dd_rate - fail_dd_rate >= 0.05) AND
              (succ_dd_rate >= 0.30) AND
              (succ_recovered_after_dd >= 0.20) AND
              (prefix_succ_dd_rate - prefix_fail_dd_rate >= 0)

The last clause is a length-confound control: failed episodes run for more
steps and therefore have more opportunities to show a drawdown.  Truncating
every curve to its first 60 steps must not reverse the sign of the gap.

If H_supported is False the hypothesis is REFUTED in this project and NO
v3.40 CAL/DEV/blind episode block may be opened.  That negative conclusion is
published on its own instead of silently swapping in a different story.
"""
import datetime
import glob
import hashlib
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v340_objective_gap_diagnosis.json")

DRAWDOWN = 0.10          # exactly the frozen B[6] trigger threshold
RECOVER_AT = 0.90        # frozen COV_TH (reward units)
SUCC_DD_MIN = 0.30
DELTA_MIN = 0.05
RECOVER_MIN = 0.20
PREFIX = 60              # length-confound control (frozen before reading curves)

BASE_GLOB = "06_pusht/v33[5-9]_[BD][12]_OFF_110.json"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def static_structure():
    """Parse the frozen 110 source; never import or execute the runner."""
    p = os.path.join(SDIR, "110_pusht_lbx.py")
    t = open(p, encoding="utf-8").read()
    m = re.search(r"return np\.asarray\(\[(.*?)\],\s*np\.float64\)", t, re.S)
    assert m, "cannot locate baseline() coefficient vector"
    # Positional parse: symbolic k_pose/k_rot/k_ang entries become None so
    # that index 6 really is the drawdown penalty, never a shifted literal.
    parts = [x.strip() for x in m.group(1).split(",")]
    b_literals = []
    for part in parts:
        mm = re.match(r"^([0-9]*\.?[0-9]+)", part)
        b_literals.append(float(mm.group(1)) if mm else None)
    assert len(b_literals) == 9, \
        "unexpected baseline entry count: %r" % b_literals
    assert b_literals[6] is not None, "B[6] must be a literal"
    lb = re.search(r"lb_B\s*=\s*(\d+)", t)
    kp = re.search(r"W_POSE0,\s*W_POSE1\s*=\s*([0-9.]+),\s*([0-9.]+)", t)
    gate = re.search(r"-max\(0\.0,\s*c_now\s*-\s*mn\s*-\s*([0-9.]+)\)", t)
    assert lb and kp and gate, "cannot parse lb_B / k_pose / drawdown gate"
    w0, w1 = float(kp.group(1)), float(kp.group(2))
    dd_th = float(gate.group(1))
    pen = b_literals[6]

    # Worked example, frozen numbers, no simulation.
    d = 0.20
    e = 0.05
    pen_val = -pen * max(0.0, d - dd_th)
    pose_g_lo = w0 * e
    pose_g_hi = (w0 + w1) * e
    return {
        "source": "scripts/110_pusht_lbx.py",
        "source_sha256": sha(p),
        "baseline_literal_coefficients": b_literals,
        "phi6_drawdown_penalty_coefficient": pen,
        "drawdown_trigger_threshold": dd_th,
        "k_pose_range": [w0, w0 + w1],
        "lb_B_first_layer_candidates_for_depth2": int(lb.group(1)),
        "pose_err_definition": ("scripts/92_pusht_uap.py: "
                                "||GOAL-c||/256 + 1.2*|wrap(GOAL_TH-th)|/pi"),
        "worked_example": {
            "drawdown_d": d, "pose_improvement_e": e,
            "drawdown_penalty_score": round(pen_val, 6),
            "pose_gain_score_at_stall0": round(pose_g_lo, 6),
            "pose_gain_score_at_stall1": round(pose_g_hi, 6),
            "penalty_over_max_pose_gain": round(abs(pen_val) / pose_g_hi, 4),
        },
        "structural_claim": (
            "A candidate that temporarily gives up coverage is penalised by "
            "the LARGEST coefficient in B, and depth-2 lookahead only sees "
            "the top lb_B=2 layer-1 candidates; the comment claiming depth-2 "
            "can represent give-up-then-recover trajectories is therefore "
            "structurally gated, not a free representation."),
    }


def iter_rows(x):
    """Yield dict rows carrying a success flag and a numeric curve."""
    if isinstance(x, dict):
        if "success" in x:
            for k in ("cov_curve", "reward_curve", "rs", "curve"):
                v = x.get(k)
                if isinstance(v, list) and len(v) >= 5:
                    yield x, k
                    break
        for v in x.values():
            yield from iter_rows(v)
    elif isinstance(x, list):
        for v in x:
            yield from iter_rows(v)


def drawdown_stats(curve, th=DRAWDOWN):
    a = [float(v) for v in curve if isinstance(v, (int, float))]
    if len(a) < 5:
        return None
    peak = a[0]
    mx = 0.0
    last_big = -1
    for i, v in enumerate(a):
        peak = max(peak, v)
        dd = peak - v
        mx = max(mx, dd)
        if dd >= th:
            last_big = i
    has = last_big >= 0
    after = max(a[last_big + 1:]) if (has and last_big + 1 < len(a)) else None
    return {
        "has_drawdown": has,
        "max_drawdown": round(mx, 4),
        "recovered_after_last_drawdown": (
            bool(after is not None and after >= RECOVER_AT) if has else None),
        "curve_max": round(max(a), 4),
        "n_steps": len(a),
    }


def main():
    prior = [p for p in glob.glob(os.path.join(PDIR, "v340_*.json"))
             if not p.endswith("v340_objective_gap_diagnosis.json")]
    assert not prior, \
        "other v3.40 artefacts already exist; this diagnosis must run FIRST"
    st = static_structure()

    files = sorted(glob.glob(os.path.join(ROOT, BASE_GLOB)))
    assert len(files) >= 8, "too few frozen OFF baselines: %d" % len(files)

    seen = set()
    succ, fail = [], []
    file_cert = []
    for p in files:
        d = json.load(open(p, encoding="utf-8"))
        n_here = 0
        ck = None
        for row, ck in iter_rows(d):
            sd = row.get("seed")
            curve = row[ck]
            key = (sd, round(float(curve[0]), 6), len(curve),
                   round(float(max(curve)), 6))
            if key in seen:
                continue
            seen.add(key)
            s = drawdown_stats(curve)
            if s is None:
                continue
            rec = {"seed": sd, "ok": bool(row.get("success")), **s}
            ps = drawdown_stats(curve[:PREFIX])
            rec["prefix_has_drawdown"] = bool(ps and ps["has_drawdown"])
            (succ if rec["ok"] else fail).append(rec)
            n_here += 1
        file_cert.append({"file": os.path.relpath(p, ROOT),
                          "sha256": sha(p), "n_rows_used": n_here,
                          "curve_key": ck if n_here else None})

    def rate(rows, key):
        if not rows:
            return 0.0
        return sum(1 for r in rows if r[key]) / float(len(rows))

    s_dd = rate(succ, "has_drawdown")
    f_dd = rate(fail, "has_drawdown")
    s_pre = rate(succ, "prefix_has_drawdown")
    f_pre = rate(fail, "prefix_has_drawdown")
    # among successful episodes WITH a drawdown, fraction that recovered
    swd = [r for r in succ if r["has_drawdown"]]
    rec_rate = (sum(1 for r in swd if r["recovered_after_last_drawdown"])
                / float(len(swd))) if swd else 0.0
    med_dd_s = sorted(r["max_drawdown"] for r in succ)[len(succ) // 2] if succ else 0.0
    med_dd_f = sorted(r["max_drawdown"] for r in fail)[len(fail) // 2] if fail else 0.0

    supported = bool((s_dd - f_dd >= DELTA_MIN)
                     and (s_dd >= SUCC_DD_MIN)
                     and (rec_rate >= RECOVER_MIN)
                     and (s_pre - f_pre >= 0.0))

    cert = {
        "version": "v3.40 objective-gap diagnosis",
        "script": "scripts/293_v340_objective_gap.py",
        "created": datetime.datetime.now().astimezone().isoformat(),
        "episodes_run": 0,
        "read_only": True,
        "honesty": (
            "ZERO new episodes. Only already published frozen OFF_110 "
            "baseline JSON curves are read. No seed, threshold, rule, "
            "verdict or historical number is changed. This diagnosis is "
            "NOT used to select any v3.40 arm or tune any v3.40 parameter; "
            "it only decides, by criteria fixed BEFORE reading the curves, "
            "whether the external objective hypothesis transfers at all."),
        "external_evidence": {
            "citation": ("Yicheng Pan, 5 October 2026, 'Prediction, Action "
                         "Ranking, and Closed-Loop Control: A Replay-Verified "
                         "Audit of Visual World Models in PushT', "
                         "Hugging Face dataset KineJIng/research-notes"),
            "objective": "d = ||p_hat-p_goal||_2 + 20*|wrap(th_hat-th_goal)|",
            "coverage_as": "secondary tie-breaker only",
            "confirmation": "coverage-objective CEM 11/50 -> terminal-pose CEM 33/50",
            "mcnemar_exact_two_sided": 1.04904e-5,
            "exploratory": "coverage CEM 1/8 -> pose CEM 6/8, McNemar p=0.0625",
            "migration_caveat": (
                "The external controller uses a contact-model forecaster, "
                "192 twenty-step rollouts per decision and 5-action execution "
                "under the official 95% coverage rule. This project uses an "
                "exact-replica branch rollout, 16-step execution and the "
                "frozen reward>=0.90 for 5 consecutive steps / 300 steps "
                "criterion. Success rates are NOT directly comparable."),
        },
        "frozen_falsification_rule": {
            "drawdown_threshold": DRAWDOWN,
            "recover_at": RECOVER_AT,
            "succ_dd_rate_min": SUCC_DD_MIN,
            "succ_minus_fail_min": DELTA_MIN,
            "recovered_after_dd_min": RECOVER_MIN,
            "prefix_length": PREFIX,
            "formula": ("H_supported = (succ_dd - fail_dd >= 0.05) AND "
                        "(succ_dd >= 0.30) AND (recovered_after_dd >= 0.20) "
                        "AND (prefix_succ_dd - prefix_fail_dd >= 0)"),
            "length_confound_note": (
                "Failure episodes are longer and have more chances to show a "
                "drawdown; the 60-step prefix clause freezes a sign check "
                "BEFORE reading the curves."),
            "if_false": ("publish REFUTED and do NOT open any v3.40 "
                         "CAL/DEV/blind episode block"),
        },
        "static_structure": st,
        "files_read": file_cert,
        "n_files": len(file_cert),
        "n_unique_episodes": len(succ) + len(fail),
        "n_success": len(succ),
        "n_failure": len(fail),
        "succ_drawdown_rate": round(s_dd, 4),
        "fail_drawdown_rate": round(f_dd, 4),
        "drawdown_rate_gap": round(s_dd - f_dd, 4),
        "prefix_succ_drawdown_rate": round(s_pre, 4),
        "prefix_fail_drawdown_rate": round(f_pre, 4),
        "prefix_drawdown_rate_gap": round(s_pre - f_pre, 4),
        "succ_with_drawdown_n": len(swd),
        "succ_recovered_after_drawdown_rate": round(rec_rate, 4),
        "median_max_drawdown_success": round(med_dd_s, 4),
        "median_max_drawdown_failure": round(med_dd_f, 4),
        "hypothesis_supported": supported,
        "decision": ("OPEN v3.40 POC block" if supported
                     else "HYPOTHESIS REFUTED - do NOT open v3.40 episode block"),
    }
    json.dump(cert, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("files %d | unique episodes %d (succ %d / fail %d)"
          % (len(file_cert), len(succ) + len(fail), len(succ), len(fail)))
    print("drawdown>=%.2f : success %.4f | failure %.4f | gap %+.4f"
          % (DRAWDOWN, s_dd, f_dd, s_dd - f_dd))
    print("success episodes WITH drawdown that later recovered: %.4f (%d)"
          % (rec_rate, len(swd)))
    print("median max drawdown: success %.4f | failure %.4f"
          % (med_dd_s, med_dd_f))
    print("prefix(%d) drawdown: success %.4f | failure %.4f | gap %+.4f"
          % (PREFIX, s_pre, f_pre, s_pre - f_pre))
    print("static: B[6]=%.2f gate=%.2f lb_B=%d penalty/max_pose_gain=%.2fx"
          % (st["phi6_drawdown_penalty_coefficient"],
             st["drawdown_trigger_threshold"],
             st["lb_B_first_layer_candidates_for_depth2"],
             st["worked_example"]["penalty_over_max_pose_gain"]))
    print("HYPOTHESIS_SUPPORTED", supported, "|", cert["decision"])
    print("wrote", OUT)


if __name__ == "__main__":
    main()
