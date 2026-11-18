#!/usr/bin/env python
"""744 - v3.58 UNIQUE pre-registered paired blind test (ZERO episodes).

MUST run BEFORE any H / DEV / B1 / B2 shard exists. Locks byte-for-byte the
trained checkpoint, the learned-policy module, the derived runner, the frozen
comparator, the statistics, the shard layout, N=300, C1-C5 (VERBATIM from
v3.53), the Tier rule, seed novelty and every honesty boundary.

No architecture / hyperparameter / N / criterion may be changed afterwards.
"""
import os
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v358_preregistration.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# ---- hard temporal gate --------------------------------------------------
for pat in ("v358_H_*_s*.json", "v358_DEV_*_s*.json",
            "v358_B1_*_s*.json", "v358_B2_*_s*.json",
            "v358_blind_verdict.json", "v358_dev_screen.json",
            "v358_audit.json", "v358_final_gate.json",
            "v358_figure_certificate.json"):
    hits = sorted(glob.glob(os.path.join(PDIR, pat)))
    assert not hits, "prereg must precede %s: %r" % (pat, hits)

SC = J(os.path.join(PDIR, "v358_scope_preregistration.json"))
TR = J(os.path.join(PDIR, "v358_train_certificate.json"))
DV = J(os.path.join(PDIR, "v358_runner_derivation.json"))
NV = J(os.path.join(PDIR, "v358_seed_novelty.json"))
V353 = J(os.path.join(PDIR, "v353_preregistration.json"))
assert SC["status"] == "FROZEN BEFORE ANY v3.58 TRAINING, STATISTIC OR EPISODE"
assert SC["rule_sha256"] == \
    "a01c33bdb7b07ae5cc49ae669ff598203986bd4726fd5e04651ee1df498c574a"
assert SC["bearing_surface"] == "POLICY_CLASS / TRAINING_OBJECTIVE"
assert SC["primary_endpoint"]["N_FROZEN"] == 300
assert SC["primary_endpoint"]["criteria"] == \
    V353["rule"]["primary_endpoint"]["criteria"], "C1-C5 changed"
assert SC["primary_endpoint"]["tier_rule"] == \
    V353["rule"]["primary_endpoint"]["tier_rule"], "Tier rule changed"

# training was real, on GPU, and consumed ZERO policy episodes
assert TR["policy_episodes_run"] == 0
assert TR["episodes_run_by_this_script"] == 0
assert TR["device"] == "cuda"
assert TR["checkpoint_reload_ok"] is True
assert TR["n_train_episodes"] == 185 and TR["n_val_episodes"] == 21
assert TR["epochs"] == 40 and TR["best_epoch"] == 38
assert TR["architecture_selection_rule"].startswith(
    "Only TRAINING VALIDATION loss")
assert TR["scope_rule_sha256"] == SC["rule_sha256"]
assert TR["checkpoint_sha256"] == DV["checkpoint_sha256"]
assert TR["model_definition_sha256"] == DV["model_definition_sha256"]

assert DV["episodes_run_by_this_script"] == 0
assert DV["n_replacements"] == 6
assert DV["ldp_off_is_literal_no_op"] is True
assert DV["independent_rng"] is True
assert DV["lazy_torch_import"] is True
assert DV["source_sha256"] == \
    "0ac5699411cdec5cb2ce7800fd7e1cf10ae48d9e69a499b79495df2255cbaef9"
assert DV["scope_rule_sha256"] == SC["rule_sha256"]

assert NV["disjoint_by_set"] is True and NV["overlap_count"] == 0
assert NV["v358_seed_count"] == 380
assert NV["orthogonality"]["hit_count"] == 0
assert NV["scope_rule_sha256"] == SC["rule_sha256"]

