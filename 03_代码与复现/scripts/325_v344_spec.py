#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""325 - v3.44 TDB complete prospective preregistration.  ZERO episodes.

MUST be written and frozen BEFORE any v3.44 episode exists -- including
the offline teacher-library generation episodes, which use their own
dedicated seed pool and are never part of any effect estimate.

No DEV early stopping (design fix carried over from v3.43): the single
blind test MUST run once regardless of the CAL/DEV direction.
"""
import ast
import glob
import hashlib
import json
import os
import re
import time

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v344_tdb_preregistration.json")

GEN = list(range(89000, 89060))          # 60, OFFLINE LIBRARY ONLY
CAL = list(range(89100, 89140))
D1 = list(range(89200, 89240))
D2 = list(range(89300, 89340))
B1 = list(range(89400, 89440))
B2 = list(range(89500, 89540))
NEW = sorted(GEN + CAL + D1 + D2 + B1 + B2)

CRITERIA = {
    "C1": "blind delta > 0",
    "C2": "McNemar exact two-sided p < 0.05",
    "C3": "B1 and B2 deltas are both >= 0 and at least one > 0",
    "C4": "ON is not worse than OFF on either pool by more than 1 seed",
    "C5": ("mechanism activation > 0: at least one candidate sequence is "
           "actually drawn from a teacher-library frame on >= 5% of "
           "planning steps (pre-registered, not tuned)"),
}
TIER_RULE = ("5/5 -> TIER-1; 4/5 with C2 -> TIER-2; "
             "otherwise TIER-3 NEGATIVE")

MECHANISM = {
    "name": "TDB (Teacher-Distilled Demonstration Bootstrap)",
    "version": "v3.44",
    "load_bearing_surface": "OFFLINE demonstration action distribution",
    "formula": ("B_aug = UNION(B_official_206_demos, B_teacher_success_traj); "
                "PCA proj + cKDTree rebuilt on the union; "
                "retrieve() and demo_candidates_plus() unchanged"),
    "same_W": True,
    "same_phi": True,
    "same_exact_branch": True,
    "same_action_sequence_postprocessing": True,
    "same_exec": 16,
    "same_horizon": 32,
    "same_knn": 6,
    "same_criteria": "COV_TH=0.90, HOLD_STEPS=5, MAX_STEPS=300",
    "new_hyperparameters": 0,
    "off_path": "byte-identical to frozen 110_pusht_lbx.py (B_official only)",
    "not_a_mechanism": [
        "no re-weighting of the two libraries",
        "no per-episode teacher-frame quota",
        "no change of retrieval key, PCA dim or distance metric",
        "no change of scoring, triggering or committed actions",
        "no threshold / Tier / criterion edits after seeing results",
    ],
}


def scan_historical_seeds():
    """AST-parsed constant ranges + explicit seed-bearing JSON fields.
    Files belonging to v3.44 itself are EXCLUDED so the new seeds are not
    circularly counted as historical."""
    files = []
    for base in ("scripts", "06_pusht", "05_report", "logs"):
        for ext in ("*.py", "*.sh", "*.json", "*.txt"):
            files += glob.glob(os.path.join(ROOT, base, "**", ext),
                               recursive=True)
    files = sorted(set(f for f in files
                       if os.path.isfile(f) and "v344" not in
                       os.path.basename(f)))
    seeds = set()
    for p in files:
        try:
            src = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        if p.endswith(".py"):
            try:
                tree = ast.parse(src)
                for n in ast.walk(tree):
                    if isinstance(n, ast.Call) and \
                            isinstance(n.func, ast.Name) and \
                            n.func.id == "range" and len(n.args) >= 2:
                        a, b = n.args[0], n.args[1]
                        if isinstance(a, ast.Constant) and \
                                isinstance(b, ast.Constant) and \
                                isinstance(a.value, int) and \
                                isinstance(b.value, int):
                            lo, hi = a.value, b.value
                            if 1000 <= lo < 1000000 and 0 < hi - lo <= 1000:
                                seeds.update(range(lo, hi))
            except SyntaxError:
                pass
        for m in re.finditer(r"range\(\s*(\d{4,6})\s*,\s*(\d{4,6})\s*\)",
                             src):
            lo, hi = int(m.group(1)), int(m.group(2))
            if 0 < hi - lo <= 1000:
                seeds.update(range(lo, hi))
        if p.endswith(".json"):
            try:
                d = json.loads(src)
                def walk(o, key=""):
                    if isinstance(o, dict):
                        for k, v in o.items():
                            walk(v, k)
                    elif isinstance(o, list):
                        for v in o:
                            walk(v, key)
                    elif isinstance(o, int) and "seed" in key.lower() and \
                            1000 <= o < 1000000:
                        seeds.add(o)
                walk(d)
            except (ValueError, TypeError):
                pass
    return files, seeds


def main():
    files, hist = scan_historical_seeds()
    overlap = sorted(set(NEW) & hist)
    seed_scan = dict(
        n_files_scanned=len(files),
        n_historical_declared_seeds=len(hist),
        n_new_seeds=len(NEW),
        overlap=overlap,
        clean=(len(overlap) == 0),
        method=("AST constant range() calls + explicit regex ranges + "
                "seed-keyed JSON integers; all v344_* files excluded"),
    )
    assert seed_scan["clean"], "new seeds overlap history: %s" % overlap[:10]

    doc = dict(
        version="V344 TDB COMPLETE PROSPECTIVE PREREGISTRATION",
        written_before_any_v344_episode=True,
        created_local=time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
        mechanism=MECHANISM,
        library_spec=dict(
            source="51_pusht_cem_teacher.run with record extended to pixels",
            env="gym_pusht/PushT-v0, obs_type=pixels_agent_pos",
            generation_seeds=dict(first=GEN[0], last=GEN[-1], n=len(GEN)),
            generation_seed_use=("OFFLINE ASSET CONSTRUCTION ONLY; never "
                                 "enters CAL / DEV / blind / any effect "
                                 "estimate"),
            persisted_fields=["data/images (96x96x3 uint8)",
                              "data/actions (2,) float32",
                              "data/states (2,) agent_pos",
                              "data/episode_start", "data/episode_len"],
            privileged_state_persisted=False,
            privileged_state_read_at_deployment=False,
            keep_only_successful_trajectories=True,
            frozen_after_generation=True,
            sha256_recorded_in="v344_teacher_library_certificate.json",
        ),
        seeds=dict(
            GEN_teacher_library=dict(first=GEN[0], last=GEN[-1], n=len(GEN),
                                     pool="89000-89059"),
            CAL_permanently_excluded=[CAL[0], CAL[-1]],
            D1=[D1[0], D1[-1]],
            D2=[D2[0], D2[-1]],
            B1=[B1[0], B1[-1]],
            B2=[B2[0], B2[-1]],
            n_cal=len(CAL), n_dev=len(D1) + len(D2),
            n_blind=len(B1) + len(B2),
            n_effect_episode_seeds=len(CAL) + len(D1) + len(D2) +
            len(B1) + len(B2),
        ),
        seed_scan=seed_scan,
        pipeline=[
            "0 OFFLINE: generate + freeze teacher library on GEN seeds",
            "1 CAL  : paired OFF/ON, PERMANENTLY EXCLUDED from the effect",
            "2 DEV  : paired OFF/ON, DESCRIPTIVE ONLY, NOT a stopping rule, "
            "never pooled into the primary effect",
            "3 Stage-2 gate: INTEGRITY ONLY (no outcome direction used)",
            "4 ONE blind test B1+B2, MUST run once regardless of DEV",
        ],
        no_stopping_rule=True,
        integrity_only_stage2=True,
        outcome_direction_used_as_gate=False,
        criteria=CRITERIA,
        tier_rule=TIER_RULE,
        statistics=dict(
            test="paired McNemar exact two-sided",
            alpha=0.05,
            delta_ci=("Clopper-Pearson on discordant pairs, mapped to "
                      "paired Delta"),
            ci_comparability=("Same convention as v3.43; NOT comparable to "
                              "the Wilson/Newcombe intervals used in older "
                              "blocks"),
            independent_recompute_required=True,
        ),
        honesty_commitments=[
            "no confirmation-set tuning of any kind",
            "no blind re-run, no seed append, no pool cherry-picking",
            "no threshold / criterion / Tier edits after seeing results",
            "no CAL or DEV pooling into the primary effect",
            "negative results published in full regardless of sign",
            "historical numbers and Tiers (45/60=75%, 17/20, p=0.012939, "
            "Tier 1, teacher 90%) are NEVER back-filled or edited",
            "a green audit is never presented as an effect improvement",
        ],
        negative_result_policy=("Published in full; mechanism activation "
                                "must still be reported so the reader can "
                                "distinguish a null mechanism from an inert "
                                "one"),
        episodes_run=0,
        episodes_run_by_this_script=0,
    )
    body = json.dumps(doc, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    doc["content_self_sha256"] = hashlib.sha256(body).hexdigest()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)
    blob = open(OUT, "rb").read()
    print("scanned files", seed_scan["n_files_scanned"],
          "historical declared seeds", seed_scan["n_historical_declared_seeds"],
          "new seeds", seed_scan["n_new_seeds"],
          "overlap", seed_scan["overlap"])
    print("content_self_sha256", doc["content_self_sha256"])
    print("file sha256", hashlib.sha256(blob).hexdigest())
    print("wrote", OUT)
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
