#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.48 CAL / D1 / D2 DESCRIPTIVE report.  ZERO new episodes.

CAL is PERMANENTLY EXCLUDED.  D1/D2 are DESCRIPTIVE ONLY.  None of these
numbers is a gate, a stopping rule, a tuning signal, or part of the primary
effect.  The unique blind test MUST still run.
"""
import os
import json
import glob
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v348_dev_descriptive.json")


def shards(pool, arm):
    fs = sorted(glob.glob(os.path.join(
        PDIR, "v348_%s_%s_s*.json" % (pool, arm))))
    rows = []
    for f in fs:
        d = json.load(open(f, encoding="utf-8"))
        rows.extend(d["rows"])
    rows.sort(key=lambda r: r["seed"])
    return rows, [os.path.basename(f) for f in fs]


def main():
    assert not os.path.isfile(OUT), "descriptive report already written"
    # Must be written BEFORE the blind test.
    assert not glob.glob(os.path.join(PDIR, "v348_B?_*.json")), (
        "descriptive report must precede the blind test")
    spec = json.load(open(os.path.join(PDIR,
                          "v348_clc_preregistration.json"), encoding="utf-8"))
    out = dict(
        certificate="v3.48 CAL / D1 / D2 descriptive (NOT a gate)",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0,
        episodes_run_by_this_script=0,
        written_before_blind=True,
        cal_status="PERMANENTLY EXCLUDED",
        dev_status="DESCRIPTIVE ONLY; never a stopping rule; never merged "
                   "into the primary effect",
        pools={},
        blind_test_must_run=True,
        honest_boundary=(
            "Descriptive deltas are NOT results of the primary effect.  "
            "Delta sign is NOT a verdict."))
    for pool in ("CAL", "D1", "D2"):
        off, fo = shards(pool, "OFF")
        on, fn = shards(pool, "ON")
        assert len(off) == len(on) == 40, (pool, len(off), len(on))
        assert [r["seed"] for r in off] == [r["seed"] for r in on]
        assert [r["seed"] for r in off] == spec["seed_pools"][pool]
        gained = sum(1 for a, b in zip(off, on)
                     if not a["success"] and b["success"])
        lost = sum(1 for a, b in zip(off, on)
                   if a["success"] and not b["success"])
        ns_off = sum(r["success"] for r in off)
        ns_on = sum(r["success"] for r in on)
        out["pools"][pool] = dict(
            n=40, off_success=ns_off, on_success=ns_on,
            gained=gained, lost=lost, net=gained - lost,
            delta=round((gained - lost) / 40.0, 4),
            off_files=fo, on_files=fn,
            used_as_gate=False, used_for_tuning=False,
            merged_into_primary_effect=False)
        print("%s OFF %d/40 -> ON %d/40 | gained %d lost %d net %+d "
              "delta %+.4f | DESCRIPTIVE ONLY"
              % (pool, ns_off, ns_on, gained, lost, gained - lost,
                 (gained - lost) / 40.0))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("CAL PERMANENTLY EXCLUDED; D1/D2 descriptive ONLY")
    print("DEV is NOT a gate; the unique blind test MUST run.")
    print("episodes_run 0 | ->", OUT)


if __name__ == "__main__":
    main()