# ---- byte-level freeze of EVERYTHING that executes -----------------------
FROZEN = {
    "frozen_110": sha(os.path.join(SDIR, "110_pusht_lbx.py")),
    "frozen_510": sha(os.path.join(SDIR, "510_pusht_vabe.py")),
    "ldp_520": sha(os.path.join(SDIR, "520_pusht_ldp.py")),
    "ldp_model_definition": sha(os.path.join(SDIR, "v358_ldp.py")),
    "ldp_checkpoint": sha(os.path.join(PDIR, "v358_ldp_ckpt.pt")),
    "official_demo_hdf5": sha(os.path.join(PDIR, "pusht_demos.hdf5")),
    "deployable_vabe_module": sha(os.path.join(SDIR, "v353_vabe.py")),
    "bcp_rollout": sha(os.path.join(SDIR, "86_pusht_bcp.py")),
    "v353_preregistration": sha(os.path.join(PDIR,
                                             "v353_preregistration.json")),
    "v354_preregistration": sha(os.path.join(PDIR,
                                             "v354_preregistration.json")),
    "v354_blind_verdict": sha(os.path.join(PDIR,
                                           "v354_blind_verdict.json")),
    "v355_blind_verdict": sha(os.path.join(PDIR,
                                           "v355_blind_verdict.json")),
    "v358_scope": sha(os.path.join(PDIR,
                                   "v358_scope_preregistration.json")),
    "v358_train_certificate": sha(os.path.join(
        PDIR, "v358_train_certificate.json")),
    "v358_runner_derivation": sha(os.path.join(
        PDIR, "v358_runner_derivation.json")),
    "v358_seed_novelty": sha(os.path.join(PDIR, "v358_seed_novelty.json")),
}
assert FROZEN["frozen_110"] == SC["frozen_code"]["110_pusht_lbx.py"]
assert FROZEN["frozen_510"] == DV["source_sha256"]
assert FROZEN["ldp_520"] == DV["derived_sha256"]
assert FROZEN["ldp_model_definition"] == DV["model_definition_sha256"]
assert FROZEN["ldp_checkpoint"] == DV["checkpoint_sha256"]
assert FROZEN["official_demo_hdf5"] == SC["training_data"]["sha256"]
assert FROZEN["deployable_vabe_module"] == SC["frozen_code"]["v353_vabe.py"]

ARM_MAP = {
    "OFF510": "scripts/510_pusht_vabe.py --vabe --vabe-arm BR. FROZEN "
              "v3.54 TIER-1 arm, the PRIMARY comparator. cands_a = KNN "
              "retrieval over official demos only.",
    "ON": "scripts/520_pusht_ldp.py --vabe --vabe-arm BR --ldp. IDENTICAL "
          "frozen planner + 6 trained conditional-DDPM action chunks per "
          "replan, appended as ('LDP', seq, None) and scored by the SAME "
          "frozen exact-SFC phi_of / W.dot(phi) verifier. Inference reads "
          "ONLY obs['pixels'] and obs['agent_pos'].",
}
assert SC["primary_endpoint"]["off_arm"].startswith("frozen 510")
assert SC["primary_endpoint"]["on_arm"].startswith("derived 520")

POOLS = SC["seed_rule"]["pools_FROZEN"]
SHARD = {
    "seeds_per_shard": 10,
    "seed_formula": "S0 = POOL_BASE + shard_index * 10; seeds = S0..S0+9",
    "pools": {
        "H":   dict(base=POOLS["H"][0],   n_seeds=40,  n_shards=4,
                    arms=["OFF510", "ON"], diagnose=True,
                    purpose="DESCRIPTIVE ONLY development pool"),
        "DEV": dict(base=POOLS["DEV"][0], n_seeds=40,  n_shards=4,
                    arms=["OFF510", "ON"], diagnose=True,
                    purpose="DESCRIPTIVE ONLY development pool"),
        "B1":  dict(base=POOLS["B1"][0],  n_seeds=150, n_shards=15,
                    arms=["OFF510", "ON"], diagnose=False,
                    purpose="UNIQUE pre-registered paired blind test"),
        "B2":  dict(base=POOLS["B2"][0],  n_seeds=150, n_shards=15,
                    arms=["OFF510", "ON"], diagnose=False,
                    purpose="UNIQUE pre-registered paired blind test"),
    },
    "total_shards": 76,
    "total_episodes": 760,
    "blind_primary_paired_seeds": 300,
    "blind_primary_episodes": 600,
    "batch_submission_rule": (
        "ALL 76 shards are submitted in ONE batch with NO intermediate "
        "inspection and NO conditional branch. H/DEV results can therefore "
        "not physically influence whether, how or with what parameters the "
        "B1/B2 blind test is run. dev_screen and verdict are computed only "
        "AFTER every shard has finished."),
}

