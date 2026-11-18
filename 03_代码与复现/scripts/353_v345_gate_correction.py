#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""353 - disclose an integrity-check FALSE POSITIVE before the blind test.

ZERO episodes.  Run BEFORE re-running the corrected 345 gate.
"""
import json, os, glob, hashlib, shutil

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
GATE = os.path.join(PDIR, "v345_stage2_gate.json")
SUP = os.path.join(PDIR, "v345_stage2_gate_rev0_superseded.json")
OUT = os.path.join(PDIR, "v345_gate_check_correction.json")
PRE = os.path.join(PDIR, "v345_orb_preregistration.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


# ---- 1. the blind test has NOT run -------------------------------------
blind = sorted(glob.glob(os.path.join(PDIR, "v345_B?_*.json")))
assert not blind, ("blind already ran", blind[:5])
assert not os.path.isfile(os.path.join(ROOT, "logs",
                                       "v345_blind_start.txt"))

# ---- 2. capture the failed gate ----------------------------------------
g = json.load(open(GATE, encoding="utf-8"))
assert g["n_checks"] == 35 and g["n_pass"] == 34
assert g["gate_pass"] is False and g["blind_prior"] == 0
failed = [c["name"] for c in g["checks"] if not c["passed"]]
assert failed == ["no stopping rule is pre-registered"], failed
if not os.path.isfile(SUP):
    shutil.copyfile(GATE, SUP)
assert sha(SUP) == sha(GATE)

# ---- 3. root cause, proven from the frozen pre-registration -------------
pre = json.load(open(PRE, encoding="utf-8"))
assert not any("MUST run" in s for s in pre["pipeline"])
assert any("MUST run" in s for s in pre["honesty_commitments"])
assert any("descriptive ONLY" in s for s in pre["pipeline"])

doc = dict(
    kind="INTEGRITY_CHECK_FALSE_POSITIVE_CORRECTION_NOT_AN_OUTCOME",
    version="v3.45", episodes_run_by_this_script=0,
    blind_episodes_run_before_fix=0,
    blind_start_marker_present=False,
    cal_dev_results_visible_at_fix_time=True,
    cal_dev_results_used_to_change_any_judgement=False,
    failed_run=dict(n_pass=34, n_checks=35,
                    failed_checks=failed, gate_sha256=sha(GATE)),
    root_cause=("345's ck('no stopping rule is pre-registered') searched "
                "for the literal 'MUST run' inside pre['pipeline'], but "
                "the frozen pre-registration states that commitment in "
                "pre['honesty_commitments'] instead. The pre-registration "
                "is correct and unaltered; the CHECK referenced the wrong "
                "field. Proven above by asserting both facts."),
    correction=("Check 'descriptive ONLY' in pre['pipeline'] AND "
                "'MUST run' in pre['honesty_commitments']. This is "
                "STRICTLY STRONGER (it verifies both fields), not weaker."),
    gate_rev0_preserved=dict(file=os.path.basename(SUP), sha256=sha(SUP)),
    preregistration_file_sha256=sha(PRE),
    preregistration_content_self_sha256=pre["content_self_sha256"],
    unchanged=dict(criteria=True, tier_rule=True, statistics=True,
                   alpha=True, effect_seed_pools=True, pipeline=True,
                   honesty_commitments=True, preregistration_bytes=True,
                   runner_bytes=True, control_actions=True,
                   cal_numbers=True, dev_numbers=True, blind_results=True,
                   gate_integrity_only=True,
                   gate_outcome_direction_used=False,
                   blind_tests_allowed=1),
    disclosure_timing=("BEFORE the one-and-only blind test; not outcome "
                       "peeking, not a stopping rule, not a criterion edit"),
    honesty=("This is a source-level integrity-check correction, NOT a "
             "result, NOT an effect improvement, and NOT a reason to "
             "re-run or re-fish the blind test."),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)
print("failed run 34/35 ->", failed)
print("root cause: 'MUST run' is in honesty_commitments, not pipeline:",
      not any("MUST run" in s for s in pre["pipeline"]),
      any("MUST run" in s for s in pre["honesty_commitments"]))
print("rev0 gate preserved sha", sha(SUP)[:16])
print("blind episodes before fix: 0")
print("wrote", OUT, "| episodes run by this script: 0")
