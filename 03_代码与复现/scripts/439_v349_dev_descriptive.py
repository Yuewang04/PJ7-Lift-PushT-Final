#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.49 descriptive pools.  ZERO new episodes (reads existing shard files).

CAL is PERMANENTLY EXCLUDED.  D1/D2 are DESCRIPTIVE ONLY: they are NOT a
gate, NOT a stopping rule, and are NEVER merged into the primary effect.
The unique blind test MUST still run regardless of these numbers.
"""
import os
import json
import glob
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v349_dev_descriptive.json")
SPEC = os.path.join(PDIR, "v349_ibc_preregistration.json")


def rows(pool, arm):
    fs = sorted(glob.glob(os.path.join(
        PDIR, "v349_%s_%s_s*.json" % (pool, arm))))
    assert len(fs) == 4, (pool, arm, "expected 4 shards", len(fs))
    out = []
    for f in fs:
        part = json.load(open(f, encoding="utf-8"))["rows"]
        assert len(part) == 10, (f, len(part))
        out.extend(part)
    out.sort(key=lambda r: r["seed"])
    assert len(out) == 40, (pool, arm, len(out))
    return out


def main():
    assert not os.path.isfile(OUT), "descriptive certificate already exists"
    spec = json.load(open(SPEC, encoding="utf-8"))
    assert spec["episodes_run"] == 0
    assert not glob.glob(os.path.join(PDIR, "v349_B?_*.json")), \
        "blind results must not exist yet"

    summary = {}
    for pool in ("CAL", "D1", "D2"):
        off, on = rows(pool, "OFF"), rows(pool, "ON")
        assert [r["seed"] for r in off] == spec["seed_pools"][pool]
        assert [r["seed"] for r in off] == [r["seed"] for r in on]
        assert all(r["ibc"]["enabled"] is False for r in off)
        assert all(r["ibc"]["enabled"] is True for r in on)
        g = sum(1 for a, b in zip(off, on)
                if not a["success"] and b["success"])
        l = sum(1 for a, b in zip(off, on)
                if a["success"] and not b["success"])
        so, sn = sum(r["success"] for r in off), sum(
            r["success"] for r in on)
        summary[pool] = dict(
            n=40, off_success=so, on_success=sn,
            gained=g, lost=l, net=g - l,
            delta=round((g - l) / 40.0, 4),
            note=("PERMANENTLY EXCLUDED" if pool == "CAL"
                  else "DESCRIPTIVE ONLY; NOT a gate"))

    doc = {
        "certificate": "v3.49 descriptive pools (CAL excluded, D1/D2 "
                       "descriptive only)",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "episodes_run_by_this_script": 0,
        "pools": summary,
        "cal_status": "PERMANENTLY EXCLUDED; never used for any purpose",
        "dev_status": (
            "D1/D2 are DESCRIPTIVE ONLY.  They are NOT a stopping rule, "
            "NOT a gate, NOT tuning data, and are NOT merged into the "
            "primary effect.  No constant, criterion, Tier or seed was "
            "changed after reading them."),
        "blind_test_must_run": True,
        "honest_boundary": (
            "Descriptive deltas are NOT results and NOT effect "
            "improvements.  Delta sign is NOT a verdict.  p<0.05 with "
            "Delta<0 is a significant WORSENING."),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 DESCRIPTIVE POOLS ===")
    for pool in ("CAL", "D1", "D2"):
        q = summary[pool]
        print("  %s OFF %d/40 -> ON %d/40 | gained %d lost %d net %+d "
              "delta %+.4f | %s"
              % (pool, q["off_success"], q["on_success"], q["gained"],
                 q["lost"], q["net"], q["delta"], q["note"]))
    print("CAL PERMANENTLY EXCLUDED; D1/D2 descriptive ONLY")
    print("DEV is NOT a gate; the unique blind test MUST run.")
    print("episodes_run 0 | ->", OUT)


if __name__ == "__main__":
    main()
