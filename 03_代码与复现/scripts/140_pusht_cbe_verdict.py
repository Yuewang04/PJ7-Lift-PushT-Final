#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.27 CBE: ZERO-EPISODE read-only verdict from the frozen spec + probes.

Executes no env.reset / env.step.  Everything is recomputed from the eight
probe JSON files and the two already-frozen formal JSON files.
"""
import os
import json
import glob
import math
import datetime
import hashlib
import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
ARMS = ["OFF", "N2_24", "N2_36", "N2_ALL"]
CANDIDATES = ["N2_24", "N2_36", "N2_ALL"]
POOLS = ["CAL", "GEN"]
BOOT_SEED = 20261107
BOOT_N = 10000


def jload(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(65536), b""):
            h.update(blk)
    return h.hexdigest()


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def mcnemar_exact(a, b):
    """Two-sided exact binomial on discordant pairs."""
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2.0 ** n)
    return float(min(1.0, 2.0 * tail))


def paired_bootstrap(off, cand):
    rng = np.random.default_rng(BOOT_SEED)
    a = np.asarray(off, np.float64)
    b = np.asarray(cand, np.float64)
    n = len(a)
    idx = rng.integers(0, n, size=(BOOT_N, n))
    deltas = b[idx].mean(axis=1) - a[idx].mean(axis=1)
    return dict(delta=round(float(b.mean() - a.mean()), 4),
                ci95=[round(float(np.quantile(deltas, 0.025)), 4),
                      round(float(np.quantile(deltas, 0.975)), 4)],
                p_two_side_fraction_below_zero=round(
                    float((deltas <= 0).mean()), 4))


def bits(probe):
    """Per-seed success bits in the probe's own seed order."""
    return [bool(r["success"]) for r in probe["rows"]]


