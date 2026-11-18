#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""730 - v3.57 ZERO-EPISODE scope / falsification-gate freeze.

MUST run before ANY v3.57 statistic, render probe, certificate, figure,
runner or document.  Locks the ACID direction-A hypothesis, the exact-SFC
scientific caveat, the IDM definition, the Q1/Q2 numeric gates, the
failure rule, and (prospectively) the seed pools and primary N in case the
premise passes.

This round is FIRST a premise test, NOT a blind test.  If Q1 or Q2 fails by
the thresholds frozen here, direction A is CLOSED with a zero-episode
negative release: no runner, no preregistration, no seed, no policy episode.
"""
import os
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
RDIR = os.path.join(ROOT, "results")
OUT = os.path.join(PDIR, "v357_scope_preregistration.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# ---- hard temporal gate: no downstream v3.57 artifact may exist ----------
DOWNSTREAM = [
    "v357_orthogonality.json", "v357_idm_dataset.json",
    "v357_premise_measurement.json", "v357_runner_derivation.json",
    "v357_off_equivalence.json", "v357_mechanism.json",
    "v357_seed_novelty.json", "v357_preregistration.json",
    "v357_blind_verdict.json", "v357_negative_release.json",
    "v357_audit.json", "v357_final_gate.json", "v357_packed_verify.json",
    "v357_figure_certificate.json", "v357_deck_certificate.json",
    "v357_meta_pool.json", "v357_evidence.json",
]
existing = [f for f in DOWNSTREAM if os.path.isfile(os.path.join(PDIR, f))]
existing += [p for p in sorted(glob.glob(os.path.join(PDIR, "v357_*")))
             if p != OUT]
existing += sorted(glob.glob(os.path.join(RDIR, "v357_*")))
existing += sorted(glob.glob(os.path.join(RDIR, "fig_v3_v357_*")))
existing += sorted(glob.glob(os.path.join(RDIR, "V357_*")))
existing += sorted(glob.glob(os.path.join(RDIR, "ppt_v357_*")))
if os.path.isfile(os.path.join(SDIR, "512_pusht_iac.py")):
    existing.append("scripts/512_pusht_iac.py")
assert not existing, "scope freeze must precede all v3.57 artifacts: %r" % existing

# ---- frozen code lineage (read-only) -------------------------------------
FROZEN_CODE = {
    "110_pusht_lbx.py": sha(os.path.join(SDIR, "110_pusht_lbx.py")),
    "510_pusht_vabe.py": sha(os.path.join(SDIR, "510_pusht_vabe.py")),
    "511_pusht_cac.py": sha(os.path.join(SDIR, "511_pusht_cac.py")),
    "86_pusht_bcp.py": sha(os.path.join(SDIR, "86_pusht_bcp.py")),
    "71_pusht_sfc_bacs.py": sha(os.path.join(SDIR, "71_pusht_sfc_bacs.py")),
    "v353_vabe.py": sha(os.path.join(SDIR, "v353_vabe.py")),
}
assert FROZEN_CODE["110_pusht_lbx.py"] == \
    "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170"
assert FROZEN_CODE["510_pusht_vabe.py"] == \
    "0ac5699411cdec5cb2ce7800fd7e1cf10ae48d9e69a499b79495df2255cbaef9"

# ---- authorising external evidence (v3.56, read-only) -------------------
DIAG = os.path.join(RDIR, "V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md")
META = os.path.join(RDIR, "v356", "v356_meta_analysis.json")
SCOPE356 = os.path.join(PDIR, "v356_scope_preregistration.json")
ANCHOR = {
    "diagnosis_path": "results/V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md",
    "diagnosis_sha256": sha(DIAG),
    "meta_certificate_path": "results/v356/v356_meta_analysis.json",
    "meta_certificate_sha256": sha(META),
    "v356_scope_sha256": sha(SCOPE356),
    "section": "6 direction A (the most transferable falsifiable direction)",
    "direction_A_verbatim": (
        "A（最可迁移） 规划代价加入「逆动力学动作一致性」残差 | S4 ACID | "
        "直接打在 110 的 exact-SFC + phi 打分上；不需要换 policy class；"
        "IDM 可复用已有离线演示/推T 轨迹，原文明确 requires no extra data；"
        "v3.52 已实测「只看预测终态」的候选选择显著有害 | "
        "需全新 seed 池、零 episode 前提测量、新预注册、唯一盲测。"
        "零 episode 可证伪门：若离线轨迹训练不出有效 IDM，"
        "或一致性残差与真实覆盖率分歧不相关，则零 episode 负面发布、"
        "不开盲测、不放宽门槛"),
    "acid_primary_quote": (
        "However, the standard planning cost judges a candidate solely by "
        "how close its predicted terminal state lies to the goal, leaving "
        "the realizability of the intermediate transitions unchecked--a "
        "predicted trajectory can look convincing while the environment "
        "rollout drifts away from it."),
    "acid_primary": "arXiv:2607.02403v2 (abs + HTML Table 1 read verbatim)",
    "acid_table1_used": (
        "Le-WM PushT 92.7+/-3.1 -> 94.0+/-2.0; "
        "PLDM PushT 74.7+/-3.1 -> 78.7+/-1.2. "
        "MetaWorld and Push-T numbers are NOT comparable."),
}

# ---- published history is read-only, never re-scored --------------------
HISTORY = {}
for tag, fn in (("v353", "v353_blind_verdict.json"),
                ("v354", "v354_blind_verdict.json"),
                ("v355", "v355_blind_verdict.json")):
    p = os.path.join(PDIR, fn)
    HISTORY[tag] = {"sha256": sha(p),
                    "tier": J(p)["criteria"]["tier"],
                    "delta": J(p)["primary"]["delta"],
                    "p": J(p)["primary"]["mcnemar_exact_two_sided_p"]}
assert HISTORY["v353"]["tier"] == "TIER-3 NEGATIVE (4/5)"
assert HISTORY["v354"]["tier"] == "TIER-1"
assert HISTORY["v355"]["tier"] == "TIER-3 NEGATIVE (4/5)"
assert abs(HISTORY["v354"]["delta"] - 0.1125) < 1e-12

# ---- frozen IDM / observation definition ---------------------------------
IDM = {
    "purpose": ("inverse-dynamics action-consistency residual, ACID S4, "
                "mapped onto the frozen exact-SFC planner"),
    "observation_o_t": [
        "agent_x/512", "agent_y/512", "block_x/512", "block_y/512",
        "cos(2*theta)", "sin(2*theta)",
        "agent_speed/512", "block_angular_velocity"],
    "observation_note": (
        "o_t is derived from the SECOND SIMULATOR's internal rollout state, "
        "which the frozen planner already uses exclusively for model-based "
        "planning. It is a deployable visual-geometry proxy (image moments + "
        "two-frame differences). It NEVER reads the real environment's "
        "privileged block.angle/position, coverage, reward, success, "
        "teacher state, or a third simulator."),
    "model_input": "concat(o_t, o_{t+1}) -> 16-D",
    "model_target": "a_t / 512 -> 2-D (the action that produced the transition)",
    "model_class": "closed-form ridge regression, pure numpy, deterministic",
    "ridge_lambda_FROZEN": 1e-3,
    "split_seed_FROZEN": 3570001,
    "train_fraction_FROZEN": 0.75,
    "dataset_source": (
        "STATIC exact-SFC forward probes from freshly rendered random states; "
        "NO policy episode, NO reward-based success decision, NO policy rollout"),
    "probe_rng_seed_FROZEN": 3570002,
    "n_static_states_FROZEN": 240,
    "steps_per_probe_FROZEN": 16,
    "n_transitions_min_FROZEN": 3000,
    "consistency_residual": (
        "r = mean_t || G(o_t,o_{t+1}) - a_t ||_2 / 512 over the first 16 "
        "steps of a candidate's predicted exact-SFC rollout"),
}

# ---- predictive-divergence label (privileged only as an OFFLINE LABEL) ---
DIVERGENCE = {
    "definition": (
        "d = mean |curve_pred[:16] - curve_true[:16]|, where curve_pred is "
        "the exact-SFC rollout from the DEPLOYABLE VABE-estimated state and "
        "curve_true is the exact-SFC rollout from the TRUE state. "
        "True state is used ONLY as an offline label; it is never read by "
        "the deployable mechanism or by any blind-test runner."),
    "candidates_per_state_FROZEN": 4,
    "candidate_source": (
        "deterministic linear agent->block approach chunk with frozen "
        "per-candidate Gaussian jitter (sigma 8 px), NO demonstration "
        "retrieval, NO policy, NO teacher"),
    "candidate_rng_seed_FROZEN": 3570003,
    "n_q2_pairs_min_FROZEN": 200,
}

# ---- Q1 / Q2 numeric gates, ALL frozen before any measurement ------------
GATES = {
    "Q1_idm_validity": {
        "constant_baseline": "per-component training-set action mean",
        "mae_relative_improvement_min": 0.10,
        "pearson_corr_min": 0.40,
        "held_out_transitions_min": 800,
        "rule": ("Q1 passes iff held-out IDM MAE <= 0.90 * constant-baseline "
                 "MAE AND flattened Pearson corr(a_hat, a) >= 0.40 AND "
                 "held-out transitions >= 800"),
    },
    "Q2_residual_informativeness": {
        "spearman_rho_min": 0.15,
        "permutation_p_max": 0.05,
        "n_permutations_FROZEN": 2000,
        "permutation_seed_FROZEN": 3570004,
        "residual_std_floor": 1e-6,
        "quartile_gap_rule": ("mean(d | r in top quartile) MUST exceed "
                              "mean(d | r in bottom quartile)"),
        "valid_pairs_min": 200,
        "rule": ("Q2 passes iff std(r) >= 1e-6 AND Spearman(r,d) >= 0.15 "
                 "AND two-sided permutation p < 0.05 AND the quartile gap "
                 "is positive AND valid pairs >= 200"),
        "structural_caveat": (
            "If std(r) < 1e-6 the residual is STRUCTURALLY UNINFORMATIVE: "
            "an exact-physics rollout trivially reproduces the conditioning "
            "action, so ACID's world-model-hallucination premise does not "
            "transfer. This is a mechanism-level falsification, not bad luck."),
    },
    "failure_rule": (
        "If Q1 OR Q2 fails: close direction A with a ZERO-EPISODE NEGATIVE "
        "RELEASE. No runner derivation, no blind preregistration, no seed "
        "consumption, no policy episode, no threshold relaxation, no signal "
        "substitution, no extra probes, no post-hoc gate change."),
    "decision_rule": (
        "PASS = Q1 AND Q2, evaluated ONLY by the frozen thresholds above. "
        "FAIL = otherwise. The decision string is written verbatim into the "
        "premise certificate and is never revised after the fact."),
}

# ---- prospective design, frozen NOW (only used if the premise passes) -----
POOLS = {
    "PREM": [3180000, 3180199],
    "H": [3180200, 3180239],
    "DEV": [3180240, 3180279],
    "B1": [3180300, 3180449],
    "B2": [3180500, 3180649],
}
PROSPECTIVE = {
    "seed_pools_FROZEN": POOLS,
    "seed_novelty_rule": (
        "set-level disjointness against ALL historical seed values scanned "
        "from every 06_pusht JSON; overlap_count MUST be 0. A single upper "
        "bound is NOT sufficient because early rounds used seeds > 3180000."),
    "primary_N_FROZEN": 300,
    "primary_N_rationale": (
        "Prospectively set, citing the v3.56 power illustration: v3.55 at "
        "N=200 with delta +0.0450 needed roughly N=300 for a first p<0.05 "
        "at its observed discordant rate. One single primary test, no "
        "pooling, no seed top-up, no N change after seeing any result."),
    "primary_endpoint": (
        "OFF = frozen 510 --vabe --vabe-arm BR (the v3.54 TIER-1 arm); "
        "ON = derived 512 --vabe --vabe-arm BR --iac. Paired B1+B2."),
    "criteria_and_tier": (
        "VERBATIM from 06_pusht/v353_preregistration.json, asserted "
        "byte-for-byte by the blind preregistration script; C1-C5 and the "
        "Tier rule are NOT re-authored in this round."),
    "cal": "permanently excluded, as in every prior round",
    "dev": "descriptive only, never a stopping rule, never pooled into primary",
}

RULE_BODY = {
    "version": "v3.57",
    "codename": "IAC / Inverse-dynamics Action Consistency",
    "type": "ZERO-EPISODE EXTERNAL-HYPOTHESIS TRANSFER TEST",
    "bearing_surface": "PLANNING_OBJECTIVE / TRANSITION_REALIZABILITY",
    "bearing_note": (
        "v3.56 found all 12 published blind rounds kept the SAME frozen 110 "
        "handcrafted planner. This is the first round targeting the planner "
        "cost itself with an externally-sourced, falsifiable hypothesis. "
        "It is orthogonal to v3.53 STATE_ESTIMATION, v3.55 "
        "COMMITMENT_CADENCE, and all action-value/prior patches."),
    "scientific_caveat_FROZEN_BEFORE_MEASUREMENT": (
        "ACID assumes a LEARNED visual world model that can hallucinate "
        "unrealisable intermediate transitions. The frozen 110/510 planner "
        "instead scores candidates with 86_pusht_bcp.py::rollout -> "
        "fast_step on the SAME pymunk simulator (exact-SFC). The "
        "applicability of ACID's premise is therefore UNKNOWN and is exactly "
        "what Q1/Q2 test. No conclusion is pre-assumed."),
    "frozen_code": FROZEN_CODE,
    "authorising_external_evidence": ANCHOR,
    "published_history_read_only": HISTORY,
    "idm_definition": IDM,
    "predictive_divergence_label": DIVERGENCE,
    "premise_gates": GATES,
    "prospective_design_if_premise_passes": PROSPECTIVE,
    "red_lines": [
        "delta > 0 is a numeric direction ONLY, never significance, never "
        "TIER-1/2, never an effect improvement",
        "p < 0.05 WITH delta < 0 is statistically significant WORSENING",
        "CAL is permanently excluded; DEV is descriptive and never pooled",
        "teacher gain is a privileged upper bound, never deployable lift",
        "one unique pre-registered blind test per round, fresh disjoint seeds",
        "no seed top-up, no p-value pooling, no re-run of a published blind test",
        "no post-hoc criteria/Tier/threshold change",
        "mechanism activation, premise pass, orthogonality certificate, "
        "teacher gain, headroom, DEV positive, audit green, archive md5, "
        "300 DPI figures, deck pages and meta-analysis conclusions are "
        "NONE of them a deployable effect improvement",
        "positive and negative results are both published verbatim",
    ],
    "prohibited_this_round": [
        "no modification of any published Tier / delta / p / CI / seed",
        "no use of published blind results to derive parameters",
        "no teacher arm in the primary endpoint",
        "no CAL tuning",
        "no direction-C policy-class change (requires separate authorisation)",
    ],
    "policy_episodes_authorized_by_this_scope": 0,
    "status": "FROZEN BEFORE ANY v3.57 STATISTIC WAS COMPUTED",
}

rule_sha = hashlib.sha256(
    json.dumps(RULE_BODY, sort_keys=True, ensure_ascii=False,
               separators=(",", ":")).encode("utf-8")).hexdigest()

cert = dict(RULE_BODY)
cert["rule_sha256"] = rule_sha
cert["created_utc"] = datetime.datetime.now(
    datetime.timezone.utc).isoformat()
cert["episodes_run_by_this_script"] = 0
cert["certificate"] = "V357 ZERO-EPISODE SCOPE / FALSIFICATION-GATE FREEZE"

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(cert, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V357 SCOPE FROZEN", rule_sha)
print("status", RULE_BODY["status"])
print("bearing", RULE_BODY["bearing_surface"])
print("Q1", GATES["Q1_idm_validity"]["rule"])
print("Q2", GATES["Q2_residual_informativeness"]["rule"])
print("policy episodes authorized 0")
