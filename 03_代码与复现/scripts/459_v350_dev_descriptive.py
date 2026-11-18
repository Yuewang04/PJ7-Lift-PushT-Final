#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.50 descriptive CAL/D1/D2 summary. ZERO new episodes (read-only shards).

CAL is PERMANENTLY EXCLUDED. D1/D2 are DESCRIPTIVE ONLY, NOT a stopping rule,
NOT a gate, NOT merged into the primary effect. The unique blind test MUST run.
"""
import os
import json
import glob
import datetime

P = "06_pusht/"
OUT = os.path.join(P, "v350_dev_descriptive.json")

pools = {}
for pool in ("CAL", "D1", "D2"):
    rows = {}
    for arm in ("OFF", "ON"):
        fs = sorted(glob.glob(os.path.join(
            P, "v350_%s_%s_s*.json" % (pool, arm))))
        assert len(fs) == 4, (pool, arm, len(fs))
        rs = []
        for f in fs:
            rs.extend(json.load(open(f, encoding="utf-8"))["rows"])
        rs.sort(key=lambda r: r["seed"])
        assert len(rs) == 40, (pool, arm, len(rs))
        rows[arm] = rs
    off, on = rows["OFF"], rows["ON"]
    assert [r["seed"] for r in off] == [r["seed"] for r in on]
    g = sum(1 for a, b in zip(off, on) if not a["success"] and b["success"])
    l = sum(1 for a, b in zip(off, on) if a["success"] and not b["success"])
    noff = sum(r["success"] for r in off)
    non = sum(r["success"] for r in on)
    pools[pool] = dict(
        n=40, off_success=noff, on_success=non,
        gained=g, lost=l, net=g - l, delta=round((g - l) / 40.0, 4),
        status=("PERMANENTLY EXCLUDED" if pool == "CAL"
                else "DESCRIPTIVE ONLY; NOT a gate"),
        cal_permanently_excluded=(pool == "CAL"))

doc = dict(
    certificate="V350 DEV DESCRIPTIVE (READ-ONLY, ZERO NEW EPISODES)",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    episodes_run=0, episodes_run_by_this_script=0,
    pools=pools,
    cal_permanently_excluded=True,
    dev_is_not_a_gate=True,
    dev_not_merged_into_primary_effect=True,
    blind_test_must_run=True,
    honest_boundary=(
        "DEV deltas are descriptive only. No DEV outcome may tune a "
        "constant, add a seed, change a criterion or Tier, or substitute "
        "for the unique pre-registered blind test."))
json.dump(doc, open(OUT, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, sort_keys=True)

for pool in ("CAL", "D1", "D2"):
    q = pools[pool]
    print("%-4s OFF %d/40 -> ON %d/40 | gained %d lost %d net %+d "
          "delta %+.4f | %s"
          % (pool, q["off_success"], q["on_success"], q["gained"],
             q["lost"], q["net"], q["delta"], q["status"]))
print("CAL PERMANENTLY EXCLUDED; D1/D2 descriptive ONLY")
print("DEV is NOT a gate; the unique blind test MUST run.")
print("episodes_run 0")
