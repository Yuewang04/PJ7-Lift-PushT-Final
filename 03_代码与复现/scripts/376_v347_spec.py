#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""376 - v3.47 CEP full PROSPECTIVE pre-registration. ZERO episodes.

MUST run BEFORE any effect-evaluation episode (and before the TRAIN pool).
Criteria / Tier / statistics / effect seed pools / TRAIN pool / aggregation
rule / pipeline / meta-analysis rule are FROZEN here and may not be edited
afterwards.

This is a TRAINING-SIDE BEARING-PARADIGM change: the load-bearing variable is
the INITIALISATION OF THE SCORING-WEIGHT VECTOR ACROSS EPISODES (uniform
restart -> fixed TRAIN-derived cross-episode prior), not a 25th patch to
episode-internal inference.
"""
import os
import json
import glob
import re
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v347_cep_preregistration.json")

NOV = os.path.join(PDIR, "v347_cep_novelty_certificate.json")
DIAG = os.path.join(PDIR, "v347_bearing_diagnosis.json")
META = os.path.join(PDIR, "v347_meta_history.json")
assert os.path.isfile(NOV) and os.path.isfile(DIAG), \
    "375 diagnosis/novelty certificates must exist BEFORE registration"
assert json.load(open(NOV, encoding="utf-8"))["orthogonal"] is True, \
    "novelty certificate must certify orthogonality"
assert json.load(open(DIAG, encoding="utf-8"))["episodes_run"] == 0
assert os.path.isfile(META), \
    "378 meta-analysis rule must be frozen BEFORE registration"

# ---- seed pools (ALL brand new, disjoint from every historical claim) ----
PROBE = list(range(93000, 93010))    # technical smoke, NOT an effect seed
TRAIN = list(range(93100, 93180))    # 80 TRAIN seeds, TRAINING DATA ONLY
CAL = list(range(93200, 93240))      # permanently excluded from the effect
D1 = list(range(93300, 93340))
D2 = list(range(93400, 93440))
B1 = list(range(93500, 93540))
B2 = list(range(93600, 93640))
EFFECT = CAL + D1 + D2 + B1 + B2
ALLNEW = PROBE + TRAIN + EFFECT

# ---- analytic seed-novelty scan over HISTORICAL SEED DECLARATIONS -------
# Same declared-field / seed-pool parsing convention as v3.45 341 and v3.46
# 361.  A naive "any 5-digit integer" scan is disclosed separately as
# NON-AUTHORITATIVE: it also matches pixel coordinates, manifest byte counts
# and this version's own files, so it is NEVER used for the overlap decision.
OWN = ("375_v347", "376_v347", "377_v347", "378_v347", "379_v347",
       "380_pusht_cep", "381_v347", "382_v347", "383_v347", "384_v347",
       "385_v347", "v347_")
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
            r"(?:SEEDS|CAL|D1|D2|B1|B2|GEN|PROBE|TRAIN)\w*\s*=\s*"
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

# ---- frozen aggregation rule -------------------------------------------
AGGREGATION = (
    "a0 = normalize( mean_{e in TRAIN}( final_expert_weights[e] ) ), where "
    "normalize(v) = v / sum(v). All 80 TRAIN episodes are used, with NO "
    "weighting, NO filtering, NO outcome peeking, NO success-based "
    "selection, NO regularisation, NO temperature, NO learning rate, NO "
    "hyperparameter search and NO per-seed tuning. Missing rows are a hard "
    "failure, not an imputation. a0 is a FIXED 6-vector frozen in "
    "06_pusht/v347_cep_prior.json BEFORE any CAL/DEV/BLIND episode."
)

C1 = "blind delta > 0"
C2 = "McNemar exact two-sided p < 0.05"
C3 = "B1 and B2 deltas are both >= 0 and at least one > 0"
C4 = "ON is not worse than OFF on either pool by more than 1 seed"
C5 = ("mechanism activation > 0: the ON arm initialises a from the frozen "
      "TRAIN-derived a0 (not uniform) on 100% of episodes, a0 differs from "
      "uniform by L1 >= 0.01, and the committed candidate-family distribution "
      "differs between OFF and ON on at least one paired episode "
      "(pre-registered, not tuned)")

body = dict(
    version="v3.47", revision=0,
    kind="FULL PROSPECTIVE PRE-REGISTRATION / CEP TRAINING-SIDE "
         "BEARING-PARADIGM CHANGE",
    episodes_run=0,
    registered_before_any_effect_episode=True,
    created_utc=datetime.datetime.utcnow().isoformat() + "Z",
    registration_disclosure=(
        "TWO ZERO-EPISODE runs of 375 ABORTED at EXPLICIT assertions; "
        "neither wrote a certificate and neither reached 378 / 376 / 377. "
        "(1) `assert not readback_files` named "
        "['51_pusht_cem_teacher.py']: the bare substring `a0` matched the "
        "tail of the CEM scalar `sigma0` and a bare `a\\s*=` matched the "
        "tail of `sigma =`. (2) `assert not conflate` named "
        "['217_pusht_pam_cal_certs.py']: a bare `json` substring matched "
        "the `.json` suffix of a FILENAME in a function default argument; "
        "that script only lists `final_expert_weights` in a bit-identity "
        "KEYS tuple. Both were SUBSTRING FALSE POSITIVES in the NOVELTY "
        "DETECTOR, not conflicts in prior work. Fixes (disclosed in "
        "v347_bearing_diagnosis.json): word boundary around a0, left "
        "non-word boundary before `a =`, and require an actual "
        "`json.load(` call. BOTH fixes make the detector STRICTER, not "
        "looser; every raw hit is retained and adjudicated. 375 (final "
        "rerun), 378 (meta-analysis rule) and this 376 then all ran with "
        "ZERO environment episodes. No runner, no TRAIN episode, no "
        "CAL/DEV/BLIND episode and no outcome was observed before this "
        "registration was frozen. NO criterion, Tier, statistic, seed "
        "pool or honesty commitment was changed in response to either "
        "abort."),
    bearing_variable=(
        "cross-episode initialisation of the 6-expert hedge weight vector "
        "a: uniform 1/6 restart (frozen 110) -> fixed TRAIN-derived a0 (ON). "
        "Everything INSIDE an episode is bit-identical to frozen 110."),
    frozen_runner="scripts/110_pusht_lbx.py",
    frozen_runner_sha256_required=
    "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170",
    derived_runner="scripts/380_pusht_cep.py",
    derivation_rule=(
        "377 derives 380 from the frozen 110 by ASSERTED exact substitutions "
        "only. OFF path (no --cep) must be bit-identical to frozen 110 on "
        "all 23 PROBE-compared row fields. The ONLY behavioural change on "
        "the ON path is the initial value of `a`; the intra-episode "
        "hedge_update rule, all hyperparameters, candidate generation, "
        "exact rollout scoring, lookahead, polish and success criterion are "
        "UNCHANGED."),
    seed_pools=dict(
        PROBE=dict(first=PROBE[0], last=PROBE[-1], n=len(PROBE),
                   role="technical smoke only, NOT an effect seed"),
        TRAIN=dict(first=TRAIN[0], last=TRAIN[-1], n=len(TRAIN),
                   role="TRAINING DATA ONLY, permanently excluded from the "
                        "effect; runs FROZEN 110 (not the derived runner)"),
        CAL=dict(first=CAL[0], last=CAL[-1], n=len(CAL),
                 role="calibration, PERMANENTLY EXCLUDED from the effect"),
        D1=dict(first=D1[0], last=D1[-1], n=len(D1),
                role="DEV descriptive ONLY, NOT a stopping rule"),
        D2=dict(first=D2[0], last=D2[-1], n=len(D2),
                role="DEV descriptive ONLY, NOT a stopping rule"),
        B1=dict(first=B1[0], last=B1[-1], n=len(B1),
                role="unique pre-registered blind pool 1"),
        B2=dict(first=B2[0], last=B2[-1], n=len(B2),
                role="unique pre-registered blind pool 2")),
    n_new_seeds=len(ALLNEW),
    n_effect_seeds=len(EFFECT),
    n_train_seeds=len(TRAIN),
    n_blind_pairs=len(B1) + len(B2),
    seed_novelty=dict(
        method="declared seed fields + seed-pool declarations only",
        n_historical_declared_seeds=len(claimed),
        overlap=overlap,
        coarse_5digit_scan_overlap=naive_overlap,
        coarse_scan_disclaimer=(
            "NON-AUTHORITATIVE, disclosed only. The coarse scan matches "
            "pixel coordinates, manifest byte counts and this version's own "
            "files; it is NEVER used for the overlap decision.")),
    train_pool_discipline=dict(
        train_seeds_permanently_disjoint_from=
        ["CAL", "D1", "D2", "B1", "B2", "confirmation set",
         "teacher 90% pool", "historical 45/60 pool"],
        train_data_used_for="final_expert_weights ONLY",
        train_success_counts_used_for_effect=False,
        train_success_counts_used_for_row_selection=False,
        train_outcome_peeking=False,
        privileged_state_used=False,
        teacher_or_confirmation_contact=False,
        a0_frozen_before_any_cal_dev_blind_episode=True,
        aggregation_rule=AGGREGATION,
        aggregation_has_hyperparameters=False,
        new_hyperparameters=0,
        statement=(
            "TRAIN episodes exist ONLY to produce a0. Their success/failure "
            "outcomes are NEVER used to select, weight, filter or exclude "
            "TRAIN rows, NEVER used to tune any parameter, and NEVER merged "
            "into the main effect. This is a fixed closed-form aggregate, "
            "not confirmation-set tuning.")),
    statistical_protocol=dict(
        design="paired OFF/ON on identical seeds, one single blind test",
        test="McNemar exact two-sided on discordant pairs",
        alpha=0.05,
        ci="95% Clopper-Pearson on discordant pairs, mapped to paired Delta",
        ci_method_label=("Clopper-Pearson on discordant pairs, mapped to "
                         "paired Delta"),
        same_protocol_as=["v3.43", "v3.44", "v3.45", "v3.46"],
        not_comparable_to="older Wilson / Newcombe blocks",
        independent_recomputations=3,
        n_blind_tests=1,
        no_seed_append_after_blind=True,
        no_confirmation_set_tuning=True,
        dev_is_descriptive_only=True,
        cal_permanently_excluded=True,
        no_posthoc_criterion_change=True),
    criteria=dict(detail=dict(C1=C1, C2=C2, C3=C3, C4=C4, C5=C5),
                  n_checks=5,
                  tier_rule=("5/5 -> TIER-1; 4/5 with C2 -> TIER-2; "
                             "otherwise TIER-3 NEGATIVE")),
    mechanism_activation_metric=dict(
        on_initial_a_equals_a0=True,
        l1_from_uniform=">= 0.01",
        policy_changed=("family_picks distributions differ between OFF and "
                        "ON on at least one paired episode"),
        note=("Activation proves the mechanism RAN. It does NOT prove an "
              "effect and cannot change the Tier.")),
    meta_analysis_rule=dict(
        rounds=["v3.43 piBMA", "v3.44 TDB", "v3.45 ORB", "v3.46 TBF",
                "v3.47 CEP"],
        protocol="identical N=80 paired McNemar exact + Clopper-Pearson CI",
        inclusion_rule=("ALL five rounds are included regardless of their "
                        "outcome; no round may be excluded post hoc; the "
                        "rule is frozen in 06_pusht/v347_meta_history.json "
                        "BEFORE the v3.47 blind test"),
        pooling="fixed-effect pooling of discordant pairs (gained/lost sums)",
        heterogeneity="Cochran Q and I2 on inverse-variance weighted deltas",
        descriptive_only=True,
        not_a_stopping_rule=True,
        cannot_change_any_tier=True,
        honest_boundary=("A pooled CI that does not cross zero would still "
                         "NOT constitute an effect improvement for any "
                         "individual round, and no Tier may be changed by "
                         "meta-analysis.")),
    negative_result_policy=(
        "Any TIER-3 NEGATIVE verdict is published verbatim, with the exact "
        "delta, p, CI, both pool directions, C1-C5 and activation rates. "
        "A positive delta alone is NOT significance, NOT Tier-1/2 and NOT "
        "an effect improvement. Green audits, all_pass gates, matching "
        "archive md5, high activation rates and satisfying post-hoc "
        "attribution are NEVER written as an effect improvement."),
    honesty_commitments=[
        "confirmation set (17/20 vs 7/20) is NEVER touched",
        "CAL is PERMANENTLY EXCLUDED from the effect",
        "DEV is descriptive ONLY and is NOT a stopping rule",
        "the blind test runs EXACTLY ONCE on B1+B2",
        "NO seed append, NO blind re-run, NO outcome-based re-pull",
        "NO post-hoc criterion / Tier / statistic change",
        "historical numbers, Tiers and pre-registration sha are NEVER "
        "back-filled or modified",
        "teacher 90% remains an upper bound on a filtered initial-state "
        "pool, NOT a deployable universal success rate",
        "historical 45/60 = 75% remains a cross-block pooled level estimate",
        "OFF path is bit-identical to frozen 110",
        "meta-analysis is descriptive and cannot change any Tier",
        "TRAIN outcomes are never used for tuning or as effect evidence",
    ],
)

# Self-hash over the canonical body (excluding the hash field itself).
blob = json.dumps(body, ensure_ascii=False, sort_keys=True,
                  separators=(",", ":")).encode("utf-8")
body["content_self_sha256"] = hashlib.sha256(blob).hexdigest()

os.makedirs(PDIR, exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(body, f, ensure_ascii=False, indent=2)

print("=== V347 CEP PROSPECTIVE PRE-REGISTRATION (ZERO EPISODES) ===")
print("scanned %d JSON + %d PY | historical DECLARED seeds %d" %
      (len(json_files), len(py_files), len(claimed)))
print("new seeds %d (effect %d, TRAIN %d, blind pairs %d)" %
      (len(ALLNEW), len(EFFECT), len(TRAIN), len(B1) + len(B2)))
print("overlap", overlap)
print("coarse 5-digit scan overlap (disclosed, non-authoritative):",
      naive_overlap)
print("C1-C5 frozen | tier rule frozen | statistic frozen | meta rule frozen")
print("content_self_sha256", body["content_self_sha256"])
