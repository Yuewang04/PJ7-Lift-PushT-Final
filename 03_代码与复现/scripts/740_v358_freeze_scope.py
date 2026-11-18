#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""740 - v3.58 PROSPECTIVE scope / preregistration freeze.

FIRST round in 36 to change the POLICY_CLASS / TRAINING_OBJECTIVE layer:
instead of RETRIEVING demonstration chunks with KNN, a TRAINED conditional
diffusion model GENERATES action chunks from (96x96 RGB, agent_pos).  The
frozen exact-SFC planner remains the verifier that scores both retrieved
and learned chunks.

This script freezes EVERY rule BEFORE any training, statistic, episode or
v3.58 artifact exists.  Unlike v3.57, this round AUTHORISES real episodes
(development pool + one unique pre-registered blind test).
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
OUT = os.path.join(PDIR, "v358_scope_preregistration.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# ---- hard temporal gate ---------------------------------------------------
FORBIDDEN = [
    os.path.join(PDIR, "v358_train_certificate.json"),
    os.path.join(PDIR, "v358_runner_derivation.json"),
    os.path.join(PDIR, "v358_off_equivalence.json"),
    os.path.join(PDIR, "v358_mechanism.json"),
    os.path.join(PDIR, "v358_dev_screen.json"),
    os.path.join(PDIR, "v358_blind_verdict.json"),
    os.path.join(PDIR, "v358_meta_pool.json"),
    os.path.join(SDIR, "520_pusht_ldp.py"),
    os.path.join(SDIR, "v358_ldp.py"),
]
FORBIDDEN += sorted(glob.glob(os.path.join(PDIR, "v358_*")))
FORBIDDEN += sorted(glob.glob(os.path.join(RDIR, "v358_*")))
FORBIDDEN += sorted(glob.glob(os.path.join(RDIR, "fig_v3_v358_*")))
FORBIDDEN += sorted(glob.glob(os.path.join(RDIR, "V358_*")))
FORBIDDEN += sorted(glob.glob(os.path.join(PDIR, "v358_*_s*.json")))
existing = [p for p in FORBIDDEN if os.path.exists(p) and p != OUT]
assert not existing, "scope freeze must precede all v3.58 artifacts: %r" % existing

# ---- frozen code lineage --------------------------------------------------
FROZEN_CODE = {
    "110_pusht_lbx.py": sha(os.path.join(SDIR, "110_pusht_lbx.py")),
    "510_pusht_vabe.py": sha(os.path.join(SDIR, "510_pusht_vabe.py")),
    "86_pusht_bcp.py": sha(os.path.join(SDIR, "86_pusht_bcp.py")),
    "91_pusht_bcp_plus.py": sha(os.path.join(SDIR, "91_pusht_bcp_plus.py")),
    "v353_vabe.py": sha(os.path.join(SDIR, "v353_vabe.py")),
    "pusht_demos.hdf5": sha(os.path.join(PDIR, "pusht_demos.hdf5")),
}
assert FROZEN_CODE["110_pusht_lbx.py"] == \
    "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170"
assert FROZEN_CODE["510_pusht_vabe.py"] == \
    "0ac5699411cdec5cb2ce7800fd7e1cf10ae48d9e69a499b79495df2255cbaef9"

# ---- external authorisation (v3.56 meta-analysis, read-only) -------------
META = os.path.join(RDIR, "v356", "v356_meta_analysis.json")
V356 = J(META)
EXTERNAL = {
    "reason_2_verbatim": V356["answers"]["reason_2_load_bearing_surface"],
    "authorised_by_user": (
        "User explicitly chose '真换承重面冲新结果' on 2026-11-10, "
        "authorising a POLICY_CLASS / TRAINING_OBJECTIVE change which "
        "v3.56 section 6 direction C had flagged as requiring separate "
        "authorisation."),
    "external_methods": [
        "S1 Diffusion Policy (real-stanford/diffusion_policy)",
        "S2 ACT / action chunking with transformer (tonyzhaozh/act)",
        "S5 Tube Diffusion Policy",
        "v3.50 archived real GitHub raw sources (28 files)",
    ],
    "meta_certificate_sha256": sha(META),
}

# ---- training data, frozen BEFORE training --------------------------------
TRAIN_DATA = {
    "path": "06_pusht/pusht_demos.hdf5",
    "sha256": FROZEN_CODE["pusht_demos.hdf5"],
    "source": "LeRobot lerobot/pusht v3 (official human demonstrations)",
    "n_episodes": 206,
    "n_frames": 25650,
    "images": "(25650, 96, 96, 3) uint8",
    "actions": "(25650, 2) float32, target agent position in [0, 512]",
    "states": "(25650, 2) float32, agent_pos",
    "split": "by EPISODE (never by frame) to prevent temporal leakage",
    "split_fraction_train": 0.90,
    "split_seed_FROZEN": 3580001,
    "privileged_state_used": False,
    "note": (
        "These are OFFICIAL demonstrations, NOT teacher rollouts and NOT "
        "privileged-state data. Using them to TRAIN a deployable policy "
        "whose inference reads only pixels + agent_pos is legitimate; "
        "the v3.53 VABE precedent established exactly this pattern."),
}

# ---- architecture + training rule, frozen BEFORE training ----------------
MODEL = {
    "class": "conditional DDPM over 32-step action chunks (Diffusion Policy S1)",
    "chunk_shape": [32, 2],
    "action_normalisation": "a/256 - 1  ->  [-1, 1]; inverse clamp to [0, 512]",
    "image_encoder": (
        "Conv2d(3,32,5,stride2,pad2) + ReLU + "
        "Conv2d(32,64,5,stride2,pad2) + ReLU + "
        "Conv2d(64,64,3,stride2,pad1) + ReLU + AdaptiveAvgPool2d(4,4) "
        "-> flatten(1024) -> Linear(1024,128) + ReLU"),
    "conditioning": "concat(image_emb 128, agent_pos/512 2, sinusoidal t_emb 32)",
    "noise_net": (
        "MLP: concat(flat noisy chunk 64, cond 162) = 226 "
        "-> 256 -> 256 -> 64 (ReLU, no dropout)"),
    "diffusion_T": 1000,
    "beta_schedule": "linear 1e-4 -> 0.02",
    "sampler": "DDIM, 20 denoising steps, eta=0",
    "optimizer": "AdamW",
    "learning_rate_FROZEN": 1e-3,
    "batch_size_FROZEN": 256,
    "epochs_FROZEN": 40,
    "loss": "MSE(eps_pred, eps)",
    "torch_seed_FROZEN": 3580002,
    "device": "cuda if available else cpu (deterministic given seeds)",
    "episodes_run_during_training": 0,
}

INFERENCE = {
    "injection_point": (
        "inside run(), immediately after demo_candidates_plus() populates "
        "cands_a; learned chunks are appended as ('LDP', seq, None) and "
        "scored by the SAME frozen exact-SFC phi_of / W.dot(phi) verifier"),
    "n_learned_chunks_per_replan_FROZEN": 6,
    "sample_batch": "all 6 chunks denoised in ONE batched pass",
    "reads_only": ["obs['pixels'] 96x96 RGB", "obs['agent_pos']"],
    "never_reads": [
        "block.angle / block.position of the REAL env", "coverage",
        "reward", "success", "teacher state", "a third simulator"],
    "retrieved_candidates_kept": True,
    "ldp_off_is_literal_no_op": True,
    "rationale": (
        "The frozen planner keeps its depth-2 lookahead and physical "
        "verification; ONLY the source of candidate chunks changes from "
        "KNN retrieval to a TRAINED generative model. This is the "
        "POLICY_CLASS change, not an action-value patch."),
}

# ---- fresh disjoint seed pools -------------------------------------------
POOLS = {
    "H": [3200000, 3200039],       # descriptive development, 40
    "DEV": [3200100, 3200139],     # descriptive, 40
    "B1": [3200200, 3200349],      # blind primary, 150
    "B2": [3200400, 3200549],      # blind primary, 150
}


def add_values(v, out):
    if isinstance(v, bool):
        return
    if isinstance(v, int):
        out.add(int(v))
    elif isinstance(v, float) and float(v).is_integer():
        out.add(int(v))
    elif isinstance(v, list):
        for x in v:
            add_values(x, out)
    elif isinstance(v, dict):
        for x in v.values():
            add_values(x, out)


def walk(obj, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if "seed" in str(k).lower():
                add_values(v, out)
            else:
                walk(v, out)
    elif isinstance(obj, list):
        for v in obj:
            walk(v, out)


hist = set()
files = sorted(glob.glob(os.path.join(PDIR, "*.json")))
files += sorted(glob.glob(os.path.join(RDIR, "v3*", "*.json")))
n_json = 0
for p in files:
    try:
        walk(J(p), hist)
        n_json += 1
    except Exception:
        continue
new_seeds = set()
for lo, hi in POOLS.values():
    new_seeds.update(range(lo, hi + 1))
overlap = sorted(hist & new_seeds)
assert not overlap, "seed pool overlaps history: %r" % overlap[:20]

SEED_RULE = {
    "pools_FROZEN": POOLS,
    "n_json_scanned": n_json,
    "historical_seed_values": len(hist),
    "new_seed_values": len(new_seeds),
    "disjoint_by_set": True,
    "overlap_count": 0,
    "note": (
        "Disjointness is proved on the full historical seed SET, not a "
        "single upper bound, because early rounds used seeds > 3200000 "
        "(e.g. 3427175 and date-like 20261110)."),
}

# ---- primary endpoint, criteria and Tier VERBATIM from v3.53 --------------
R53 = J(os.path.join(PDIR, "v353_preregistration.json"))["rule"]
CRITERIA = dict(R53["primary_endpoint"]["criteria"])
TIER_RULE = R53["primary_endpoint"]["tier_rule"]
assert CRITERIA == {
    "C1": "primary delta > 0",
    "C2": "McNemar exact two-sided p < 0.05",
    "C3": "B1 and B2 deltas both >= 0 and at least one > 0",
    "C4": "ON not worse than OFF on either pool by more than 1 seed",
    "C5": "policy_changed_pairs >= 1 (cov_curve differs on >=1 pair)",
}
PRIMARY = {
    "N_FROZEN": 300,
    "N_rationale": (
        "Prospectively fixed BEFORE any blind result. v3.56's power "
        "illustration showed v3.55 at N=200 needed roughly N=300 for a "
        "first p<0.05 at its observed discordant rate. A first "
        "POLICY_CLASS change deserves at least that power. ONE single "
        "primary test; no pooling, no seed top-up, no N change after "
        "seeing any result."),
    "off_arm": "frozen 510_pusht_vabe.py --vabe --vabe-arm BR (v3.54 TIER-1 arm)",
    "on_arm": "derived 520_pusht_ldp.py --vabe --vabe-arm BR --ldp",
    "paired": True,
    "pools": ["B1", "B2"],
    "criteria": CRITERIA,
    "tier_rule": TIER_RULE,
    "cal": "permanently excluded",
    "dev": "DESCRIPTIVE ONLY, never a stopping rule, never pooled into primary",
    "teacher": "no teacher arm in the primary endpoint",
}

RULE_BODY = {
    "version": "v3.58",
    "codename": "LDP / Learned Diffusion chunk Policy",
    "type": "PROSPECTIVE POLICY_CLASS EXPERIMENT WITH REAL EPISODES",
    "bearing_surface": "POLICY_CLASS / TRAINING_OBJECTIVE",
    "bearing_note": (
        "v3.56 established that all 12 published blind rounds kept the SAME "
        "frozen 110 handcrafted KNN-retrieval planner, while external SOTA "
        "changes POLICY_CLASS / TRAINING_OBJECTIVE. This is the FIRST round "
        "to replace the SOURCE of candidate action chunks with a TRAINED "
        "generative model. It is orthogonal to v3.53 STATE_ESTIMATION, "
        "v3.55 COMMITMENT_CADENCE, v3.57 PLANNING_OBJECTIVE and all "
        "action-value / prior patches."),
    "authorisation": EXTERNAL,
    "frozen_code": FROZEN_CODE,
    "training_data": TRAIN_DATA,
    "model": MODEL,
    "inference": INFERENCE,
    "seed_rule": SEED_RULE,
    "primary_endpoint": PRIMARY,
    "episodes_authorized": (
        "development H+DEV (descriptive) and ONE unique pre-registered "
        "paired blind test B1+B2. No other episode block may be opened."),
    "red_lines": [
        "delta > 0 is a numeric direction ONLY, never significance, never "
        "TIER-1/2, never an effect improvement",
        "p < 0.05 WITH delta < 0 is statistically significant WORSENING",
        "CAL is permanently excluded; DEV is descriptive and never pooled",
        "teacher gain is a privileged upper bound, never deployable lift",
        "one unique pre-registered blind test, fresh disjoint seeds",
        "no seed top-up, no p-value pooling, no re-run of a published blind test",
        "no post-hoc criteria/Tier/N/architecture change",
        "architecture and hyperparameters may ONLY be revised using "
        "training VALIDATION loss, never using any episode outcome",
        "mechanism activation, training loss, audit green, archive md5, "
        "300 DPI figures and deck pages are NOT effect improvements",
        "positive and negative results are both published verbatim",
    ],
    "history_untouched": {
        "v353": "TIER-3 NEGATIVE (4/5)",
        "v354": "TIER-1 (110/160 -> 128/160, delta +0.1125)",
        "v355": "TIER-3 NEGATIVE (4/5)",
        "v356": "zero-episode meta-analysis, no Tier",
        "v357": "zero-episode negative release, no Tier",
        "frozen_main_line": "17/20 vs 7/20, p=0.012939, Tier 1, 45/60=75%",
    },
    "status": "FROZEN BEFORE ANY v3.58 TRAINING, STATISTIC OR EPISODE",
}
rule_sha = hashlib.sha256(json.dumps(
    RULE_BODY, sort_keys=True, ensure_ascii=False,
    separators=(",", ":")).encode("utf-8")).hexdigest()

cert = dict(RULE_BODY)
cert["rule_sha256"] = rule_sha
cert["created_utc"] = datetime.datetime.now(
    datetime.timezone.utc).isoformat()
cert["certificate"] = "V358 PROSPECTIVE SCOPE / PREREGISTRATION FREEZE"
cert["episodes_run_by_this_script"] = 0
cert["policy_episodes_run"] = 0

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(cert, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V358 SCOPE FROZEN", rule_sha)
print("bearing", RULE_BODY["bearing_surface"])
print("seed pool disjoint: %d historical values scanned in %d JSON, overlap 0"
      % (len(hist), n_json))
print("primary N", PRIMARY["N_FROZEN"], "criteria", len(CRITERIA), "C-rules")
print("training data 206 episodes / 25650 frames, 0 policy episodes so far")
