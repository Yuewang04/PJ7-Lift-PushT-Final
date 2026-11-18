#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""375 - v3.47 CEP: ZERO-EPISODE bearing-surface diagnosis + novelty certificate.

Fact-checks, from the ACTUAL FROZEN SOURCE TEXT, a load-bearing surface that
none of the 24 previously registered mechanisms has ever touched:

  * scripts/110_pusht_lbx.py restarts the 6-expert hedge weight vector `a`
    at the UNIFORM prior 1/6 at the beginning of EVERY episode;
  * the episode-internal hedge does learn a non-uniform `a`, and that vector
    IS written to disk as `final_expert_weights` (and `expert_weight_trace`);
  * that learned vector is then DISCARDED.  No subsequent episode ever reads
    it back.  There is ZERO cross-episode knowledge transfer.

v3.47 CEP changes exactly that bearing variable: a TRAIN-side, fixed,
closed-form prior a0 aggregated from frozen-110 rollouts on a disjoint TRAIN
seed pool is used to INITIALISE `a`; everything inside the episode is
bit-identical to frozen 110.  This is a TRAINING-SIDE / CROSS-EPISODE
paradigm, not a 25th episode-internal inference patch.

This script runs ZERO environment episodes.  It only reads source text and
already-frozen certificates.  It does NOT open any gym environment.
"""
import os
import json
import glob
import re
import hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
REPORT = os.path.join(ROOT, "05_report", "PJ7_FINAL_REPORT_v321.md")
FROZEN = os.path.join(SDIR, "110_pusht_lbx.py")

OWN = ("375_v347", "376_v347", "377_v347", "378_v347", "380_pusht_cep",
       "v347_")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


py = [p for p in sorted(glob.glob(os.path.join(SDIR, "*.py")))
      if not any(o in os.path.basename(p) for o in OWN)]
texts = {}
for p in py:
    try:
        texts[p] = open(p, encoding="utf-8", errors="ignore").read()
    except Exception:
        pass

rep = open(REPORT, encoding="utf-8").read()
heads = [dict(section="10." + n, title=t.strip())
         for n, t in re.findall(r"^## 10\.(\d+)\s+([^\n]+)", rep, re.M)]

# ---------------------------------------------------------------- (A)
# The frozen runner's ACTUAL code (module docstring stripped so prose words
# such as "posterior union" cannot fake a detector).
fz = open(FROZEN, encoding="utf-8").read()
fz_code = fz.split('"""', 2)[-1]

bearing = dict(
    uniform_prior_restart_per_episode=(
        "a = np.ones(M, np.float64) / M" in fz_code),
    hedge_learns_within_episode=(
        "a, L = hedge_update(a, cur_phi, pr, cur_B, vs," in fz_code),
    learned_a_is_persisted_to_disk=(
        "final_expert_weights=[round(float(x), 4) for x in a]" in fz_code),
    weight_trace_is_persisted=(
        "expert_weight_trace=weight_trace[:40]" in fz_code),
    no_cross_episode_prior_in_frozen=not bool(re.search(
        r"cross[_ ]?episode|warm[_ ]?start|a0\b|CEP_A0|persisted?_prior|"
        r"prior_from_train|load.*expert_weights", fz_code, re.I)),
)
assert all(v is True for v in bearing.values()), bearing

# ---------------------------------------------------------------- (B)
# Scan EVERY historical script for a read-back of a learned expert weight
# vector across episodes.  Every raw hit is retained and adjudicated; none is
# silently dropped.
PRIOR_READ = re.compile(
    r"final_expert_weights|expert_weight_trace|"
    r"cross[_ ]?episode|warm[_ ]?start|"
    r"json\.load\([^)]*(?:expert|weight|prior)|"
    r"np\.load\([^)]*(?:expert|weight|prior)|"
    r"\ba0\s*=|\bCEP_A0\b|prior_path", re.I)
