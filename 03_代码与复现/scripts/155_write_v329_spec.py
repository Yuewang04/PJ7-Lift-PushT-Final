"""v3.29 TSA -- freeze the pre-registration BEFORE any extension episode.

Design: single-stage, three independent seed blocks, one single-variable
perception-layer intervention.  The confirmatory comparison is OFF vs TSA(K=5)
on BLOCK-A + BLOCK-B (80 paired seeds).  BLOCK-C is a DECLARED exploratory
dose-response (K=3, K=9) and does NOT enter the confirmatory verdict.

K=5 is fixed here, a priori.  No seed in any of the three blocks is used to
choose K, tune a threshold, or inspect outcomes before this file is written.
"""

import datetime
import glob
import hashlib
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v329_tsa_preregistration.json")

BLOCK_A = list(range(24000, 24040))   # confirmatory layer 1
BLOCK_B = list(range(25000, 25040))   # confirmatory layer 2
BLOCK_C = list(range(26000, 26040))   # exploratory dose-response
ALL_NEW = BLOCK_A + BLOCK_B + BLOCK_C


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def scan_used_seeds():
    """Result-JSON integer scan over the three declared blocks."""
    hits = []
    for p in sorted(glob.glob(os.path.join(PDIR, "*.json"))):
        base = os.path.basename(p)
        if base.startswith("v329_"):
            continue                      # excludes this spec + derivation cert
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if (k in ("seed", "seeds") and isinstance(v, int)
                            and min(ALL_NEW) <= v <= max(ALL_NEW)):
                        hits.append((base, k, v))
                    else:
                        walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(d)
    return hits


