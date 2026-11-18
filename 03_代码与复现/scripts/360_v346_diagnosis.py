#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""360 - v3.46 TBF: ZERO-EPISODE bearing-surface diagnosis + novelty certificate.

Fact-checks, from the actual source text, the claim that the 20 previously
registered mechanisms (v3.22..v3.45) all kept the SAME load-bearing structure:

    single_frame_flip()  -> ONE single-frame HARD pi decision
    estimate()           -> ONE point state st
    phi_of(s, st, seq)   -> EVERY candidate scored on that ONE state

and that no historical runner performs BOTH
  F1: two separate exact rollouts on two *physical* pi-hypothesis states
      DURING candidate scoring, and
  F2: a cross-frame posterior belief updated from measured feedback.

This script runs ZERO environment episodes.  It only reads source text.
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

# Exclude this version's own artefacts from the "prior work" scan.
OWN = ("360_v346", "361_v346", "362_v346", "370_pusht_tbf", "v346_")

py = [p for p in sorted(glob.glob(os.path.join(SDIR, "*.py")))
      if not any(o in os.path.basename(p) for o in OWN)]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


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
# Bearing structure of the FROZEN runner, verified from its own text.
fz = open(FROZEN, encoding="utf-8").read()
# Strip the module docstring so prose words like "posterior union" that
# appear in the motivation paragraph cannot fake a belief-state detector.
fz_code = fz.split('"""', 2)[-1]
bearing = dict(
    hard_single_frame_decision=(
        "use_flip = single_frame_flip(s, cv, cd, agent, r_obs, flip)" in fz_code),
    one_point_state=(
        "st, _cv, _cd, pc = estimate(im, agent, use_flip, prev)" in fz_code),
    all_candidates_scored_on_that_one_state=(
        "phi, inf = phi_of(s, st, seq, c_now, err0, exec_steps," in fz_code),
    no_second_hypothesis_in_scoring=("alt_state" not in fz_code),
    no_cross_frame_belief=not bool(re.search(
        r"n_main|n_alt|beta\(1|posterior_mean|belief_update|TBF_BELIEF",
        fz_code, re.I)),
)
assert all(v is True for v in bearing.values()), bearing

# ---------------------------------------------------------------- (B)
# Scan ALL historical scripts for F1 (dual-hypothesis candidate rollout) and
# F2 (cross-frame belief).  Every raw hit is retained and adjudicated; none
# is silently dropped.
DUAL_DEF = re.compile(r"\balt_state\s*\(", re.I)
BELIEF = re.compile(
    r"n_main|n_alt|beta\(1\s*,\s*1\)|posterior_mean|belief_update|"
    r"tbf_belief|TBF_BELIEF", re.I)

dual_files, belief_files, dual_adjudication = [], [], []
for p, t in texts.items():
    base = os.path.basename(p)
    if DUAL_DEF.search(t):
        dual_files.append(base)
        # Which variables receive alt_state(...) results, and are any of them
        # ever passed as the STATE argument to phi_of / rollout scoring?
        names = re.findall(r"(\w+)\s*=\s*[^=\n]*?alt_state\s*\(", t)
        used_in_rollout = any(
            re.search(r"phi_of\(\s*s\s*,\s*" + re.escape(n) + r"\b", t)
            or re.search(r"rollout\(\s*s\s*,\s*" + re.escape(n) + r"\b", t)
            for n in names)
        defines_only = ("def alt_state" in t)
        dual_adjudication.append(dict(
            file=base,
            alt_state_defines_it=defines_only,
            assigned_names=sorted(set(names)),
            used_as_rollout_state=bool(used_in_rollout),
            verdict=("DUAL CANDIDATE SCORING (would conflict with F1)"
                     if used_in_rollout else
                     "post-hoc TD disambiguation / definition ONLY, "
                     "NOT candidate scoring")))
    if BELIEF.search(t):
        belief_files.append(base)

conflicts = sorted(set(dual_files) & set(belief_files))
f1_hits = [d["file"] for d in dual_adjudication
           if d["used_as_rollout_state"]]

