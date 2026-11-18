"""v3.50 PROBE verdict: bit identity + mechanism activation. ZERO new episodes.

Smoke counts are NOT a result. No stopping rule, no tuning, no blind data.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os

P = "06_pusht/"
J = lambda n: json.load(open(os.path.join(P, n), encoding="utf-8"))
W = lambda n, d: json.dump(d, open(os.path.join(P, n), "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1, sort_keys=True)
NOW = datetime.datetime.now(datetime.timezone.utc).isoformat()

fr, off, on = (J("v350_probe_frozen.json"), J("v350_probe_off.json"),
               J("v350_probe_on.json"))
assert len(fr["rows"]) == len(off["rows"]) == len(on["rows"]) == 5

# --- bit identity: every shared per-row field must be byte-equal -----------
shared = sorted(set(fr["rows"][0]) & set(off["rows"][0]))
diffs = []
for i, (a, b) in enumerate(zip(fr["rows"], off["rows"])):
    for k in shared:
        if a[k] != b[k]:
            diffs.append({"seed": a["seed"], "field": k,
                          "frozen": str(a[k])[:80], "off": str(b[k])[:80]})
bit_identity = len(diffs) == 0

off_inert = all(r["tca"]["enabled"] is False
                and r["tca"]["n_replans"] == 0
                and r["tca"]["n_blend_calls"] == 0
                for r in off["rows"])
on_enabled = all(r["tca"]["enabled"] is True for r in on["rows"])

probe = {
    "certificate": "V350 PROBE VERDICT (TECHNICAL SMOKE, NOT A RESULT)",
    "created_utc": NOW,
    "episodes_run_by_this_script": 0,
    "probe_is_a_result": False,
    "bit_identity": bit_identity,
    "compared_fields": shared,
    "n_compared_fields": len(shared),
    "n_compared_seeds": 5,
    "differences": diffs,
    "off_inert_field": off_inert,
    "on_enabled": on_enabled,
    "on_activation": {
        "n_replans": [r["tca"]["n_replans"] for r in on["rows"]],
        "n_blend_calls": [r["tca"]["n_blend_calls"] for r in on["rows"]],
        "n_boundary_samples": [r["tca"]["n_boundary_samples"] for r in on["rows"]],
        "mean_boundary_jump_l2": [r["tca"]["mean_boundary_jump_l2"] for r in on["rows"]],
        "mean_fusion_l2": [r["tca"]["mean_fusion_l2"] for r in on["rows"]],
    },
    "off_boundary_mean_jump_l2": [r["tca"]["mean_boundary_jump_l2"]
                                  for r in off["rows"]],
    "mechanism_level_note":
        "Boundary jump is a mechanism-level continuous metric (from LeRobot eval_dataset.py style). "
        "It is DESCRIPTIVE ONLY, not a criterion, not a Tier, not an effect claim.",
    "smoke_counts_NOT_a_result": {
        "frozen": sum(r["success"] for r in fr["rows"]),
        "off": sum(r["success"] for r in off["rows"]),
        "on": sum(r["success"] for r in on["rows"]),
    },
    "policy_changed_on_probe":
        any(r["tca"]["n_blend_calls"] > 0 for r in on["rows"]),
    "dev_is_not_a_gate": True,
    "blind_test_must_run": True,
}
W("v350_probe_verdict.json", probe)
W("v350_bit_identity_check.json", {
    "certificate": "V350 BIT IDENTITY CHECK",
    "episodes_run": 0,
    "bit_identity": bit_identity,
    "differences": len(diffs),
    "compared_fields_x_seeds": "%d x %d" % (len(shared), 5),
    "frozen_sha256":
        "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170",
})

print("=== V350 PROBE VERDICT ===")
print("bit identity", bit_identity, "| compared", len(shared),
      "fields x 5 seeds | differences", len(diffs))
print("OFF inert field", off_inert, "| ON enabled", on_enabled)
print("ON n_replans", probe["on_activation"]["n_replans"])
print("ON n_blend_calls", probe["on_activation"]["n_blend_calls"])
print("ON mean_boundary_jump_l2", probe["on_activation"]["mean_boundary_jump_l2"])
print("OFF mean_boundary_jump_l2", probe["off_boundary_mean_jump_l2"])
print("ON mean_fusion_l2", probe["on_activation"]["mean_fusion_l2"])
print("smoke counts (NOT a result)", probe["smoke_counts_NOT_a_result"])
print("policy changed on PROBE", probe["policy_changed_on_probe"])
print("episodes_run_by_this_script 0")