def main():
    # ---- hard gate: freeze ONLY before any v3.29 episode ------------------
    result_files = [os.path.basename(p) for p in
                    glob.glob(os.path.join(PDIR, "v329_[ABC]_*.json")) +
                    glob.glob(os.path.join(PDIR, "v329_*_formal.json"))]
    assert not result_files, "FATAL: v3.29 results already exist: %r" \
        % result_files
    hits = scan_used_seeds()
    assert not hits, "FATAL: declared seed blocks already used: %r" % hits[:8]

    frozen_runner = os.path.join(SDIR, "110_pusht_lbx.py")
    derived_runner = os.path.join(SDIR, "154_pusht_tsa.py")
    assert os.path.isfile(derived_runner), "derived runner 154 missing"

    spec = {
        "kind": "v3.29 TSA pre-registration (frozen before ANY episode)",
        "version": "v3.29",
        "frozen_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "frozen_before_any_episode": True,
        "prior_v329_results": 0,
        "prior_v329_result_files": [],

        "methodology": "single-stage three-block pre-registered "
                       "perception-layer intervention with an explicit "
                       "implementation-drift certificate",

        "motivation": "v3.28 CPE showed the privileged teacher upper bound "
                      "is 90% on BOTH the primary 20-seed block and the "
                      "independent 40-seed extension, while the deployable "
                      "policy fell 85% -> 70%.  The gap is therefore a "
                      "no-privileged-state / deployability gap, not a harder "
                      "initial-state distribution.  Seven prior mechanism "
                      "rounds all intervened DOWNSTREAM of the state "
                      "estimator (planner weights, primitives, budgets, "
                      "lookahead depth, coverage).  The estimator itself has "
                      "never been treated as an actionable variable.",

        "hypothesis": "The deployable visual angle phi is computed per frame "
                      "as 0.5*atan2(2*mu11, mu20-mu02) from a 96x96 colour "
                      "mask.  Near symmetry (mu20-mu02 ~ 0) or partial "
                      "occlusion this single-frame estimate is noise-dominated.  "
                      "A zero-training pi-periodic circular median over the "
                      "last K frames should reduce angle jitter and improve "
                      "the fraction of episodes that ever ENTER the 0.90 band.",

        "intervention": {
            "name": "TSA (Temporal Stabilisation of the visual Angle)",
            "layer": "perception / state estimation ONLY",
            "formula": "phi_t <- wrap_pi(phi_t + median_j wrap_pi(phi_j - phi_t)) "
                       "over the last K frame angles, pi-periodic",
            "K_confirmatory": 5,
            "K_exploratory": [3, 9],
            "K_noop_control": 1,
            "training": "none",
            "privileged_state_used": False,
            "same_frame_cache": "guarantees exactly ONE buffer sample per frame "
                                "and identical angle for flip disambiguation "
                                "and the state estimator",
            "unchanged": ["planner weights", "expert portfolio", "hedging",
                          "primitive generators", "branch budgets B and n2",
                          "lookahead depth", "horizon", "exec steps",
                          "termination cliff", "success criterion",
                          "300-step cap", "teacher separation"],
        },

        "frozen_runners": {
            "OFF": "scripts/110_pusht_lbx.py",
            "OFF_sha256": sha(frozen_runner),
            "TSA": "scripts/154_pusht_tsa.py",
            "TSA_sha256": sha(derived_runner),
            "derivation_certificate":
                "06_pusht/v329_runner_derivation.json",
        },

        "blocks": {
            "A": {"seeds": [BLOCK_A[0], BLOCK_A[-1]], "n": 40,
                  "role": "confirmatory layer 1",
                  "arms": ["OFF", "TSA_K1", "TSA_K5"]},
            "B": {"seeds": [BLOCK_B[0], BLOCK_B[-1]], "n": 40,
                  "role": "confirmatory layer 2 (independent replication)",
                  "arms": ["OFF", "TSA_K5"]},
            "C": {"seeds": [BLOCK_C[0], BLOCK_C[-1]], "n": 40,
                  "role": "DECLARED exploratory dose-response; "
                          "does NOT enter C1-C4 or the verdict",
                  "arms": ["OFF", "TSA_K3", "TSA_K9"]},
        },
        "arms": {
            "OFF": {"runner": "110", "tsa_k": 1,
                    "note": "byte-frozen controller, verbatim"},
            "TSA_K1": {"runner": "154", "tsa_k": 1,
                       "note": "implementation-drift certificate arm"},
            "TSA_K3": {"runner": "154", "tsa_k": 3},
            "TSA_K5": {"runner": "154", "tsa_k": 5},
            "TSA_K9": {"runner": "154", "tsa_k": 9},
        },

        "primary_endpoint": {
            "definition": "success = reward >= 0.90 for 5 consecutive steps "
                          "within 300 steps",
            "band": "[0.90, 1.0)", "hold_steps": 5, "max_steps": 300,
            "camera": "96x96 RGB + agent_pos, obs_type=pixels_agent_pos",
            "unchanged_from": "scripts/common.py / 13_pusht_eval.py",
        },

        "implementation_drift_certificate": {
            "rule": "BLOCK-A TSA_K1 success bits must equal BLOCK-A OFF "
                    "success bits with mismatch = 0",
            "if_fails": "the entire v3.29 comparison is INVALID and must be "
                        "reported as an implementation failure, not as a "
                        "scientific result",
        },

        "acceptance_rule": {
            "population": "paired A+B, n=80 seeds, OFF vs TSA_K5",
            "C1": {"name": "pooled gain >= +4",
                   "rule": "n_success(TSA_K5, A+B) >= n_success(OFF, A+B) + 4"},
            "C2": {"name": "both layers not worse",
                   "rule": "TSA_K5 >= OFF in A AND TSA_K5 >= OFF in B"},
            "C3": {"name": "paired effect + significance",
                   "rule": "(gained - lost) >= 4 AND McNemar exact "
                           "two-sided p < 0.05 on the pooled 80 pairs"},
            "C4": {"name": "stratified bootstrap lower bound > 0",
                   "rule": "stratified paired bootstrap (10000 resamples, "
                           "seed 20261107), 95% CI lower bound > 0; "
                           "resampling WITHIN each block"},
        },
        "verdict_rule": {
            "4_of_4": "TIER-1 SUPPORT: the perception layer is an actionable "
                      "degree of freedom",
            "3_of_4": "PARTIAL (3/4): report without upgrading the headline",
            "0_to_2_of_4": "TIER-3 BOUNDARY: stabilising the visual angle "
                           "does not transfer; report as a negative result",
            "note": "all four criteria are required for a SUPPORT label; "
                    "no post-hoc renaming, no re-running, no re-opening",
        },

        "statistics_declared": [
            "Wilson 95% CI per arm and pooled",
            "McNemar exact binomial two-sided on paired discordant seeds",
            "stratified paired bootstrap, 10000 resamples, seed 20261107",
            "per-seed gained / lost / net counts",
        ],
        "dose_response": {
            "arms": ["OFF", "TSA_K3", "TSA_K9"],
            "block": "C",
            "status": "EXPLORATORY / DESCRIPTIVE ONLY",
            "note": "K=3 and K=9 are inspected after the fact for monotonicity "
                    "and are explicitly NOT used to select K, re-weight the "
                    "confirmatory comparison, or rescue a failed verdict",
        },

        "anti_peeking": {
            "K_fixed_before_any_episode": True,
            "K_fixed_value": 5,
            "new_blocks_never_used_for_tuning": True,
            "primary_block_19000_19019_untouched": True,
            "cpe_block_23000_23039_untouched": True,
            "all_DEV_blocks_18000_22000_untouched": True,
            "outcome_used_to_choose_any_hyperparameter": False,
        },
        "mandatory_publication": "The verdict is published WHATEVER its sign. "
                                 "A negative or partial result is not "
                                 "suppressed, renamed, or converted into a "
                                 "claim of improved elective performance.",
        "historical_results_untouched": [
            "06_pusht/v321_holdout7_formal.json (17/20 vs 7/20, Tier 1, 4/4)",
            "06_pusht/v328_cpe_formal.json + v328_cpe_verdict.json "
            "(pooled 45/60, PARTIAL 3/4)",
            "all v3.22-v3.27 DEV-only boundary results",
        ],
        "protocol_deviation_disclosure":
            "v3.21 declared that no further CONFIRMATION block would be "
            "created.  v3.28 already disclosed one deviation (23000..23039). "
            "v3.29 is disclosed verbatim here: blocks A/B/C are NEW and "
            "prospective.  They do NOT re-open, recompute, replace or "
            "re-weight the seventh pre-registered confirmation set.  They "
            "constitute a separate, independently registered mechanism "
            "test of the perception layer.  Any headline elective-effect "
            "claim continues to rest on 19000..19019 and the v3.28 pooled "
            "estimate; a SUPPORT verdict here upgrades MECHANISM EVIDENCE, "
            "not the primary effect number.",

        "seed_novelty_evidence": {
            "method": "integer scan of key seed/seeds over 06_pusht/*.json "
                      "excluding v329_* declaration files, plus a check that "
                      "no v329 result file exists at freeze time",
            "declared_blocks": ["24000..24039", "25000..25039",
                                "26000..26039"],
            "json_integer_hits_in_declared_blocks": [],
            "existing_v329_result_files": [],
            "note": "both lists asserted empty at freeze time",
        },
    }

    json.dump(spec, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("FROZEN", OUT)
    print("  frozen_at           =", spec["frozen_at"])
    print("  prior_v329_results  =", spec["prior_v329_results"])
    print("  confirmatory K      =", spec["intervention"]["K_confirmatory"])
    print("  blocks              = A %d, B %d, C %d"
          % (len(BLOCK_A), len(BLOCK_B), len(BLOCK_C)))
    print("  OFF sha256          =", spec["frozen_runners"]["OFF_sha256"][:16])
    print("  TSA sha256          =", spec["frozen_runners"]["TSA_sha256"][:16])
    print("  sha256(spec)        =", sha(OUT))


if __name__ == "__main__":
    main()