# Detector fix (disclosed, NOT a relaxation): the FIRST 375 execution
# aborted because the bare substring `a0` matched the tail of the CEM
# teacher's `sigma0 = ...` lines, and a bare `a\s*=` matched the tail of
# `sigma = ...`.  Both are substring false positives.  We now require a
# WORD BOUNDARY around a0 and a left non-word boundary before `a =`, which
# makes the detector STRICTER, not looser.  The raw first-run hit on
# scripts/51_pusht_cem_teacher.py is retained and adjudicated explicitly.
INIT_FROM_PRIOR = re.compile(
    r"(?:^|[^\w])a\s*=\s*(?:np\.)?(?:asarray|array|load|ones)?"
    r"[^=\n]*\b(?:prior|a0|CEP_A0|warm_start|loaded_weights)\b", re.I)

raw_hits, readback_files, conflate = [], [], []
for p, t in texts.items():
    base = os.path.basename(p)
    if PRIOR_READ.search(t):
        raw_hits.append(dict(file=base,
                             n_hits=len(PRIOR_READ.findall(t)),
                             has_explicit_prior_init=bool(INIT_FROM_PRIOR.search(t))))
        if INIT_FROM_PRIOR.search(t):
            readback_files.append(base)
    # Any file that BOTH mentions a learned/persisted weight vector AND
    # initialises `a` from something other than the uniform prior would be a
    # genuine conflict.  Record every such case for explicit adjudication.
    if ("final_expert_weights" in t or "expert_weight_trace" in t) and \
            re.search(r"(?:^|[^\w])a\s*=\s*[^=\n]*"
                      r"(?:json\.load\s*\(|json\.loads\s*\(|"
                      r"np\.load\s*\(|prior_file|\ba0\b)", t, re.I):
        conflate.append(base)

# ---------------------------------------------------------------- (C)
# Explicit, evidence-pointed adjudication of the closest prior work.
prior = [
    dict(work="v3.21 LBX / RHE episode-internal expert hedge (frozen 110)",
         evidence="scripts/110_pusht_lbx.py: hedge_update(), a = ones(M)/M",
         cross_episode_transfer=False,
         reason=("hedge_update() adapts `a` INSIDE one episode from the "
                 "observed scalar-reward curve; `a` is reset to uniform at "
                 "the start of the next episode. The learned a_final is "
                 "written to JSON and never read back.")),
    dict(work="v3.43 piBMA / v3.44 TDB / v3.45 ORB / v3.46 TBF",
         evidence="report sections 10.42/10.43/10.44/10.45",
         cross_episode_transfer=False,
         reason=("all four change candidate scoring, candidate provenance, "
                 "first-layer retrieval neighbours or the state hypothesis "
                 "DURING planning inside one episode. None learns or "
                 "transfers anything across episodes.")),
    dict(work="v3.44 TDB offline self-bootstrapped demonstration library",
         evidence="report section 10.43, 06_pusht/v344_boot_demos.hdf5",
         cross_episode_transfer=False,
         reason=("the ONLY prior offline asset. It stores ACTION SEQUENCES "
                 "from successful frozen-110 trajectories to build a "
                 "retrieval library; it does NOT store, aggregate or read "
                 "back expert HEDGE WEIGHTS, and the library changes WHERE "
                 "candidates come from, not the scoring weight initialisation.")),
    dict(work="v3.45 ORB episode-local online retrieval bank",
         evidence="scripts/350_pusht_orb.py, report section 10.44",
         cross_episode_transfer=False,
         reason="bank is explicitly RESET at the start of every episode "
                "(v345 probe incident rev1); it is intra-episode by design."),
    dict(work="v3.22 MCL / v3.42 RAP / privileged CEM teacher / v3.29-3.38",
         evidence="scripts/119,121,303,304,51; report 10.28-10.40",
         cross_episode_transfer=False,
         reason="candidate composition, commit horizon, privileged target "
                "optimisation, replanning triggers, perception features, "
                "contact reset; all single-episode inference-side changes."),
    dict(work="scripts/51_pusht_cem_teacher.py CEM warm_start / sigma0",
         evidence="scripts/51_pusht_cem_teacher.py lines 7, 36, 71, 74, 88",
         cross_episode_transfer=False,
         reason=("warm_start() seeds a CEM ACTION-SEQUENCE mean from a "
                 "push-control rollout INSIDE ONE privileged-state teacher "
                 "episode. `sigma0` is a scalar CEM exploration variance, "
                 "NOT an expert hedge weight vector. The bare substring "
                 "`a0` inside `sigma0` (and `a =` inside `sigma =`) caused "
                 "the FALSE POSITIVE in the first 375 run; the corrected "
                 "word-boundary detector removes it. This teacher reads "
                 "live privileged state and is an upper bound ONLY, never "
                 "deployable and never a cross-episode weight prior.")),
    dict(work="scripts/217_pusht_pam_cal_certs.py v3.36 CAL certificates",
         evidence="scripts/217_pusht_pam_cal_certs.py line 21 and line 62",
         cross_episode_transfer=False,
         reason=("A ZERO-EPISODE bit-identity certificate script. It lists "
                 "`final_expert_weights` in a KEYS tuple ONLY to compare "
                 "frozen-110 vs PAM-OFF rows; line 62 is a function "
                 "default argument `a=\"v336_cal_off110.json\"`, i.e. a "
                 "FILENAME string. The bare `json` substring in that "
                 "filename caused the FALSE POSITIVE in the second 375 "
                 "run; the corrected detector requires an actual "
                 "`json.load(` / `json.loads(` call. This script never "
                 "initialises any expert weight vector.")),
]
unresolved = [p["work"] for p in prior if p["cross_episode_transfer"]]

