#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""383 - CAL / DEV descriptive statistics. ZERO new episodes.

CAL is PERMANENTLY EXCLUDED from the effect. DEV is DESCRIPTIVE ONLY and is
NOT a stopping rule: the pre-registered blind test MUST run regardless of
these numbers. No outcome direction is used as a gate anywhere.
"""
import os
import json

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v347_dev_descriptive.json")


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def paired(off, on, label):
    a = J(off)
    b = J(on)
    ra = {int(r["seed"]): bool(r["success"]) for r in a["rows"]}
    rb = {int(r["seed"]): bool(r["success"]) for r in b["rows"]}
    assert sorted(ra) == sorted(rb), (label, "seed mismatch")
    assert len(ra) == 40, (label, "row count", len(ra))
    g = sum(1 for s in ra if rb[s] and not ra[s])
    l = sum(1 for s in ra if ra[s] and not rb[s])
    no = sum(ra.values())
    nn = sum(rb.values())
    return dict(label=label, n=len(ra), off_success=no, on_success=nn,
                off_rate=round(no / len(ra), 4),
                on_rate=round(nn / len(ra), 4),
                gained=g, lost=l, net=g - l,
                delta=round((g - l) / len(ra), 4))


pools = [
    paired("v347_CAL_OFF.json", "v347_CAL_ON.json", "CAL"),
    paired("v347_D1_OFF.json", "v347_D1_ON.json", "D1"),
    paired("v347_D2_OFF.json", "v347_D2_ON.json", "D2"),
]

res = dict(
    version="v3.47", kind="CAL_DEV_DESCRIPTIVE_ONLY",
    episodes_run=0, episodes_run_by_this_script=0,
    script="scripts/383_v347_dev_descriptive.py",
    pools=pools,
    cal_permanently_excluded=True,
    cal_merged_into_main_effect=False,
    dev_is_descriptive_only=True,
    dev_used_as_stopping_rule=False,
    outcome_direction_used_as_gate=False,
    blind_test_must_run=True,
    honesty_commitments=[
        "CAL outcomes are reported once and PERMANENTLY EXCLUDED",
        "DEV outcomes are descriptive and are NOT a stopping rule",
        "no parameter, criterion, Tier, seed pool or statistic was changed "
        "in response to these numbers",
        "the unique blind test runs on B1+B2 exactly once",
    ],
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

print("=== V347 CAL / DEV DESCRIPTIVE (ZERO NEW EPISODES) ===")
for p in pools:
    print("  %-4s OFF %2d/%d -> ON %2d/%d | gained %2d lost %2d net %+d "
          "delta %+.4f" %
          (p["label"], p["off_success"], p["n"], p["on_success"], p["n"],
           p["gained"], p["lost"], p["net"], p["delta"]))
print("CAL permanently excluded | DEV descriptive ONLY | "
      "outcome direction used as gate: False")
print("DEV is NOT a gate; blind test MUST run.")
