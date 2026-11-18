"""76 · Freeze the v3.11 holdout-5 protocol BEFORE any 14000..14019 episode.

Runs ZERO episodes.  It hard-asserts seed novelty by scanning EVERY project
script and EVERY 06_pusht JSON (now including 14xxx/15xxx literals), pools
the DEV-only candidates on the SAME new development block 15000..15039,
applies a pre-declared ranking rule, and freezes the condition list, the
metric and the statistics exactly once.

A central honesty rule of v3.11: the state-privileged TEACHER (73) and the
VISION-STATE policy (74) MUST NOT be conflated.  Only the vision-state
policy is eligible for freezing; the teacher is background UPPER-BOUND
evidence and is never used to reinterpret a measured deployable score.
"""
import os
import re
import json
import glob
from datetime import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v311_holdout5_preregistration.json")
SEEDS = list(range(14000, 14020))
DEV_BLOCK = "15000..15039"

EXCLUDE = {"DCF_NO_CEM", "DCF_NO_BAND", "DCF_NO_PARK", "DCF_NO_SFC",
           "ACG_NO_DEMO", "random", "VSE", "DR_BH", "SR_H40",
           "OCVC_10_DRBH", "DCF_FULL"}

SOURCES = [
    dict(source="74", name="DCF_V", dev="v311_dev_DCF_V.json",
         runner="74_pusht_dcf_vision.py",
         label="DCF-V vision-state, zero-velocity approximation",
         deployable=True),
    dict(source="74", name="DCF_VV", dev="v311_dev_DCF_VV.json",
         runner="74_pusht_dcf_vision.py",
         label="DCF-V vision-state + finite-difference velocity estimate",
         deployable=True),
    dict(source="73", name="DCF_TEACHER", dev="v311_dev_DCF_FULL.json",
         runner="73_pusht_dcf.py",
         label="DCF state-privileged TEACHER upper bound", deployable=False),
]

SELF_SCRIPTS = {"76_write_holdout5_prereg.py", "77_pusht_holdout5_eval.py"}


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
        if os.path.basename(p) == os.path.basename(OUT):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                walk(json.load(f))
        except Exception:
            pass
    return used


def collect_script_literals():
    used = set()
    pat = re.compile(r"\b(1[0-9]\d{3})\b|[^\d]([5-9]\d{3})\b")
    for p in glob.glob(os.path.join(SDIR, "*.py")):
        if os.path.basename(p) in SELF_SCRIPTS:
            continue
        with open(p, encoding="utf-8", errors="ignore") as f:
            for m in pat.finditer(f.read()):
                v = m.group(1) or m.group(2)
                if v:
                    used.add(int(v))
    return used


