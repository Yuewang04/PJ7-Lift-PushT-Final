"""63: 在任何 holdout-3 rollout 之前，落盘 v3.9 预注册文件。

本脚本不跑任何 episode、不读 12000..12019、不做任何评测。
它只做一件事：把「方法、参数、初态、口径、统计量、判定规则」冻结到磁盘，
随后由 61 号脚本读取并校验其 mtime 早于评测开始时间。
"""
import os
import json
from datetime import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v39_holdout3_preregistration.json")


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def main():
    assert not os.path.isfile(OUT), \
        "pre-registration already exists; NEVER overwrite a frozen protocol"
    bh = J("bh_sr_dev.json")
    dar = J("dar_cg_dev.json")

    # 唯一一次、且在任何确认集 episode 之前发生的选择
    order = ["SR_H40_FIXED", "DR_ONLY", "BH_ONLY", "DR_BH"]
    assert all(k in bh["conditions"] for k in order)
    ranked = sorted(order, key=lambda k: (
        -bh["conditions"][k]["success_rate"],
        -bh["conditions"][k]["mean_max_coverage"], k))
    frozen_name = ranked[0]
    frozen_cfg = dict(bh["conditions"][frozen_name]["config"])

    prereg = dict(
        protocol="v3.9 holdout-3 pre-registration (frozen BEFORE any episode)",
        written_at=datetime.now().isoformat(),
        written_by="63_write_holdout3_prereg.py (no episode run by this script)",
        confirmation_seeds=list(range(12000, 12020)),
        seed_novelty=(
            "12000..12019 have never appeared as a seed in any project "
            "script or result JSON. Previously used: 5000..50xx (train/dev "
            "for PushT & Lift), 9000..9019 (Lift test), 10000..10019 "
            "(PushT original test, v3.6), 11000..11019 (PushT holdout-2, "
            "v3.8). Dev set for v3.9 is the separate 7000..7039."),
        runner_script="62_pusht_bh_sr.py",
        runner_note="One single runner and one single retrieval index for "
                    "every condition; the ONLY difference is the cfg dict.",
        selection_rule=(
            "Among the 4 pre-declared 2x2 conditions in bh_sr_dev.json only, "
            "rank by (success_rate DESC, mean_max_coverage DESC, name ASC) "
            "and freeze the top one. Success rate is the official main metric "
            "and therefore the primary key. This selection happens once, "
            "before any holdout-3 episode; the resulting name and config are "
            "copied verbatim below and are never changed afterwards."),
        selection_note=(
            "62_pusht_bh_sr.py's own best_dev_condition field ranks by "
            "mean_max_coverage and therefore says DR_ONLY. The frozen "
            "condition here is DR_BH because the pre-registered rule ranks "
            "by the OFFICIAL success rate first. Both dev numbers are "
            "reported verbatim in development_evidence; no number is hidden "
            "and the rule was written before any holdout-3 episode."),
        development_evidence=dict(
            dev_seeds=bh["dev_seeds"],
            conditions={k: dict(
                success_rate=bh["conditions"][k]["success_rate"],
                mean_max_coverage=bh["conditions"][k]["mean_max_coverage"],
                n_reached_band=bh["conditions"][k]["n_reached_band"],
                n_terminated=bh["conditions"][k]["n_terminated"])
                for k in order},
            falsified_hypotheses_from_60=dict(
                note="All three hypotheses in 60_pusht_dar_cg.py were "
                     "tested on DEV seeds 7000..7039; two were falsified.",
                delta_action_replay=dict(
                    assumption="v3.8 transfer gap comes from replaying "
                               "ABSOLUTE [0,512]^2 agent target points",
                    DAR_ONLY_mmc=dar["conditions"]["DAR_ONLY"][
                        "mean_max_coverage"],
                    SR_H40_FIXED_mmc=dar["conditions"]["SR_H40_FIXED"][
                        "mean_max_coverage"],
                    verdict="FALSIFIED (DAR_ONLY is far worse)"),
                confidence_gating=dict(
                    assumption="fixed H=40 overfits; gate H by retrieval "
                               "distance",
                    CG_ONLY_mmc=dar["conditions"]["CG_ONLY"][
                        "mean_max_coverage"],
                    verdict="FALSIFIED (CG_ONLY is worse)"),
                drift_retrieval=dict(
                    assumption="open-loop replay accumulates drift; "
                               "visual drift should trigger early "
                               "re-retrieval",
                    DR_ONLY_mmc=dar["conditions"]["DR_ONLY"][
                        "mean_max_coverage"],
                    verdict="SUPPORTED on DEV"))),
        frozen_condition=dict(
            name=frozen_name, config=frozen_cfg,
            dev_success_rate=bh["conditions"][frozen_name]["success_rate"],
            dev_mean_max_coverage=bh["conditions"][frozen_name][
                "mean_max_coverage"]),
        frozen_calibration=dar["calibration"],
        conditions_order=order,
        control_configs={k: dict(bh["conditions"][k]["config"])
                         for k in order},
        metric=dict(
            max_steps=300,
            rule="reward >= 0.90 for 5 consecutive steps",
            environment="gym_pusht/PushT-v0, obs_type=pixels_agent_pos",
            note="Identical to 13_pusht_eval.py / 44 / 59; no threshold "
                 "change, no step-budget change, no seed picking."),
        statistics=dict(
            declared=["Wilson 95% CI on success rate",
                      "McNemar exact two-sided on paired successes "
                      "(frozen vs SR_H40_FIXED, frozen vs VSE)",
                      "paired bootstrap (10000 resamples, seed 20261106) "
                      "on per-seed max coverage difference"],
            rule="These three, and only these three, are used to judge "
                 "significance. No post-hoc test selection."),
        decision_rule=dict(
            direction="frozen is called a 'positive direction on holdout-3' "
                      "only if BOTH its success count and its mean max "
                      "coverage exceed SR_H40_FIXED",
            significance="A method-level superiority claim additionally "
                         "requires McNemar p<0.05 AND the paired-bootstrap "
                         "95% CI excluding 0. Otherwise the result is "
                         "reported as non-significant, regardless of "
                         "the point estimates.",
            negative="All negative / non-significant outcomes are reported "
                     "verbatim; no threshold relaxation, no re-run, no "
                     "seed substitution."),
        boundaries=dict(
            original_test_10000_10019="v3.6 results reported unchanged; "
                                      "NOT re-evaluated",
            holdout2_11000_11019="v3.8 results reported unchanged; "
                                 "NOT re-evaluated",
            no_dev_to_confirmation_leakage=(
                "All hyperparameters (H=40, drift_q75, BAND_LO=0.80, "
                "BAND_HI=0.90, HOLD_LOCK=5) are fixed on DEV seeds "
                "7000..7039 and copied into this file before evaluation."),
            band_hold_is_the_official_metric=(
                "BAND_HI=0.90 and HOLD_LOCK=5 ARE the course's official "
                "main metric, not a new or relaxed criterion.")))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(prereg, f, ensure_ascii=False, indent=2)
    print("[prereg] wrote", OUT, flush=True)
    print("[prereg] frozen:", frozen_name, frozen_cfg, flush=True)
    print("[prereg] dev ranking:", ranked, flush=True)


if __name__ == "__main__":
    main()
