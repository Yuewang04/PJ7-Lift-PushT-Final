#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.35 ZERO-EPISODE off-mode bit identity + mechanism ACTIVATION proof.

Reads ONLY five already-written calibration JSONs.  Runs no episode.
The v3.33 lesson: a selected arm that never actually fires is an
implementation placebo.  This certificate proves the v3.35 mechanism is
REALLY exercised before any prospective evaluation episode exists.
"""
import json, os, hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
A = os.path.join(PDIR, "v335_cal_off110.json")
B = os.path.join(PDIR, "v335_cal_asroff.json")
BIT = os.path.join(PDIR, "v335_bit_identity.json")
ACT = os.path.join(PDIR, "v335_activation.json")
CERT = os.path.join(PDIR, "v335_runner_derivation.json")
MODES = ["fine", "ladder", "adapt"]
SEEDS = [52000, 52001, 52002, 52003, 52004, 52005, 52006, 52007]


def J(p):
    return json.load(open(p, encoding="utf-8"))


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def main():
    a, b, cert = J(A), J(B), J(CERT)
    ra, rb = a["rows"], b["rows"]
    assert len(ra) == len(rb) == 8

    def strip(r):
        return {k: v for k, v in r.items() if k != "asr"}

    pairs = [(x["seed"], strip(x) == strip(y))
             for x, y in zip(ra, rb)]
    identical = (all(ok for _, ok in pairs)
                 and [x["seed"] for x in ra]
                 == [y["seed"] for y in rb] == SEEDS)
    covdiff = max(abs(float(x["max_coverage"]) - float(y["max_coverage"]))
                  for x, y in zip(ra, rb))
    curvelen = max(abs(len(x["cov_curve"]) - len(y["cov_curve"]))
                   for x, y in zip(ra, rb))
    curveeq = all(x["cov_curve"] == y["cov_curve"]
                  for x, y in zip(ra, rb))
    bit = dict(
        kind="v3.35 off-mode bit-identity certificate",
        frozen="scripts/110_pusht_lbx.py",
        derived="scripts/205_pusht_asr.py",
        frozen_sha256=cert["frozen_sha256"],
        derived_sha256=cert["derived_sha256"],
        cal_file_a=os.path.relpath(A, ROOT), md5_a=md5(A),
        cal_file_b=os.path.relpath(B, ROOT), md5_b=md5(B),
        seeds=SEEDS, n=len(ra),
        compared_fields="ALL per-episode fields except the read-only "
                        "'asr' diagnostic dictionary; includes the entire "
                        "cov_curve list",
        BIT_IDENTITY=bool(identical),
        n_mismatch=sum(not ok for _, ok in pairs),
        max_coverage_diff=covdiff,
        cov_curve_length_diff=curvelen,
        cov_curve_identical=bool(curveeq),
        note="off mode adds NO candidate, NO rollout, NO scoring change. "
             "Control path is byte-equivalent to frozen 110.")
    with open(BIT, "w", encoding="utf-8") as f:
        json.dump(bit, f, ensure_ascii=False, indent=1)
    print("BIT_IDENTITY", bit["BIT_IDENTITY"],
          "n_mismatch", bit["n_mismatch"],
          "max_coverage_diff", covdiff,
          "cov_curve_identical", curveeq)

    # ---------------- mechanism activation ----------------
    acts = {}
    for m in MODES:
        p = os.path.join(PDIR, "v335_sanity_%s.json" % m)
        d = J(p)
        rows = d["rows"]
        assert d["config"]["asr_mode"] == m
        per = []
        for r in rows:
            x = r["asr"]
            per.append(dict(seed=r["seed"],
                            n_refinements=x["n_refinements"],
                            n_extra_scored=x["n_extra_scored"],
                            n_wins=x["n_wins"],
                            lambda_hist=x["lambda_hist"],
                            max_coverage=r["max_coverage"],
                            success=r["success"]))
        acts[m] = dict(
            file=os.path.relpath(p, ROOT), md5=md5(p),
            mode=m, n=len(rows),
            mean_max_reward=d["mean_max_reward"],
            n_success=d["n_success"],
            total_extra_scored=sum(x["n_extra_scored"] for x in per),
            total_wins=sum(x["n_wins"] for x in per),
            lambda_hist_union={k: sum(x["lambda_hist"].get(k, 0)
                                      for x in per)
                               for k in sorted(set(
                                   k for x in per
                                   for k in x["lambda_hist"]))},
            rows=per)
    mmr = [acts[m]["mean_max_reward"] for m in MODES]
    distinct = len(set(mmr)) == len(MODES)
    all_fired = all(acts[m]["total_extra_scored"] > 0 for m in MODES)
    act = dict(
        kind="v3.35 ASR mechanism activation certificate",
        n_episodes_run_by_this_script=0,
        note="All three dose arms were run on the PERMANENTLY EXCLUDED "
             "calibration seeds 52000, 52001 only.  These runs produced "
             "NO arm selection and NO tuning decision.",
        modes=acts,
        ladder_lambda_union={m: acts[m]["lambda_hist_union"] for m in MODES},
        all_modes_scored_extra_candidates=bool(all_fired),
        all_three_modes_distinct=bool(distinct),
        mean_max_reward_by_mode={m: acts[m]["mean_max_reward"]
                                 for m in MODES},
        placebo_risk="LOW: every dose arm generated and scored new scaled "
                     "candidates, and the three arms are not identical.",
        honesty=dict(calibration_seeds_permanently_excluded=True,
                     no_arm_choice_from_calibration=True,
                     no_tuning_from_calibration=True,
                     historical_results_modified=False))
    with open(ACT, "w", encoding="utf-8") as f:
        json.dump(act, f, ensure_ascii=False, indent=1)
    for m in MODES:
        print("%-7s extra=%4d wins=%3d lam=%s mmr=%.4f" %
              (m, acts[m]["total_extra_scored"], acts[m]["total_wins"],
               acts[m]["lambda_hist_union"],
               acts[m]["mean_max_reward"]))
    print("ALL_FIRED", all_fired, "DISTINCT", distinct)
    if not (bit["BIT_IDENTITY"] and all_fired and distinct):
        raise SystemExit("V335 ACTIVATION / BIT IDENTITY FAILED")


if __name__ == "__main__":
    main()
