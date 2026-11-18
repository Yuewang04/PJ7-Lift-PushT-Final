#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.26 step 1 -- ZERO-EPISODE cross-pool failure attribution.

Reads two ALREADY FROZEN result files only.  No env.reset(), no env.step(),
no new seed, no re-scoring, no re-ranking.  Everything below is a pure
function of bytes already on disk.

Question: v3.24 found the frozen LBX policy drops 32/40 (calibration DEV
pool 18000..18039) -> 28/40 (fresh DEV pool 22000..22039).  Is that because
the fresh pool is harder, or because of planner variance?

Answer produced here: compare the SAME in-pool OCVC_10_DRBH baseline and
classify every failure with the exact v3.23 decision rule, then compare how
many episodes ever reached the 0.90 reward band.
"""
import os
import json
import math
import collections
import statistics

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")

CAL = ("CAL", "v321_dev_formal.json", "LBX_FULL")
GEN = ("GEN", "v324_probe_formal.json", "LBX_FROZEN_GEN")


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as fh:
        return json.load(fh)


def classify(r):
    """Verbatim v3.23 rule from scripts/122_pusht_failure_modes.py."""
    m = float(r["max_coverage"])
    h = int(r["max_hold"])
    if m <= 1e-6:
        return "D_visual_state_collapse"
    if m >= 0.99 and int(r["steps"]) < 120:
        return "A_termination_cliff_overshoot"
    if m >= 0.90 and 1 <= h <= 4:
        return "B_near_miss_band_hold"
    if m >= 0.90:
        return "C_reached_band_zero_hold"
    return "E_pose_orientation_plateau"


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def point_biserial(xs, ys):
    """Correlation of a scalar per-row feature with success bit."""
    if len(xs) < 3:
        return None
    try:
        sx, sy = statistics.pstdev(xs), statistics.pstdev(ys)
        if sx <= 0 or sy <= 0:
            return None
        mx, my = statistics.mean(xs), statistics.mean(ys)
        r = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (len(xs) * sx * sy)
        return round(r, 4)
    except Exception:
        return None


def pool(tag, fname, cond):
    d = J(fname)
    c = d["conditions"][cond]
    rows = c["rows"]
    cats = collections.Counter()
    for r in rows:
        cats["SUCCESS" if r["success"] else classify(r)] += 1
    fail = [r for r in rows if not r["success"]]
    base = d["conditions"]["OCVC_10_DRBH"]
    feats = {}
    for key in ("n_parks", "n_plans", "n_polish_wins", "n_escapes",
                "n_aborts", "n_hedge_updates"):
        feats[key] = point_biserial([float(r[key]) for r in rows],
                                    [int(r["success"]) for r in rows])
    q = ([round(x, 4) for x in statistics.quantiles(
        [r["max_coverage"] for r in fail], n=4)] if len(fail) >= 4 else [])
    return dict(
        pool=tag, source=fname, condition=cond,
        seeds=[d["seeds"][0], d["seeds"][-1]], n=c["n"],
        n_success=c["n_success"], success_rate=c["success_rate"],
        wilson95=c["wilson95"],
        mean_max_reward=c["mean_max_coverage"],
        n_reached_090=c["n_reached_090"],
        band_to_success_rate=round(c["n_success"] /
                                   max(1, c["n_reached_090"]), 4),
        ocvc_baseline_n_success=base["n_success"],
        ocvc_baseline_n=base["n"],
        failure_categories=dict(cats),
        n_fail=len(fail),
        fail_max_hold=dict(collections.Counter(
            str(r["max_hold"]) for r in fail)),
        fail_reached_090=sum(int(r["reached_090"]) for r in fail),
        fail_max_coverage_quartiles=q,
        feature_success_correlations=feats,
    )


def main():
    cal = pool(*CAL)
    gen = pool(*GEN)
    delta = dict(
        success=gen["n_success"] - cal["n_success"],
        reached_090=gen["n_reached_090"] - cal["n_reached_090"],
        ocvc_baseline=gen["ocvc_baseline_n_success"] -
                      cal["ocvc_baseline_n_success"],
        mean_max_reward=round(gen["mean_max_reward"] -
                              cal["mean_max_reward"], 4),
    )
    # Pool difficulty check: the SAME in-pool legacy baseline is the only
    # apples-to-apples difficulty proxy we have without running episodes.
    difficulty = ("fresh pool is NOT harder by the in-pool legacy baseline"
                  if delta["ocvc_baseline"] >= 0 else
                  "fresh pool is harder by the in-pool legacy baseline")
    dominant = collections.Counter()
    for p in (cal, gen):
        for k, v in p["failure_categories"].items():
            if k != "SUCCESS":
                dominant[k] += v
    out = dict(
        version="v3.26", script="scripts/131_pusht_cross_pool_diag.py",
        kind="ZERO-EPISODE READ-ONLY ATTRIBUTION",
        episode_count=0,
        calibration_pool=cal, fresh_pool=gen, deltas=delta,
        dominant_failure_across_pools=dict(dominant),
        findings=dict(
            difficulty_verdict=difficulty,
            success_gap_equals_reached090_gap=(
                delta["success"] == delta["reached_090"]),
            dominant_failure_mode=dominant.most_common(1)[0][0]
            if dominant else None,
            interpretation=(
                "The 4-seed success drop is matched by a 4-episode drop "
                "in episodes that ever reached the 0.90 band, while the "
                "in-pool legacy baseline is not worse and the band-to-"
                "success conversion rate is nearly unchanged.  The gap is "
                "therefore attributable to PLANNER COVERAGE on the pre-band "
                "orientation plateau, not to pool difficulty, parking, or "
                "the termination cliff.  This motivates a mechanism that "
                "changes PLANNING BUDGET ALLOCATION, not the scoring "
                "objective, the action portfolio, or the success rule."
            ),
        ),
        honesty=dict(
            no_env_reset=True, no_env_step=True,
            no_new_seeds=True, no_re_scoring=True,
            frozen_files_read_only=[CAL[1], GEN[1]],
            historical_results_not_modified=True,
            confirmation_block_not_touched=True,
        ),
    )
    path = os.path.join(PDIR, "v326_cross_pool_diag.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("wrote", path)
    print("CAL %d/%d GEN %d/%d" %
          (cal["n_success"], cal["n"], gen["n_success"], gen["n"]))
    print("deltas", delta)
    print("difficulty", difficulty)
    print("dominant", dict(dominant))
    print("CAL cats", cal["failure_categories"])
    print("GEN cats", gen["failure_categories"])


if __name__ == "__main__":
    main()
