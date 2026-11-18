"""66 · Freeze the v3.10 holdout-4 protocol BEFORE any 13000..13019 episode.

Runs ZERO episodes.  It does four things:
  1. Hard-assert (scanning every project script and result JSON) that the
     confirmation seeds 13000..13019 were never used as a seed.
  2. Pool the three DEV-only method families (65 GSBC, 68 OCVC-SR,
     69 ELDR), EXCLUDE pre-declared baselines, and freeze the top candidate
     by a pre-declared ranking rule.  No human cherry-picking.
  3. Freeze the condition list, metric, statistics and decision rule.
  4. Record the demonstration-solvability ceiling (64) as BACKGROUND only.

The ceiling evidence does NOT change, relax or replace the course main
criterion: reward >= 0.90 for 5 consecutive steps / 300 steps.
"""
import os
import re
import json
import glob
from datetime import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v310_holdout4_preregistration.json")
SEEDS = list(range(13000, 13020))

# Pre-declared baseline / control names that are NOT eligible for freezing.
EXCLUDE = {"SR_H40_FIXED", "DR_BH", "GSBC_PLAIN", "random", "VSE"}

SOURCES = [
    dict(source="65", dev="v310_gsbc_dev.json", runner="65_pusht_gsbc.py",
         label="GSBC dense closed-loop regression"),
    dict(source="68", dev="v310_ocvc_dev.json", runner="68_pusht_ocvc.py",
         label="OCVC-SR object-centric visual correction"),
    dict(source="69", dev="v310_eldr_dev.json", runner="69_pusht_eldr.py",
         label="ELDR episode-locked demonstration replay"),
]

ABLATION_OF = {
    "68": "DR_BH",          # same runner, ocvc_w = 0
    "69": "ELDR_W0",        # same runner, ocvc_w = 0, no band-hold
    "65": "GSBC_PLAIN",
}


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def collect_json_seeds():
    used = set()

    def walk(o, key=""):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, k)
        elif isinstance(o, list):
            for v in o:
                walk(v, key)
        elif isinstance(o, int) and not isinstance(o, bool):
            if "seed" in key.lower() and 1000 <= o <= 99999:
                used.add(int(o))

    for p in glob.glob(os.path.join(PDIR, "*.json")):
        with open(p, encoding="utf-8") as f:
            try:
                walk(json.load(f))
            except Exception:
                pass
    return used


# These two files are the CURRENT protocol: the 13000..13019 literals in
# them ARE the first declaration of the new seed block, not prior usage.
# Excluding them is declared explicitly in the protocol for transparency.
SELF_SCRIPTS = {"66_write_holdout4_prereg.py",
                "67_pusht_holdout4_eval.py"}


def collect_script_literals():
    used = set()
    pat = re.compile(r"\b(1[23]\d{3})\b")
    for p in glob.glob(os.path.join(SDIR, "*.py")):
        if os.path.basename(p) in SELF_SCRIPTS:
            continue
        with open(p, encoding="utf-8", errors="ignore") as f:
            for m in pat.findall(f.read()):
                used.add(int(m))
    return used


