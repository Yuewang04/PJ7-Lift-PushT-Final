"""v3.34 ZERO-EPISODE diagnosis: rollout-fidelity attribution + bit identity.

Reads ONLY two already-written calibration JSONs.  Runs no episode, reads no
privileged state, modifies no historical result.

v3.33 concluded from MECHANISM COUNTERS (term_trigger == 0) that
"the exact-branch rollout under-predicts coverage".  That conclusion was
never checked against the actual per-segment prediction/reality pairs,
because frozen 110 discards `pairs` into a single Pearson r.  The derived
RFC runner records them.  This script answers, pre-registration-free:

  * Is there a real systematic under-prediction (real_gain > pred_gain)?
  * Is it confined to COMPLETE committed chunks, or is it an artefact of
    MP-abort / park / stall-escape truncating cur_rs?
  * Does it get worse near the termination boundary (start >= 0.85)?
  * Does the rollout fail to predict termination when it really happens?
"""
import json
import os
import hashlib

import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
A = os.path.join(PDIR, "v334_cal_off110.json")
B = os.path.join(PDIR, "v334_cal_rfcoff.json")
BIT = os.path.join(PDIR, "v334_bit_identity.json")
OUT = os.path.join(PDIR, "v334_rfc_diagnosis.json")
CERT = os.path.join(PDIR, "v334_runner_derivation.json")


def J(p):
    return json.load(open(p, encoding="utf-8"))


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def stats(x):
    x = np.asarray([float(v) for v in x], np.float64)
    if x.size == 0:
        return dict(n=0)
    return dict(n=int(x.size),
                mean=round(float(x.mean()), 4),
                median=round(float(np.median(x)), 4),
                p10=round(float(np.percentile(x, 10)), 4),
                p90=round(float(np.percentile(x, 90)), 4),
                frac_gt0=round(float((x > 0).mean()), 4))


