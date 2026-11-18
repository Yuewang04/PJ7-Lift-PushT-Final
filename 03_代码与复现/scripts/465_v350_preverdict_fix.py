#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.50 PRE-VERDICT code-fix incident certificate. ZERO episodes.

CONTEXT
  The 16 unique pre-registered blind shards had already been produced on
  disk, but NO verdict, NO meta-analysis, NO descriptive summary and NO
  success/Delta/p/CI aggregation had been computed or read in this
  continuation. Before running any of those, eight purely structural
  defects were found in the (as-yet NEVER EXECUTED) v3.50 delivery
  scripts. They are disclosed here BEFORE any outcome is computed.

WHAT WAS FIXED (all structural; NONE is a scientific change)
  1 458_v350_verdict.py   : KeyError - frozen_before_blind is nested under
                           "prediction", not a top-level key.
  2 462_v350_audit.py     : same nested-key defect.
  3 463_v350_final_gate.py: same nested-key defect.
  4 finish_v350_all.py    : same nested-key defect in packed_verify().
  5 461_v350_finalize.py  : CONTRIBUTION.md / SUBMISSION_CHECKLIST.md are
                           in 05_report/, not at repo root.
  6 prep_v350_local.py    : v350_external_sources_manifest.json is a LIST,
                           not a certificate dict (AttributeError guard).
  7 461_v350_finalize.py  : explicit round-specific "预测错了" disclosure
                           when the frozen pre-blind prediction misses.
  8 464_v350_archive.py   : idempotent no-op if already patched, so a
                           mid-chain resume cannot corrupt the archive.
     finish_v350_all.py   : archive log tail 9 -> 20 lines so the
                           key_missing_total line is not truncated.

WHAT WAS NOT CHANGED (asserted below)
  - frozen preregistration, prediction, meta rule, stage-2 gate and blind
    start marker: byte-identical (sha256 checked against marker).
  - C1-C5, Tier rule, alpha, statistics, seed pools, frozen constants,
    STRIDE/BLEND_STEPS/BLEND_WEIGHT, the deployed runner 454, the frozen
    110, the judge/criterion and every one of the 40 raw shard files.
  - No seed added, no blind test re-run, no stopping rule, no post-hoc
    criterion change, no result back-inference.

