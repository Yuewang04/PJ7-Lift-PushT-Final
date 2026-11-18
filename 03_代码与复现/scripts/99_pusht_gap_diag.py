"""99 - Read-only diagnosis of the deployable <-> teacher gap (v3.16).

Executes ZERO environment steps.  Reads only already-frozen DEV JSONs and
classifies every seed by failure mode.  All numbers come from the JSON.
"""
import json
import os

import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v316_gap_diagnosis.json")


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def traj(r, n=8):
    a = np.asarray(r["cov_curve"], float)
    if len(a) == 0:
        return []
    return [round(float(x), 3) for x in np.interp(
        np.linspace(0, len(a) - 1, min(n, len(a))),
        np.arange(len(a)), a)]


def main():
    d = J("v315_dev_formal.json")
    C = d["conditions"]
    t = {r["seed"]: r for r in C["UAP_TEACHER"]["rows"]}
    u = {r["seed"]: r for r in C["UAP_ROTGAIN"]["rows"]}
    f = {r["seed"]: r for r in C["UAP_FULL"]["rows"]}
    o = {r["seed"]: r for r in C["OCVC_10_DRBH"]["rows"]}
    seeds = sorted(t)

    gap, both, neither = [], [], []
    for s in seeds:
        if t[s]["success"] and not u[s]["success"]:
            gap.append(s)
        elif t[s]["success"] and u[s]["success"]:
            both.append(s)
        elif not t[s]["success"]:
            neither.append(s)

    cats = {}
    detail = []
    for s in gap:
        r = u[s]
        a = np.asarray(r["cov_curve"], float)
        mx = float(r["max_coverage"])
        if mx < 0.05:
            cat = "E_visual_state_failure"
        elif mx >= 0.995:
            cat = "D_termination_cliff_overshoot"
        elif 0.62 <= mx <= 0.80:
            cat = "B_orientation_plateau"
        elif mx < 0.62:
            cat = "A_never_established_contact"
        else:
            cat = "C_late_arrival_or_other"
        cats[cat] = cats.get(cat, 0) + 1
        detail.append(dict(seed=s, category=cat,
                           teacher_max_reward=round(
                               float(t[s]["max_coverage"]), 4),
                           teacher_steps=int(t[s]["steps"]),
                           deployable_max_reward=round(mx, 4),
                           deployable_steps=int(r["steps"]),
                           max_hold=int(r["max_hold"]),
                           n_plans=int(r["n_plans"]),
                           n_aborts=int(r["n_aborts"]),
                           n_parks=int(r["n_parks"]),
                           n_escapes=int(r["n_escapes"]),
                           trajectory_downsampled=traj(r)))

    regressions = sorted(s for s in seeds
                         if f[s]["success"] and not u[s]["success"])
    gains = sorted(s for s in seeds
                   if u[s]["success"] and not f[s]["success"])

    out = dict(
        version="v3.16", script="scripts/99_pusht_gap_diag.py",
        kind="READ-ONLY diagnosis; zero environment steps executed",
        source="06_pusht/v315_dev_formal.json",
        source_sha_note="frozen v3.15 DEV, 40 seeds 18000..18039",
        teacher="UAP_TEACHER (privileged live state, upper bound only)",
        deployable="UAP_ROTGAIN (frozen v3.15 DEV winner by the declared rule)",
        prior_method="UAP_FULL", baseline="OCVC_10_DRBH",
        counts=dict(n_seeds=len(seeds),
                    teacher_success=sum(t[s]["success"] for s in seeds),
                    deployable_success=sum(u[s]["success"] for s in seeds),
                    prior_method_success=sum(f[s]["success"] for s in seeds),
                    baseline_success=sum(o[s]["success"] for s in seeds),
                    teacher_only_gap=len(gap),
                    solved_by_both=len(both),
                    teacher_also_failed=len(neither)),
        teacher_only_gap_seeds=gap,
        teacher_also_failed_seeds=neither,
        gap_failure_categories=cats,
        gap_detail=detail,
        rotgain_vs_full=dict(
            regressions=regressions, n_regressions=len(regressions),
            gains=gains, n_gains=len(gains),
            net=int(sum(u[s]["success"] for s in seeds)
                   - sum(f[s]["success"] for s in seeds)),
            interpretation="ROTGAIN is a TRADE (different seeds solved), "
                           "not a uniform improvement; 40-seed DEV reverses "
                           "the 8-seed probe verdict, so small-n probe "
                           "conclusions are never treated as confirmatory."),
        next_mechanism_targets=[
            "B_orientation_plateau: ACE temporal pi disambiguation + "
            "analytic angle alignment (97)",
            "E_visual_state_failure: detect estimator collapse and "
            "re-acquire the object (v3.17 candidate)",
            "D_termination_cliff_overshoot: penalise branch-predicted peaks "
            "near reward 1.0 so the 5-step band can be held (v3.17 candidate)"],
        honesty=dict(no_episode_re_run=True,
                     no_result_re_scored=True,
                     no_seed_block_merged=True))
    with open(OUT, "w", encoding="utf-8") as fp:
        json.dump(out, fp, ensure_ascii=False, indent=2)
    print("wrote", OUT)
    print("gap", len(gap), "categories", cats)
    print("rotgain regressions", regressions, "gains", gains)


if __name__ == "__main__":
    main()
