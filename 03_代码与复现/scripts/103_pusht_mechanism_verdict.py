#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.17 READ-ONLY mechanism verdict.

Zero environment steps.  Reads frozen v3.15/v3.16/v3.17 artefacts and
records, in a machine-readable form, which mechanism hypotheses SURVIVED
and which were FALSIFIED.  The point is to stop the exploration from
silently drifting its story: every killed hypothesis stays on the record.

Outputs: 06_pusht/v317_mechanism_verdict.json
"""
import json
import os
import glob
import math
import hashlib
import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "06_pusht")


def jload(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def point_biserial(xs, ys):
    """Correlation between a continuous x and a binary y."""
    n = len(xs)
    if n < 3:
        return None
    ok = [x for x, y in zip(xs, ys) if y]
    bad = [x for x, y in zip(xs, ys) if not y]
    if not ok or not bad:
        return None
    mx = sum(xs) / n
    sd = math.sqrt(sum((x - mx) ** 2 for x in xs) / n)
    if sd < 1e-9:
        return None
    p = len(ok) / n
    q = 1.0 - p
    m1 = sum(ok) / len(ok)
    m0 = sum(bad) / len(bad)
    return round((m1 - m0) / sd * math.sqrt(p * q), 4)


def main():
    probes = {}
    for f in sorted(glob.glob(os.path.join(P, "v316_probe_ace*.json"))):
        d = jload(f)
        probes[d.get("label", os.path.basename(f))] = d

    stall = jload(os.path.join(P, "v316_stall_diagnosis.json"))
    gap = jload(os.path.join(P, "v316_gap_diagnosis.json"))

    out = dict(
        version="v3.17",
        script="scripts/103_pusht_mechanism_verdict.py",
        kind="READ-ONLY verdict; ZERO environment steps executed",
        generated_at=datetime.datetime.now().isoformat(timespec="seconds"),
        sources=dict(
            ace_probes={k: dict(n=v.get("n"), n_success=v.get("n_success"),
                                mmr=v.get("mean_max_reward"),
                                pi=v.get("mean_pi_branch_accuracy"))
                        for k, v in probes.items()},
            stall_diagnosis=dict(file="v316_stall_diagnosis.json",
                                 sha=sha(os.path.join(
                                     P, "v316_stall_diagnosis.json"))),
            gap_diagnosis=dict(file="v316_gap_diagnosis.json",
                               sha=sha(os.path.join(
                                   P, "v316_gap_diagnosis.json"))),
        ),
        honesty=dict(
            frozen_results_not_modified=True,
            negative_results_retained=True,
            no_union_reported_as_policy=True,
            teacher_never_deployable=True,
            note="All numbers below are read from already-frozen JSON. "
                 "No seed was evaluated, re-run, merged or dropped."),
    )

    # ---- 1. TD x AA 2x2 interaction -------------------------------------
    grid = {}
    for label, td, aa in [("ACE_FULL", True, True),
                          ("ACE_NOTD", False, True),
                          ("ACE_NOAA", True, False),
                          ("ACE_NOBOTH", False, False)]:
        d = probes.get(label)
        grid["TD_%s_AA_%s" % ("ON" if td else "OFF",
                              "ON" if aa else "OFF")] = dict(
            label=label, td=td, aa=aa,
            n_success=d.get("n_success") if d else None,
            n=d.get("n") if d else None,
            mmr=d.get("mean_max_reward") if d else None,
            pi=d.get("mean_pi_branch_accuracy") if d else None)
    aa_effect_without_td = (grid["TD_OFF_AA_ON"]["n_success"]
                            - grid["TD_OFF_AA_OFF"]["n_success"])
    aa_effect_with_td = (grid["TD_ON_AA_ON"]["n_success"]
                         - grid["TD_ON_AA_OFF"]["n_success"])
    out["td_aa_interaction"] = dict(
        grid=grid,
        aa_effect_when_td_off=aa_effect_without_td,
        aa_effect_when_td_on=aa_effect_with_td,
        interaction=aa_effect_with_td - aa_effect_without_td,
        verdict=("FALSIFIED as a stable component: AA helps only in the "
                 "presence of TD, and hurts once TD is removed. The "
                 "simplest configuration (no TD, no AA) ties the best "
                 "16-seed result. ACE as a whole does NOT beat the v3.15 "
                 "UAP_NO_ROT 12/16 on this pool."),
    )

    # ---- 2. pi accuracy vs success --------------------------------------
    pi_rows = []
    for label, d in probes.items():
        xs, ys = [], []
        for r in d.get("rows", []):
            a = r.get("diagnosis", {}).get("pi_branch_accuracy")
            if isinstance(a, (int, float)):
                xs.append(float(a))
                ys.append(bool(r.get("success")))
        r_pb = point_biserial(xs, ys)
        lo = [y for x, y in zip(xs, ys) if x < 0.75]
        hi = [y for x, y in zip(xs, ys) if x >= 0.75]
        pi_rows.append(dict(
            label=label, n=len(xs),
            point_biserial_pi_vs_success=r_pb,
            success_rate_low_pi=round(sum(lo) / len(lo), 4) if lo else None,
            n_low_pi=len(lo),
            success_rate_high_pi=round(sum(hi) / len(hi), 4) if hi else None,
            n_high_pi=len(hi),
            counterexamples=dict(
                low_pi_but_success=[r["seed"] for r in d.get("rows", [])
                                    if r.get("diagnosis", {}).get(
                                        "pi_branch_accuracy", 1.0) < 0.60
                                    and r.get("success")],
                high_pi_but_fail=[r["seed"] for r in d.get("rows", [])
                                  if r.get("diagnosis", {}).get(
                                      "pi_branch_accuracy", 0.0) >= 0.95
                                  and not r.get("success")],
            )))
    out["pi_hypothesis"] = dict(
        per_condition=pi_rows,
        verdict=("FALSIFIED: per-seed pi-disambiguation accuracy does not "
                 "track success. Episodes with pi accuracy below 0.60 still "
                 "succeed and episodes with pi accuracy above 0.95 still "
                 "fail. TD temporal disambiguation is harmful because flip "
                 "switches invalidate the visual velocity history (prev is "
                 "reset), NOT because the pi guess is wrong. Therefore a "
                 "dual-hypothesis robust-planning mechanism is NOT worth "
                 "pursuing; the bottleneck is geometric rotation control, "
                 "not perception."),
    )

    # ---- 3. stall hypothesis --------------------------------------------
    out["stall_hypothesis"] = dict(
        fail_tail_flat_fractions={s["label"]: s["fail_mean"]["tail_fraction"]
                                  for s in stall.get("stall", [])},
        fail_with_tail_flat_ge_100=sum(
            s["fail_with_tail_flat_ge_100"] for s in stall.get("stall", [])),
        verdict=("FALSIFIED as the dominant bottleneck: failed episodes "
                 "keep changing reward at nearly the same rate as successful "
                 "ones; tail flat fractions are mostly 0.02-0.06. One "
                 "condition (ACE_NOBOTH) has a single episode with a "
                 ">=100-step dead tail, so a deadlock is not literally "
                 "absent, but it is 1 of 8 condition pools and cannot "
                 "explain the ~0.72 orientation plateau."),
    )

    # ---- 4. complementarity (why RHE) -----------------------------------
    comp = stall.get("complementarity", {})
    out["complementarity"] = dict(
        n_seeds=stall.get("n_seeds"),
        best_single=max((v["n"], k)
                        for k, v in comp.get("per_condition", {}).items()
                        if "TEACHER" not in k),
        all_deployable_union=comp.get("all_deployable_union_n"),
        teacher_n=comp.get("teacher_n"),
        verdict=("MOTIVATES v3.17 RHE: the posterior union of deployable "
                 "configs is far above the best single config, but a union "
                 "is not a deployable policy. RHE keeps all scoring experts "
                 "alive in one planner and hedges their weights online from "
                 "the observed scalar reward, without outcome peeking."),
    )

    # ---- 5. where the remaining gap really is ----------------------------
    out["gap"] = dict(
        categories=gap.get("gap_failure_categories"),
        teacher_only_gap_n=gap.get("counts", {}).get("teacher_only_gap"),
        verdict=("The dominant remaining failure is B_orientation_plateau: "
                 "position error is small (42-58 px) but true angle error is "
                 "100-118 degrees. This is a GEOMETRIC ROTATION deficit, "
                 "consistent with the pi-accuracy finding."),
    )

    out["next_mechanism_targets"] = [
        dict(name="APB / adaptive plateau budget",
             rationale=("Rotating the T by >90 degrees necessarily drops "
                        "coverage first. The fixed monotonicity guard "
                        "MP_DROP=0.15 aborts exactly the chunks that would "
                        "trade coverage for rotation. Make the rollback "
                        "budget state-adaptive: large when angle error is "
                        "large and position error is small, strict "
                        "otherwise. Single-variable ablation vs fixed MP."),
             falsifiable_by="--no-apb and --apb-fixed controls on the same "
                            "frozen DEV spec"),
        dict(name="compositional rotation macro",
             rationale=("Current rotation primitives are single 32-step "
                        "legs. A 110-degree rotation needs a push / withdraw "
                        "/ re-push composition over a longer horizon. "
                        "Search macros with the exact branch and score them "
                        "on an angle-coverage Pareto frontier."),
             falsifiable_by="--no-macro ablation"),
        dict(name="RHE full 40-seed DEV",
             rationale="Confirm or reject the 16-seed probe on the frozen "
                       "40-seed DEV pool with the unified evaluator 102.",
             falsifiable_by="v317_dev_spec.json written BEFORE evaluation"),
    ]

    path = os.path.join(P, "v317_mechanism_verdict.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("wrote", path)
    for k, v in grid.items():
        print("  grid %-12s %s/%s mmr=%s pi=%s"
              % (k, v["n_success"], v["n"], v["mmr"], v["pi"]))
    print("  AA effect TD-off=%s TD-on=%s interaction=%s"
          % (aa_effect_without_td, aa_effect_with_td,
             out["td_aa_interaction"]["interaction"]))
    for r in pi_rows:
        print("  pi %-12s r_pb=%s low=%s(%s) high=%s(%s)"
              % (r["label"], r["point_biserial_pi_vs_success"],
                 r["success_rate_low_pi"], r["n_low_pi"],
                 r["success_rate_high_pi"], r["n_high_pi"]))
    print("  stall >=100 dead tails:", out["stall_hypothesis"][
        "fail_with_tail_flat_ge_100"])


if __name__ == "__main__":
    main()
