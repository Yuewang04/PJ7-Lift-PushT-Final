#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""304 - v3.42 ZERO-EPISODE pre-registered GATE for periodic prefix re-anchor.

Question, frozen BEFORE any curve is read:
  Imagine-Act-Correct (github.com/hank1224/imagine-act-correct) reports that
  planning H steps, executing only K < H, then RE-ANCHORING on the measured
  state turns 0/20 -> 14/20 (nominal) and 0/20 -> 15/20 (1.5x inertia OOD).
  On the frozen v3.21 contract (H = EXEC = 16 committed in full), a fixed
  K = 8 prefix would re-plan 2x as often.  Before spending any policy
  episodes, is there STRUCTURAL evidence that the SECOND HALF of a committed
  16-step chunk is where damage accumulates?

  This is deliberately DIFFERENT from 301.  301 looked for a fast,
  consecutive in-chunk downward signal (a reaction window) and found almost
  none (0.0217).  302 then showed the damaging drawdown is a SLOW ~100-step
  drift.  A slow drift produces little single-step signal but CAN produce a
  consistent NEGATIVE NET over the tail of a 16-step block.  Hence this gate
  measures per-block NET tail loss, not consecutive drops.

  A fixed short prefix can only help if:
    T1  failure trajectories have enough blocks whose tail loses coverage,
    T2  that tail loss discriminates failure from success,
    T3  successful trajectories are NOT systematically interrupted, and
    T4  the sign of T2 survives a length-confound control (first 4 blocks
        only, because failed episodes are longer and get more blocks).

  All thresholds below are written BEFORE any curve is read, and the rule is
  persisted to its OWN file first (v342_pre_frozen_rule.json) so that the
  ordering is auditable.  If the rule fails, NO v3.42 CAL/DEV/blind episode
  block may be opened -- same discipline as 293 / 301.

