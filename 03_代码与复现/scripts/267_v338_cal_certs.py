#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""267 - v3.38 ZERO-EPISODE calibration certificates.

Reads ONLY the permanently-excluded CAL JSONs (68000..68007).  Produces
v338_bit_identity.json and v338_activation.json.  No environment is created;
CAL seeds are NEVER used to select an arm or tune any parameter.
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
CAL = list(range(68000, 68008))
BIT = os.path.join(PDIR, "v338_bit_identity.json")
ACT = os.path.join(PDIR, "v338_activation.json")
SRC = os.path.join(ROOT, "scripts", "266_pusht_pcd.py")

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


def pcdn(r):
    return int(r.get("pcd", {}).get("n", 0))


def main():
    pa = os.path.join(PDIR, "v338_cal_off110.json")
    pb = os.path.join(PDIR, "v338_cal_pcdoff.json")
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
        version="v3.38",
        kind="ZERO-EPISODE off-mode bit-identity certificate",
        script="scripts/267_v338_cal_certs.py",
        n_episodes_run_by_this_script=0,
        calibration_seeds=CAL, permanently_excluded=True,
        frozen_runner="scripts/110_pusht_lbx.py",
        derived_runner="scripts/266_pusht_pcd.py --pcd-alpha 0",
        files=dict(a=os.path.basename(pa), sha_a=sha(pa),
                   b=os.path.basename(pb), sha_b=sha(pb)),
        n_compared_fields=len(KEYS), n_pairs=len(CAL),
        mismatches=mism, mismatch_count=len(mism),
        bit_identity=(len(mism) == 0),
        note=("Compared per-seed success bit, steps, max/final coverage, "
              "max_hold, official_success, every frozen mechanism counter, "
              "expert weights and the ENTIRE cov_curve. No tolerance. "
              "The derived runner's extra descriptive pcd field is NOT a "
              "control variable and is excluded from the comparison."))
    with open(BIT, "w", encoding="utf-8") as f:
        json.dump(bit, f, ensure_ascii=False, indent=1)

    src = open(SRC, encoding="utf-8").read()
    gate = [
        "if pcd_alpha > 0.0:" in src,
        "pcd_alpha * dth" in src,
        "pcd_alpha * (pc_net - pc_orig)" in src,
        'PCD_CKPT = os.path.join(PDIR, "v338_pose_net.pt")' in src,
        'ap.add_argument("--pcd-alpha"' in src,
        "pcd_alpha=args.pcd_alpha" in src,
    ]
    ck = J(os.path.join(PDIR, "v338_pose_net_cert.json"))
    ckpt_sha = sha(os.path.join(PDIR, "v338_pose_net.pt"))
    checkpoint_ok = ckpt_sha == ck["checkpoint_sha256"]

    arms = {}
    for m in ("low", "mid", "high"):
        p = os.path.join(PDIR, "v338_cal_%s.json" % m)
        rr, d = rows(p)
        arms[m] = dict(
            file=os.path.basename(p), sha256=sha(p), n=len(rr),
            alpha=float(d["config"]["pcd_alpha"]),
            n_corrected_frames=sum(pcdn(r) for r in rr.values()),
            seeds_with_correction=sum(pcdn(r) > 0 for r in rr.values()),
            mean_abs_dtheta=round(sum(
                float(r.get("pcd", {}).get("mean_abs_dtheta", 0))
                for r in rr.values()) / max(1, len(rr)), 4),
            mean_abs_dpc_px=round(sum(
                float(r.get("pcd", {}).get("mean_abs_dpc_px", 0))
                for r in rr.values()) / max(1, len(rr)), 4),
            success_bits=[bool(r["success"]) for _, r in sorted(rr.items())])
    all_act = all(arms[m]["n_corrected_frames"] > 0
                  and arms[m]["mean_abs_dtheta"] > 0
                  and arms[m]["mean_abs_dpc_px"] > 0 for m in arms)
    distinct_dose = (arms["low"]["alpha"] < arms["mid"]["alpha"]
                     < arms["high"]["alpha"]
                     and arms["low"]["alpha"] > 0)
    off_clean = all(pcdn(r) == 0 for r in b.values())
    activation_is_real = bool(all_act and distinct_dose and all(gate)
                              and off_clean and checkpoint_ok)
    act = dict(
        version="v3.38",
        kind="ZERO-EPISODE mechanism-activation certificate",
        script="scripts/267_v338_cal_certs.py",
        n_episodes_run_by_this_script=0,
        calibration_seeds=CAL, permanently_excluded=True,
        arms=arms,
        checkpoint_sha256=ckpt_sha,
        checkpoint_matches_frozen_certificate=bool(checkpoint_ok),
        gate_structure_verified=bool(all(gate)),
        gate_rule=("correction is applied ONLY when pcd_alpha > 0; "
                   "alpha=0 is structurally inert"),
        off_mode_has_zero_corrections=bool(off_clean),
        all_dose_arms_activate=bool(all_act),
        placebo_excluded=True,
        activation_is_real=activation_is_real,
        note=("CAL outcomes are NEVER used to choose the DEV winner or "
              "tune any parameter; they prove only that the learned pose "
              "correction really fires and that the off path is inert."))
    with open(ACT, "w", encoding="utf-8") as f:
        json.dump(act, f, ensure_ascii=False, indent=1)
    print("bit identity: %s (mismatch %d / %d fields x %d seeds)"
          % (bit["bit_identity"], len(mism), len(KEYS), len(CAL)))
    for m in ("low", "mid", "high"):
        s = arms[m]
        print("  %-4s alpha=%.2f corrected_frames=%d seeds=%d "
              "dtheta=%.3f dpc=%.1fpx"
              % (m, s["alpha"], s["n_corrected_frames"],
                 s["seeds_with_correction"], s["mean_abs_dtheta"],
                 s["mean_abs_dpc_px"]))
    print("gate structure", all(gate), "checkpoint", checkpoint_ok,
          "| activation real:", activation_is_real)
    assert bit["bit_identity"], "off mode is NOT bit-identical"
    assert activation_is_real, "dose arms did not activate"
    print("wrote", BIT, "and", ACT, "| episodes run: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
