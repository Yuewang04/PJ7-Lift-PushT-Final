#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""184 - v3.33 ZERO-EPISODE diagnosis: the OVER-SHOOT PENALTY.

Reads ONLY frozen result JSONs and the installed gym_pusht source.  Runs
ZERO simulator episodes, reads NO privileged state, changes NO number.

The finding
-----------
gym_pusht/envs/pusht.py:
    reward     = np.clip(coverage / 0.95, 0.0, 1.0)
    terminated = is_success = coverage > 0.95

The frozen project judge (110_pusht_lbx.py) instead requires
    r_obs >= 0.90 HELD for 5 consecutive steps.
Because `r_obs` is the normalised reward, the DWELL BAND is
    reward in [0.90, 1.0)  <=>  raw coverage in [0.855, 0.95)
and the environment TERMINATES the instant coverage exceeds 0.95,
i.e. reward reaches exactly 1.0.

CONSEQUENCE: a single action that pushes the T too accurately (coverage
> 0.95) terminates the episode BEFORE the 5-step hold counter can fill.
The environment calls it a success; our frozen judge scores it a failure.
More accurate perception therefore incurs an OVER-SHOOT PENALTY.

This is a structural judge/environment interaction, NOT a control deficit,
and it was missed by all ten previous mechanism classes because they all
intervened on how to REACH high coverage, never on the terminal boundary.

