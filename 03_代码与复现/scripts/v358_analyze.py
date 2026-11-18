#!/usr/bin/env python
"""v3.58 analysis helpers. ZERO episodes. Frozen formulas from v3.52-v3.55.

The McNemar / delta-CI / paired implementations are byte-for-byte the same
logic as v355_analyze.py; only the shard prefix changes. No statistic in
this file was chosen, relaxed or re-derived after any blind result.
"""
import os
import json
import glob
import math
import re
import hashlib

D = "06_pusht"
ALPHA = 0.05
SHARD_RE = re.compile(r"v358_(H|DEV|B1|B2)_(OFF510|ON)_s([0-9]+)\.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def shard_files():
    return sorted(f for f in glob.glob(os.path.join(D, "v358_*.json"))
                  if SHARD_RE.fullmatch(os.path.basename(f)))


def load_shards(pattern):
    fs = sorted(glob.glob(pattern))
    fs = [f for f in fs if SHARD_RE.fullmatch(os.path.basename(f))]
    if not fs:
        raise SystemExit("no shards for " + pattern)
    rows = []
    for f in fs:
        rows.extend(json.load(open(f, encoding="utf-8"))["rows"])
    rows.sort(key=lambda r: int(r["seed"]))
    return rows, fs


def arm(tag, pool):
    return load_shards(os.path.join(D, "v358_%s_%s_s*.json" % (pool, tag)))[0]


def mcnemar_exact(g, l):
    n = g + l
    if n == 0:
        return 1.0
    k = min(g, l)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / float(2 ** n)
    return float(min(1.0, 2.0 * tail))


def delta_ci(g, l, N, alpha=ALPHA):
    from scipy.stats import beta
    n = g + l
    if n == 0:
        return [0.0, 0.0]
    lo = float(beta.ppf(alpha / 2, g, l + 1)) if g > 0 else 0.0
    hi = float(beta.ppf(1 - alpha / 2, g + 1, l)) if l > 0 else 1.0
    return [(2 * lo - 1) * n / N, (2 * hi - 1) * n / N]


def paired(off, on, tag):
    assert len(off) == len(on)
    by = set()
    for a, b in zip(off, on):
        sd = int(a["seed"])
        if sd in by or sd != int(b["seed"]):
            raise SystemExit("seed mismatch / duplicate %d" % sd)
        by.add(sd)
    off_rows = sorted(off, key=lambda r: int(r["seed"]))
    on_rows = sorted(on, key=lambda r: int(r["seed"]))
    assert [r["seed"] for r in off_rows] == [r["seed"] for r in on_rows]
    g = sum(1 for a, b in zip(off_rows, on_rows)
            if (not bool(a["success"])) and bool(b["success"]))
    l = sum(1 for a, b in zip(off_rows, on_rows)
            if bool(a["success"]) and (not bool(b["success"])))
    N = len(off_rows)
    os_ = sum(bool(r["success"]) for r in off_rows)
    ns_ = sum(bool(r["success"]) for r in on_rows)
    changed = sum(1 for a, b in zip(off_rows, on_rows)
                  if a.get("cov_curve") != b.get("cov_curve"))
    return dict(tag=tag, N=N, off_success=os_, on_success=ns_,
                off_rate=os_ / N, on_rate=ns_ / N,
                gained=g, lost=l, delta=(g - l) / N,
                mcnemar_exact_two_sided_p=mcnemar_exact(g, l),
                delta_ci_95=delta_ci(g, l, N),
                n_discordant=g + l, policy_changed_pairs=changed,
                per_pool={})


def dump(obj, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True)