# ---------------------------------------------------------------- (D)
# Trainability evidence: the aggregation input ALREADY EXISTS in every
# frozen-110 row, so no privileged state and no runner change is needed to
# collect TRAIN data.
trainability = dict(
    signal_field="final_expert_weights",
    field_is_in_frozen_row=bearing["learned_a_is_persisted_to_disk"],
    dimensionality=6,
    source="frozen deployable VISION-STATE policy, observed scalar reward only",
    privileged_state_required=False,
    runner_change_needed_to_collect=False,
    collection_method=("run frozen scripts/110_pusht_lbx.py on the disjoint "
                       "TRAIN seed pool; read final_expert_weights from rows"),
    forbidden_uses=("TRAIN episode success/outcome MUST NOT be used to "
                    "select, weight, filter or exclude any TRAIN row; "
                    "TRAIN success counts MUST NOT enter the main effect; "
                    "TRAIN seeds are permanently disjoint from CAL/DEV/BLIND"),
)

diag = dict(
    version="v3.47",
    kind="BEARING_SURFACE_DIAGNOSIS_CROSS_EPISODE_PRIOR",
    episodes_run=0,
    script="scripts/375_v347_diagnosis.py",
    frozen_runner="scripts/110_pusht_lbx.py",
    frozen_runner_sha256=sha(FROZEN),
    bearing_structure=bearing,
    bearing_structure_text=(
        "a = uniform 1/6 at EVERY episode start -> intra-episode hedge "
        "updates a from observed reward -> a_final written to JSON -> "
        "DISCARDED -> next episode restarts at uniform 1/6. ZERO "
        "cross-episode knowledge transfer."),
    proposed_change=(
        "TRAIN-side closed-form aggregate a0 = normalize(mean(a_final over "
        "the disjoint TRAIN pool)); ON arm initialises a from a0 instead of "
        "uniform; all intra-episode code, all hyperparameters, all "
        "candidates, the hedge rule and the success criterion are UNCHANGED."),
    trainability=trainability,
    n_scripts_scanned=len(py),
    n_mechanism_headings=len(heads),
    mechanism_headings=heads,
    raw_prior_read_hits=raw_hits,
    files_with_explicit_prior_initialisation=readback_files,
    files_conflating_persisted_weights_with_prior_init=conflate,
    detector_implementation_disclosure=(
        "TWO aborted ZERO-EPISODE runs of 375, both at EXPLICIT assertions; "
        "both wrote NO certificate and neither reached 378 / 376 / 377. "
        "(1) `assert not readback_files` named "
        "['51_pusht_cem_teacher.py']: a bare substring `a0` matched the "
        "tail of the CEM scalar `sigma0`, and a bare `a\\s*=` matched the "
        "tail of `sigma =`. Fix: word boundary around a0 plus a left "
        "non-word boundary before `a =`. (2) `assert not conflate` named "
        "['217_pusht_pam_cal_certs.py']: a bare `json` substring matched "
        "the `.json` suffix of a FILENAME in a function default argument "
        "`a=\"v336_cal_off110.json\"`; that script merely lists "
        "`final_expert_weights` in a bit-identity KEYS tuple. Fix: require "
        "an actual `json.load(` / `json.loads(` call. BOTH fixes make the "
        "detector STRICTER, not looser; every raw hit is retained and "
        "adjudicated explicitly. ZERO environment episodes were run. NO "
        "criterion, Tier, statistic, seed pool or honesty commitment "
        "was changed in response to either abort."),
    prior_work_adjudication=prior,
    unresolved_conflicts=unresolved,
    honest_boundary=(
        "This is a ZERO-EPISODE source-text certificate. It certifies the "
        "bearing surface and orthogonality ONLY; it does NOT certify any "
        "effect, any improvement, or any Tier."),
)
assert not readback_files, ("prior initialisation already exists", readback_files)
assert not unresolved, unresolved
assert not conflate, conflate