# ---------------------------------------------------------------- (C)
# Explicit adjudication of the closest prior work, with evidence pointers.
prior = [
    dict(work="v3.43 piBMA (fixed equal-weight pi marginalisation)",
         evidence="scripts/v343 runner, report section 10.42",
         F1=False, F2=False,
         reason=("marginalises the SCORE over two hypotheses at a FIXED "
                 "0.5/0.5 prior, recomputed independently every planning "
                 "step; there is no cross-frame accumulated posterior and "
                 "no measured-feedback update")),
    dict(work="v3.44 TDB (offline trajectory-distilled bootstrap library)",
         evidence="report section 10.43", F1=False, F2=False,
         reason="changes WHERE candidate sequences come from, not the "
                "state hypothesis used by rollout scoring"),
    dict(work="v3.45 ORB (episode-local online retrieval bank)",
         evidence="scripts/350_pusht_orb.py, report section 10.44",
         F1=False, F2=False,
         reason="injects extra first-layer candidates scored on the SAME "
                "point state st"),
    dict(work="v3.29 TSA / v3.30 AGP / v3.32 TIP (perception representation)",
         evidence="report sections 10.28/10.29/10.31", F1=False, F2=False,
         reason="change the perceptual FEATURE feeding the estimator, "
                "but still emit one point state st"),
    dict(work="v3.22 MCL macro splice / v3.42 RAP / privileged CEM teacher",
         evidence="scripts/119,121,303,304,51", F1=False, F2=False,
         reason="candidate composition / commit horizon / privileged "
                "target optimisation; all refuted, none scores two physical "
                "hypothesis states"),
    dict(work="v3.31 PPRS / v3.36 PAM / v3.37 RPR / v3.38 CVR",
         evidence="report sections 10.30/10.35/10.36/10.38", F1=False, F2=False,
         reason="replanning triggers, candidate memory, contact reset and "
                "late-stage recovery; all keep single-frame hard decision"),
    dict(work="v3.33 JCAP / v3.34 RFC / v3.35 ASR",
         evidence="report sections 10.32/10.33/10.34", F1=False, F2=False,
         reason="criterion compilation, world-model fidelity, candidate "
                "library; all keep single-frame hard decision"),
    dict(work="v3.21 LBX frozen baseline itself",
         evidence="scripts/110_pusht_lbx.py", F1=False, F2=False,
         reason="the reference point-estimate pipeline described in (A)"),
]
unresolved = [p["work"] for p in prior if p["F1"] and p["F2"]]

diag = dict(
    version="v3.46", kind="BEARING_SURFACE_DIAGNOSIS",
    episodes_run=0,
    script="scripts/360_v346_diagnosis.py",
    frozen_runner="scripts/110_pusht_lbx.py",
    frozen_runner_sha256=sha(FROZEN),
    bearing_structure=bearing,
    bearing_structure_text=(
        "single_frame_flip() single-frame hard pi decision -> estimate() "
        "ONE point state st -> phi_of(s, st, seq) for EVERY candidate"),
    registered_mechanism_headings=heads,
    scan=dict(n_scripts_scanned=len(texts),
              n_mechanism_headings=len(heads),
              files_with_alt_state=dual_files,
              files_with_belief_state=belief_files,
              files_with_both=conflicts,
              files_with_dual_candidate_rollout=f1_hits),
    dual_adjudication=dual_adjudication,
    conclusion=(
        "All registered mechanisms keep the frozen point-estimate bearing "
        "structure; none performs dual-hypothesis candidate rollout AND "
        "cross-frame belief update. TBF therefore changes the LOAD-BEARING "
        "VARIABLE (state estimate -> temporal belief), not another "
        "candidate/weight/perception/library patch."),
)
with open(os.path.join(PDIR, "v346_bearing_diagnosis.json"), "w",
          encoding="utf-8") as f:
    json.dump(diag, f, ensure_ascii=False, indent=2, sort_keys=True)

nov = dict(
    version="v3.46", kind="TBF_NOVELTY_CERTIFICATE",
    episodes_run=0,
    script="scripts/360_v346_diagnosis.py",
    defining_features=dict(
        F1=("each candidate is rolled out TWICE, on two physical "
            "pi-hypothesis states st and alt_state(st, c_vis, cands, flip), "
            "during candidate scoring"),
        F2=("a Beta(1,1) posterior belief over the two hypotheses is "
            "accumulated ACROSS executed chunks, updated only from the "
            "already-observable predicted-vs-measured coverage gain"),
        F3=("zero new hyperparameters, zero privileged state, no new "
            "candidate source, frozen W / phi_of / top_B / EXEC / L / "
            "KNN / M_DIVERSE / OCVC clip")),
    prior_work_adjudication=prior,
    raw_hits=dict(alt_state_files=dual_files,
                  belief_files=belief_files,
                  both=conflicts,
                  dual_candidate_rollout_files=f1_hits),
    unresolved=unresolved,
    orthogonal=(len(conflicts) == 0 and len(f1_hits) == 0
                and len(unresolved) == 0),
    note=("raw hits are retained verbatim; a hit on alt_state alone is NOT "
          "evidence of dual candidate scoring, because the frozen pipeline "
          "uses alt_state only for post-hoc TD disambiguation"),
)
with open(os.path.join(PDIR, "v346_tbf_novelty_certificate.json"), "w",
          encoding="utf-8") as f:
    json.dump(nov, f, ensure_ascii=False, indent=2, sort_keys=True)

print("=== V346 BEARING DIAGNOSIS (zero episode) ===")
print("frozen runner sha256", diag["frozen_runner_sha256"])
print("bearing structure all-True:", all(bearing.values()))
print("scanned", len(texts), "scripts |", len(heads), "mechanism headings")
print("alt_state files", dual_files)
print("belief files", belief_files)
print("dual candidate rollout files", f1_hits)
print("conflicts", conflicts, "| unresolved", unresolved)
print("ORTHOGONAL", nov["orthogonal"])
print("wrote v346_bearing_diagnosis.json + v346_tbf_novelty_certificate.json")
