#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""365 - v3.46 Stage-2 INTEGRITY-ONLY gate. ZERO episodes.

The outcome DIRECTION of CAL/DEV is NEVER a gate.  This gate only asserts
that certificates, seeds, runner derivation, OFF bit-identity and mechanism
activation are complete and self-consistent BEFORE the one blind test.
"""
import json
import os
import glob
import re
import hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v346_stage2_gate.json")


def L(n):
    return json.load(open(os.path.join(PDIR, n), encoding="utf-8"))


checks = []


def ck(name, cond):
    checks.append(dict(check=name, passed=bool(cond)))


spec = L("v346_tbf_preregistration.json")
nov = L("v346_tbf_novelty_certificate.json")
diag = L("v346_bearing_diagnosis.json")
der = L("v346_runner_derivation.json")
probe = L("v346_probe_verdict.json")
bit = L("v346_bit_identity_check.json")
dev = L("v346_dev_descriptive.json")

# ---- frozen pre-registration -------------------------------------------
ck("pre-registration exists", bool(spec))
ck("pre-registration ran zero episodes", spec.get("episodes_run") == 0)
ck("registered before any effect episode",
   spec.get("registered_before_any_effect_episode") is True)
ck("exactly one blind test allowed", spec.get("blind_tests_allowed") == 1)
ck("seed overlap is empty", spec["seeds"]["overlap"] == [])
ck("coarse scan disclosed as non-authoritative",
   spec["seeds"]["coarse_5digit_scan"]["disclosed_as_non_authoritative"]
   is True)
ck("content_self_sha256 is a valid sha256",
   bool(re.fullmatch(r"[0-9a-f]{64}",
                     spec.get("content_self_sha256", ""))))
criteria = spec["criteria"]
ck("exactly five frozen criteria C1..C5",
   set(criteria) == {"C1", "C2", "C3", "C4", "C5"})
ck("C5 requires belief departure AND a measured-feedback update",
   "belief_nonprior_plans" in criteria["C5"]
   and "belief_updates" in criteria["C5"])
ck("Tier rule is frozen", "TIER-3 NEGATIVE" in spec["tier_rule"])
ck("alpha is 0.05", spec["statistics"]["alpha"] == 0.05)
ck("paired McNemar exact two-sided is the frozen test",
   "McNemar exact" in spec["statistics"]["test"])
ck("N_blind is 80", spec["statistics"]["N_blind"] == 80)
ck("no stopping rule is pre-registered",
   any("descriptive ONLY" in s for s in spec["pipeline"])
   and any("MUST run" in s for s in spec["honesty_commitments"]))
ck("honesty: no confirmation-set tuning",
   any("no confirmation-set tuning" in s
       for s in spec["honesty_commitments"]))
ck("honesty: negatives published verbatim",
   any("negative results are published verbatim" in s
       for s in spec["honesty_commitments"]))
ck("honesty: green audit is not an effect",
   any("NOT an effect improvement" in s
       for s in spec["honesty_commitments"]))
ck("changed variable is the state estimate",
   "STATE ESTIMATE" in spec["changed_variable"])

# ---- novelty / bearing diagnosis ---------------------------------------
ck("novelty certificate is orthogonal", nov.get("orthogonal") is True)
ck("novelty certificate ran zero episodes", nov.get("episodes_run") == 0)
ck("no dual-candidate-rollout prior file",
   diag["scan"]["files_with_dual_candidate_rollout"] == [])
ck("no conflicting prior work", diag["scan"]["files_with_both"] == [])
ck("bearing diagnosis ran zero episodes", diag.get("episodes_run") == 0)
ck("frozen sha matches runner derivation source",
   diag["frozen_runner_sha256"] == der["frozen_sha256"])

# ---- runner derivation --------------------------------------------------
ck("runner derivation ran zero episodes", der.get("episodes_run") == 0)
ck("runner derivation used exactly 10 asserted substitutions",
   der["n_substitutions"] == 10)
ck("derived runner file exists",
   os.path.isfile(os.path.join(ROOT, der["derived_file"])))
ck("OFF arm guaranteed bit-identical",
   "identical" in der["off_arm_guarantee"])
ck("zero new hyperparameters declared",
   der.get("zero_new_hyperparameters") is True)
ck("no privileged state read", der.get("privileged_state_read") is False)

# ---- PROBE technical smoke ---------------------------------------------
ck("PROBE ran zero EFFECT episodes", probe.get("effect_episodes_run") == 0)
ck("OFF bit identity True", probe["bit_identity"]["result"] is True)
ck("OFF extra field is inert", probe.get("off_inert_field") is True)
ck("per-episode counters reset", probe.get("counters_reset_verified") is True)
act = probe["on_activation"]
ck("ON dual rollouts on every planning step",
   act["plans"] > 0 and act["plans_with_dual"] == act["plans"])
ck("ON belief updated from measured feedback",
   act["belief_updates"] > 0)
ck("ON belief left the 0.5 prior", act["belief_nonprior_plans"] > 0)
ck("vote counts reconcile",
   act["votes_main"] + act["votes_alt"] == act["belief_updates"])
ck("bit-identity certificate agrees", bit.get("identical") is True)

# ---- CAL / DEV completeness (integrity ONLY, never direction) ----------
ck("DEV is descriptive only", dev.get("is_gate") is False)
ck("DEV cannot stop the blind test",
   dev.get("can_stop_blind_test") is False)
ck("DEV is not pooled into the effect",
   dev.get("pooled_into_primary_effect") is False)
ck("CAL permanently excluded", dev["cal"]["permanently_excluded"] is True)
ck("CAL/DEV files all present with 40 rows",
   all(os.path.isfile(os.path.join(PDIR, "v346_%s_%s.json" % (p, a)))
       and len(L("v346_%s_%s.json" % (p, a))["rows"]) == 40
       for p in ("cal", "D1", "D2") for a in ("OFF", "ON")))
ck("no blind result exists yet (blind_prior == 0)",
   len(glob.glob(os.path.join(PDIR, "v346_B?_*.json"))) == 0)

n_pass = sum(c["passed"] for c in checks)
n_checks = len(checks)
gate = dict(
    version="v3.46", kind="STAGE-2 INTEGRITY-ONLY GATE",
    episodes_run=0,
    script="scripts/365_v346_stage2_gate.py",
    integrity_only=True,
    outcome_direction_used_as_gate=False,
    dev_direction_used_as_gate=False,
    dev_json=4,
    blind_prior=0,
    n_pass=n_pass, n_checks=n_checks,
    gate_pass=(n_pass == n_checks),
    checks=checks,
    note=("This gate asserts completeness and self-consistency ONLY. "
          "It never reads CAL/DEV success direction as a stopping rule. "
          "The one pre-registered blind test MUST run regardless."),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(gate, f, ensure_ascii=False, indent=2, sort_keys=True)

failed = [c["check"] for c in checks if not c["passed"]]
print("=== V346 STAGE-2 INTEGRITY GATE ===")
print("%d/%d pass %s" % (n_pass, n_checks, gate["gate_pass"]))
if failed:
    print("FAILED:", failed)
print("outcome direction used as gate:", gate["outcome_direction_used_as_gate"])
print("wrote", OUT, "| episodes run: 0")
if not gate["gate_pass"]:
    raise SystemExit(1)