RULE = {
    "version": "v3.58",
    "codename": "LDP / Learned Diffusion chunk Policy",
    "type": "PROSPECTIVE POLICY_CLASS EXPERIMENT WITH REAL EPISODES",
    "design": "ONE unique pre-registered paired blind test, incremental "
              "OFF510 (frozen v3.54 TIER-1 VABE-BR) vs ON (same planner + "
              "trained conditional-DDPM candidate chunks), B1+B2, N=300.",
    "load_bearing_surface": "POLICY_CLASS / TRAINING_OBJECTIVE",
    "mechanism": dict(
        SC["model"],
        injection_point=SC["inference"]["injection_point"],
        reads_only=SC["inference"]["reads_only"],
        never_reads=SC["inference"]["never_reads"],
        ldp_off_is_literal_no_op=True,
        retrieved_candidates_kept=True),
    "authorisation": SC["authorisation"],
    "primary_comparator": "FROZEN v3.54 TIER-1 arm VABE-BR (OFF510)",
    "primary_arm": "VABE-BR + LDP trained diffusion action-chunk candidates",
    "arm_to_runner": ARM_MAP,
    "pools": POOLS,
    "primary_endpoint": {
        "N": 300,
        "pools": ["B1", "B2"],
        "paired": True,
        "statistic": "McNemar exact two-sided on paired per-seed success",
        "delta": "(gained - lost) / N",
        "ci": "95% delta CI from v355_analyze.delta_ci (beta-quantile on "
              "discordant pairs), VERBATIM frozen formula",
        "criteria": dict(SC["primary_endpoint"]["criteria"]),
        "tier_rule": SC["primary_endpoint"]["tier_rule"],
        "single_run": "ONE test. No pooling, no seed top-up, no re-run, "
                      "no post-hoc N / criterion / Tier change.",
        "criteria_verbatim_from": "v353_preregistration.json rule.primary_endpoint",
    },
    "training": dict(
        data=SC["training_data"],
        train_certificate=dict(
            n_train_episodes=TR["n_train_episodes"],
            n_val_episodes=TR["n_val_episodes"],
            epochs=TR["epochs"], best_epoch=TR["best_epoch"],
            best_val_loss=TR["best_val_loss"],
            first_epoch_val_loss=TR["first_epoch_val_loss"],
            policy_episodes_run=TR["policy_episodes_run"]),
        selection_rule=TR["architecture_selection_rule"]),
    "dev": "DESCRIPTIVE ONLY. Never a stopping rule, never used to choose "
           "architecture / hyperparameters / N / criteria, never pooled "
           "into the primary effect.",
    "H": "DESCRIPTIVE ONLY development pool.",
    "CAL": "PERMANENTLY EXCLUDED",
    "teacher": "NO teacher arm in the primary endpoint. Any teacher gain "
               "is a privileged upper bound, NEVER a deployable lift.",
    "seed_novelty": dict(
        method="full historical seed SET disjointness + POLICY_CLASS "
               "orthogonality scan (743)",
        v358_seed_count=NV["v358_seed_count"],
        historical_seed_count=NV["historical_seed_count"],
        overlap_count=NV["overlap_count"],
        orthogonality_hit_count=NV["orthogonality"]["hit_count"],
        prior_max_N=NV["prior_max_N"], v358_primary_N=300,
        honest_distinction=NV["orthogonality"]["honest_distinction"]),
    "shard_layout": SHARD,
    "honesty_boundaries": list(SC["red_lines"]),
    "history_untouched": dict(SC["history_untouched"]),
    "pre_preregistration_disclosure": (
        "Before this preregistration ONLY these v3.58 artifacts exist: "
        "740 scope freeze, 741 real GPU training + frozen checkpoint "
        "(0 policy episodes), 742 textual runner derivation, 520 derived "
        "runner, 3 OFF/ON equivalence + mechanism-activation SMOKE files "
        "(v358_eq_off510 / v358_eq_off520 / v358_eq_on), and 743 zero-episode "
        "seed novelty + orthogonality. The smoke used ONLY H-pool seeds "
        "3200000 and 3200001 (6 episodes total across the three arms) to "
        "prove OFF510 == OFF520 bit-for-bit and that LDP candidates are "
        "actually picked. NO B1/B2 seed was touched, NO blind episode was "
        "run, NO episode outcome was used to select the checkpoint, "
        "architecture, hyperparameters, N, criteria or Tier. The frozen "
        "VABE-BR estimator was NOT retrained or re-thresholded."),
    "frozen_sha256": FROZEN,
    "episodes_run_by_this_script": 0,
}

body = dict(
    certificate="V358 UNIQUE PRE-REGISTERED BLIND TEST",
    status="FROZEN BEFORE THE FIRST BLIND EPISODE",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    rule=RULE,
)
body["rule_sha256"] = hashlib.sha256(
    json.dumps(RULE, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(body, f, indent=2, sort_keys=True, ensure_ascii=False)
print("V358 PREREG FROZEN", OUT)
print("rule_sha256", body["rule_sha256"])
print("primary N=300 | OFF510 vs ON | 76 shards / 760 episodes | episodes 0")
for k, v in FROZEN.items():
    print("  ", k, v[:16])