def main():
    spec = jload(os.path.join(PDIR, "v327_probe_spec.json"))
    spec_path = os.path.join(PDIR, "v327_probe_spec.json")
    spec_mtime = os.path.getmtime(spec_path)

    probes = {}
    for pool in POOLS:
        for arm in ARMS:
            p = os.path.join(PDIR, "v327_probe_%s_%s.json" % (pool, arm))
            probes[(pool, arm)] = (p, jload(p))

    earliest_probe_mtime = min(os.path.getmtime(p) for p, _ in probes.values())
    prereg_order_ok = spec_mtime < earliest_probe_mtime

    # ---- OFF validity: bit identity with the two FROZEN formal results ----
    frozen = {
        "CAL": ("v321_dev_formal.json", "LBX_FULL"),
        "GEN": ("v324_probe_formal.json", "LBX_FROZEN_GEN"),
    }
    off_identity = {}
    for pool, (fn, cond) in frozen.items():
        fd = jload(os.path.join(PDIR, fn))
        fbits = [bool(r["success"])
                 for r in fd["conditions"][cond]["rows"]]
        pbits = bits(probes[(pool, "OFF")][1])
        off_identity[pool] = dict(
            frozen_file=fn, frozen_condition=cond,
            n_frozen=len(fbits), n_probe=len(pbits),
            bit_identical=(fbits == pbits),
            n_mismatch=sum(x != y for x, y in zip(fbits, pbits)))

    # ---- per-pool / per-arm summary ----
    per_pool = {}
    for pool in POOLS:
        rec = {}
        for arm in ARMS:
            d = probes[(pool, arm)][1]
            rec[arm] = dict(
                n=d["n"], n_success=d["n_success"],
                success_rate=round(d["success_rate"], 4),
                wilson95=wilson(d["n_success"], d["n"]),
                mean_max_reward=d["mean_max_reward"],
                n_reached_090=d["n_reached_090"])
        per_pool[pool] = rec

    # ---- contrasts vs OFF, paired per seed ----
    off_bits_pool = {p: bits(probes[(p, "OFF")][1]) for p in POOLS}
    contrasts = {}
    for arm in CANDIDATES:
        gained, lost = [], []
        for pool in POOLS:
            cb = bits(probes[(pool, arm)][1])
            ob = off_bits_pool[pool]
            assert len(cb) == len(ob) == 40
            seeds = (list(range(18000, 18040)) if pool == "CAL"
                     else list(range(22000, 22040)))
            for sd, o, c in zip(seeds, ob, cb):
                if c and not o:
                    gained.append(int(sd))
                if o and not c:
                    lost.append(int(sd))
        a, b = len(gained), len(lost)
        pooled_off = (per_pool["CAL"]["OFF"]["n_success"] +
                      per_pool["GEN"]["OFF"]["n_success"])
        pooled_cand = (per_pool["CAL"][arm]["n_success"] +
                       per_pool["GEN"][arm]["n_success"])
        # Thresholds come FROM THE FROZEN SPEC, never from the observed data.
        off_ref = {p: int(spec["pools"][p]["frozen_off_success"])
                   for p in POOLS}
        boot = paired_bootstrap(
            off_bits_pool["CAL"] + off_bits_pool["GEN"],
            bits(probes[("CAL", arm)][1]) + bits(probes[("GEN", arm)][1]))
        clauses = {
            "C1_pooled_ge_off_plus_4": (
                pooled_cand >= off_ref["CAL"] + off_ref["GEN"] + 4),
            "C2_both_pools_not_worse": (
                per_pool["CAL"][arm]["n_success"] >= off_ref["CAL"] and
                per_pool["GEN"][arm]["n_success"] >= off_ref["GEN"]),
            "C3_gained_minus_lost_ge_4": (a - b) >= 4,
            "C4_mcnemar_and_bootstrap": (
                mcnemar_exact(a, b) < 0.05 and boot["ci95"][0] > 0),
        }
        contrasts[arm] = dict(
            gained_seeds=sorted(gained), lost_seeds=sorted(lost),
            gained=a, lost=b, net=a - b,
            pooled_off_success=pooled_off, pooled_success=pooled_cand,
            pooled_delta=pooled_cand - pooled_off,
            mcnemar_exact_pooled_descriptive=round(mcnemar_exact(a, b), 6),
            per_pool_mcnemar={
                p: round(mcnemar_exact(
                    sum(1 for x, y in zip(bits(probes[(p, arm)][1]),
                                          off_bits_pool[p]) if x and not y),
                    sum(1 for x, y in zip(bits(probes[(p, arm)][1]),
                                          off_bits_pool[p]) if y and not x)),
                    6) for p in POOLS},
            paired_bootstrap_pooled_descriptive=boot,
            clauses=clauses,
            all_four=all(clauses.values()))

    promising = [a for a in CANDIDATES if contrasts[a]["all_four"]]
    all_off_identical = all(v["bit_identical"] for v in off_identity.values())
    if not all_off_identical or not prereg_order_ok:
        verdict = ("INVALID: OFF bit-identity or pre-registration order "
                   "failed; no claim is made")
    elif promising:
        verdict = ("DEV-ONLY PROMISING (NOT confirmatory): coverage arm(s) "
                   "%s satisfy all four pre-frozen clauses; this does NOT "
                   "alter Tier 1 and is NOT a confirmation result" % promising)
    else:
        verdict = ("TIER-3 NEGATIVE: widening second-layer primitive coverage "
                   "does not improve the frozen LBX policy on two DEV pools; "
                   "the coverage hypothesis is FALSIFIED under the "
                   "pre-frozen rule")

    out = dict(
        version="v3.27", script="scripts/140_pusht_cbe_verdict.py",
        kind="ZERO-EPISODE READ-ONLY VERDICT", episode_count=0,
        created_at=datetime.datetime.now().isoformat(),
        spec_file="06_pusht/v327_probe_spec.json",
        spec_sha256=sha256(spec_path),
        spec_mtime=datetime.datetime.fromtimestamp(
            spec_mtime).isoformat(),
        earliest_probe_mtime=datetime.datetime.fromtimestamp(
            earliest_probe_mtime).isoformat(),
        preregistration_order_verified=prereg_order_ok,
        off_arm_bit_identity=off_identity,
        per_pool=per_pool, contrasts=contrasts,
        candidate_arms=CANDIDATES, promising_arms=promising,
        verdict=verdict,
        boundary=dict(
            tier1_unchanged=True,
            seventh_block_not_consumed_or_reopened=True,
            seventh_frozen_success=17, seventh_ocvc_success=7,
            no_new_confirmation_block=True,
            dev_pools_reused=True,
            success_rule_changed=False,
            historical_results_not_modified=True,
            promising_is_not_confirmatory=True,
            pooled_statistics_are_descriptive_only=True,
            note=("C1-C4 were frozen before any v3.27 episode.  Pooled "
                  "McNemar/bootstrap are DESCRIPTIVE because the two DEV "
                  "pools are not a single randomized experiment; no "
                  "cross-pool causal inference is claimed.")))

    path = os.path.join(PDIR, "v327_cbe_verdict.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("VERDICT ->", path)
    print(" prereg order verified :", prereg_order_ok)
    print(" OFF bit identity      :",
          {k: v["bit_identical"] for k, v in off_identity.items()})
    for p in POOLS:
        print(" %s:" % p, {a: "%d/40" % per_pool[p][a]["n_success"]
                           for a in ARMS})
    for a in CANDIDATES:
        c = contrasts[a]
        print(" %-7s pooled %d/80 (off %d/80) gained %d lost %d net %+d  "
              "C1..C4 %s" % (a, c["pooled_success"], c["pooled_off_success"],
                             c["gained"], c["lost"], c["net"],
                             [c["clauses"][k] for k in sorted(c["clauses"])]))
    print(" promising arms        :", promising)
    print(" VERDICT               :", verdict)


if __name__ == "__main__":
    main()