HONESTY: this certificate is a GATE on structural opportunity, not an effect
estimate.  Frozen curves were generated under EXEC=16 and cannot tell us what
EXEC=8 trajectories would do.  Even if PROCEED, the only admissible evidence
is a NEW pre-registered, single blind test.
"""
import glob
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v342_reanchor_gate.json")
RULE = os.path.join(PDIR, "v342_pre_frozen_rule.json")
NOVEL = os.path.join(PDIR, "v342_horizon_novelty_certificate.json")

# ---- PRE-FROZEN constants (structural, NOT tuned) -----------------------
H_COMMIT = 16          # frozen EXEC in 110; NOT a tuned value
K_PREFIX = 8           # external repo uses predict 8 / execute 4 = H/2
BAD_TAIL = 0.05        # net coverage loss over the tail considered damaging
T1_FAIL_BAD_TAIL_MIN = 0.30
T2_FAIL_MINUS_SUCC_MEAN_MIN = 0.02
T3_SUCC_BAD_TAIL_MAX = 0.25
T4_PREFIX_BLOCKS = 4   # first 64 steps, length-confound control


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


def blocks(a):
    """Non-overlapping H_COMMIT-step blocks aligned to the frozen commit."""
    out = []
    for t in range(0, len(a) - H_COMMIT, H_COMMIT):
        c0 = float(a[t])
        ck = float(a[t + K_PREFIX])
        ch = float(a[t + H_COMMIT])
        out.append({"t": t,
                    "d_first": ck - c0,
                    "d_tail": ch - ck,
                    "tail_loss": max(0.0, -(ch - ck)),
                    "bad": (-(ch - ck)) >= BAD_TAIL})
    return out


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def summarize(rows):
    bs = [b for r in rows for b in r["blocks"]]
    return {"n_episodes": len(rows),
            "n_blocks": len(bs),
            "bad_tail_rate": round(
                sum(1 for b in bs if b["bad"]) / len(bs), 4) if bs else 0.0,
            "mean_tail_loss": round(mean([b["tail_loss"] for b in bs]), 4),
            "mean_d_tail": round(mean([b["d_tail"] for b in bs]), 4),
            "mean_d_first": round(mean([b["d_first"] for b in bs]), 4)}


def main():
    # --- 0. no v3.42 episode artefacts may pre-exist -----------------------
    forbidden = [os.path.basename(p) for p in glob.glob(PDIR + "/v342_*")
                 if os.path.basename(p) not in
                 {"v342_horizon_novelty_certificate.json",
                  "v342_reanchor_gate.json",
                  "v342_pre_frozen_rule.json"}]
    assert not forbidden, "v3.42 artefacts already exist: %s" % forbidden[:6]
    assert not glob.glob(ROOT + "/logs/v342_*"), "v3.42 logs already exist"
    assert os.path.isfile(NOVEL), "novelty certificate must exist first"
    nov = json.load(open(NOVEL, encoding="utf-8"))
    assert nov["orthogonal"] is True, "novelty NOT established"

    # --- 1. FREEZE THE RULE, on disk, BEFORE reading ANY curve -------------
    rule = {
        "version": "v3.42 PRE-FROZEN falsification rule",
        "written_before_any_curve_was_read": True,
        "parent_certificate": {
            "path": "06_pusht/v342_horizon_novelty_certificate.json",
            "sha256": sha(NOVEL),
            "orthogonal": True},
        "constants": {
            "H_COMMIT": H_COMMIT, "K_PREFIX": K_PREFIX,
            "BAD_TAIL": BAD_TAIL,
            "T1_fail_bad_tail_min": T1_FAIL_BAD_TAIL_MIN,
            "T2_fail_minus_succ_mean_min": T2_FAIL_MINUS_SUCC_MEAN_MIN,
            "T3_succ_bad_tail_max": T3_SUCC_BAD_TAIL_MAX,
            "T4_prefix_blocks": T4_PREFIX_BLOCKS},
        "formula": (
            "H_supported = (fail_bad_tail_rate >= 0.30) "
            "AND (fail_mean_tail_loss - succ_mean_tail_loss >= 0.02) "
            "AND (succ_bad_tail_rate <= 0.25) "
            "AND (gap over the FIRST 4 blocks of every episode >= 0)"),
        "if_true": ("PROCEED: open ONE NEW fully pre-registered v3.42 block "
                    "(new seeds, two-stage look-ahead, DEV hard cap, exactly "
                    "one blind test, mandatory publication either way). "
                    "The runner must keep the H=16 candidate-scoring window "
                    "unchanged and only shorten the COMMIT prefix."),
        "if_false": ("publish REFUTED and do NOT open any v3.42 CAL/DEV/"
                     "blind episode block; CLOSE the periodic-prefix "
                     "re-anchoring assumption family in this project"),
        "note": ("Thresholds are fixed BEFORE any curve is read. H_COMMIT is "
                 "the frozen EXEC constant, K_PREFIX = H/2 mirrors the "
                 "external repo's predict-8/execute-4 contract. BAD_TAIL is "
                 "half of v3.40's 0.10 drawdown definition, kept as a "
                 "structural constant and NOT tuned. This is a GATE on "
                 "structural opportunity, never an effect estimate."),
    }
    json.dump(rule, open(RULE, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    # --- 2. only NOW read the frozen published curves ----------------------
    files = sorted(glob.glob(os.path.join(
        PDIR, "v33[5-9]_[BD][12]_OFF_110.json")))
    assert len(files) >= 8, "insufficient frozen OFF baselines"
    seen, succ, fail = set(), [], []
    for p in files:
        d = json.load(open(p, encoding="utf-8"))
        for row, k in iter_rows(d):
            c = row[k]
            key = (row.get("seed"), round(float(c[0]), 6), len(c),
                   round(float(max(c)), 6))
            if key in seen:
                continue
            seen.add(key)
            a = [float(v) for v in c if isinstance(v, (int, float))]
            rec = {"ok": bool(row.get("success")), "blocks": blocks(a)}
            (succ if rec["ok"] else fail).append(rec)

    s_all, f_all = summarize(succ), summarize(fail)
    early_s = summarize([{"blocks": r["blocks"][:T4_PREFIX_BLOCKS]}
                         for r in succ])
    early_f = summarize([{"blocks": r["blocks"][:T4_PREFIX_BLOCKS]}
                         for r in fail])
    gap = round(f_all["mean_tail_loss"] - s_all["mean_tail_loss"], 4)
    early_gap = round(early_f["mean_tail_loss"]
                      - early_s["mean_tail_loss"], 4)

    clauses = {
        "T1_fail_bad_tail_rate_ge_0.30": bool(
            f_all["bad_tail_rate"] >= T1_FAIL_BAD_TAIL_MIN),
        "T2_fail_minus_succ_mean_ge_0.02": bool(
            gap >= T2_FAIL_MINUS_SUCC_MEAN_MIN),
        "T3_succ_bad_tail_rate_le_0.25": bool(
            s_all["bad_tail_rate"] <= T3_SUCC_BAD_TAIL_MAX),
        "T4_first4_blocks_gap_nonnegative": bool(early_gap >= 0),
    }
    supported = all(clauses.values())
    decision = (
        "PROCEED - structural opportunity for a fixed short commit prefix "
        "exists; open ONE NEW fully pre-registered v3.42 block"
        if supported else
        "HYPOTHESIS REFUTED - do NOT open any v3.42 CAL/DEV/blind episode "
        "block; publish the refutation and CLOSE the periodic-prefix "
        "re-anchoring assumption family in this project")

    out = {
        "version": "v3.42 periodic-prefix re-anchor ZERO-EPISODE gate",
        "script": "scripts/304_v342_reanchor_gate.py",
        "episodes_run": 0,
        "read_only": True,
        "status": "GATE_ONLY_NOT_AN_EFFECT_ESTIMATE",
        "pre_frozen_rule": {
            "path": "06_pusht/v342_pre_frozen_rule.json",
            "sha256": sha(RULE),
            "written_before_any_curve_was_read": True,
        },
        "novelty_certificate": {
            "path": "06_pusht/v342_horizon_novelty_certificate.json",
            "sha256": sha(NOVEL),
            "orthogonal": nov["orthogonal"],
        },
        "external_evidence": nov["external_evidence"]["primary"],
        "counter_evidence": nov["external_evidence"]["counter_evidence"],
        "n_files": len(files),
        "n_unique_episodes": len(succ) + len(fail),
        "n_success": len(succ),
        "n_failure": len(fail),
        "success_all_blocks": s_all,
        "failure_all_blocks": f_all,
        "success_first4_blocks": early_s,
        "failure_first4_blocks": early_f,
        "mean_tail_loss_gap_failure_minus_success": gap,
        "first4_blocks_gap": early_gap,
        "clauses": clauses,
        "hypothesis_supported": supported,
        "decision": decision,
        "honesty_boundary": (
            "Frozen curves were produced under EXEC=16. A shorter commit "
            "prefix produces DIFFERENT trajectories; this gate can only say "
            "whether there is structural opportunity, never what the success "
            "rate would be. The external repo's 0/20 baseline is a single "
            "initial learned plan, NOT a matched execute-8-vs-execute-4 "
            "comparison (the authors say so explicitly), and its 0.95 "
            "coverage criterion differs from this project's frozen 0.90x5. "
            "DCDP shows naive shorter-horizon replanning can HURT (88.4 -> "
            "84.6). No number here may be reported as a projected gain."),
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print("rule frozen at", RULE, "sha256", sha(RULE)[:16])
    print("files %d | unique episodes %d (success %d / failure %d)"
          % (len(files), out["n_unique_episodes"], len(succ), len(fail)))
    print("all-block bad-tail rate  failure %.4f | success %.4f"
          % (f_all["bad_tail_rate"], s_all["bad_tail_rate"]))
    print("mean tail loss  failure %.4f | success %.4f | gap %+.4f"
          % (f_all["mean_tail_loss"], s_all["mean_tail_loss"], gap))
    print("first-4-block gap %+.4f" % early_gap)
    print("clauses", clauses)
    print("DECISION:", decision)
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
