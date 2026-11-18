#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""293b - v3.40 ZERO-EPISODE stratified follow-up on the REFUTED hypothesis.

IMPORTANT HONESTY BOUNDARY
--------------------------
293 already REFUTED the external objective hypothesis by a rule frozen BEFORE
any curve was read, and its certificate is left byte-for-byte untouched.  This
script is EXPLORATORY / DESCRIPTIVE ONLY.  Nothing here overturns that
refutation, changes any criterion, selects any arm, or opens a v3.40 episode
block.  Its single purpose is to locate WHERE the remaining failure mass sits,
so that a FUTURE, separately pre-registered block (if the user chooses one)
has a data-grounded hypothesis instead of another guess.

The early/late split below is a post-hoc description.  It is NOT a rescued
positive result and must never be reported as one.
"""
import datetime
import glob
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v340_failure_topology.json")
DIAG = os.path.join(PDIR, "v340_objective_gap_diagnosis.json")
BASE_GLOB = "06_pusht/v33[5-9]_[BD][12]_OFF_110.json"
EARLY = 60
DEEP = 0.20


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


def profile(a):
    """Return drawdown timing/depth descriptors for one reward curve."""
    a = [float(v) for v in a if isinstance(v, (int, float))]
    if len(a) < 5:
        return None
    peak = a[0]
    first_deep = -1
    last_deep = -1
    mx = 0.0
    for i, v in enumerate(a):
        peak = max(peak, v)
        dd = peak - v
        mx = max(mx, dd)
        if dd >= DEEP:
            if first_deep < 0:
                first_deep = i
            last_deep = i
    return {
        "n": len(a),
        "max_dd": round(mx, 4),
        "first_deep_step": first_deep,
        "last_deep_step": last_deep,
        "deep_in_early": bool(0 <= first_deep < EARLY),
        "deep_in_late": bool(last_deep >= EARLY),
        "tail_max": round(max(a[EARLY:]), 4) if len(a) > EARLY else None,
        "curve_max": round(max(a), 4),
    }


def main():
    diag = json.load(open(DIAG, encoding="utf-8"))
    assert diag["hypothesis_supported"] is False, \
        "293 must be a REFUTED diagnosis; do not reframe it"
    assert diag["decision"].startswith("HYPOTHESIS REFUTED")

    files = sorted(glob.glob(os.path.join(ROOT, BASE_GLOB)))
    seen = set()
    rows = []
    for p in files:
        d = json.load(open(p, encoding="utf-8"))
        for row, ck in iter_rows(d):
            c = row[ck]
            key = (row.get("seed"), round(float(c[0]), 6), len(c),
                   round(float(max(c)), 6))
            if key in seen:
                continue
            seen.add(key)
            pr = profile(c)
            if pr is None:
                continue
            rows.append({"ok": bool(row.get("success")), **pr})

    s = [r for r in rows if r["ok"]]
    f = [r for r in rows if not r["ok"]]

    def rate(rs, key):
        return (sum(1 for r in rs if r[key]) / float(len(rs))) if rs else 0.0

    def median(rs, key):
        v = sorted(r[key] for r in rs if r[key] is not None)
        return v[len(v) // 2] if v else None

    out = {
        "version": "v3.40 exploratory failure topology",
        "script": "scripts/293b_v340_failure_topology.py",
        "created": datetime.datetime.now().astimezone().isoformat(),
        "episodes_run": 0,
        "read_only": True,
        "status": "EXPLORATORY_DESCRIPTIVE_ONLY",
        "honesty": (
            "The 293 certificate is untouched and its REFUTED decision stands. "
            "This is a post-hoc stratification, NOT a rescued positive result, "
            "NOT a criterion change, NOT arm selection, and it does NOT open "
            "any v3.40 CAL/DEV/blind episode block. Historical numbers, "
            "Tier assignments and pre-registration hashes are unchanged."),
        "parent_certificate": {
            "file": "06_pusht/v340_objective_gap_diagnosis.json",
            "sha256": sha(DIAG),
            "hypothesis_supported": diag["hypothesis_supported"],
            "decision": diag["decision"],
        },
        "files_read": [{"file": os.path.relpath(p, ROOT), "sha256": sha(p)}
                       for p in files],
        "n_unique_episodes": len(rows),
        "n_success": len(s),
        "n_failure": len(f),
        "deep_threshold": DEEP,
        "early_window_steps": EARLY,
        "success": {
            "median_max_drawdown": median(s, "max_dd"),
            "median_length": median(s, "n"),
            "rate_deep_drawdown": round(
                sum(1 for r in s if r["max_dd"] >= DEEP) / float(len(s)), 4),
            "rate_deep_in_early": round(rate(s, "deep_in_early"), 4),
            "rate_deep_in_late": round(rate(s, "deep_in_late"), 4),
            "median_first_deep_step": median(
                [r for r in s if r["first_deep_step"] >= 0],
                "first_deep_step"),
        },
        "failure": {
            "median_max_drawdown": median(f, "max_dd"),
            "median_length": median(f, "n"),
            "rate_deep_drawdown": round(
                sum(1 for r in f if r["max_dd"] >= DEEP) / float(len(f)), 4),
            "rate_deep_in_early": round(rate(f, "deep_in_early"), 4),
            "rate_deep_in_late": round(rate(f, "deep_in_late"), 4),
            "median_first_deep_step": median(
                [r for r in f if r["first_deep_step"] >= 0],
                "first_deep_step"),
            "median_tail_max": median(f, "tail_max"),
        },
    }
    # Descriptive contrast, explicitly NOT a test and NOT a criterion.
    out["descriptive_contrast"] = {
        "late_deep_rate_gap_failure_minus_success": round(
            rate(f, "deep_in_late") - rate(s, "deep_in_late"), 4),
        "early_deep_rate_gap_success_minus_failure": round(
            rate(s, "deep_in_early") - rate(f, "deep_in_early"), 4),
        "interpretation": (
            "Full-length drawdown is predominantly a FAILURE signal (293). "
            "Any early-window excess of small drawdowns in successful "
            "trajectories is descriptive only and must not be used to reopen "
            "the refuted hypothesis or to justify a threshold tweak."),
    }
    out["if_a_future_block_is_opened"] = {
        "must_be": ("a NEW pre-registration with NEW seeds, its own falsifiable "
                    "criterion frozen before any curve is read, and ONE blind "
                    "test"),
        "external_options_with_evidence": [
            ("DCDP arXiv:2603.01953: per-step dynamic correction INSIDE an "
             "open-loop action chunk (history bank + differential features); "
             "naive full replanning degrades static 88.4->84.6, DCDP 92.5"),
            ("arXiv:2609.23439: future-feasibility feedback - check that the "
             "next several subgoals remain reachable, feed failed checks back "
             "into path cost before executing the first action"),
            ("arXiv:2608.18227: discrete contact library with dominant "
             "pose-error component selection (face-normal through CoG -> "
             "translation, offset push -> rotation)"),
        ],
        "explicitly_do_not": [
            "do NOT relax B[6] as a threshold tweak inside this block",
            "do NOT reuse v3.39 blind seeds or re-open any prior verdict",
            "do NOT merge DEV into the main effect or change any Tier",
        ],
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("n %d (succ %d / fail %d)" % (len(rows), len(s), len(f)))
    print("success : med_dd %.4f | deep_late %.4f | deep_early %.4f"
          % (out["success"]["median_max_drawdown"],
             out["success"]["rate_deep_in_late"],
             out["success"]["rate_deep_in_early"]))
    print("failure : med_dd %.4f | deep_late %.4f | deep_early %.4f"
          % (out["failure"]["median_max_drawdown"],
             out["failure"]["rate_deep_in_late"],
             out["failure"]["rate_deep_in_early"]))
    print("STATUS", out["status"], "| 293 REFUTED stands")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
