#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.26 UBS verdict -- ZERO additional episodes, pure read-only裁决.

Applies the decision rule that was frozen in v326_probe_spec.json BEFORE
any UBS episode.  Also verifies the OFF arm is bit-identical, seed by
seed, to the two ALREADY FROZEN LBX results; if not, that is reported as
a real interface discrepancy rather than quietly ignored.
"""
import os
import json
import math
import hashlib
import datetime

import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
ARMS = ["OFF", "GATE", "GATE_STALL", "FIX_B3"]
POOLS = ["CAL", "GEN"]
CANDIDATES = ["GATE", "GATE_STALL"]


def J(p):
    with open(os.path.join(PDIR, p), encoding="utf-8") as fh:
        return json.load(fh)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def wilson(k, n, z=1.959963984540054):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def mcnemar_exact(a_only, b_only):
    n = a_only + b_only
    if n == 0:
        return dict(a_only=0, b_only=0, p_exact_two_sided=1.0)
    k = min(a_only, b_only)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2.0 ** n)
    return dict(a_only=a_only, b_only=b_only,
                p_exact_two_sided=round(min(1.0, 2.0 * tail), 6))


def paired_bootstrap(a, b, n_boot=10000, seed=26001107):
    a = np.asarray(a, np.float64)
    b = np.asarray(b, np.float64)
    d = a - b
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n_boot, len(d)))
    means = d[idx].mean(axis=1)
    p_two = min(1.0, 2.0 * min(float((means <= 0).mean()),
                               float((means >= 0).mean())))
    return dict(delta=round(float(d.mean()), 4),
                ci95=[round(float(x), 4) for x in
                      np.percentile(means, [2.5, 97.5])],
                p_bootstrap=round(p_two, 4),
                n_boot=n_boot)


def bits(rows):
    return {int(r["seed"]): int(bool(r["success"])) for r in rows}


def main():
    spec_path = os.path.join(PDIR, "v326_probe_spec.json")
    spec = J("v326_probe_spec.json")
    probes = {}
    for p in POOLS:
        for a in ARMS:
            probes[(p, a)] = J("v326_probe_%s_%s.json" % (p, a))

    # --- pre-registration order check -----------------------------------
    spec_mtime = os.path.getmtime(spec_path)
    probe_mtimes = {k: os.path.getmtime(
        os.path.join(PDIR, "v326_probe_%s_%s.json" % k))
        for k in probes}
    order_ok = all(spec_mtime < m for m in probe_mtimes.values())

    # --- OFF arm bit-identity against frozen history --------------------
    frozen = {
        "CAL": ("v321_dev_formal.json", "LBX_FULL"),
        "GEN": ("v324_probe_formal.json", "LBX_FROZEN_GEN"),
    }
    identity = {}
    for p in POOLS:
        f, cond = frozen[p]
        old = bits(J(f)["conditions"][cond]["rows"])
        new = bits(probes[(p, "OFF")]["rows"])
        common = sorted(set(old) & set(new))
        mismatch = [s for s in common if old[s] != new[s]]
        identity[p] = dict(frozen_file=f, frozen_condition=cond,
                           n_common=len(common), n_seed_mismatch=len(mismatch),
                           mismatched_seeds=mismatch,
                           bit_identical=(len(common) == 40 and
                                          len(mismatch) == 0))

    # --- per-pool summaries ---------------------------------------------
    summary = {}
    for p in POOLS:
        summary[p] = {}
        for a in ARMS:
            d = probes[(p, a)]
            rows = d["rows"]
            k = sum(int(r["success"]) for r in rows)
            summary[p][a] = dict(
                n=d["n"], n_success=k, success_rate=round(k / d["n"], 4),
                wilson95=wilson(k, d["n"]),
                mean_max_reward=d["mean_max_reward"],
                n_reached_090=d["n_reached_090"],
                mean_ubs_B=round(float(np.mean(
                    [r["ubs_mean_B"] for r in rows
                     if r.get("ubs_mean_B") is not None])), 4)
                if any(r.get("ubs_mean_B") is not None
                       for r in rows) else None)

    # --- per-candidate contrasts ----------------------------------------
    contrasts = {}
    for a in CANDIDATES + ["FIX_B3"]:
        gained, lost = [], []
        for p in POOLS:
            o = bits(probes[(p, "OFF")]["rows"])
            n = bits(probes[(p, a)]["rows"])
            for s in sorted(set(o) & set(n)):
                if n[s] and not o[s]:
                    gained.append(s)
                if o[s] and not n[s]:
                    lost.append(s)
        pooled_a, pooled_o = [], []
        for p in POOLS:
            o = bits(probes[(p, "OFF")]["rows"])
            n = bits(probes[(p, a)]["rows"])
            for s in sorted(set(o) & set(n)):
                pooled_a.append(n[s])
                pooled_o.append(o[s])
        mc = mcnemar_exact(len(gained), len(lost))
        bs = paired_bootstrap(pooled_a, pooled_o)
        rule = spec["decision_rule"]["promising_iff"]
        cond = [
            summary["CAL"][a]["n_success"] >= summary["CAL"]["OFF"]["n_success"],
            summary["GEN"][a]["n_success"] >= summary["GEN"]["OFF"]["n_success"],
            (summary["CAL"][a]["n_success"] +
             summary["GEN"][a]["n_success"]) >
            (summary["CAL"]["OFF"]["n_success"] +
             summary["GEN"]["OFF"]["n_success"]),
            len(gained) - len(lost) >= 0,
        ]
        contrasts[a] = dict(
            gained_seeds=sorted(gained), lost_seeds=sorted(lost),
            n_gained=len(gained), n_lost=len(lost),
            net=len(gained) - len(lost),
            mcnemar=mc, paired_bootstrap=bs,
            rule_clauses=rule, rule_pass=cond,
            all_clauses_pass=all(cond),
            evaluated_as_candidate=(a in CANDIDATES),
        )

    promising = [a for a in CANDIDATES
                 if contrasts[a]["all_clauses_pass"]]
    verdict = ("DEV-ONLY PROMISING (not a confirmation, Tier 1 unchanged)"
               if promising else
               "TIER-3 NEGATIVE: uncertainty-gated planning budget does "
               "not improve the frozen LBX policy on two DEV pools; "
               "hypothesis FALSIFIED under the pre-frozen rule")

    out = dict(
        version="v3.26", script="scripts/134_pusht_ubs_verdict.py",
        kind="ZERO-EPISODE READ-ONLY VERDICT", episode_count=0,
        spec_file="06_pusht/v326_probe_spec.json",
        spec_sha256=sha(spec_path),
        spec_mtime=datetime.datetime.fromtimestamp(
            spec_mtime).isoformat(timespec="seconds"),
        preregistration_order_verified=order_ok,
        earliest_probe_mtime=datetime.datetime.fromtimestamp(
            min(probe_mtimes.values())).isoformat(timespec="seconds"),
        off_arm_bit_identity=identity,
        per_pool=summary,
        contrasts=contrasts,
        candidate_arms=CANDIDATES,
        promising_arms=promising,
        verdict=verdict,
        boundary=dict(
            tier1_unchanged=True,
            seventh_block_not_consumed_or_reopened=True,
            seventh_frozen_success=spec["honesty"]["seventh_frozen_success"],
            seventh_ocvc_success=spec["honesty"]["seventh_ocvc_success"],
            no_new_confirmation_block=True,
            dev_pools_reused=True,
            controls=["FIX_B3"],
            if_promising=spec["decision_rule"]["if_promising"],
            historical_results_not_modified=True,
        ),
    )
    path = os.path.join(PDIR, "v326_ubs_verdict.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("wrote", path)
    print("order_ok", order_ok)
    print("OFF identity", {p: identity[p]["bit_identical"] for p in POOLS})
    for p in POOLS:
        print(p, {a: "%d/%d" % (summary[p][a]["n_success"],
                                summary[p][a]["n"])
                  for a in ARMS})
    for a in CANDIDATES + ["FIX_B3"]:
        c = contrasts[a]
        print("%-11s gained=%d lost=%d net=%+d clauses=%s p=%.4f ci=%s" %
              (a, c["n_gained"], c["n_lost"], c["net"],
               c["rule_pass"], c["mcnemar"]["p_exact_two_sided"],
               c["paired_bootstrap"]["ci95"]))
    print("VERDICT", verdict)


if __name__ == "__main__":
    main()
