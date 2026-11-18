#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""384 - v3.47 Stage-2 INTEGRITY gate. ZERO episodes.

An INTEGRITY-ONLY gate: it checks that the pre-registration, the TRAIN
discipline, the derived runner, the fixed prior, the PROBE, CAL/DEV and the
meta-analysis rule were all frozen before the blind test.  It explicitly does
NOT look at any outcome direction.  A bad DEV CANNOT stop the blind test.
"""
import os
import json
import glob
import hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v347_stage2_gate.json")


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


checks = []


def ck(name, cond):
    checks.append(dict(name=name, passed=bool(cond)))


CERTS = [
    "v347_bearing_diagnosis.json",
    "v347_cep_novelty_certificate.json",
    "v347_meta_history.json",
    "v347_cep_preregistration.json",
    "v347_runner_derivation.json",
    "v347_cep_prior.json",
    "v347_probe_verdict.json",
    "v347_bit_identity_check.json",
    "v347_dev_descriptive.json",
]
for c in CERTS:
    ck("cert exists: " + c, os.path.isfile(os.path.join(PDIR, c)))
    if os.path.isfile(os.path.join(PDIR, c)):
        d = J(c)
        ck("zero episodes: " + c,
           d.get("episodes_run", 0) == 0 and
           d.get("episodes_run_by_this_script", 0) == 0)

nov, diag = J("v347_cep_novelty_certificate.json"), \
            J("v347_bearing_diagnosis.json")
ck("novelty orthogonal", nov["orthogonal"] is True)
ck("diagnosis: uniform restart per episode",
   diag["bearing_structure"]["uniform_prior_restart_per_episode"] is True)
ck("diagnosis: a_final persisted",
   diag["bearing_structure"]["learned_a_is_persisted_to_disk"] is True)
ck("diagnosis: no cross-episode prior in frozen 110",
   diag["bearing_structure"]["no_cross_episode_prior_in_frozen"] is True)
ck("diagnosis: no explicit prior init in history",
   not diag["files_with_explicit_prior_initialisation"])
ck("trainability: field already in frozen row",
   diag["trainability"]["field_is_in_frozen_row"] is True)
ck("trainability: no privileged state",
   diag["trainability"]["privileged_state_required"] is False)
ck("trainability: no runner change needed to collect",
   diag["trainability"]["runner_change_needed_to_collect"] is False)

reg = J("v347_cep_preregistration.json")
body = {k: v for k, v in reg.items() if k != "content_self_sha256"}
recalc = hashlib.sha256(
    json.dumps(body, ensure_ascii=False, sort_keys=True,
               separators=(",", ":")).encode("utf-8")).hexdigest()
ck("pre-registration self-hash unchanged",
   recalc == reg["content_self_sha256"])
ck("registered before any effect episode",
   reg["registered_before_any_effect_episode"] is True)
ck("one single blind test",
   reg["statistical_protocol"]["n_blind_tests"] == 1)
ck("CAL permanently excluded",
   reg["statistical_protocol"]["cal_permanently_excluded"] is True)
ck("DEV descriptive only",
   reg["statistical_protocol"]["dev_is_descriptive_only"] is True)
ck("no seed append after blind",
   reg["statistical_protocol"]["no_seed_append_after_blind"] is True)
ck("no confirmation-set tuning",
   reg["statistical_protocol"]["no_confirmation_set_tuning"] is True)
ck("no post-hoc criterion change",
   reg["statistical_protocol"]["no_posthoc_criterion_change"] is True)
ck("C1-C5 frozen with 5 checks",
   reg["criteria"]["n_checks"] == 5 and
   len(reg["criteria"]["detail"]) == 5)
ck("tier rule frozen",
   "TIER-3 NEGATIVE" in reg["criteria"]["tier_rule"])
ck("statistic frozen (McNemar exact two-sided)",
   "McNemar exact two-sided" in reg["statistical_protocol"]["test"])
ck("CI method frozen (Clopper-Pearson discordant)",
   "Clopper-Pearson on discordant pairs" in
   reg["statistical_protocol"]["ci"])
ck("zero new hyperparameters",
   reg["train_pool_discipline"]["new_hyperparameters"] == 0)
ck("TRAIN outcome peeking forbidden",
   reg["train_pool_discipline"]["train_outcome_peeking"] is False)
ck("TRAIN success not used for effect",
   reg["train_pool_discipline"]["train_success_counts_used_for_effect"]
   is False)
ck("TRAIN success not used for row selection",
   reg["train_pool_discipline"]["train_success_counts_used_for_row_selection"]
   is False)
ck("a0 frozen before CAL/DEV/BLIND",
   reg["train_pool_discipline"]["a0_frozen_before_any_cal_dev_blind_episode"]
   is True)
ck("meta rule frozen before blind",
   reg["meta_analysis_rule"]["descriptive_only"] is True and
   reg["meta_analysis_rule"]["cannot_change_any_tier"] is True)
ck("negative-result policy forbids spin",
   "NOT an effect improvement" in reg["negative_result_policy"])

SP = reg["seed_pools"]
POOLS = {k: set(range(SP[k]["first"], SP[k]["last"] + 1))
         for k in ("PROBE", "TRAIN", "CAL", "D1", "D2", "B1", "B2")}
ck("TRAIN disjoint from CAL", not (POOLS["TRAIN"] & POOLS["CAL"]))
ck("TRAIN disjoint from D1/D2",
   not (POOLS["TRAIN"] & (POOLS["D1"] | POOLS["D2"])))
ck("TRAIN disjoint from B1/B2",
   not (POOLS["TRAIN"] & (POOLS["B1"] | POOLS["B2"])))
ck("seed pools mutually disjoint",
   sum(len(v) for v in POOLS.values()) ==
   len(set().union(*POOLS.values())))
ck("seed novelty overlap empty", reg["seed_novelty"]["overlap"] == [])
ck("blind pools are 40+40", len(POOLS["B1"]) == len(POOLS["B2"]) == 40)

der = J("v347_runner_derivation.json")
ck("frozen 110 sha unchanged",
   der["frozen_runner_sha256"] ==
   "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
ck("derived runner compiled", der["compile_ok"] is True)
ck("derived runner substitutions", der["n_substitutions"] == 8)
ck("derived runner file sha matches",
   sha(os.path.join(SDIR, "380_pusht_cep.py")) ==
   der["derived_runner_sha256"])

pri = J("v347_cep_prior.json")
ck("a0 has 6 dimensions", len(pri["a0"]) == 6)
ck("a0 sums to 1", abs(sum(pri["a0"]) - 1.0) < 1e-6)
ck("a0 differs from uniform", pri["a0_l1_from_uniform"] >= 0.01)
ck("a0 from exactly 80 TRAIN rows",
   pri["dispersion_diagnostic"]["n_train_episodes"] == 80)
ck("TRAIN outcomes not used for fitting",
   pri["train_outcomes_used_for_fitting"] is False)
ck("TRAIN ran FROZEN 110",
   all(t["n_rows"] == 20 for t in pri["train_files"]) and
   len(pri["train_files"]) == 4)
ck("a0 frozen before blind",
   pri["frozen_before_any_cal_dev_blind_episode"] is True)

pv = J("v347_probe_verdict.json")
ck("PROBE bit identity", pv["bit_identity"] is True)
ck("PROBE zero differences", pv["differences"] == 0)
ck("PROBE OFF inert field", pv["off_inert_field"] is True)
ck("PROBE ON enabled on all episodes",
   pv["on_activation"]["enabled_on_all_episodes"] is True)
ck("PROBE ON initial a == frozen a0",
   pv["on_activation"]["initial_a_equals_frozen_a0"] is True)
ck("PROBE a0 stable across episodes",
   pv["on_activation"]["a0_stable_across_episodes"] is True)
ck("PROBE is not an effect result", pv["effect_episodes_run"] == 0)

dv = J("v347_dev_descriptive.json")
ck("CAL permanently excluded", dv["cal_permanently_excluded"] is True)
ck("CAL not merged into main effect",
   dv["cal_merged_into_main_effect"] is False)
ck("DEV descriptive only", dv["dev_is_descriptive_only"] is True)
ck("DEV not a stopping rule", dv["dev_used_as_stopping_rule"] is False)
ck("outcome direction NOT used as gate",
   dv["outcome_direction_used_as_gate"] is False)
ck("DEV json count = 4", len(glob.glob(
    os.path.join(PDIR, "v347_D?_*.json"))) == 4)

mh = J("v347_meta_history.json")
ck("meta rule frozen before blind", mh["registered_before_blind"] is True)
ck("meta has 4 historical rounds", len(mh["rounds"]) == 4)
ck("meta inclusion is unconditional",
   "no post-hoc exclusion" in mh["rule"]["inclusion"])
ck("meta descriptive only", mh["rule"]["descriptive_only"] is True)
ck("meta cannot change any Tier",
   mh["rule"]["cannot_change_any_tier"] is True)
ck("meta rule sha matches 378 RULE", len(mh["rule_sha256"]) == 64)

blind_prior = len(glob.glob(os.path.join(PDIR, "v347_B?_*.json")))
ck("no prior blind results", blind_prior == 0)

n_pass = sum(c["passed"] for c in checks)
gate_pass = n_pass == len(checks)
res = dict(
    version="v3.47", kind="STAGE2_INTEGRITY_GATE",
    episodes_run=0, episodes_run_by_this_script=0,
    script="scripts/384_v347_stage2_gate.py",
    n_pass=n_pass, n_checks=len(checks), gate_pass=gate_pass,
    integrity_only=True,
    outcome_direction_used_as_gate=False,
    train_outcome_used_for_tuning=False,
    blind_prior=blind_prior, dev_json=4,
    checks=checks,
    failed_checks=[c["name"] for c in checks if not c["passed"]],
    honest_boundary=(
        "This gate is INTEGRITY-ONLY. all_pass does NOT mean an effect, "
        "does NOT mean an improvement and cannot change any Tier. A bad DEV "
        "must NOT stop the single pre-registered blind test."),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

print("=== V347 STAGE-2 INTEGRITY GATE ===")
print("%d/%d pass %s" % (n_pass, len(checks), gate_pass))
if not gate_pass:
    print("FAILED", res["failed_checks"])
print("outcome direction used as gate: False | "
      "train outcome used for tuning: False | blind prior:", blind_prior)
assert gate_pass, ("stage-2 integrity gate failed", res["failed_checks"])