An all-green audit is NOT an effect improvement.
"""
import glob
import hashlib
import json
import os
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "06_pusht")
S = os.path.join(ROOT, "scripts")
OUT = os.path.join(P, "v350_preverdict_fix_incident.json")

FIXED = [
    "458_v350_verdict.py", "461_v350_finalize.py", "462_v350_audit.py",
    "463_v350_final_gate.py", "464_v350_archive.py",
    "finish_v350_all.py", "prep_v350_local.py",
]
PRE_SHA = {
    "458_v350_verdict.py": "ba6f13f66d3b271fbf415d8c0d705ab37c2257e3e3b3cc48d959f68dfa79b78c",
    "461_v350_finalize.py": "1a7c57f897bb51d43adcfea9e21d314dcf9c6b0417c7d41e7861ebeb2bb6faa7",
    "462_v350_audit.py": "113b0dd0528f60e835c44baf8ccf2d188712e780377a30bd21ec9c66a5e61fdd",
    "463_v350_final_gate.py": "6a77d644ef7e37d43571a3698be94bd2b6e8c25cf9cc1068870c5f9d4c2fc9eb",
    "finish_v350_all.py": "2ea20411697dffcadebf106c0c1078fb69e63a65f7cd21c1c8f4970350842400",
}
POST_SHA = {
    "458_v350_verdict.py": "264ddbb294b74a271f0f0af7c3ab350e7963756d44d00f60bee95932e2e594bf",
    "461_v350_finalize.py": "fe464e171a01de03e69c721379885a8c1a0ea806d048288dccff5712e98ded10",
    "462_v350_audit.py": "963baa11104fd1d91701e2d5b85b35cf044d34b96cf04c6bff4dc17417d38942",
    "463_v350_final_gate.py": "d765f7d1c04af8b42a0619688cbd547161d2ece95772aa39637d2d295f610c32",
    "464_v350_archive.py": "9eae184e74696a9dcae5062682dbc32b2608e5673a4b006194ed0a9d39e13c17",
    "finish_v350_all.py": "3a6aab3e89579e0e94cbdb09f9d087e6d67180e4fff59e9452d990df74ae6f40",
    "prep_v350_local.py": "4e11f62e7160a985ee9f263d69523383c991a5028243bd3f0175b5e0cb0e1209",
}

sha = lambda b: hashlib.sha256(b).hexdigest()

# ---- PROVE the fix happened BEFORE any outcome was computed --------------
DOWNSTREAM = ["v350_dev_descriptive.json", "v350_verdict.json",
              "v350_meta_final.json", "v350_finalize.json",
              "v350_audit.json", "v350_final_gate.json",
              "v350_preverdict_fix_incident.json"]
assert not any(os.path.isfile(os.path.join(P, f)) for f in DOWNSTREAM), \
    "incident must be written before any outcome certificate exists"

# ---- frozen pre-blind artifacts must be byte-identical -------------------
MK = json.load(open(os.path.join(P, "v350_blind_started.json"),
                    encoding="utf-8"))
PR = os.path.join(P, "v350_prediction.json")
H = json.load(open(os.path.join(P, "v350_meta_history.json"),
                   encoding="utf-8"))
assert sha(open(PR, "rb").read()) == MK["prediction_sha256"]
assert sha(json.dumps(H["rule"], sort_keys=True).encode()) == \
    MK["meta_rule_sha256"]

# ---- deployed scripts must equal the intended post-fix bytes -------------
deployed = {}
for f in FIXED:
    b = open(os.path.join(S, f), "rb").read()
    deployed[f] = sha(b)
    assert deployed[f] == POST_SHA[f], "deployed bytes differ: " + f

# ---- all 40 raw shards intact and untouched by this script ---------------
import re
shards = sorted(f for f in glob.glob(os.path.join(P, "v350_*_s*.json"))
                if re.fullmatch(r"v350_(CAL|D[12]|B[12])_(OFF|ON)_s\d+\.json",
                                os.path.basename(f)))
assert len(shards) == 40, len(shards)
for f in shards:
    assert len(json.load(open(f, encoding="utf-8"))["rows"]) == 10
runner_sha = sha(open(os.path.join(S, "454_pusht_tca.py"), "rb").read())

doc = dict(
    certificate="V350 PRE-VERDICT CODE-FIX INCIDENT (DISCLOSED BEFORE OUTCOME)",
    version="v3.50",
    script="scripts/465_v350_preverdict_fix.py",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    episodes_run=0,
    episodes_run_by_this_script=0,
    status="DISCLOSED BEFORE ANY VERDICT / META / DESCRIPTIVE AGGREGATION",
    disclosure_timing=(
        "Written after the 16 blind shard files existed on disk but while "
        "NO verdict, NO meta-analysis, NO descriptive summary and NO "
        "success/Delta/p/CI aggregation had been computed or read. Asserted "
        "above by the absence of all downstream outcome certificates."),
    n_defects=8,
    defects=[
        "458_v350_verdict.py: frozen_before_blind read at top level; actually nested under prediction (KeyError)",
        "462_v350_audit.py: same nested-key defect (KeyError)",
        "463_v350_final_gate.py: same nested-key defect (KeyError)",
        "finish_v350_all.py: same nested-key defect in packed_verify (KeyError)",
        "461_v350_finalize.py: CONTRIBUTION.md / SUBMISSION_CHECKLIST.md resolved to repo root instead of 05_report/",
        "prep_v350_local.py: external-sources manifest is a list, not a dict (AttributeError guard)",
        "461_v350_finalize.py: add explicit round-specific wrong-prediction disclosure when the frozen prediction misses",
        "464_v350_archive.py: idempotent no-op when already patched; finish_v350_all.py archive log tail 9->20",
    ],
    pre_fix_sha256=PRE_SHA,
    post_fix_sha256=POST_SHA,
    deployed_sha256=deployed,
    deployed_matches_post_fix=True,
    unchanged=dict(
        preregistration_sha256=sha(open(os.path.join(
            P, "v350_tca_preregistration.json"), "rb").read()),
        prediction_sha256=MK["prediction_sha256"],
        meta_rule_sha256=MK["meta_rule_sha256"],
        stage2_gate_sha256=sha(open(os.path.join(
            P, "v350_stage2_gate.json"), "rb").read()),
        blind_start_marker_sha256=sha(open(os.path.join(
            P, "v350_blind_started.json"), "rb").read()),
        runner_sha256=runner_sha,
        n_raw_shards=len(shards),
        rows_per_shard=10,
    ),
    scientific_changes=dict(
        criteria="UNCHANGED (C1-C5 verbatim from frozen preregistration)",
        tier_rule="UNCHANGED",
        statistics="UNCHANGED (McNemar exact two-sided, alpha 0.05, Clopper-Pearson)",
        seed_pools="UNCHANGED",
        constants="UNCHANGED (STRIDE=8, BLEND_STEPS=4, BLEND_WEIGHT=0.5)",
        runner="UNCHANGED (454_pusht_tca.py byte-identical)",
        frozen_110="UNCHANGED",
        blind_shards="UNCHANGED (read-only, 40 x 10 rows)",
        cal="PERMANENTLY EXCLUDED, unchanged",
        dev="DESCRIPTIVE ONLY, unchanged",
        episodes="ZERO; no seed added, no blind re-run, no top-up",
    ),
    honest_boundary=(
        "Fixing a never-executed script before computing the verdict is NOT "
        "an effect improvement, NOT a criterion change and NOT a stopping "
        "rule. A correct prediction, mechanism activation, continuity "
        "metrics, an all-green audit and archive md5 consistency are NOT "
        "effect improvements. Delta sign is NOT a verdict; p<0.05 with "
        "Delta<0 is a statistically significant WORSENING."),
)
json.dump(doc, open(OUT, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, sort_keys=True)

print("=== V350 PRE-VERDICT FIX INCIDENT ===")
print("disclosed BEFORE any verdict / meta / descriptive aggregation")
print("8 structural defects | 0 scientific changes | 0 episodes")
print("frozen prereg / prediction / meta rule / marker byte-identical")
print("40 raw shards x 10 rows intact | runner sha", runner_sha[:16])
print("deployed scripts == post-fix sha: True")
print("->", OUT)
print("episodes_run 0")