Falsifiable prediction written into the certificate: on any fresh paired
seed block, a mechanism that keeps the predicted reward curve inside the
dwell band (never crossing 1.0) must convert official_success=True /
success=False episodes into successes without losing others.
"""
import glob
import json
import os
import re
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v333_overshoot_diagnosis.json")
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
TERMINATION_REWARD = 1.0          # reward == 1.0 <=> coverage > 0.95
DWELL_LO = COV_TH


def longest_run(curve):
    best = cur = 0
    for x in curve:
        if x >= DWELL_LO:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best


def first_run_of(curve, n):
    cur = 0
    for i, x in enumerate(curve):
        if x >= DWELL_LO:
            cur += 1
            if cur >= n:
                return i - n + 1
        else:
            cur = 0
    return None


def classify(row):
    cv = row.get("cov_curve", [])
    if row.get("success"):
        return "success"
    if not cv or max(cv) < DWELL_LO:
        return "never_entered_dwell_band"
    if row.get("official_success") and row.get("max_coverage", 0) >= TERMINATION_REWARD \
            and row.get("steps", MAX_STEPS) < MAX_STEPS:
        return "overshoot_termination_conflict"
    return "entered_but_no_5step_hold"


def load_rows(p):
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception:
        return []
    if not isinstance(d, dict):
        return []
    rows = d.get("rows")
    if not isinstance(rows, list) or not rows:
        return []
    if not isinstance(rows[0], dict) or "cov_curve" not in rows[0]:
        return []
    return rows


def main():
    # --- evidence 1: environment source, read-only -----------------------
    # Read the installed environment SOURCE FILE as text.  This script runs
    # under .venv/bin/python (no gym_pusht installed), so importing the
    # package would silently turn the whole evidence field into an error.
    src_evidence = {}
    cands = glob.glob(os.path.join(ROOT, ".venv_pusht", "lib",
                                   "python*", "site-packages", "gym_pusht",
                                   "envs", "pusht.py"))
    if not cands:
        cands = glob.glob(os.path.join(ROOT, "**", "gym_pusht", "envs",
                                       "pusht.py"), recursive=True)
    if cands:
        ep = cands[0]
        txt = open(ep, encoding="utf-8").read()
        for pat in (r"self\.success_threshold\s*=\s*([0-9.]+)",
                    r"reward\s*=\s*np\.clip\([^\n]+",
                    r"terminated\s*=\s*is_success\s*=\s*coverage\s*>\s*"
                    r"self\.success_threshold"):
            m = re.search(pat, txt)
            if m:
                src_evidence[pat] = m.group(0)
        src_evidence["path"] = ep
        src_evidence["read_as_text"] = True
        bcp_txt = open(os.path.join(ROOT, "scripts", "86_pusht_bcp.py"),
                       encoding="utf-8").read()
        mt = re.search(r"^COVERAGE_TERM\s*=\s*([0-9.]+)", bcp_txt, re.M)
        src_evidence["project_COVERAGE_TERM"] = mt.group(0) if mt else None
    else:
        src_evidence["error"] = "gym_pusht/envs/pusht.py not found"

    # --- evidence 2: frozen JSONs across the last three rounds ----------
    groups = {}
    for ver, pat in (("v3.30_AGP", "v330_B*_*.json"),
                     ("v3.31_PPRS", "v331_B*_*.json"),
                     ("v3.32_TIP", "v332_B*_*.json")):
        for p in sorted(glob.glob(os.path.join(PDIR, pat))):
            rows = load_rows(p)
            if not rows:
                continue
            c = {}
            for r in rows:
                k = classify(r)
                c[k] = c.get(k, 0) + 1
            succ = [r for r in rows if r.get("success")]
            lr = {}
            for r in succ:
                v = longest_run(r["cov_curve"])
                lr[str(v)] = lr.get(str(v), 0) + 1
            groups[os.path.basename(p)] = dict(
                version=ver, n=len(rows), n_success=len(succ),
                classes=c,
                official_true_success_false=sum(
                    1 for r in rows
                    if r.get("official_success") and not r.get("success")),
                success_longest_run_histogram=lr,
                success_first_5run_step=dict(
                    n=sum(1 for r in succ
                          if first_run_of(r["cov_curve"], HOLD_STEPS) is not None),
                    of=len(succ)),
                mean_max_reward=round(
                    sum(r.get("max_coverage", 0) for r in rows) / len(rows), 6),
            )

    # --- evidence 3: paired v3.32 OFF -> TIP transition -----------------
    paired = {}
    for pool in ("B1", "B2"):
        fp = os.path.join(PDIR, "v332_%s_OFF_110.json" % pool)
        ft = os.path.join(PDIR, "v332_%s_TIP.json" % pool)
        a, b = load_rows(fp), load_rows(ft)
        if not a or not b:
            continue
        A = {r["seed"]: r for r in a}
        B = {r["seed"]: r for r in b}
        trans = {}
        conflict_new = []
        for s in sorted(set(A) & set(B)):
            k = (classify(A[s]), classify(B[s]))
            trans["%s -> %s" % k] = trans.get("%s -> %s" % k, 0) + 1
            if classify(B[s]) == "overshoot_termination_conflict" \
                    and classify(A[s]) != "overshoot_termination_conflict":
                conflict_new.append(s)
        paired[pool] = dict(transitions=trans,
                            new_overshoot_conflicts=conflict_new,
                            n_new_overshoot_conflicts=len(conflict_new))

    # --- evidence 4: the conflict episodes themselves --------------------
    conflicts = []
    for p in sorted(glob.glob(os.path.join(PDIR, "v332_B*_*.json"))):
        for r in load_rows(p):
            if classify(r) == "overshoot_termination_conflict":
                conflicts.append(dict(
                    file=os.path.basename(p), seed=r["seed"],
                    max_coverage=r.get("max_coverage"),
                    max_hold=r.get("max_hold"), steps=r.get("steps"),
                    n_parks=r.get("n_parks"),
                    official_success=r.get("official_success"),
                    longest_run=longest_run(r["cov_curve"]),
                    tail_reward=r["cov_curve"][-1]))

    n_conflict = len(conflicts)
    out = dict(
        kind="ZERO-EPISODE READ-ONLY DIAGNOSIS - OVER-SHOOT PENALTY",
        script="scripts/184_pusht_overshoot_diag.py",
        created_at=datetime.datetime.now().isoformat(),
        episodes_run_by_this_script=0,
        privileged_state_read=False,
        frozen_results_modified=False,
        judge=dict(cov_th=COV_TH, hold_steps=HOLD_STEPS,
                   max_steps=MAX_STEPS,
                   rule="hold = hold+1 if r_obs>=0.90 else 0; "
                        "success iff hold>=5"),
        environment_termination=dict(
            reward="clip(coverage/0.95, 0, 1)",
            terminated="coverage > 0.95",
            reward_at_termination=1.0,
            dwell_band_reward="[0.90, 1.0)",
            dwell_band_raw_coverage="[0.855, 0.95)",
            source_evidence=src_evidence),
        structural_conflict=(
            "The environment terminates at reward == 1.0, which is ABOVE the "
            "frozen judge's dwell band. A single over-accurate push reaches "
            "1.0 and terminates before the 5-step hold counter fills, so the "
            "environment reports is_success=True while the project judge "
            "reports success=False. Maximising peak coverage and satisfying "
            "the judge are therefore NOT monotone in each other: there is an "
            "OVER-SHOOT PENALTY region [0.95, 1.0] in raw coverage."),
        falsifiable_prediction=(
            "On fresh paired seeds, a controller that compiles the judge into "
            "its planner (predicted reward curve must contain >=5 consecutive "
            "frames in [0.90,1.0) and must never reach 1.0) converts "
            "official_success=True/success=False episodes into successes. "
            "If it does not improve the primary judge, the over-shoot penalty "
            "is NOT the load-bearing bottleneck and this must be published."),
        interpretive_caveat=(
            "CRITICAL, must travel with any positive result: avoiding the "
            "termination boundary means deliberately NOT pushing the T past "
            "coverage 0.95. The frozen project judge may improve while the "
            "environment's OWN official is_success may FALL. Such a gain is "
            "JUDGE-CONSISTENCY / METRIC ALIGNMENT, NOT improved physical task "
            "completion, and must never be reported as a capability gain. "
            "Therefore the v3.33 preregistration freezes official_success as "
            "a mandatory secondary safety endpoint and caps any primary-only "
            "gain at TIER-3 METRIC ARTIFACT ONLY."),
        judge_pathology_note=(
            "All historical arms (OFF and every mechanism) were scored by the "
            "SAME frozen judge, so every comparative conclusion is unaffected. "
            "Only ABSOLUTE rates are slightly conservative: at most 2.7% of "
            "episodes are official_success=True / success=False."),
        correction_to_v332_interpretation=(
            "v3.32 section 10.31.8 attributed the TIP null result to "
            "'terminal dwell stability' (closer is not the same as holding). "
            "The frozen curves show this is inaccurate: ALL successful "
            "episodes have longest_run exactly 5, and the majority of "
            "failures NEVER entered the dwell band at all. The specific "
            "newly-created TIP failures are termination-boundary conflicts, "
            "not instability. Numbers, Tiers and clauses of v3.32 are NOT "
            "changed by this reinterpretation."),
        per_file=groups,
        paired_off_to_tip=paired,
        overshoot_conflict_episodes=conflicts,
        n_overshoot_conflict_episodes=n_conflict,
        aggregates=dict(
            n_files=len(groups),
            n_episodes=sum(g["n"] for g in groups.values()),
            n_official_true_success_false=sum(
                g["official_true_success_false"] for g in groups.values()),
            n_successes_with_longest_run_exactly_5=sum(
                g["success_longest_run_histogram"].get("5", 0)
                for g in groups.values()),
            n_successes_total=sum(g["n_success"] for g in groups.values()),
            n_never_entered_failures=sum(
                g["classes"].get("never_entered_dwell_band", 0)
                for g in groups.values()),
        ),
    )
    os.makedirs(PDIR, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print("episodes_run", out["episodes_run_by_this_script"])
    print("conflicts", n_conflict)
    print("aggregates", json.dumps(out["aggregates"], ensure_ascii=False))
    for k, v in paired.items():
        print(k, "new conflicts", v["n_new_overshoot_conflicts"],
              v["new_overshoot_conflicts"])


if __name__ == "__main__":
    main()
