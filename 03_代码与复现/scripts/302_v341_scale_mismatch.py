#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""302 - EXPLORATORY, DESCRIPTIVE ONLY: time-scale mismatch certificate.

ZERO episodes.  Does NOT reopen, soften or re-test the pre-frozen rule in
301; 301 stays REFUTED.  This script only explains WHY 17 blind-tested
inference-side mechanisms and the two externally-motivated assumption
families (v3.40 objective, v3.41 chunk-internal) all failed: the damaging
dynamics unfold on a time scale of ~100 steps (about six 16-step committed
chunks), while every mechanism acted at a block boundary, in one frame, or
in the late segment.

All outputs are DESCRIPTIVE.  They are not a verdict, not a selection, not
a threshold, and cannot be used to reopen any prior decision.
"""
import glob
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v341_scale_mismatch.json")
DIAG = os.path.join(PDIR, "v341_chunk_gap_diagnosis.json")

FROZEN_SCALES = {
    "EXEC_committed_chunk_steps": 16,
    "STAGNATION_escape_steps": 55,
    "RPR_CVR_late_window_steps": 55,
    "MAX_STEPS_episode_horizon": 300,
    "HOLD_STEPS_termination": 5,
    "COV_TH": 0.90,
}
LEVELS = (0.70, 0.80, 0.90)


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


def med(a):
    b = sorted(a)
    return b[len(b) // 2] if b else None


def frac(a):
    return round(sorted(a)[len(a) // 2], 4) if a else None


def curve_stats(c):
    a = [float(v) for v in c if isinstance(v, (int, float))]
    n = len(a)
    peak = max(a)
    t_peak = a.index(peak)
    t_last = {lv: max([k for k, v in enumerate(a) if v >= lv],
                      default=-1) for lv in LEVELS}
    t_success = -1
    for k in range(0, n - 5 + 1):
        if all(v >= 0.90 - 1e-9 for v in a[k:k + 5]):
            t_success = k
            break
    return {"n": n, "peak": round(peak, 4), "t_peak": t_peak,
            "t_last_above": t_last, "t_success": t_success}


def collect_nets(x, out):
    """Best-effort recursive harvest of paired blind-test net values."""
    if isinstance(x, dict):
        for k, v in x.items():
            if k == "net" and isinstance(v, int) and not isinstance(v, bool):
                out.append(v)
            else:
                collect_nets(v, out)
    elif isinstance(x, list):
        for v in x:
            collect_nets(v, out)


def main():
    diag = json.load(open(DIAG, encoding="utf-8"))
    assert diag["hypothesis_supported"] is False, \
        "301 must stay REFUTED; this script is descriptive only"
    assert diag["episodes_run"] == 0

    files = sorted(glob.glob(os.path.join(
        PDIR, "v33[5-9]_[BD][12]_OFF_110.json")))
    seen, suc, fai = set(), [], []
    for p in files:
        d = json.load(open(p, encoding="utf-8"))
        for row, k in iter_rows(d):
            c = row[k]
            key = (row.get("seed"), round(float(c[0]), 6), len(c),
                   round(float(max(c)), 6))
            if key in seen:
                continue
            seen.add(key)
            (suc if bool(row.get("success")) else fai).append(curve_stats(c))

    fpeaks = [r["t_peak"] for r in fai]
    speaks = [r["t_peak"] for r in suc]
    fterm = [r["n"] for r in fai]
    sterm = [r["t_success"] for r in suc if r["t_success"] >= 0]
    f80 = [r["t_last_above"][0.80] for r in fai
           if r["t_last_above"][0.80] >= 0]

    verdicts = sorted(glob.glob(os.path.join(PDIR, "*verdict*.json")))
    nets, verdict_rows = [], []
    for p in verdicts:
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        here = []
        collect_nets(d, here)
        v = d.get("verdict", "")
        nets += here
        verdict_rows.append({
            "file": os.path.basename(p),
            "verdict": str(v)[:60],
            "nets_found": here[:2],
            "tier3": "TIER-3" in str(v),
        })

    deep_med_f = diag["median_deep_duration_failure"]
    ratio = (round(deep_med_f / FROZEN_SCALES["EXEC_committed_chunk_steps"], 2)
             if deep_med_f else None)
    out = {
        "version": "v3.41 time-scale mismatch (EXPLORATORY_DESCRIPTIVE_ONLY)",
        "script": "scripts/302_v341_scale_mismatch.py",
        "episodes_run": 0,
        "read_only": True,
        "status": "EXPLORATORY_DESCRIPTIVE_ONLY",
        "parent_certificate": {
            "path": "06_pusht/v341_chunk_gap_diagnosis.json",
            "sha256": sha(DIAG),
            "decision": diag["decision"],
            "hypothesis_supported": diag["hypothesis_supported"],
        },
        "does_not_reopen": (
            "This certificate is descriptive. It does NOT change 301's "
            "pre-frozen rule, does NOT open an episode block, and cannot "
            "be used to re-judge any prior verdict."),
        "frozen_scales": FROZEN_SCALES,
        "n_unique_episodes": len(suc) + len(fai),
        "n_success": len(suc),
        "n_failure": len(fai),
        "failure_peak_time_median": med(fpeaks),
        "success_peak_time_median": med(speaks),
        "failure_episode_length_median": med(fterm),
        "success_termination_time_median": med(sterm),
        "failure_last_above_080_median": med(f80),
        "failure_peak_before_step_60_rate": round(
            sum(1 for x in fpeaks if x < 60) / max(1, len(fpeaks)), 4),
        "failure_peak_after_step_150_rate": round(
            sum(1 for x in fpeaks if x >= 150) / max(1, len(fpeaks)), 4),
        "median_deep_drawdown_duration_failure": deep_med_f,
        "median_deep_drawdown_duration_success":
            diag["median_deep_duration_success"],
        "deep_drawdown_duration_over_one_chunk": ratio,
        "scale_mismatch_statement": (
            "The damaging deep drawdown lasts a median of %s steps, about "
            "%s committed 16-step chunks, while all 17 blind-tested "
            "mechanisms acted at block boundaries, in single frames, or "
            "inside a 55-step late window."
            % (deep_med_f, ratio)),
        "blind_verdict_files_scanned": len(verdicts),
        "paired_net_values_harvested": len(nets),
        "nets_negative": sum(1 for x in nets if x < 0),
        "nets_nonnegative": sum(1 for x in nets if x >= 0),
        "verdict_rows": verdict_rows,
        "honesty_boundary": (
            "The net values are harvested best-effort from heterogeneous "
            "verdict JSON schemas and are shown for context only; they are "
            "NOT a pooled statistical estimate and must not be used as one."),
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print("unique episodes %d (success %d / failure %d)"
          % (out["n_unique_episodes"], len(suc), len(fai)))
    print("median peak time  failure %s | success %s"
          % (med(fpeaks), med(speaks)))
    print("median failure episode length %s | success termination %s"
          % (med(fterm), med(sterm)))
    print("deep-drawdown median %s steps = %s x 16-step chunks"
          % (deep_med_f, ratio))
    print("verdict files %d | paired net values %d (negative %d / >=0 %d)"
          % (len(verdicts), len(nets), out["nets_negative"],
             out["nets_nonnegative"]))
    print("status EXPLORATORY_DESCRIPTIVE_ONLY | episodes run 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
