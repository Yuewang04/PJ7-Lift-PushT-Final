#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""361 - v3.46 TBF full prospective pre-registration. ZERO episodes.

MUST run BEFORE any effect-evaluation episode.  Criteria / Tier / statistics
/ effect seed pools / pipeline are frozen here and may not be edited later.
This is a BEARING-PARADIGM change, not a 21st incremental patch: the load
bearing variable is the STATE ESTIMATE itself (single-frame hard point
estimate -> cross-frame posterior belief over two physical pi hypotheses).
"""
import os
import json
import glob
import re
import hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v346_tbf_preregistration.json")

NOV = os.path.join(PDIR, "v346_tbf_novelty_certificate.json")
DIAG = os.path.join(PDIR, "v346_bearing_diagnosis.json")
assert os.path.isfile(NOV) and os.path.isfile(DIAG), \
    "360 diagnosis/novelty certificates must exist BEFORE registration"
assert json.load(open(NOV, encoding="utf-8"))["orthogonal"] is True, \
    "novelty certificate must certify orthogonality"
assert json.load(open(DIAG, encoding="utf-8"))["episodes_run"] == 0

# ---- seed pools (ALL brand new, disjoint from every historical claim) ----
PROBE = list(range(92000, 92010))   # technical smoke, NOT an effect seed
CAL = list(range(92100, 92140))     # permanently excluded from the effect
D1 = list(range(92200, 92240))
D2 = list(range(92300, 92340))
B1 = list(range(92400, 92440))
B2 = list(range(92500, 92540))
EFFECT = CAL + D1 + D2 + B1 + B2
ALLNEW = PROBE + EFFECT

# ---- analytic seed-novelty scan over HISTORICAL SEED DECLARATIONS ------
# Same declared-field / seed-pool parsing convention as v3.45 341.  A naive
# "any 5-digit integer" scan is disclosed separately as NON-AUTHORITATIVE:
# it also matches pixel coordinates, manifest byte counts and this version's
# own files, so it is NEVER used for the overlap decision.
OWN = ("360_v346", "361_v346", "362_v346", "370_pusht_tbf", "v346_")
json_files = sorted(glob.glob(os.path.join(PDIR, "*.json")))
py_files = [f for f in sorted(glob.glob(os.path.join(SDIR, "*.py")))
            if not any(o in os.path.basename(f) for o in OWN)]
scan_files = json_files + py_files

claimed = set()


def collect(v):
    if isinstance(v, bool):
        return
    if isinstance(v, int):
        if 10000 <= v <= 99999:
            claimed.add(v)
    elif isinstance(v, float) and v.is_integer():
        collect(int(v))
    elif isinstance(v, str) and re.fullmatch(r"\d{5}", v.strip()):
        collect(int(v.strip()))
    elif isinstance(v, (list, tuple)):
        for x in v:
            collect(x)
    elif isinstance(v, dict):
        for k, x in v.items():
            collect(x)
            if isinstance(k, str) and k.lower() in ("first", "last") \
                    and isinstance(x, int) and isinstance(v.get("n"), int):
                lo, hi = v.get("first"), v.get("last")
                if lo is not None and hi is not None and 0 < hi - lo <= 500:
                    claimed.update(range(int(lo), int(hi) + 1))


def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(k, str) and "seed" in k.lower():
                collect(v)
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)


for f in json_files:
    if any(o in os.path.basename(f) for o in OWN):
        continue
    try:
        walk(json.load(open(f, encoding="utf-8")))
    except Exception:
        pass
for f in py_files:
    try:
        t = open(f, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    for m in re.finditer(r"range\(\s*(\d{5})\s*,\s*(\d{5})\s*\)", t):
        a, b = int(m.group(1)), int(m.group(2))
        if 0 < b - a <= 500:
            claimed.update(range(a, b))
    for m in re.finditer(
            r"(?:SEEDS|CAL|D1|D2|B1|B2|GEN|PROBE)\w*\s*=\s*"
            r"\[([0-9,\s]+)\]", t):
        for x in re.findall(r"\d{5}", m.group(1)):
            collect(int(x))

overlap = sorted(set(ALLNEW) & claimed)
assert not overlap, ("seed reuse detected", overlap[:20])

naive = set()
for f in scan_files:
    try:
        t = open(f, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    for m in re.finditer(r"(?<!\d)(\d{5})(?!\d)", t):
        naive.add(int(m.group(1)))
naive_overlap = sorted(set(ALLNEW) & naive)

body = dict(
    version="v3.46", revision=0,
    kind="FULL PROSPECTIVE PRE-REGISTRATION / TBF BEARING-PARADIGM CHANGE",
    episodes_run=0,
    registered_before_any_effect_episode=True,
    registration_disclosure=(
        "The FIRST execution of 360 aborted with a local field-name "
        "KeyError in the novelty adjudication list comprehension. It wrote "
        "NO certificate, ran ZERO episodes, and did not reach 361 or 362. "
        "The field reference was corrected and the chain re-run; no "
        "criterion, Tier, statistic, seed pool or honesty commitment was "
        "changed by that correction. The analytic seed-novelty scan "
        "accepts ONLY explicit "
        "seed fields / seed-pool declarations (same convention as v3.45 341); "
        "a naive any-5-digit scan is disclosed below as non-authoritative "
        "because it also matches pixel coordinates and manifest byte counts. "
        "The 360 bearing-surface diagnosis and novelty certificate were "
        "written and verified BEFORE this registration. Zero effect episodes "
        "had run before this file was written."),
    mechanism=dict(
        name=("TBF / Temporal Belief Filtering over pi hypotheses "
              "(bearing-paradigm change, NOT an incremental patch)"),
        one_line=(
            "Instead of committing every planning step to ONE hard-decided "
            "point state, each candidate is rolled out TWICE - on the two "
            "physical pi-hypothesis states st and "
            "alt_state(st, c_vis, cands, flip) - and scored with "
            "b*v_main + (1-b)*v_alt, where b is a Beta(1,1) posterior "
            "belief accumulated ACROSS executed chunks. The belief is "
            "updated only from the already-observable difference between "
            "predicted and measured coverage gain of the executed chunk "
            "(one vote to whichever hypothesis predicted better)."),
        off_arm="bit-identical to frozen 110_pusht_lbx.py (--tbf absent)",
        on_arm=("--tbf: dual-hypothesis exact rollouts + posterior-weighted "
                "score + cross-frame belief; everything else frozen"),
        new_hyperparameters=0,
        belief_prior="Beta(1,1) => b = (n_main + 1) / (n_main + n_alt + 2)",
        belief_update_signal=(
            "per executed chunk: |pred_gain_main - real_gain| vs "
            "|pred_gain_alt - real_gain|; one vote to the smaller error; "
            "ties are discarded; NO threshold, NO temperature, NO weight"),
        frozen_quantities=[
            "W", "phi_of", "top_B=6 (lb_B=2)", "EXEC=16", "L=32",
            "KNN=6", "M_DIVERSE=6", "clip(+-60) OCVC",
            "AP metric", "official global cKDTree",
            "COV_TH=0.90", "HOLD_STEPS=5", "MAX_STEPS=300",
            "single_frame_flip hard decision (still computed, never removed)",
            "estimate() calibration", "hedge / polish / LBX / park / mp",
            "clip(0,512) action bound",
        ],
        belief_reset_per_episode=True,
        belief_persists_across_episodes=False,
        scoring="frozen W.phi computed on BOTH hypothesis states, then "
                "posterior-weighted; no new learned weight",
        deployability=(
            "reads ONLY 96x96 RGB, agent_pos and the scalar reward; "
            "the second simulator is used for model-based planning ONLY; "
            "no privileged state is read (alt_state is derived from the "
            "frozen visual calibration, exactly as in post-hoc TD replay)"),
    ),
    changed_variable=(
        "the STATE ESTIMATE used for branch scoring: single-frame "
        "hard-decided point state -> cross-frame posterior belief over "
        "the two physical pi hypotheses, with dual exact rollouts"),
    why_not_incremental=(
        "v3.22-v3.45 all changed candidates / weights / perception / "
        "libraries / replanning while keeping the point state st fixed "
        "(certified in v346_bearing_diagnosis.json). v3.43 piBMA used a "
        "FIXED 0.5/0.5 marginalisation recomputed independently each step; "
        "TBF adds a MEASURED-FEEDBACK posterior accumulated across the "
        "episode, which is a different decision variable."),
    seeds=dict(PROBE_technical=PROBE, CAL_excluded=CAL,
               D1=D1, D2=D2, B1=B1, B2=B2,
               n_effect_episode_pools=5, n_effect_seeds=len(EFFECT),
               n_probe_seeds=len(PROBE),
               historical_declared_seed_numbers=len(claimed),
               overlap=overlap,
               coarse_5digit_scan=dict(
                   disclosed_as_non_authoritative=True,
                   reason=("a naive any-5-digit scan also matches pixel "
                           "coordinates, manifest byte counts and this "
                           "version's own files; it is NOT a seed "
                           "declaration and is excluded from the overlap "
                           "decision"),
                   naive_overlap=naive_overlap)),
    criteria=dict(
        C1="blind delta > 0",
        C2="McNemar exact two-sided p < 0.05",
        C3="B1 and B2 deltas are both >= 0 and at least one > 0",
        C4="ON is not worse than OFF on either pool by more than 1 seed",
        C5=("mechanism activation > 0: the cross-frame belief left its "
            "0.5 prior on >= 5% of planning steps "
            "(belief_nonprior_plans / plans >= 0.05) AND at least one "
            "measured-feedback belief update occurred "
            "(belief_updates >= 1). Pre-registered, not tuned."),
    ),
    tier_rule=("5/5 -> TIER-1; 4/5 with C2 -> TIER-2; "
               "otherwise TIER-3 NEGATIVE"),
    statistics=dict(
        test="paired McNemar exact two-sided",
        alpha=0.05,
        ci="Clopper-Pearson on discordant pairs, mapped to paired Delta",
        ci_level=0.95,
        comparability=("same convention as v3.43/v3.44/v3.45; NOT "
                       "comparable to older Wilson/Newcombe blocks"),
        N_blind=80,
    ),
    pipeline=[
        "360 bearing-surface diagnosis + novelty certificate (zero episode)",
        "361 pre-registration (zero episode, BEFORE any effect episode)",
        "362 assertion-based runner derivation from frozen 110 (zero episode)",
        "363 OFF bit-identity + PROBE technical smoke (NOT effect seeds)",
        "CAL on 92100..92139 (permanently excluded from the effect)",
        "D1/D2 DEV descriptive ONLY - is_gate=False, cannot stop the blind",
        "Stage-2 INTEGRITY-ONLY gate (outcome direction is NOT a gate)",
        "ONE and only ONE blind test on B1+B2 (80 paired seeds)",
        "verdict by the frozen criteria/Tier above; publish positive OR negative",
        "independent recompute + mechanism attribution certificate",
    ],
    honesty_commitments=[
        "no confirmation-set tuning of any kind",
        "no additional seeds after the blind test",
        "no blind-test re-fishing or selective pooling",
        "no post-hoc change of criteria, Tier, statistics or seed pools",
        "CAL is permanently excluded from the primary effect",
        "DEV is descriptive only and is never merged into the effect",
        "the blind test MUST run regardless of DEV direction",
        "negative results are published verbatim, not spun",
        "historical numbers/Tiers (45/60=75%, 17/20 vs 7/20, p=0.012939, "
        "Tier 1, teacher 90%, v3.22-v3.45) are not edited",
        "a green audit / 100% dual-rollout coverage is NOT an effect improvement",
        "a high belief activation (C5) is NOT an effect improvement",
        "asset or integrity incidents are disclosed, never reported as outcomes",
        "the dual rollout never reads privileged state; teacher mode is "
        "excluded from the deployable effect evaluation",
    ],
    historical_results_untouched=True,
    blind_tests_allowed=1,
)
canon = json.dumps(body, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
body["content_self_sha256"] = hashlib.sha256(canon).hexdigest()
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(body, f, ensure_ascii=False, indent=2, sort_keys=True)
print("scanned", len(scan_files), "files | historical DECLARED seeds",
      len(claimed), "| new seeds", len(ALLNEW), "| overlap", overlap)
print("coarse 5-digit scan overlap (disclosed, non-authoritative):",
      naive_overlap)
print("content_self_sha256", body["content_self_sha256"])
print("wrote", OUT, "| episodes run: 0")
