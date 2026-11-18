#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""312 - v3.43 piBMA FULL PROSPECTIVE PRE-REGISTRATION.  ZERO episodes.

MUST be the FIRST v3.43 artefact written, BEFORE any CAL / DEV / blind
episode exists.  Everything below is frozen; no field is edited afterwards.
If a result is disappointing, the result is published as-is.

DESIGN DIFFERENCE vs v3.22-v3.42
--------------------------------
Previous blocks used a DEV early-stop: if DEV looked bad, no blind test was
opened.  That is defensible but creates a SELECTIVE-REPORTING filter (only
promising mechanisms reach the unbiased pool).  This block pre-registers a
FIXED pipeline with NO early stop:

    CAL (sanity + mechanism activation, PERMANENTLY EXCLUDED)
      -> DEV (descriptive only, NOT a stopping rule, NOT pooled into effect)
        -> ONE AND ONLY blind test, RUN REGARDLESS OF DEV OUTCOME

so the blind effect estimate is published whatever it turns out to be.
"""
import datetime
import glob
import hashlib
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v343_pbma_preregistration.json")
NOV = os.path.join(PDIR, "v343_pbma_novelty_certificate.json")

CAL = list(range(88000, 88040))
D1 = list(range(88100, 88140))
D2 = list(range(88200, 88240))
B1 = list(range(88300, 88340))
B2 = list(range(88400, 88440))
NEW = sorted(set(CAL + D1 + D2 + B1 + B2))

MECHANISM = {
    "name": "piBMA (pi-Branch Bayesian Marginalization)",
    "version": "v3.43",
    "load_bearing_variable": (
        "candidate score at the planning step: point-estimate orientation "
        "-> equal-weight expectation over both pi hypotheses"),
    "formula": "s_marg(c) = 0.5*(W.phi(st_main)) + 0.5*(W.phi(st_alt))",
    "st_main": "the flip selected by single_frame_flip (unchanged)",
    "st_alt": "ace.alt_state(st, c_vis, cands, flip) -- already exists in 97",
    "same_W": True,
    "same_exact_branch": True,
    "same_action_sequence": True,
    "same_exec": 16,
    "new_hyperparameters": 0,
    "top_B_budget": 6,
    "top_B_rationale": (
        "PURE COMPUTATION BUDGET, not a research variable: only the top-6 "
        "point-estimate candidates are re-scored under both hypotheses. "
        "Candidates outside the top-6 are strictly dominated under the point "
        "estimate and cannot be promoted by a bounded average; this claim "
        "is machine-checked in the audit by recomputing the full ranking on "
        "a frozen diagnostic sample. B is frozen NOW and is never tuned."),
    "arms": {
        "OFF": "frozen scripts/110_pusht_lbx.py, bit-identical scoring",
        "ON": "derived runner, marginalised scoring, everything else frozen",
    },
    "exact_degeneration": (
        "With one hypothesis (R=1) the derived runner reduces to frozen 110 "
        "line-for-line; a dedicated bit-identity certificate compares OFF "
        "curves on the SAME seeds."),
}

JUDGEMENT = {
    "primary_endpoint": "paired success-rate difference on the ONE blind set",
    "delta": "n_success(ON)/N - n_success(OFF)/N on B1+B2 (N=80)",
    "test": "two-sided exact binomial McNemar on discordant pairs",
    "alpha": 0.05,
    "ci": "95% Wilson-based interval on the paired difference (Newcombe)",
    "criteria": {
        "C1": "blind delta > 0",
        "C2": "McNemar exact two-sided p < 0.05",
        "C3": "B1 and B2 deltas are both >= 0 and at least one > 0",
        "C4": "ON is not worse than OFF on either pool by more than 1 seed",
        "C5": ("mechanism activation > 0 and ON actually changes the "
               "committed action sequence on >= 5% of planning steps"),
    },
    "tier_rule": {
        "TIER-1": "5/5 criteria pass",
        "TIER-2": "4/5 criteria pass AND C2 passes",
        "TIER-3-NEGATIVE": "anything else (including any delta <= 0)",
    },
    "no_stopping_rule": (
        "DEV is descriptive ONLY. There is NO gate that can prevent the "
        "blind test. The blind test is run exactly once, whatever DEV shows."),
    "effect_pooling": (
        "CAL and DEV are NEVER merged into the primary effect estimate. "
        "The report shows all three stages side by side."),
    "confirmation_set": (
        "The seventh-group confirmation set (17/20 vs 7/20, p=0.012939, "
        "Tier 1) is NEVER used to tune, select, or re-score anything here. "
        "Historical numbers, Tiers and pre-registration shas are NOT "
        "back-filled."),
    "seed_integrity": (
        "Analytic seed-novelty scan (JSON seed keys/lists, range(a,b), "
        "--seeds in shell). No new seed is appended after this file exists."),
    "blind_uniqueness": (
        "run_v343_blind.sh refuses to start if any v343_B*.json already "
        "exists; blind_start.txt carries a nanosecond mtime marker."),
    "negative_result_policy": (
        "A negative or null result is published in full: verdict JSON, "
        "300 DPI figures, report section, deck pages and archive. It is "
        "not softened, re-scored, or explained away."),
}

PIPELINE = [
    "311 novelty certificate (zero episodes)",
    "312 THIS pre-registration (zero episodes)",
    "313 asserted substitutions -> 314_pusht_pbma.py + derivation cert",
    "run_v343_cal.sh   : 40 fresh seeds, OFF+ON, sanity + activation only",
    "run_v343_dev.sh   : 2x40 fresh seeds, OFF+ON, descriptive only",
    "315 dev descriptive statistics (NOT a gate, NOT an effect estimate)",
    "316 stage-2 gate  : checks ONLY integrity/prior-blind/spec-sha, "
    "                    NEVER checks whether DEV looks promising",
    "run_v343_blind.sh : ONE blind test, 2x40 fresh seeds, OFF+ON",
    "317 verdict       : McNemar + C1-C5 + CI + Tier",
    "318 figures       : 300 DPI, human-reviewed for overlap",
    "319 finalize      : report 10.42 / status 20 / README",
    "320 archive extend, 321 audit, 322 final gate",
    "local: 54-page deck, lint, packed verify, md5, work log",
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def historical_seeds():
    """Same analytic scanner as 281, but excludes ONLY v3.43's own outputs.

    Unlike 281 this does NOT exclude v339/v340/v341/v342 files: their
    declared seeds must count as history too.
    """
    found, files = {}, []
    for pat in ("06_pusht/*.json", "05_report/*.json", "99_legacy/*.json",
                "scripts/*.py", "scripts/*.sh", "*.py", "*.sh",
                "logs/*.log", "logs/*.txt"):
        files += glob.glob(os.path.join(ROOT, pat))
    n_files = 0
    for p in files:
        bn = os.path.basename(p)
        if bn.startswith("v343_") or "v343" in bn or "pbma" in bn.lower():
            continue
        try:
            t = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        n_files += 1
        vals = set()
        for a, b in re.findall(r"range\(\s*(\d{4,6})\s*,\s*(\d{4,6})\s*\)",
                               t):
            lo, hi = int(a), int(b)
            if 0 < hi - lo <= 2000:
                vals.update(range(lo, hi))
        for m in re.findall(r"--seeds?\s+([0-9\-\s]+)", t):
            for tok in m.split():
                if re.fullmatch(r"\d{4,6}", tok):
                    vals.add(int(tok))
                elif re.fullmatch(r"\d{4,6}-\d{4,6}", tok):
                    lo, hi = map(int, tok.split("-"))
                    if 0 < hi - lo <= 2000:
                        vals.update(range(lo, hi + 1))
        if p.endswith(".json"):
            try:
                d = json.loads(t)
            except Exception:
                d = None
            if d is not None:
                def walk(x):
                    if isinstance(x, dict):
                        for k, v in x.items():
                            if k in ("seed", "seeds", "dev_seeds",
                                     "calibration_seeds", "blind_seeds",
                                     "holdout_seeds", "evaluation_seeds",
                                     "train_seeds", "val_seeds"):
                                if isinstance(v, int) and 1000 <= v <= 999999:
                                    vals.add(v)
                                elif isinstance(v, list):
                                    for e in v:
                                        if isinstance(e, int) \
                                                and 1000 <= e <= 999999:
                                            vals.add(e)
                            else:
                                walk(v)
                    elif isinstance(x, list):
                        for e in x:
                            walk(e)
                walk(d)
        for v in vals:
            found[v] = found.get(v, 0) + 1
    return found, n_files


def main():
    # ---- HARD PRECONDITION: no v3.43 episodes may exist yet -------------
    prior = []
    for pat in ("v343_cal*.json", "v343_D*.json", "v343_B*.json",
                "v343_dev*.json", "v343_stage2_gate.json",
                "v343_verdict.json", "v343_bit_identity.json",
                "v343_activation.json"):
        prior += glob.glob(os.path.join(PDIR, pat))
    assert not prior, "REFUSE: v3.43 episode artefacts already exist: %s" \
        % prior[:5]
    assert os.path.isfile(NOV), "REFUSE: run 311 novelty certificate first"
    nov = json.load(open(NOV, encoding="utf-8"))
    assert nov["orthogonal"] is True and nov["episodes_run"] == 0

    hist, n_files = historical_seeds()
    overlap = sorted(set(NEW) & set(hist))
    print("scanned files", n_files, "historical declared seeds", len(hist))
    print("new seeds", len(NEW), "overlap", overlap[:12])
    assert not overlap, "seed novelty FAILED: %s" % overlap[:10]

    spec = {
        "version": "V343 piBMA PROSPECTIVE PRE-REGISTRATION (frozen)",
        "script": "scripts/312_v343_spec.py",
        "created_utc": datetime.datetime.now(
            datetime.timezone.utc).isoformat(),
        "episodes_run": 0,
        "seed_scan": {
            "n_files_scanned": n_files,
            "n_historical_declared_seeds": len(hist),
            "n_new_seeds": len(NEW),
            "overlap": overlap,
            "clean": True,
        },
        "seeds": {
            "CAL_permanently_excluded": [CAL[0], CAL[-1]],
            "D1": [D1[0], D1[-1]], "D2": [D2[0], D2[-1]],
            "B1": [B1[0], B1[-1]], "B2": [B2[0], B2[-1]],
            "n_cal": len(CAL), "n_dev": len(D1) + len(D2),
            "n_blind": len(B1) + len(B2),
        },
        "novelty_certificate_sha256": sha(
            open(NOV, "rb").read()),
        "frozen_criterion": {
            "COV_TH": 0.90, "HOLD_STEPS": 5, "MAX_STEPS": 300,
            "obs_type": "pixels_agent_pos", "EXEC": 16,
        },
        "mechanism": MECHANISM,
        "judgement": JUDGEMENT,
        "pipeline": PIPELINE,
        "historical_results_untouched": (
            "45/60=75%, seventh group 17/20 vs 7/20 p=0.012939 Tier 1, "
            "teacher 90%, all v3.22-v3.42 numbers and Tiers unchanged."),
        "contribution_placeholders": (
            "5 members' names / student IDs / contribution percentages "
            "remain editable placeholders; NOT filled by the assistant."),
    }
    payload = json.dumps(spec, ensure_ascii=False, indent=2,
                         sort_keys=True).encode("utf-8")
    spec["content_self_sha256"] = sha(payload)
    raw = json.dumps(spec, ensure_ascii=False, indent=2,
                     sort_keys=True).encode("utf-8")
    with open(OUT, "wb") as f:
        f.write(raw)
    print("content self sha", spec["content_self_sha256"])
    print("file sha256", sha(raw))
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