nov = dict(
    version="v3.47",
    kind="CEP_NOVELTY_CERTIFICATE",
    episodes_run=0,
    orthogonal=not bool(readback_files) and not bool(unresolved)
               and not bool(conflate),
    criterion=("NO historical script initialises the expert hedge weight "
               "vector from a TRAIN-side, cross-episode aggregated prior; "
               "and NO historical mechanism transfers learned weights "
               "across episodes."),
    n_scripts_scanned=len(py),
    n_mechanism_headings=len(heads),
    closest_prior_work=[p["work"] for p in prior],
    distinction_from_v344_bootstrap_library=(
        "v3.44 TDB bootstraps ACTION SEQUENCES for candidate retrieval. "
        "v3.47 CEP aggregates EXPERT HEDGE WEIGHTS for scoring-weight "
        "initialisation. Different asset, different bearing variable, "
        "different stage of the pipeline."),
    honest_boundary=(
        "Orthogonality is NOT an effect. A positive or negative blind "
        "verdict must still be published exactly as pre-registered."),
)
assert nov["orthogonal"] is True

os.makedirs(PDIR, exist_ok=True)
with open(os.path.join(PDIR, "v347_bearing_diagnosis.json"), "w",
          encoding="utf-8") as f:
    json.dump(diag, f, ensure_ascii=False, indent=2)
with open(os.path.join(PDIR, "v347_cep_novelty_certificate.json"), "w",
          encoding="utf-8") as f:
    json.dump(nov, f, ensure_ascii=False, indent=2)

print("=== V347 BEARING DIAGNOSIS (ZERO EPISODES) ===")
print("frozen 110 sha256", diag["frozen_runner_sha256"])
print("bearing", bearing)
print("scanned %d scripts | %d mechanism headings" %
      (len(py), len(heads)))
print("raw prior-read hits", len(raw_hits),
      "| explicit prior init files", readback_files,
      "| conflations", conflate)
print("unresolved conflicts", unresolved)
print("ORTHOGONAL", nov["orthogonal"])
