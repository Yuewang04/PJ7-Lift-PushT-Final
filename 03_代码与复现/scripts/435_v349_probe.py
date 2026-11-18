#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.49 PROBE verdict: OFF bit-identity + ON activation.  ZERO new episodes.

Reads the three PROBE result files produced by run_v349_probe.sh and asserts:
  * OFF rows are bit-identical to frozen 110 on EVERY field present in frozen,
    on all 5 PROBE seeds;
  * OFF's ibc block is fully inert;
  * ON's ibc block is enabled on all episodes, the gate triggers at least
    once, the budget is respected, and ON actually changes the deployed
    policy on at least one paired episode.
PROBE is a technical smoke test, NOT an effect episode and NOT a result.
PROBE counts are NEVER used to change GATE_TAU, LAMBDA, B_MAX or any
pre-registered constant.
"""
import os
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT_V = os.path.join(PDIR, "v349_probe_verdict.json")
OUT_B = os.path.join(PDIR, "v349_bit_identity_check.json")
F = os.path.join(PDIR, "v349_probe_frozen.json")
O = os.path.join(PDIR, "v349_probe_off.json")
N = os.path.join(PDIR, "v349_probe_on.json")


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
        r.get("ibc", {}).get("enabled") is False
        and r.get("ibc", {}).get("applied_steps") == 0
        and r.get("ibc", {}).get("nonzero_steps") == 0
        and r.get("ibc", {}).get("action_changed_steps") == 0
        and r.get("ibc", {}).get("gate_trigger_steps") == 0
        for r in orr)
    assert bit_identity, ("OFF is NOT bit-identical to frozen 110", diffs[:5])
    assert off_inert, "OFF ibc block is not inert"

    # ---- ON activation ---------------------------------------------------
    on_enabled = all(r.get("ibc", {}).get("enabled") is True for r in nr)
    on_applied = [r.get("ibc", {}).get("applied_steps", 0) for r in nr]
    on_nonzero = [r.get("ibc", {}).get("nonzero_steps", 0) for r in nr]
    on_changed = [r.get("ibc", {}).get("action_changed_steps", 0) for r in nr]
    on_l1 = [r.get("ibc", {}).get("residual_l1", 0.0) for r in nr]
    on_cv0 = [r.get("ibc", {}).get("cv0_valid_chunks", 0) for r in nr]
    on_gate = [r.get("ibc", {}).get("gate_trigger_steps", 0) for r in nr]
    on_budget = [r.get("ibc", {}).get("budget_used_chunks", 0) for r in nr]
    on_maxjump = [r.get("ibc", {}).get("max_jump", 0.0) for r in nr]
    policy_changed = any(
        norm(a.get("cov_curve")) != norm(b.get("cov_curve"))
        or a.get("success") != b.get("success")
        for a, b in zip(orr, nr))
    assert on_enabled, "ON ibc not enabled on all episodes"
    assert sum(on_cv0) > 0, "ON had no valid centroid anchor"
    assert sum(on_gate) > 0, "ON gate never triggered on PROBE"
    assert sum(on_applied) > 0, "ON applied no correction"
    assert sum(on_nonzero) > 0, "ON applied no nonzero residual"
    assert sum(on_changed) > 0, "ON changed no executed action"
    assert all(b <= c for b, c in zip(on_budget, on_cv0)), \
        "intervention budget exceeded per-chunk limit"
    assert policy_changed, "ON did not change the deployed policy"

    spec = load(os.path.join(PDIR, "v349_ibc_preregistration.json"))
    assert spec["episodes_run"] == 0
    c = spec["mechanism"]["frozen_constants"]
    assert all(r["ibc"]["lambda_"] == c["LAMBDA"]
               and r["ibc"]["d_clip"] == c["D_CLIP"]
               and r["ibc"]["gate_tau"] == c["GATE_TAU"]
               and r["ibc"]["b_max"] == c["B_MAX"]
               for r in nr), "runner constants drifted from pre-registration"

    # v3.48 density comparison is READ ONLY and NOT used to tune anything.
    v348 = load(os.path.join(PDIR, "v348_verdict.json"))
    m348 = v348["mechanism_activation"]
    dens348 = round(m348["action_changed_steps"] /
                    m348["applied_steps"], 6)
    dens349_probe = round(sum(on_changed) / max(1, sum(
        r.get("steps", 0) for r in nr)), 6)

    bdoc = {
        "certificate": "v3.49 OFF bit-identity vs frozen 110",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run_by_this_script": 0,
        "n_probe_seeds": len(fr),
        "compared_fields": sorted(compared_fields),
        "n_compared_fields": len(compared_fields),
        "n_compared_cells": compared_cells,
        "differences": diffs,
        "bit_identity": bit_identity,
        "off_ibc_field_inert": off_inert,
        "frozen_sha256": hashlib.sha256(
            open(os.path.join(ROOT, "scripts/110_pusht_lbx.py"),
                 "rb").read()).hexdigest(),
    }
    with open(OUT_B, "w", encoding="utf-8") as fh:
        json.dump(bdoc, fh, ensure_ascii=False, indent=2, sort_keys=True)

    vdoc = {
        "certificate": "v3.49 PROBE technical smoke verdict",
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
            "gate_trigger_steps": on_gate,
            "budget_used_chunks": on_budget,
            "max_jump": on_maxjump,
            "policy_changed_on_probe": policy_changed,
        },
        "probe_success_counts": {
            "frozen": sum(r["success"] for r in fr),
            "off": sum(r["success"] for r in orr),
            "on": sum(r["success"] for r in nr),
        },
        "v348_read_only_density": {
            "applied_steps": m348["applied_steps"],
            "action_changed_steps": m348["action_changed_steps"],
            "density": dens348,
            "note": "PUBLISHED v3.48 density, read only; NOT a tuning signal.",
        },
        "v349_probe_intervention_per_step": dens349_probe,
        "probe_outcome_note": (
            "PROBE success counts and activation counts are a TECHNICAL "
            "smoke signal only.  They are NOT used as a gate, NOT tuned on, "
            "and NOT merged into the primary effect.  No frozen constant "
            "may be changed because of PROBE.  The unique blind test MUST "
            "still run."),
        "honest_boundary": (
            "Activation is NOT effect improvement.  Delta sign is NOT a "
            "verdict: a positive Delta does not mean significance, Tier-1/2, "
            "or effect improvement.  p<0.05 with Delta<0 is a significant "
            "WORSENING."),
    }
    with open(OUT_V, "w", encoding="utf-8") as fh:
        json.dump(vdoc, fh, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 PROBE VERDICT ===")
    print("bit identity", bit_identity, "| compared",
          len(compared_fields), "fields x", len(fr), "seeds",
          "| differences", len(diffs))
    print("OFF inert field", off_inert)
    print("ON gate_trigger_steps", on_gate, "| applied", on_applied)
    print("ON nonzero", on_nonzero, "| changed", on_changed)
    print("ON budget_used_chunks", on_budget, "| cv0 chunks", on_cv0)
    print("ON max_jump", on_maxjump)
    print("policy changed on PROBE", policy_changed)
    print("v3.48 published density", dens348,
          "| v3.49 PROBE interventions/step", dens349_probe)
    print("smoke counts (NOT a result):", vdoc["probe_success_counts"])
    print("episodes_run 0 | ->", OUT_V, OUT_B)


if __name__ == "__main__":
    main()
