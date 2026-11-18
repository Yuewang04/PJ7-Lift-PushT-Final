#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1257c -- ZERO-EPISODE READ-ONLY probe of frozen verdict facts.

Collects the exact verdict strings and the v3.90 descriptive numbers so the
M1 protocol report contains NO invented or over-generalised claim.
NO episode, NO statistic computed, NO file modified.
"""
import glob
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"

KEYS = ("verdict", "kind", "decision", "conclusion", "tier", "verdict_code",
        "primary_verdict", "adjudication", "outcome")

print("==== verdict strings per round ====")
for v in range(376, 394):
    d = os.path.join(ROOT, "results", "v%d" % v)
    fs = sorted(glob.glob(os.path.join(d, "*verdict*.json")))
    for p in fs:
        o = json.load(open(p, encoding="utf-8"))
        vals = []
        for k in KEYS:
            if isinstance(o.get(k), str):
                vals.append("%s=%s" % (k, o[k]))
        # any all-caps status-like string anywhere at top level
        for k, val in o.items():
            if k in KEYS:
                continue
            if isinstance(val, str) and 4 < len(val) < 80 and val.upper() == val \
                    and ("REPLICATION" in val or "ABSENT" in val or "CONFIRM" in val
                         or "INCONCLUSIVE" in val or "TIER" in val):
                vals.append("%s=%s" % (k, val))
        print("  v3.%d %-36s %s" % (v - 300, os.path.basename(p), " | ".join(vals) or "(no status string)"))

print("\n==== v3.90 secondary DESCRIPTIVE numbers ====")
o = json.load(open(os.path.join(ROOT, "results", "v390", "v390_blind_verdict.json"),
                   encoding="utf-8"))
sec = o.get("secondary_DESCRIPTIVE_ONLY", {})
print(json.dumps(sec, ensure_ascii=False, indent=2)[:5000])
print("\ntop-level no_tier_decision =", o.get("no_tier_decision"),
      "| no_tier1_nomination =", o.get("no_tier1_nomination"),
      "| verdict =", o.get("verdict"))

print("\n==== v3.89 verdict: is the identifiability caveat disclosed? ====")
o89 = json.load(open(os.path.join(ROOT, "results", "v389", "v389_blind_verdict.json"),
                     encoding="utf-8"))
print("top-level keys:", sorted(o89.keys()))
for k in ("verdict", "kind", "caveats", "disclosure", "notes", "interpretation",
          "reason", "limitations"):
    if k in o89:
        print("  %s = %s" % (k, str(o89[k])[:600]))
