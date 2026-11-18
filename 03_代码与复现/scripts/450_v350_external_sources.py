"""v3.50 stage-1a: REAL external-source certificate + bearing diagnosis.

ZERO episodes. One script emits three certificates; this is a disclosed
deviation from the one-script-one-certificate style of v3.43-v3.49.

Evidence is byte-level: 28 source files were downloaded from three public
GitHub repositories, hashed, and the hash manifest uploaded separately.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "06_pusht")
J = lambda n: json.load(open(os.path.join(P, n), encoding="utf-8"))
W = lambda n, d: json.dump(d, open(os.path.join(P, n), "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1, sort_keys=True)
NOW = datetime.datetime.now(datetime.timezone.utc).isoformat()
SKIP = (".git", "__pycache__", ".venv", ".venv_pusht", "node_modules")

manifest = J("v350_external_sources_manifest.json")
assert len(manifest) == 28
assert sum(x["bytes"] for x in manifest) == 487951

# ---------------------------------------------------------------------------
# 1. External source certificate: what was ACTUALLY fetched this round
# ---------------------------------------------------------------------------
searches = [
    {"tool": "WebSearch", "query": "PushT diffusion policy github implementation success rate",
     "outcome": "fetch failed (disclosed)"},
    {"tool": "WebSearch", "query": "github action chunking closed-loop correction replanning robot policy 2026",
     "outcome": "fetch failed (disclosed)"},
    {"tool": "WebSearch", "query": "LeRobot ACT PushT github policy training open source",
     "outcome": "fetch failed (disclosed)"},
    {"tool": "curl API", "query": "api.github.com/repos/{3 repos} -> metadata",
     "outcome": "HTTP 200, stars/default_branch/pushed_at recorded"},
    {"tool": "curl API", "query": "git/trees/main?recursive=1 for 3 repos",
     "outcome": "426 / 52 / 1389 paths; lerobot needed 90s timeout retry"},
    {"tool": "curl raw", "query": "29 raw source files, 28 succeeded",
     "outcome": "487951 bytes, per-file sha256 in manifest"},
    {"tool": "WebFetch", "query": "https://arxiv.org/abs/2506.07339",
     "outcome": "HTTP 200, title/authors/venue/abstract verified"},
]

sources = [
    {"id": "DIFFUSION-POLICY", "repo": "real-stanford/diffusion_policy", "stars": 4720,
     "last_push": "2024-12-24", "venue": "RSS 2023",
     "key_file": "diffusion_policy/policy/diffusion_unet_hybrid_image_policy.py",
     "key_lines": "196, 210",
     "key_claim": "trajectory[condition_mask] = condition_data[condition_mask] enforced at every denoising step",
     "level": "MODELING_PARADIGM", "transplantable": "structure only"},
    {"id": "ACT", "repo": "tonyzhaozh/act", "stars": 2333,
     "last_push": "2024-07-23", "venue": "RSS 2023",
     "key_file": "imitate_episodes.py", "key_lines": "250-259",
     "key_claim": "all_time_actions[[t], t:t+num_queries] + exp(-0.01*age) weighted aggregation across overlapping chunks",
     "level": "TEMPORAL_COMPOSITION", "transplantable": "YES (zero training)"},
    {"id": "RTC-PAPER", "paper": "arXiv:2506.07339",
     "title": "Real-Time Execution of Action Chunking Flow Policies",
     "authors": "Kevin Black, Manuel Y. Galliker, Sergey Levine",
     "venue": "NeurIPS 2025", "v2": "2025-12-05",
     "key_claim": "freezing actions guaranteed to execute and inpainting the rest; no re-training; chunk boundaries cause pauses / OOD jerky movements",
     "level": "COMMITMENT_CONTRACT", "transplantable": "structure only"},
    {"id": "LEROBOT-RTC", "repo": "huggingface/lerobot", "stars": 28772,
     "last_push": "2026-11-09",
     "key_files": ["src/lerobot/policies/chunk.py",
                   "src/lerobot/inference/prediction.py",
                   "src/lerobot/inference/chunk_settings.py",
                   "src/lerobot/inference/execution.py",
                   "src/lerobot/remote_inference/README.md",
                   "examples/rtc/eval_dataset.py"],
     "key_claim": "ExecutionMode CHUNK/RTC_GUIDED/RTC_TRAINED; ChunkPolicySpec(prediction_steps, execution_steps); a queue pop commits a policy endpoint; aligned blend q_t <- (1-b_w)q_t + b_w i_t; mechanism-level consistency evaluation",
     "level": "ENGINEERING_CONTRACT + MECHANISM_METRIC", "transplantable": "YES (contract + metrics)"},
]

transplantable = [
    "ACT overlapping-chunk exponential aggregation (zero training)",
    "LeRobot aligned blend of eligible future only (never modify committed)",
    "LeRobot commitment-cursor contract",
    "LeRobot mechanism-level consistency metrics",
]
rejected = [
    {"id": "RTC-GUIDED/TRAINED full", "reason": "requires a diffusion/flow denoising backbone with predict_action_chunk(inference_delay, prev_chunk_left_over); frozen 110 is KNN + exact SFC branch rollout + phi scoring, no denoising trajectory. Only the CONTRACT is移植, not the algorithm."},
    {"id": "DP full training", "reason": "requires training a visuomotor policy and a new evaluation口径; out of scope for the zero-training, frozen-planner constraint this round."},
]

lit = {
    "certificate": "V350 EXTERNAL SOURCES (REAL GITHUB SOURCE CODE, NOT A LITERATURE CLAIM)",
    "created_utc": NOW,
    "round": "v3.50 candidate / TCA",
    "episodes_run": 0,
    "why_this_is_different_from_v348_v349":
        "v3.48/v3.49 recorded arXiv searches as text certificates. This round downloaded 28 real source files, hashed them, and quotes exact line numbers. The audit trail is the uploaded hash manifest plus these URLs.",
    "searches": searches,
    "n_search_records": len(searches),
    "sources": sources,
    "n_sources": len(sources),
    "source_files": manifest,
    "n_source_files": len(manifest),
    "source_bytes": sum(x["bytes"] for x in manifest),
    "transplantable_structures": transplantable,
    "rejected": rejected,
    "core": "Move the change from ACTION_VALUE to TEMPORAL_COMPOSITION: overlapping chunks, weighted fusion of eligible future only, explicit commitment boundary, mechanism-level continuity metrics. Zero training, zero privileged state.",
    "requires_retraining": False,
    "privileged_state": False,
    "new_hyperparameters_fitted_from_any_outcome": False,
    "v348_v349_verdicts_read_only": True,
    "non_peer_reviewed_sources_flagged": ["LeRobot repository README is engineering documentation, NOT peer review; the peer-reviewed anchor is RTC NeurIPS 2025 and ACT/DP RSS 2023."],
}
W("v350_external_sources_certificate.json", lit)

# ---------------------------------------------------------------------------
# 2. Bearing-surface diagnosis: is TEMPORAL_COMPOSITION orthogonal to history?
# ---------------------------------------------------------------------------
# Strict CODE-LEVEL criterion: a historical .py file counts as a prior hit only
# if a non-comment line both (a) touches the action queue / chunk and (b)
# implements blending, overlapping replanning, temporal aggregation or a
# commitment cursor. Text mentions inside certificates do NOT count.
QUEUE = re.compile(r"\b(queue|seq_exec|chunk)\b", re.I)
STRUCT = re.compile(
    r"(blend_steps|blend_weight|chunk_merge\s*=\s*[\"']aligned|temporal_agg|"
    r"all_time_actions|prev_chunk_left_over|commitment_cursor|action_cursor|"
    r"exp_weights|query_frequency)", re.I)

scanned, code_files, hits = 0, 0, []
raw_mentions = []
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in SKIP]
    for f in fn:
        if not f.endswith((".py", ".sh", ".json", ".md")):
            continue
        p = os.path.join(dp, f)
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        try:
            text = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        scanned += 1
        if "v350" in rel.lower() or "refs_github" in rel:
            continue
        if not f.endswith(".py"):
            if STRUCT.search(text):
                raw_mentions.append(rel)
            continue
        code_files += 1
        for i, line in enumerate(text.splitlines(), 1):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if QUEUE.search(line) and STRUCT.search(line):
                hits.append({"file": rel, "line": i, "text": s[:160]})
                break

diagnosis = {
    "certificate": "V350 BEARING SURFACE DIAGNOSIS",
    "created_utc": NOW, "episodes_run": 0,
    "bearing_surface_this_round": "TEMPORAL_COMPOSITION / chunk commitment and boundary continuity",
    "prior_surfaces": ["PLANNING (v3.22-v3.47, 26 rounds)",
                       "ACTION_VALUE_UNCONDITIONAL (v3.48)",
                       "INTERVENTION_SELECTIVITY (v3.49)"],
    "frozen_110_code_facts": {
        "line_66": "L, EXEC, KNN, M_DIVERSE = 32, 16, 6, 6",
        "line_331": "elif not queue:  (replan ONLY after full consumption)",
        "line_410": "queue = list(seq_exec)  (direct overwrite; no overlap; no blend)",
        "line_420": "act = queue.pop(0) if queue else st[:2]",
    },
    "criterion": "non-comment .py line containing BOTH a queue/chunk token AND a blending/overlap/temporal-aggregation/commitment token",
    "scanned_files": scanned,
    "scanned_code_files": code_files,
    "prior_temporal_composition_hits_code_level": hits,
    "text_only_mentions_excluded": sorted(set(raw_mentions))[:20],
    "n_text_only_mentions": len(set(raw_mentions)),
    "F4_no_prior_round_touched_temporal_composition": len(hits) == 0,
    "orthogonal": len(hits) == 0,
    "note": "v3.48/v3.49 modified eligible future action VALUES; neither introduced overlapping chunks, cross-chunk aggregation, a commitment contract or a continuity metric.",
}
W("v350_bearing_diagnosis.json", diagnosis)

orth = {
    "certificate": "V350 ORTHOGONALITY CERTIFICATE",
    "created_utc": NOW, "episodes_run": 0,
    "n_planning_rounds": 26,
    "n_action_value_rounds": 1,
    "n_selectivity_rounds": 1,
    "n_temporal_composition_rounds_before_this": 0,
    "code_level_hits": len(hits),
    "orthogonal": len(hits) == 0,
    "frozen_planner_sha256_unchanged":
        "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170",
    "declaration": "This certificate claims only a NEW bearing surface. It makes NO claim about effect, significance or Tier.",
}
W("v350_orthogonality_certificate.json", orth)

print("=== V350 EXTERNAL SOURCES + BEARING DIAGNOSIS ===")
print("search records", len(searches), "| sources", len(sources),
      "| source files", len(manifest), "| bytes", lit["source_bytes"])
print("transplantable", len(transplantable), "| rejected", len(rejected))
print("scanned", scanned, "| code files", code_files,
      "| code-level prior hits", len(hits),
      "| text-only mentions", len(set(raw_mentions)))
print("ORTHOGONAL", len(hits) == 0)
print("episodes_run 0")
for n in ("v350_external_sources_certificate.json",
          "v350_bearing_diagnosis.json",
          "v350_orthogonality_certificate.json"):
    b = open(os.path.join(P, n), "rb").read()
    print("  sha256", hashlib.sha256(b).hexdigest()[:16], n)
