#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.48 PROBE verdict: OFF bit-identity + ON activation.  ZERO new episodes.

Reads the three PROBE result files produced by run_v348_probe.sh and asserts:
  * OFF rows are bit-identical to frozen 110 on EVERY field present in frozen
    (all scalar / list / dict values), on all 5 PROBE seeds;
  * OFF's clc block is fully inert;
  * ON's clc block is enabled on all episodes with a nonzero residual on at
    least one, and ON actually changes the executed policy on at least one
    paired episode.
PROBE is a technical smoke test, NOT an effect episode and NOT a result.
"""
import os
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT_V = os.path.join(PDIR, "v348_probe_verdict.json")
OUT_B = os.path.join(PDIR, "v348_bit_identity_check.json")
F = os.path.join(PDIR, "v348_probe_frozen.json")
O = os.path.join(PDIR, "v348_probe_off.json")
N = os.path.join(PDIR, "v348_probe_on.json")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def norm(v):
    return json.dumps(v, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def main():
    assert all(os.path.isfile(p) for p in (F, O, N)), "PROBE files missing"
    assert not os.path.isfile(OUT_V), "PROBE verdict already exists"
    f, o, n = load(F), load(O), load(N)
    fr, orr, nr = f["rows"], o["rows"], n["rows"]
    assert len(fr) == len(orr) == len(nr) == 5, (
        "expected 5 PROBE rows", len(fr), len(orr), len(nr))
    assert [r["seed"] for r in fr] == [r["seed"] for r in orr] == [
        r["seed"] for r in nr], "seed alignment broken"

    # ---- OFF bit identity ------------------------------------------------
    diffs, compared_fields, compared_cells = [], set(), 0
    for a, b in zip(fr, orr):
        for k, v in a.items():
            compared_fields.add(k)
            compared_cells += 1
            if norm(v) != norm(b.get(k)):
                diffs.append(dict(seed=a["seed"], field=k,
                                  frozen=norm(v)[:120],
                                  off=norm(b.get(k))[:120]))
    bit_identity = (len(diffs) == 0)

    off_inert = all(
        r.get("clc", {}).get("enabled") is False
        and r.get("clc", {}).get("applied_steps") == 0
        and r.get("clc", {}).get("nonzero_steps") == 0
        and r.get("clc", {}).get("action_changed_steps") == 0
        for r in orr)
    assert bit_identity, ("OFF is NOT bit-identical to frozen 110", diffs[:5])
    assert off_inert, "OFF clc block is not inert"

    # ---- ON activation ---------------------------------------------------
    on_enabled = all(r.get("clc", {}).get("enabled") is True for r in nr)
    on_applied = [r.get("clc", {}).get("applied_steps", 0) for r in nr]
    on_nonzero = [r.get("clc", {}).get("nonzero_steps", 0) for r in nr]
    on_changed = [r.get("clc", {}).get("action_changed_steps", 0) for r in nr]
    on_l1 = [r.get("clc", {}).get("residual_l1", 0.0) for r in nr]
    on_cv0 = [r.get("clc", {}).get("cv0_valid_chunks", 0) for r in nr]
    policy_changed = any(
        norm(a.get("cov_curve")) != norm(b.get("cov_curve"))
        or a.get("success") != b.get("success")
        for a, b in zip(orr, nr))
    assert on_enabled, "ON clc not enabled on all episodes"
    assert sum(on_nonzero) > 0, "ON applied no nonzero residual"
    assert sum(on_changed) > 0, "ON changed no executed action"
    assert sum(on_cv0) > 0, "ON had no valid centroid anchor"
    assert policy_changed, "ON did not change the deployed policy"

    spec = load(os.path.join(PDIR, "v348_clc_preregistration.json"))
    assert spec["episodes_run"] == 0
    assert spec["mechanism"]["frozen_constants"]["LAMBDA"] == 1.0
    assert all(r["clc"]["lambda_"] == 1.0 and r["clc"]["d_clip"] == 40.0
               for r in nr), "runner constants drifted from pre-registration"

    bdoc = {
        "certificate": "v3.48 OFF bit-identity vs frozen 110",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run_by_this_script": 0,
        "n_probe_seeds": len(fr),
        "compared_fields": sorted(compared_fields),
        "n_compared_fields": len(compared_fields),
        "n_compared_cells": compared_cells,
        "differences": diffs,
        "bit_identity": bit_identity,
        "off_clc_field_inert": off_inert,
        "frozen_sha256": hashlib.sha256(
            open(os.path.join(ROOT, "scripts/110_pusht_lbx.py"),
                 "rb").read()).hexdigest(),
    }
    with open(OUT_B, "w", encoding="utf-8") as fh:
        json.dump(bdoc, fh, ensure_ascii=False, indent=2, sort_keys=True)

    vdoc = {
        "certificate": "v3.48 PROBE technical smoke verdict",
        "created_utc": bdoc["created_utc"],
        "episodes_run_by_this_script": 0,
        "probe_is_effect_episode": False,
        "probe_is_a_result": False,
        "bit_identity": bit_identity,
        "off_inert_field": off_inert,
        "on_activation": {
            "enabled_on_all_episodes": on_enabled,
            "applied_steps": on_applied,
            "nonzero_steps": on_nonzero,
            "action_changed_steps": on_changed,
            "residual_l1": on_l1,
            "cv0_valid_chunks": on_cv0,
            "policy_changed_on_probe": policy_changed,
        },
        "probe_success_counts": {
            "frozen": sum(r["success"] for r in fr),
            "off": sum(r["success"] for r in orr),
            "on": sum(r["success"] for r in nr),
        },
        "probe_outcome_note": (
            "PROBE success counts are a TECHNICAL smoke signal only.  They "
            "are NOT used as a gate, NOT tuned on, and NOT merged into the "
            "primary effect.  The unique blind test MUST still run."),
        "honest_boundary": (
            "Activation is NOT effect improvement.  Delta sign is NOT a "
            "verdict: a positive Delta does not mean significance, Tier-1/2, "
            "or effect improvement."),
    }
    with open(OUT_V, "w", encoding="utf-8") as fh:
        json.dump(vdoc, fh, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V348 PROBE VERDICT ===")
    print("bit identity", bit_identity, "| compared",
          len(compared_fields), "fields x", len(fr), "seeds",
          "| differences", len(diffs))
    print("OFF inert field", off_inert)
    print("ON applied_steps", on_applied)
    print("ON nonzero_steps", on_nonzero, "| changed", on_changed)
    print("ON residual_l1", on_l1, "| cv0 chunks", on_cv0)
    print("policy changed on PROBE", policy_changed)
    print("smoke counts (NOT a result):", vdoc["probe_success_counts"])
    print("episodes_run 0 | ->", OUT_V, OUT_B)


if __name__ == "__main__":
    main()
