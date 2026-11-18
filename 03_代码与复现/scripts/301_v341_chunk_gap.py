#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""301 - v3.41 ZERO-EPISODE falsifiable diagnosis of the chunk-internal window.

Question (frozen BEFORE reading any curve):
  DCDP (arXiv:2603.01953) says a closed-loop correction INSIDE the open-loop
  action chunk beats both pure open-loop and naive per-step full replanning.
  AST certificate 300 proves this variable has never been touched here.  But
  before spending 480 policy episodes, is there a STRUCTURAL window for it?

  A chunk-internal correction can only help if a damaging drawdown
  (a) completes within one 16-step committed chunk (not a slow cross-chunk
      drift that no in-chunk signal can reach),
  (b) lasts long enough (>= 6 steps) for a correction to take effect, and
  (c) is preceded by a detectable early downward signal;
  and, crucially, if this signature is RARE among successful trajectories,
  otherwise any correction will also disrupt trajectories that are still
  recovering -- the exact failure mode of v3.37 RPR and v3.39 CVR.

ALL thresholds below are written BEFORE any curve is read.  If the
pre-frozen rule fails, the hypothesis is REFUTED and NO v3.41 CAL/DEV/blind
episode block is opened (same discipline as v3.40 / 293).
"""
import glob
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v341_chunk_gap_diagnosis.json")
ORTHO = os.path.join(PDIR, "v341_orthogonality_certificate.json")

# ---- PRE-FROZEN constants (structural, not tuned) -----------------------
DD_DEPTH = 0.20          # same deep-drawdown definition as v3.40 / 293b
MAX_CHUNK = 16           # frozen EXEC in 110_pusht_lbx.py, NOT a tuned value
MIN_WINDOW = 6           # a correction needs several steps to take effect
EARLY_STEPS = 3          # inspect only the first 3 steps after the peak
EARLY_DROPS_MIN = 2      # >= 2 consecutive downward steps
DROP_EPS = 0.01          # single-step drop considered meaningful

T1_FAIL_RATE_MIN = 0.40  # enough failures have an actionable in-chunk window
T2_GAP_MIN = 0.10        # signature must discriminate failure from success
T3_SUCC_RATE_MAX = 0.30  # success trajectories must rarely be disturbed


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def iter_rows(x):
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


def events(a):
    """(peak_idx, valley_idx, peak_value, valley_value) for each deep drawdown."""
    out = []
    if len(a) < 5:
        return out
    peak, pi = float(a[0]), 0
    valley, vi = float(a[0]), 0
    in_dd = False
    for k in range(1, len(a)):
        v = float(a[k])
        if not in_dd:
            if v > peak + 1e-9:
                peak, pi, valley, vi = v, k, v, k
            elif peak - v >= DD_DEPTH:
                in_dd = True
                valley, vi = v, k
        else:
            if v < valley:
                valley, vi = v, k
            if v > peak + 1e-9:
                out.append((pi, vi, peak, valley))
                peak, pi, valley, vi = v, k, v, k
                in_dd = False
    if in_dd:
        out.append((pi, vi, peak, valley))
    return out


def early_signal(a, pi, vi):
    run = best = 0
    j = pi + 1
    hi = min(vi, pi + 1 + EARLY_STEPS)
    while j < hi and j + 1 < len(a):
        if float(a[j + 1]) - float(a[j]) < -DROP_EPS:
            run += 1
            best = max(best, run)
        else:
            run = 0
        j += 1
    return best >= EARLY_DROPS_MIN


def episode_stats(curve):
    a = [float(v) for v in curve
         if isinstance(v, (int, float))]
    ev = events(a)
    durs, depths, chunk_scale, actionable, react = [], [], [], [], []
    for pi, vi, pk, vl in ev:
        d = vi - pi
        durs.append(d)
        depths.append(pk - vl)
        cs = d <= MAX_CHUNK
        rw = d >= MIN_WINDOW
        es = early_signal(a, pi, vi)
        chunk_scale.append(cs)
        react.append(rw)
        actionable.append(bool(cs and rw and es))
    return {
        "n_events": len(ev),
        "has_deep": len(ev) > 0,
        "has_actionable": any(actionable),
        "chunk_scale_rate": (sum(chunk_scale) / len(chunk_scale)
                             if chunk_scale else 0.0),
        "median_duration": (sorted(durs)[len(durs) // 2]
                            if durs else None),
        "median_depth": (round(sorted(depths)[len(depths) // 2], 4)
                         if depths else None),
        "durations": durs,
    }


def rate(rows, key):
    return (sum(1 for r in rows if r[key]) / float(len(rows))
            if rows else 0.0)


def main():
    # must run BEFORE any v3.41 evidence other than the two zero-episode certs
    allowed = {"v341_orthogonality_certificate.json",
               "v341_chunk_gap_diagnosis.json"}
    prior = [os.path.basename(p) for p in glob.glob(PDIR + "/v341_*")
             if os.path.basename(p) not in allowed]
    assert not prior, "v3.41 artefacts already exist: %s" % prior[:6]
    assert not glob.glob(ROOT + "/logs/v341_*"), "v3.41 logs already exist"
    assert os.path.isfile(ORTHO), "orthogonality certificate must exist first"
    orth = json.load(open(ORTHO, encoding="utf-8"))
    assert orth["orthogonal"] is True, "orthogonality NOT established"

    files = sorted(glob.glob(os.path.join(
        PDIR, "v33[5-9]_[BD][12]_OFF_110.json")))
    assert len(files) >= 8, "insufficient frozen OFF baselines"
    seen, succ, fail, prs = set(), [], [], []
    for p in files:
        d = json.load(open(p, encoding="utf-8"))
        for row, k in iter_rows(d):
            c = row[k]
            key = (row.get("seed"), round(float(c[0]), 6), len(c),
                   round(float(max(c)), 6))
            if key in seen:
                continue
            seen.add(key)
            st = episode_stats(c)
            rec = {"ok": bool(row.get("success")), **st}
            (succ if rec["ok"] else fail).append(rec)
            g = row.get("gain_prediction")
            if isinstance(g, dict) and g.get("pearson_r") is not None:
                prs.append(float(g["pearson_r"]))

    f_act = rate(fail, "has_actionable")
    s_act = rate(succ, "has_actionable")
    gap = f_act - s_act
    f_deep = rate(fail, "has_deep")
    s_deep = rate(succ, "has_deep")
    f_cs = sum(r["chunk_scale_rate"] for r in fail) / max(1, len(fail))
    s_cs = sum(r["chunk_scale_rate"] for r in succ) / max(1, len(succ))
    fd = sorted(x for r in fail for x in r["durations"])
    sd = sorted(x for r in succ for x in r["durations"])
    med = lambda a: (a[len(a) // 2] if a else None)
    prs.sort()

    clauses = {
        "T1_fail_actionable_rate_ge_0.40": bool(f_act >= T1_FAIL_RATE_MIN),
        "T2_fail_minus_succ_ge_0.10": bool(gap >= T2_GAP_MIN),
        "T3_succ_actionable_rate_le_0.30": bool(s_act <= T3_SUCC_RATE_MAX),
    }
    supported = all(clauses.values())
    decision = (
        "HYPOTHESIS SUPPORTED - a structurally actionable in-chunk window "
        "exists; a NEW fully pre-registered v3.41 block may be designed"
        if supported else
        "HYPOTHESIS REFUTED - do NOT open any v3.41 CAL/DEV/blind episode "
        "block; publish the refutation and CLOSE the chunk-internal "
        "correction assumption family in this project")

    out = {
        "version": "v3.41 chunk-internal window zero-episode diagnosis",
        "script": "scripts/301_v341_chunk_gap.py",
        "episodes_run": 0,
        "read_only": True,
        "parent_certificate": {
            "path": "06_pusht/v341_orthogonality_certificate.json",
            "sha256": sha(ORTHO),
            "orthogonal": orth["orthogonal"],
        },
        "external_evidence": {
            "paper": "arXiv:2603.01953 DCDP (ICRA 2026)",
            "claim": ("closed-loop correction INSIDE an open-loop action "
                      "chunk beats both pure open-loop and naive per-step "
                      "full replanning (88.4 -> 84.6 vs DCDP 92.5; "
                      "under perturbation 71.9 vs 52.8)"),
            "boundary": ("DCDP itself is LEARNING-BASED (self-supervised "
                         "dynamic feature encoder + cross-attention). This "
                         "project tests only the load-bearing VARIABLE "
                         "(in-chunk real-time correction) with a "
                         "training-free controller; it does NOT claim to "
                         "reproduce DCDP."),
        },
        "pre_frozen_falsification_rule": {
            "drawdown_depth": DD_DEPTH,
            "max_chunk_steps": MAX_CHUNK,
            "min_reaction_window": MIN_WINDOW,
            "early_steps_inspected": EARLY_STEPS,
            "early_consecutive_drops_min": EARLY_DROPS_MIN,
            "single_step_drop_eps": DROP_EPS,
            "T1_fail_rate_min": T1_FAIL_RATE_MIN,
            "T2_gap_min": T2_GAP_MIN,
            "T3_succ_rate_max": T3_SUCC_RATE_MAX,
            "formula": ("H_supported = (fail_actionable >= 0.40) AND "
                        "(fail_actionable - succ_actionable >= 0.10) AND "
                        "(succ_actionable <= 0.30)"),
            "if_false": ("publish REFUTED and do NOT open any v3.41 "
                         "CAL/DEV/blind episode block"),
            "note": ("All thresholds were fixed before any curve was read; "
                     "MAX_CHUNK is the frozen EXEC=16 constant, not tuned."),
        },
        "n_files": len(files),
        "n_unique_episodes": len(succ) + len(fail),
        "n_success": len(succ),
        "n_failure": len(fail),
        "failure_actionable_rate": round(f_act, 4),
        "success_actionable_rate": round(s_act, 4),
        "actionable_rate_gap": round(gap, 4),
        "failure_deep_drawdown_rate": round(f_deep, 4),
        "success_deep_drawdown_rate": round(s_deep, 4),
        "failure_chunk_scale_rate": round(f_cs, 4),
        "success_chunk_scale_rate": round(s_cs, 4),
        "median_deep_duration_failure": med(fd),
        "median_deep_duration_success": med(sd),
        "n_deep_events_failure": len(fd),
        "n_deep_events_success": len(sd),
        "gain_prediction_pearson_r": {
            "n": len(prs),
            "median": round(prs[len(prs) // 2], 4) if prs else None,
            "mean": round(sum(prs) / len(prs), 4) if prs else None,
            "honesty_note": ("replica/execution agreement at the SEGMENT "
                             "PEAK level is high, so the external "
                             "simulation-vs-execution divergence story "
                             "must NOT be over-claimed here; this "
                             "diagnosis tests the WITHIN-chunk time scale, "
                             "which segment peaks do not capture"),
        },
        "clauses": clauses,
        "hypothesis_supported": supported,
        "decision": decision,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print("frozen OFF files %d | unique episodes %d (success %d / failure %d)"
          % (len(files), out["n_unique_episodes"], len(succ), len(fail)))
    print("actionable  failure %.4f | success %.4f | gap %+.4f"
          % (f_act, s_act, gap))
    print("chunk-scale event rate  failure %.4f | success %.4f"
          % (f_cs, s_cs))
    print("median deep-event duration  failure %s | success %s"
          % (med(fd), med(sd)))
    print("clauses", clauses)
    print("DECISION:", decision)
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
