#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""284 - v3.39 ZERO-EPISODE calibration certificates.

Reads ONLY the permanently-excluded CAL JSONs (73000..73007).  Produces
v339_bit_identity.json and v339_activation.json.  No environment is created;
CAL seeds are NEVER used to select an arm or tune any parameter.
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
CAL = list(range(73000, 73008))
BIT = os.path.join(PDIR, "v339_bit_identity.json")
ACT = os.path.join(PDIR, "v339_activation.json")
SRC = os.path.join(ROOT, "scripts", "283_pusht_cvr.py")

KEYS = ["success", "steps", "max_coverage", "final_coverage", "max_hold",
        "official_success", "reached_090", "n_plans", "n_aborts", "n_parks",
        "n_escapes", "n_polish_wins", "n_hedge_updates", "final_flip",
        "family_picks", "final_expert_weights", "mean_expert_loss",
        "gain_prediction", "cov_curve"]


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def rows(p):
    d = J(p)
    return {int(r["seed"]): r for r in d["rows"]}, d


def ncvr(r):
    return int(r.get("n_cvr", 0))


def main():
    pa = os.path.join(PDIR, "v339_cal_off110.json")
    pb = os.path.join(PDIR, "v339_cal_cvroff.json")
    a, _ = rows(pa)
    b, _ = rows(pb)
    assert set(a) == set(b) == set(CAL), "calibration seed mismatch"
    mism = []
    for sd in CAL:
        for k in KEYS:
            if a[sd].get(k) != b[sd].get(k):
                mism.append(dict(seed=sd, key=k,
                                 a=str(a[sd].get(k))[:120],
                                 b=str(b[sd].get(k))[:120]))
    bit = dict(
        version="v3.39",
        kind="ZERO-EPISODE off-mode bit-identity certificate",
        script="scripts/284_v339_cal_certs.py",
        n_episodes_run_by_this_script=0,
        calibration_seeds=CAL, permanently_excluded=True,
        frozen_runner="scripts/110_pusht_lbx.py",
        derived_runner="scripts/283_pusht_cvr.py --cvr-mode off",
        files=dict(a=os.path.basename(pa), sha_a=sha(pa),
                   b=os.path.basename(pb), sha_b=sha(pb)),
        n_compared_fields=len(KEYS), n_pairs=len(CAL),
        mismatches=mism, mismatch_count=len(mism),
        bit_identity=(len(mism) == 0),
        note=("Compared per-seed success bit, steps, max/final coverage, "
              "max_hold, official_success, every frozen mechanism counter, "
              "expert weights and the ENTIRE cov_curve. No tolerance. "
              "The derived runner's extra descriptive cvr field is NOT a "
              "control variable and is excluded from the comparison."))
    with open(BIT, "w", encoding="utf-8") as f:
        json.dump(bit, f, ensure_ascii=False, indent=1)

    src = open(SRC, encoding="utf-8").read()
    gate = [
        'str(cvr_mode) != "off" and int(t) >= int(cvr_t_late)' in src,
        "float(last_pred_peak) <= float(max_r) + float(cvr_cf_eps)" in src,
        'last_pred_peak = (float(inf.get("pred_peak", c_now))' in src,
        'ap.add_argument("--cvr-mode"' in src,
        "cvr_t_late=CVR_ARMS[args.cvr_mode]" in src,
        '"off":  dict(t_late=10 ** 6)' in src,
    ]
    der = J(os.path.join(PDIR, "v339_runner_derivation.json"))
    frozen_242 = os.path.join(ROOT, "scripts", "242_pusht_rpr.py")
    frozen_110 = os.path.join(ROOT, "scripts", "110_pusht_lbx.py")
    lineage_ok = (sha(frozen_242) == der["frozen_source_sha256"]
                  and sha(SRC) == der["derived_sha256"]
                  and der["gate_structure_verified"] is True)

    arms = {}
    for m in ("low", "mid", "high"):
        p = os.path.join(PDIR, "v339_cal_%s.json" % m)
        rr, d = rows(p)
        arms[m] = dict(
            file=os.path.basename(p), sha256=sha(p), n=len(rr),
            t_late=int(d["config"]["cvr_arm"]["t_late"]),
            n_recoveries=sum(ncvr(r) for r in rr.values()),
            seeds_with_recovery=sum(ncvr(r) > 0 for r in rr.values()),
            n_veto_pass=sum(int(r.get("n_cfr_veto_pass", 0))
                            for r in rr.values()),
            mean_last_pred_peak=round(sum(
                float(r.get("last_pred_peak", 0)) for r in rr.values())
                / max(1, len(rr)), 4),
            success_bits=[bool(r["success"]) for _, r in sorted(rr.items())],
            cal_seeds_off_win_arm_lose=sum(
                1 for sd in CAL
                if bool(a[sd]["success"]) and not bool(rr[sd]["success"])),
            cal_seeds_off_lose_arm_win=sum(
                1 for sd in CAL
                if not bool(a[sd]["success"]) and bool(rr[sd]["success"])))
    all_act = all(arms[m]["n_recoveries"] > 0 for m in arms)
    distinct_dose = (arms["low"]["t_late"] > arms["mid"]["t_late"]
                     > arms["high"]["t_late"])
    off_clean = all(ncvr(r) == 0 for r in b.values())
    activation_is_real = bool(all_act and distinct_dose and all(gate)
                              and off_clean and lineage_ok)
    act = dict(
        version="v3.39",
        kind="ZERO-EPISODE mechanism-activation certificate",
        script="scripts/284_v339_cal_certs.py",
        n_episodes_run_by_this_script=0,
        calibration_seeds=CAL, permanently_excluded=True,
        arms=arms,
        gate_structure_verified=bool(all(gate)),
        lineage_verified=bool(lineage_ok),
        gate_rule=("recovery is committed ONLY when cvr_mode != off, "
                   "t >= t_late, max_coverage < 0.85, budget remains and "
                   "the planner's own counterfactual pred_peak predicts "
                   "no self-recovery; off is structurally inert"),
        off_mode_has_zero_recoveries=bool(off_clean),
        all_dose_arms_activate=bool(all_act),
        placebo_excluded=True,
        activation_is_real=activation_is_real,
        descriptive_cal_observation=dict(
            kind=("POST-PREREGISTRATION, PRE-DEV descriptive reading; "
                  "NOT used to select an arm, NOT a reason to change any "
                  "rule, threshold, seed, criterion or the frozen spec sha"),
            note=("A one-seed smoke on permanently-excluded CAL seed 73000 "
                  "showed cvr-mode high commits ONE recovery on a trajectory "
                  "that the frozen off runner solves (off max_coverage "
                  "0.9153 -> high 0.8926). This warns that a single-step "
                  "pred_peak may still misjudge long-horizon self-recovery. "
                  "It is a MECHANISM-DESIGN concern, NOT an implementation "
                  "bug, so NO calibration-phase correction is made. "
                  "The frozen pre-registration is executed exactly as "
                  "written and the outcome published as-is."),
            cal_off_win_arm_lose=arms["high"]["cal_seeds_off_win_arm_lose"],
            cal_off_lose_arm_win=arms["high"]["cal_seeds_off_lose_arm_win"]),
        note=("CAL outcomes are NEVER used to choose the DEV winner or "
              "tune any parameter; they prove only that recovery really "
              "fires, that the off path is inert and that the dose arms "
              "are distinct."))
    with open(ACT, "w", encoding="utf-8") as f:
        json.dump(act, f, ensure_ascii=False, indent=1)
    print("bit identity: %s (mismatch %d / %d fields x %d seeds)"
          % (bit["bit_identity"], len(mism), len(KEYS), len(CAL)))
    for m in ("low", "mid", "high"):
        s = arms[m]
        print("  %-4s t_late=%d recoveries=%d seeds=%d veto=%d "
              "off_win_arm_lose=%d"
              % (m, s["t_late"], s["n_recoveries"],
                 s["seeds_with_recovery"], s["n_veto_pass"],
                 s["cal_seeds_off_win_arm_lose"]))
    print("gate structure", all(gate), "lineage", lineage_ok,
          "| activation real:", activation_is_real)
    assert bit["bit_identity"], "off mode is NOT bit-identical"
    assert activation_is_real, "dose arms did not activate"
    print("wrote", BIT, "and", ACT, "| episodes run: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