def main():
    assert not os.path.isfile(OUT), \
        "pre-registration already exists; NEVER overwrite a frozen protocol"

    used_json = collect_json_seeds()
    used_lit = collect_script_literals()
    conflict = sorted(set(SEEDS) & (used_json | used_lit))
    print("[novelty] json seed values:", len(used_json),
          "| script 12xxx/13xxx literals:", len(used_lit), flush=True)
    assert not conflict, "confirmation seeds are NOT novel: " + str(conflict)
    print("[novelty] 13000..13019 clean, zero prior seed usage", flush=True)

    dev_all, candidates = {}, []
    for meta in SOURCES:
        p = os.path.join(PDIR, meta["dev"])
        if not os.path.isfile(p):
            print("[pool] SKIP (not finished yet):", meta["dev"], flush=True)
            continue
        d = J(meta["dev"])
        dev_all[meta["source"]] = d
        for name, v in d["conditions"].items():
            key = (meta["source"], name)
            if name in EXCLUDE:
                continue
            candidates.append(dict(
                source=meta["source"], name=name,
                runner=meta["runner"],
                config=dict(v["config"]),
                success_rate=v["success_rate"],
                mean_max_coverage=v["mean_max_coverage"]))
    assert candidates, "no eligible DEV candidate found"

    # PRE-DECLARED ranking: official main metric first, then continuous
    # metric, then deterministic tie-breaks. Applied once, here, before any
    # holdout-4 episode.
    candidates.sort(key=lambda x: (-x["success_rate"],
                                   -x["mean_max_coverage"],
                                   x["source"], x["name"]))
    frozen = candidates[0]
    print("[pool] eligible candidates:", len(candidates),
          "| frozen:", frozen["source"], frozen["name"],
          frozen["success_rate"], round(frozen["mean_max_coverage"], 4),
          flush=True)

    src = frozen["source"]
    abl_name = ABLATION_OF[src]
    abl_dev = dev_all[src]["conditions"][abl_name]

    # build the exact condition list; de-duplicate by name
    spec, seen = [], set()

    def add(name, source, runner, cfg):
        if name in seen:
            return
        seen.add(name)
        spec.append(dict(name=name, source=source, runner=runner,
                         config=dict(cfg)))

    add(frozen["name"], src, frozen["runner"], frozen["config"])
    add(abl_name, src, frozen["runner"], abl_dev["config"])
    prev = J("v39_holdout3_preregistration.json")
    cc = prev["control_configs"]
    # controls use the SAME 68 runner with ocvc_w=0.0, read verbatim from
    # the DEV json so that the only difference from FROZEN is the w switch
    d68 = dev_all["68"]["conditions"]
    add("DR_BH", "68", "68_pusht_ocvc.py", d68["DR_BH"]["config"])
    add("SR_H40", "68", "68_pusht_ocvc.py",
        d68["SR_H40_FIXED"]["config"])
    add("VSE", "vse", "45_pusht_hybrid.py", {})
    add("random", "random", "", {})

    ceiling = J("v310_demo_ceiling.json")
    gsbc = dev_all.get("65", {}).get("conditions", {})

    prereg = dict(
        protocol="v3.10 holdout-4 pre-registration (frozen BEFORE any episode)",
        written_at=datetime.now().isoformat(),
        written_by="66_write_holdout4_prereg.py (no episode run by this script)",
        confirmation_seeds=SEEDS,
        seed_novelty=dict(
            assertion="hard-asserted in 66 by scanning all scripts/*.py and "
                      "06_pusht/*.json for prior seed usage",
            n_json_seed_values_scanned=len(used_json),
            n_script_literals_scanned=len(used_lit),
            excluded_current_protocol_scripts=sorted(SELF_SCRIPTS),
            exclusion_reason="the 13000..13019 literals in 66/67 ARE the "
                             "first declaration of this seed block, not "
                             "prior usage; all other scripts scanned",
            conflicts=conflict,
            previously_used="5000..50xx (v3.6/3.7 train), 7000..7039 "
                           "(v3.9 dev), 8000..8039 (v3.10 dev), "
                           "9000..9019 (Lift test), 10000..10019 (v3.6 "
                           "test), 11000..11019 (v3.8 holdout-2), "
                           "12000..12019 (v3.9 holdout-3)"),
        method=dict(
            name="v3.10 pool: GSBC / OCVC-SR / ELDR",
            description="Three DEV-only method families derived from the "
                        "v3.8 absolute-action-offset diagnosis and the v3.10 "
                        "expert-demonstration ceiling audit",
            deployable=True,
            inputs="96x96 RGB + agent_pos + scalar reward only; "
                   "no simulator ground truth"),
        selection_rule=(
            "Pool every non-baseline condition from the pre-declared DEV "
            "files 65/68/69 (all on the same never-used block 8000..8039). "
            "EXCLUDE = " + sorted(EXCLUDE).__repr__() + ". "
            "Rank by (success_rate DESC, mean_max_coverage DESC, "
            "source ASC, name ASC) and freeze the top one. This is an "
            "EXPLORATORY multi-candidate selection, which is why the ONLY "
            "confirmatory claim comes from a single blind holdout-4 run. "
            "Applied once, here, before any holdout-4 episode."),
        candidate_pool=[dict(source=c["source"], name=c["name"],
                             success_rate=c["success_rate"],
                             mean_max_coverage=c["mean_max_coverage"])
                        for c in candidates],
        development_evidence={
            s: dict(dev_seeds=d["dev_seeds"],
                    conditions={k: dict(
                        success_rate=v["success_rate"],
                        mean_max_coverage=v["mean_max_coverage"],
                        n_reached_090=v.get("n_reached_090"))
                        for k, v in d["conditions"].items()})
            for s, d in dev_all.items()},
        falsified_family=dict(
            source="65 GSBC dense closed-loop regression",
            dev_conditions={k: dict(success_rate=v["success_rate"],
                                    mean_max_coverage=v["mean_max_coverage"])
                            for k, v in gsbc.items()},
            verdict="FALSIFIED on DEV: pure state->action regression collapses "
                    "under covariate shift (zero successes in all 5 configs). "
                    "Kept as a credible negative result."),
        frozen_condition=dict(
            name=frozen["name"], source=src, runner=frozen["runner"],
            config=frozen["config"],
            dev_success_rate=frozen["success_rate"],
            dev_mean_max_coverage=frozen["mean_max_coverage"]),
        ablation_control=dict(name=abl_name, source=src,
                              config=dict(abl_dev["config"]),
                              note="w=0 / plain counterpart in the SAME "
                                   "runner: single-variable control"),
        conditions_spec=spec,
        conditions_order=[x["name"] for x in spec],
        prior_calibration=prev["frozen_calibration"],
        prior_control_configs=cc,
        metric=dict(
            max_steps=300,
            rule="reward >= 0.90 for 5 consecutive steps",
            environment="gym_pusht/PushT-v0, obs_type=pixels_agent_pos",
            note="Identical to 13_pusht_eval.py / 44 / 59 / 61; NO threshold "
                 "change, NO step-budget change, NO seed picking."),
        background_evidence=dict(
            source="06_pusht/v310_demo_ceiling.json (64, zero rollout)",
            n_demo_episodes=ceiling["n_episodes"],
            demo_episodes_with_5_consecutive_ge_090=ceiling[
                "episodes_with_5_consecutive_ge_090"],
            demo_main_criterion_pass_rate=ceiling["main_criterion_pass_rate"],
            demo_max_reward_over_all_episodes=max(
                e["max_reward"] for e in ceiling["episodes"]),
            demo_official_success_episodes=ceiling[
                "episodes_official_success"],
            demo_mean_episode_max_reward=ceiling["mean_episode_max_reward"],
            interpretation="Expert trajectories rarely satisfy the course "
                           "main criterion and NEVER cross r=0.95; expert "
                           "tails are constant once r>=0.90 (park still). "
                           "An upper-bound / criterion-difficulty argument.",
            IMPORTANT="Background evidence ONLY. It does NOT change the main "
                      "criterion, does NOT introduce a new success threshold, "
                      "and is NOT used to reinterpret any measured score."),
        statistics=dict(
            declared=["Wilson 95% CI on success rate",
                      "McNemar exact two-sided on paired successes "
                      "(frozen vs DR_BH, frozen vs VSE, frozen vs SR_H40)",
                      "paired bootstrap (10000 resamples, seed 20261106) "
                      "on per-seed max coverage difference"],
            rule="These three, and only these three, judge significance. "
                 "No post-hoc test selection."),
        decision_rule=dict(
            positive_direction="frozen success_rate and mean_max_coverage "
                               "both exceed all prior-generation controls "
                               "on holdout-4",
            significance_requires="McNemar p<0.05 AND paired-bootstrap 95% "
                                  "CI excluding 0 for the same comparison",
            honesty="Without significance, report a positive DIRECTION only "
                    "and state explicitly that the optional-task goal is "
                    "still not achieved. Holdout-2 / holdout-3 / original "
                    "test results are reported unchanged and never merged."),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(prereg, f, ensure_ascii=False, indent=2)
    print("[prereg] conditions:", prereg["conditions_order"], flush=True)
    print("[prereg] wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
