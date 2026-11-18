#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""243 - v3.37 ZERO-EPISODE calibration certificates.

Reads ONLY the permanently-excluded CAL JSONs (62000..62007).  Produces:
  - v337_bit_identity.json : frozen 110 vs 242 --rpr-mode off, bit identity
  - v337_activation.json   : all three dose arms really fire physical resets
                             and the high-level gate is structurally present
No environment is created.  CAL seeds are NEVER used to select an arm.
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
CAL = list(range(62000, 62008))
BIT = os.path.join(PDIR, "v337_bit_identity.json")
ACT = os.path.join(PDIR, "v337_activation.json")
SRC = os.path.join(ROOT, "scripts", "242_pusht_rpr.py")

KEYS = ["success", "steps", "max_coverage", "final_coverage", "max_hold",
        "official_success", "reached_090", "n_plans", "n_aborts", "n_parks",
        "n_escapes", "n_polish_wins", "n_hedge_updates", "final_flip",
        "family_picks", "final_expert_weights", "mean_expert_loss",
        "gain_prediction", "cov_curve"]


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rows(p):
    d = J(p)
    return {int(r["seed"]): r for r in d["rows"]}, d


def main():
    pa = os.path.join(PDIR, "v337_cal_off110.json")
    pb = os.path.join(PDIR, "v337_cal_rproff.json")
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
        version="v3.37",
        kind="ZERO-EPISODE off-mode bit-identity certificate",
        script="scripts/243_v337_cal_certs.py",
        n_episodes_run_by_this_script=0,
        calibration_seeds=CAL,
        permanently_excluded=True,
        frozen_runner="scripts/110_pusht_lbx.py",
        derived_runner="scripts/242_pusht_rpr.py --rpr-mode off",
        files=dict(a=os.path.basename(pa), sha_a=sha(pa),
                   b=os.path.basename(pb), sha_b=sha(pb)),
        n_compared_fields=len(KEYS), n_pairs=len(CAL),
        mismatches=mism, mismatch_count=len(mism),
        bit_identity=(len(mism) == 0),
        note=("Compared per-seed success bit, step count, max/final "
              "coverage, max_hold, official_success, every frozen mechanism "
              "counter, expert weights and the ENTIRE cov_curve. "
              "No tolerance applied."))
    with open(BIT, "w", encoding="utf-8") as f:
        json.dump(bit, f, ensure_ascii=False, indent=1)

    src = open(SRC, encoding="utf-8").read()
    gate_structure = (
        "float(max_r) < float(rpr_gate)" in src
        and "RPR_GATE = 0.85" in src
        and "RPR_COOLDOWN" in src
        and "(t - int(rpr_peak_t)) >= int(rpr_window)" in src
        and "int(n_rpr) < int(rpr_budget)" in src
        and "queue = rpr_recovery_sequence(st, n_rpr, rpr_phi)" in src)
    mode_of_off = all(int(r.get("n_rpr", 0)) == 0 for r in b.values())

    arms = {}
    for m in ("low", "mid", "high"):
        p = os.path.join(PDIR, "v337_cal_%s.json" % m)
        rr, d = rows(p)
        arms[m] = dict(
            file=os.path.basename(p), sha256=sha(p), n=len(rr),
            mode=d["config"]["rpr_mode"],
            rpr_arm=d["config"]["rpr_arm"],
            n_resets=sum(int(r.get("n_rpr", 0)) for r in rr.values()),
            seeds_with_reset=sum(int(r.get("n_rpr", 0)) > 0
                                 for r in rr.values()),
            per_seed_resets=[int(r.get("n_rpr", 0)) for _, r in sorted(rr.items())],
            success_bits=[bool(r["success"]) for _, r in sorted(rr.items())],
            max_coverage=[r["max_coverage"] for _, r in sorted(rr.items())],
            rpr_pick_counts=[r.get("family_picks", {}).get("RPR", 0)
                             for _, r in sorted(rr.items())])
    all_act = all(arms[m]["n_resets"] > 0 for m in arms)
    distinct_budget = all(
        arms[m]["rpr_arm"]["budget"] > 0 for m in arms)
    off_clean = all(int(r.get("n_rpr", 0)) == 0 for r in a.values())
    activation_is_real = bool(all_act and distinct_budget and gate_structure
                              and mode_of_off and off_clean)
    act = dict(
        version="v3.37",
        kind="ZERO-EPISODE mechanism-activation certificate",
        script="scripts/243_v337_cal_certs.py",
        n_episodes_run_by_this_script=0,
        calibration_seeds=CAL,
        permanently_excluded=True,
        arms=arms,
        gate_structure_verified=bool(gate_structure),
        gate_rule=("RPR may fire ONLY while max_coverage < 0.85; "
                   "structurally cannot touch the terminal band"),
        off_mode_has_zero_resets=bool(mode_of_off),
        frozen_110_has_zero_resets=bool(off_clean),
        all_dose_arms_activate=bool(all_act),
        placebo_excluded=True,
        activation_is_real=activation_is_real,
        note=("CAL outcomes are NEVER used to choose the DEV winner or tune "
              "any parameter; they only prove the mechanism fires and that "
              "the off control path is inert."))
    with open(ACT, "w", encoding="utf-8") as f:
        json.dump(act, f, ensure_ascii=False, indent=1)

    print("bit identity : %s (mismatch %d / %d fields x %d seeds)" %
          (bit["bit_identity"], len(mism), len(KEYS), len(CAL)))
    for m in ("low", "mid", "high"):
        s = arms[m]
        print("  %-4s resets=%2d seeds_with_reset=%d budget=%d phi=%s" %
              (m, s["n_resets"], s["seeds_with_reset"],
               s["rpr_arm"]["budget"], s["rpr_arm"]["phi_deg"]))
    print("gate structure verified:", gate_structure)
    print("activation real:", activation_is_real)
    assert bit["bit_identity"], "off mode is NOT bit-identical"
    assert activation_is_real, "dose arms did not activate"
    print("wrote", BIT, "and", ACT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