def main():
    assert not os.path.isfile(OUT), \
        "pre-registration already exists; NEVER overwrite a frozen protocol"
    used_json = collect_json_seeds()
    used_lit = collect_script_literals()
    conflict = sorted(set(SEEDS) & (used_json | used_lit))
    print("[novelty] json seed values:", len(used_json),
          "| script literals:", len(used_lit), flush=True)
    assert not conflict, "confirmation seeds are NOT novel: " + str(conflict)
    print("[novelty] 14000..14019 clean, zero prior seed usage", flush=True)

    dev_all, candidates = {}, []
    for meta in SOURCES:
        d = J(meta["dev"])
        dev_all[meta["name"]] = d
        if not meta["deployable"] or meta["name"] in EXCLUDE:
            continue
        # single-condition DEV file: the file itself IS the condition, and
        # its frozen config is copied verbatim (no human editing).
        candidates.append(dict(
            source=meta["source"], name=meta["name"],
            runner=meta["runner"], config=dict(d.get("config", {})),
            success_rate=d["success_rate"],
            mean_max_coverage=d["mean_max_reward"]))
    assert candidates, "no eligible deployable DEV candidate found"
    candidates.sort(key=lambda x: (-x["success_rate"],
                                   -x["mean_max_coverage"],
                                   x["source"], x["name"]))
    frozen = candidates[0]
    print("[pool] eligible deployable candidates:", len(candidates),
          "| frozen:", frozen["source"], frozen["name"],
          frozen["success_rate"], round(frozen["mean_max_coverage"], 4),
          flush=True)

    prev = J("v310_holdout4_preregistration.json")
    cal = prev["prior_calibration"]
    d68 = J("v310_ocvc_dev.json")["conditions"]

    spec = []

    def add(name, source, runner, cfg):
        if any(x["name"] == name for x in spec):
            return
        spec.append(dict(name=name, source=source, runner=runner,
                         config=dict(cfg)))

    add(frozen["name"], frozen["source"], frozen["runner"], frozen["config"])
    # single-variable ablation: inherit EVERY frozen parameter, flip only CEM
    abl_cfg = dict(frozen["config"])
    abl_cfg["no_cem"] = True
    add("DCF_V_NO_CEM", "74", "74_pusht_dcf_vision.py", abl_cfg)
    add("DCF_TEACHER", "73", "73_pusht_dcf.py", dict())
    add("OCVC_10_DRBH", "68", "68_pusht_ocvc.py",
        d68["OCVC_10_DRBH"]["config"])
    add("DR_BH", "68", "68_pusht_ocvc.py", d68["DR_BH"]["config"])
    add("SR_H40", "68", "68_pusht_ocvc.py",
        d68["SR_H40_FIXED"]["config"])
    add("VSE", "vse", "45_pusht_hybrid.py", dict())
    add("random", "random", "", dict())

    teacher = dev_all["DCF_TEACHER"]
    vision = dev_all[frozen["name"]]
    prereg = dict(
        protocol="v3.11 holdout-5 pre-registration (frozen BEFORE any episode)",
        written_at=datetime.now().isoformat(),
        written_by="76_write_holdout5_prereg.py (zero episodes)",
        confirmation_seeds=SEEDS,
        seed_novelty=dict(
            assertion="hard-asserted in 76 by scanning all scripts/*.py for "
                      "4-digit 5xxx-19xxx literals and all 06_pusht/*.json "
                      "for seed-valued integers",
            n_json_seed_values_scanned=len(used_json),
            n_script_literals_scanned=len(used_lit),
            excluded_current_protocol_scripts=sorted(SELF_SCRIPTS),
            conflicts=conflict,
            previously_used="5000..50xx (v3.6/v3.7 train), 7000..7039 "
                           "(v3.9 dev), 8000..8039 (v3.10 dev), 9000..9019 "
                           "(Lift test), 10000..10019 (v3.6 test), "
                           "11000..11019 (holdout-2), 12000..12019 "
                           "(holdout-3), 13000..13019 (holdout-4), "
                           "15000..15039 (v3.11 DEV + offline SE(2) "
                           "calibration 15000..15239)"),
        method=dict(
            name="v3.11 DCF-V (demonstration-conditioned counterfactual "
                 "fitting, vision state)",
            root_cause="70/71: gym_pusht sets center_of_gravity=(0,45), so "
                       "writing body.angle after body.position silently "
                       "moves the CoG; every historical counterfactual "
                       "planner (41/48/51) searched a corrupted simulator. "
                       "Branch/real reward max abs error 0.24379 -> 0.00000 "
                       "after the SFC fix.",
            mechanism="32-step retrieved human demonstration chunk + 8-param "
                      "additive offset fitted by 2-round CEM inside an EXACT "
                      "counterfactual rollout + termination-aware band-dwell "
                      "objective + immediate contact withdrawal on r>=0.90",
            deployable_input="96x96 RGB + agent_pos + scalar reward; offline "
                             "SE(2) calibration (75); second simulator "
                             "instance for model-based planning; NO live "
                             "privileged simulator state"),
        honesty_separation=dict(
            rule="The state-privileged teacher DCF_TEACHER is an UPPER BOUND "
                 "and is reported as BACKGROUND ONLY. It is NOT eligible for "
                 "freezing, is NOT compared as a deployable score, and is "
                 "NEVER used to reinterpret the frozen vision-state result.",
            eligible_for_freezing="vision-state conditions only",
            excluded_from_pool=sorted(EXCLUDE)),
        selection_rule=(
            "Pool every deployable non-baseline condition on the SAME DEV "
            "block " + DEV_BLOCK + "; EXCLUDE = " +
            sorted(EXCLUDE).__repr__() + ". Rank by (success_rate DESC, "
            "mean_max_reward DESC, source ASC, name ASC), freeze top-1. "
            "Applied ONCE here, before any holdout-5 episode. The DEV pool "
            "is exploratory; the single blind run is the only confirmatory "
            "evidence."),
        candidate_pool=[dict(source=c["source"], name=c["name"],
                             success_rate=c["success_rate"],
                             mean_max_reward=c["mean_max_coverage"])
                        for c in candidates],
        development_evidence=dict(
            dev_block=DEV_BLOCK,
            teacher_upper_bound=dict(
                n_success=teacher["n_success"], n=teacher["n"],
                success_rate=teacher["success_rate"],
                mean_max_reward=teacher["mean_max_reward"],
                status="PRIVILEGED upper bound, background only"),
            vision_policy=dict(
                n_success=vision["n_success"], n=vision["n"],
                success_rate=vision["success_rate"],
                mean_max_reward=vision["mean_max_reward"],
                mean_angle_error_rad=round(float(__import__("numpy").mean(
                    [r["mean_angle_error_rad"] for r in vision["rows"]
                     if r.get("mean_angle_error_rad") is not None])), 4)),
            ablations={k: dict(
                n_success=J("v311_dev_%s.json" % k)["n_success"],
                success_rate=J("v311_dev_%s.json" % k)["success_rate"],
                mean_max_reward=J("v311_dev_%s.json" % k)["mean_max_reward"])
                for k in ("DCF_NO_CEM", "DCF_NO_SFC", "DCF_NO_BAND",
                          "DCF_NO_PARK", "ACG_NO_DEMO")
                if os.path.isfile(os.path.join(
                    PDIR, "v311_dev_%s.json" % k))}),
        frozen_condition=dict(name=frozen["name"], source=frozen["source"],
                              runner=frozen["runner"],
                              config=frozen["config"],
                              dev_success_rate=frozen["success_rate"],
                              dev_mean_max_reward=frozen["mean_max_coverage"]),
        conditions_spec=spec,
        conditions_order=[x["name"] for x in spec],
        prior_calibration=cal,
        metric=dict(
            max_steps=300,
            rule="reward >= 0.90 for 5 consecutive steps",
            environment="gym_pusht/PushT-v0, obs_type=pixels_agent_pos",
            note="IDENTICAL to 13 / 44 / 59 / 61 / 67. NO threshold change, "
                 "NO step-budget change, NO seed picking, NO test-seed "
                 "re-use."),
        statistics=dict(
            declared=["Wilson 95% CI on success rate",
                      "McNemar exact two-sided on paired successes "
                      "(frozen vs OCVC_10_DRBH, frozen vs DCF_V_NO_CEM, "
                      "frozen vs DR_BH)",
                      "paired bootstrap (10000 resamples, seed 20261106) on "
                      "per-seed max reward difference"],
            rule="These three, and only these three, judge significance. "
                 "No post-hoc test selection."),
        decision_rule=dict(
            positive_direction="frozen success_rate and mean_max_reward both "
                               "exceed all prior-generation deployable "
                               "controls on holdout-5",
            significance_requires="McNemar p<0.05 AND paired-bootstrap 95% "
                                  "CI excluding 0 for the same comparison",
            honesty="Without significance, report a positive DIRECTION only "
                    "and state explicitly that the optional-task goal is "
                    "still not achieved. Holdout-2 / holdout-3 / holdout-4 / "
                    "original test results are reported unchanged and NEVER "
                    "merged. The teacher upper bound never substitutes for "
                    "the deployable score."),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(prereg, f, ensure_ascii=False, indent=2)
    print("[prereg] conditions:", prereg["conditions_order"], flush=True)
    print("[prereg] wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
