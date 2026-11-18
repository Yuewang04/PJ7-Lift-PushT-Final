#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""329 - v3.44 CAL/DEV DESCRIPTIVE statistics + OFF-path bit identity.

DELIBERATELY NOT A GATE.  Nothing here can stop the blind test.  The
rev1 pre-registration (325/325b) fixes the pipeline: the blind test runs
regardless of whether DEV looks good or bad.  This script also NEVER pools
CAL/DEV into the primary effect estimate.
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v344_tdb_preregistration.json")


def load(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def rows_of(d):
    return {int(r["seed"]): r for r in d["rows"]}


def paired(off, on):
    o, n = rows_of(off), rows_of(on)
    assert set(o) == set(n), "paired seeds differ"
    gained = sorted(s for s in o if not o[s]["success"] and n[s]["success"])
    lost = sorted(s for s in o if o[s]["success"] and not n[s]["success"])
    return dict(n=len(o),
                off=int(off["n_success"]), on=int(on["n_success"]),
                gained=gained, lost=lost,
                n_gained=len(gained), n_lost=len(lost),
                net=len(gained) - len(lost))


def main():
    spec = load("v344_tdb_preregistration.json")
    cal_off, cal_on = load("v344_cal_OFF.json"), load("v344_cal_ON.json")
    bit = load("v344_bit_identity.json")

    # ---- bit identity: derived runner WITHOUT --tdb vs frozen 110 ------
    bo, br = rows_of(cal_off), rows_of(bit)
    bit_seeds = sorted(br)
    identical, diffs = True, []
    for s in bit_seeds:
        if s not in bo:
            identical = False
            diffs.append("seed %d missing in frozen 110 CAL" % s)
            continue
        x, y = bo[s], br[s]
        for k in ("success", "steps", "max_coverage", "final_coverage",
                  "max_hold", "official_success", "reached_090",
                  "n_plans", "n_aborts", "n_parks", "n_escapes",
                  "n_polish_wins", "final_flip"):
            if x.get(k) != y.get(k):
                identical = False
                diffs.append("seed %d field %s: %r != %r" %
                             (s, k, x.get(k), y.get(k)))
        if list(x.get("cov_curve", [])) != list(y.get("cov_curve", [])):
            identical = False
            diffs.append("seed %d cov_curve differs" % s)
    bit_check = dict(
        version="V344 OFF-PATH BIT IDENTITY",
        n_probe_seeds=len(bit_seeds), probe_seeds=bit_seeds,
        derived_tdb_enabled=bit.get("tdb", {}).get("enabled"),
        identical=identical and bit.get("tdb", {}).get("enabled") is False,
        n_differences=len(diffs), differences=diffs[:20],
        note=("The derived runner with --tdb absent must reproduce frozen "
              "110 control behaviour bit-for-bit on every compared field, "
              "including the full reward curve. Only bookkeeping fields "
              "(version/script/tdb dict) may differ."))
    with open(os.path.join(PDIR, "v344_bit_identity_check.json"),
              "w", encoding="utf-8") as f:
        json.dump(bit_check, f, ensure_ascii=False, indent=2, sort_keys=True)

    # ---- descriptive (NOT an effect estimate, NOT a gate) --------------
    pools = {}
    for p in ("D1", "D2"):
        off = load("v344_%s_OFF.json" % p)
        on = load("v344_%s_ON.json" % p)
        pools[p] = paired(off, on)
        pools[p]["on_tdb"] = on.get("tdb")

    cal = paired(cal_off, cal_on)
    out = dict(
        version="V344 CAL/DEV DESCRIPTIVE (NOT a gate, NOT the effect)",
        script="scripts/329_v344_dev_descriptive.py",
        is_gate=False,
        can_stop_blind_test=False,
        pooled_into_primary_effect=False,
        cal_permanently_excluded=True,
        cal=cal,
        dev_pools=pools,
        dev_net_total=sum(pools[p]["net"] for p in pools),
        preregistration_file_sha256=hashlib.sha256(
            open(SPEC, "rb").read()).hexdigest(),
        note=("Per 325/325b (rev1 preregistration), the blind test is run "
              "exactly once WHATEVER these numbers are. This file exists for "
              "transparency and for the mechanism-activation check (C5), "
              "not for selection. Citation corrected from a v3.43 legacy "
              "cross-reference BEFORE the blind test; no number, criterion, "
              "Tier, seed or statistic was changed."))
    with open(os.path.join(PDIR, "v344_dev_descriptive.json"),
              "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("bit identity", bit_check["identical"],
          "probe seeds", bit_check["n_probe_seeds"],
          "differences", bit_check["n_differences"])
    for p in ("D1", "D2"):
        q = pools[p]
        print(p, "OFF", q["off"], "ON", q["on"],
              "gained", q["n_gained"], "lost", q["n_lost"],
              "net", q["net"])
    print("CAL (excluded) OFF", cal["off"], "ON", cal["on"],
          "net", cal["net"])
    print("DEV is NOT a gate; blind test MUST run.")
    return 0 if bit_check["identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