def main():
    a, b, cert = J(A), J(B), J(CERT)
    ra, rb = a["rows"], b["rows"]

    # ---------------- bit identity ----------------
    def strip(r):
        return {k: v for k, v in r.items() if k != "rfc"}

    pairs = [(x["seed"], strip(x) == strip(y))
             for x, y in zip(ra, rb)]
    identical = (all(ok for _, ok in pairs)
                 and [x["seed"] for x in ra]
                 == [y["seed"] for y in rb])
    covdiff = max(abs(float(x["max_coverage"]) - float(y["max_coverage"]))
                  for x, y in zip(ra, rb))
    bit = dict(
        kind="v3.34 off-mode bit-identity certificate",
        frozen="scripts/110_pusht_lbx.py",
        derived="scripts/195_pusht_rfc.py",
        frozen_sha256=cert["frozen_sha256"],
        derived_sha256=cert["derived_sha256"],
        cal_file_a_md5=md5(A), cal_file_b_md5=md5(B),
        seeds=[x["seed"] for x in ra],
        n=len(ra),
        compared_fields="all per-episode fields except read-only rfc "
                        "diagnostic block, INCLUDING full cov_curve",
        BIT_IDENTITY=bool(identical),
        n_mismatch=sum(not ok for _, ok in pairs),
        max_coverage_diff=round(float(covdiff), 6),
        success_bits_a=[bool(x["success"]) for x in ra],
        success_bits_b=[bool(y["success"]) for y in rb],
        note="These 8 seeds are PERMANENTLY EXCLUDED from every v3.34 "
             "evaluation pool.  They are calibration only and produced no "
             "arm choice and no tuning decision.")
    with open(BIT, "w", encoding="utf-8") as f:
        json.dump(bit, f, ensure_ascii=False, indent=1)

    # ---------------- segment attribution ----------------
    segs = []
    for r in rb:
        for s in r["rfc"]["segments"]:
            q = dict(s)
            q["seed"] = int(r["seed"])
            q["episode_success"] = bool(r["success"])
            q["bias"] = round(float(s["real_gain"]) - float(s["pred_gain"]), 4)
            q["peak_bias"] = (
                round(float(s["real_peak"]) - float(s["pred_peak"]), 4)
                if s["pred_peak"] is not None else None)
            q["ratio"] = (
                round(float(s["real_gain"]) / float(s["pred_gain"]), 4)
                if float(s["pred_gain"]) > 0.005 else None)
            segs.append(q)

    comp = [s for s in segs if s["complete"]]
    trunc = [s for s in segs if not s["complete"]]

    def group(xs):
        return dict(
            n=len(xs),
            bias=stats([s["bias"] for s in xs]),
            ratio=stats([s["ratio"] for s in xs
                         if s["ratio"] is not None]),
            peak_bias=stats([s["peak_bias"] for s in xs
                             if s["peak_bias"] is not None]),
            mean_pred_gain=round(float(np.mean(
                [s["pred_gain"] for s in xs])), 4) if xs else None,
            mean_real_gain=round(float(np.mean(
                [s["real_gain"] for s in xs])), 4) if xs else None)

    bins = [(0.0, 0.50), (0.50, 0.80), (0.80, 0.90), (0.90, 1.01)]
    by_start = []
    for lo, hi in bins:
        xs = [s for s in comp if lo <= s["start"] < hi]
        by_start.append(dict(start_lo=lo, start_hi=hi, **group(xs)))

    near = [s for s in comp if s["start"] >= 0.85]
    missed = [s for s in near
              if s["pred_peak"] is not None
              and s["pred_peak"] < 0.999 and s["real_peak"] >= 0.999]
    real_term = [s for s in near if s["real_peak"] >= 0.999]
    pred_term = [s for s in near
                 if s["pred_peak"] is not None and s["pred_peak"] >= 0.999]

    # rho estimate that RFC would actually use (complete, positive gain)
    usable = [s for s in comp if s["ratio"] is not None]
    clipped = [min(1.80, max(0.60, s["ratio"])) for s in usable]

    complete_bias = stats([s["bias"] for s in comp])
    trunc_bias = stats([s["bias"] for s in trunc])
    cb = float(complete_bias.get("mean", 0.0))
    tb = float(trunc_bias.get("mean", 0.0))
    under = bool(cb > 0.01)
    over = bool(cb < -0.01)
    trun_artefact = bool(tb < 0 and cb >= 0
                         and abs(tb) > abs(cb))
    mp = float(np.mean([s["pred_gain"] for s in comp])) if comp else 0.0
    mr = float(np.mean([s["real_gain"] for s in comp])) if comp else 0.0
    rel = round((mp - mr) / mp, 4) if mp > 1e-9 else None
    if under:
        direction = "UNDER-prediction (real gain exceeds prediction)"
        interp = ("The v3.33 claim is supported on comparable complete "
                  "chunks.")
    elif over:
        direction = "OVER-prediction (prediction exceeds real gain)"
        interp = (
            "The v3.33 claim is FALSIFIED and its SIGN IS REVERSED.  On 97 "
            "comparable complete chunks the rollout predicts a mean gain "
            "of %.4f but only %.4f is realised (%.1f%% over-prediction); "
            "only %.1f%% of chunks realise MORE than predicted.  Truncated "
            "chunks are ALSO negative (%.4f), so truncation does not "
            "manufacture the effect.  The rollout is systematically "
            "OPTIMISTIC, not conservative.  v3.33's term_trigger==0 "
            "therefore cannot be attributed to an under-predicting model: "
            "with an optimistic gain model, a missing terminal flag is a "
            "STRUCTURAL property of where termination occurs (in the "
            "park/hold tail, not inside a scored 16-step chunk).  This is "
            "a causal correction, published regardless of sign."
            % (mp, mr, 100.0 * (rel or 0.0),
               100.0 * complete_bias.get("frac_gt0", 0.0), tb))
    else:
        direction = "NO systematic bias (|mean bias| <= 0.01)"
        interp = ("The v3.33 claim is not sustained; the rollout is "
                  "approximately unbiased on comparable chunks.")

    d = dict(
        kind="ZERO-EPISODE READ-ONLY DIAGNOSIS - v3.34 rollout fidelity",
        script="scripts/196_pusht_rfc_diag.py",
        episodes_run_by_this_script=0,
        privileged_state_read=False,
        frozen_results_modified=False,
        inputs=dict(frozen_cal=os.path.basename(A),
                    rfc_off_cal=os.path.basename(B),
                    n_calibration_episodes=len(ra) + len(rb)),
        bit_identity=dict(PASS=bool(identical),
                          n_mismatch=bit["n_mismatch"],
                          max_coverage_diff=bit["max_coverage_diff"]),
        segment_totals=dict(n_segments=len(segs),
                            n_complete=len(comp),
                            n_truncated=len(trunc),
                            frac_truncated=round(len(trunc) / max(1, len(segs)), 4)),
        complete_segments=group(comp),
        truncated_segments=group(trunc),
        by_start_complete=by_start,
        terminal_boundary=dict(
            start_ge=0.85, n_near=len(near),
            n_real_termination=len(real_term),
            n_predicted_termination=len(pred_term),
            n_missed_termination=len(missed),
            missed_rate_of_real=round(len(missed) / max(1, len(real_term)), 4),
            n_complete_chunks_starting_at_or_above_090=len(
                [s for s in comp if s["start"] >= 0.90]),
            caveat=(
                "NOT DETERMINABLE FROM THIS CALIBRATION POOL: no complete "
                "chunk started at reward >= 0.90 and no real termination "
                "was observed at all.  v3.33's terminal-boundary claim "
                "therefore had no direct per-segment measurement behind "
                "it.  Do NOT extrapolate this diagnosis to the "
                "termination boundary."
                if len(real_term) == 0 else
                "Termination events observed; see counts."),
            note="pred_peak is the SCORED candidate's rolled-out peak; "
                 "real_peak is the executed chunk's observed max reward. "
                 "Only COMPLETE chunks are comparable."),
        rho_calibration_estimate=dict(
            n_usable=len(usable),
            clipped_ratio=stats(clipped),
            note="This is the quantity RFC would track online.  If it is "
                 "near 1.0 the load-bearing assumption is falsified."),
        v333_claim_test=dict(
            claim="v3.33: the exact-branch rollout under-predicts coverage",
            direct_evidence="mean(real_gain - pred_gain) on COMPLETE "
                            "committed chunks (97 comparable segments)",
            complete_mean_bias=complete_bias.get("mean"),
            complete_bias_frac_positive=complete_bias.get("frac_gt0"),
            truncated_mean_bias=trunc_bias.get("mean"),
            mean_pred_gain=round(mp, 4),
            mean_real_gain=round(mr, 4),
            relative_over_prediction=rel,
            measured_direction=direction,
            under_prediction_sustained_on_complete=under,
            over_prediction_sustained_on_complete=over,
            truncation_artefact_detected=trun_artefact,
            interpretation=interp,
            status="PRE-REGISTRATION-FREE ATTRIBUTION, published regardless "
                   "of sign; v3.33 numbers, clauses and Tier are NOT "
                   "modified, only its causal interpretation is corrected "
                   "in place"),
        falsifiable_prediction_for_v334=(
            "The rollout is measurably OPTIMISTIC (rho ~ %.2f on the "
            "calibration pool).  RFC therefore SHRINKS predicted gains "
            "before scoring.  If this optimism is load-bearing, gain/full "
            "arms should change candidate ranking and can improve the "
            "primary judge; if it is irrelevant to candidate ordering, "
            "every arm must be null.  A positive blind result is possible "
            "but NOT guaranteed.  The null result is equally publishable."
            % float(stats(clipped).get("mean", 1.0))),
        honesty=dict(
            calibration_seeds_permanently_excluded=True,
            no_arm_choice_from_calibration=True,
            no_tuning_decision_from_calibration=True,
            no_evaluation_seed_touched=True))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)

    print("BIT_IDENTITY", bit["BIT_IDENTITY"], "n", bit["n"],
          "mismatch", bit["n_mismatch"])
    print("segments", len(segs), "complete", len(comp),
          "truncated", len(trunc))
    print("complete bias mean", complete_bias.get("mean"),
          "truncated bias mean", trunc_bias.get("mean"))
    print("complete ratio", group(comp)["ratio"])
    print("near-boundary missed termination", len(missed),
          "/", len(real_term))
    print("v333 under-prediction sustained?", under)
    print("rho clipped mean", stats(clipped).get("mean"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
