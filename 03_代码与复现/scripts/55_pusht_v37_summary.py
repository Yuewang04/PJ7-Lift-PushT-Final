"""汇总 v3.7 推 T 诊断链 (只读, 不重跑任何实验、不评测测试初态)。

把本轮所有探索阶段的**已落盘**结果整理成一份机器可读的交付 JSON,
供 24_make_report_v3.py 生成 §10.6 / §10.7 与自查 R15 使用。

诚实条款:
  * 所有 v3.7 新条件只在训练初态 5000..5009 上开发与评估;
  * 测试初态 10000..10019 在 v3.6 已被评测过, 本轮**没有再次评测**,
    因此不产生任何新的测试集成功率数字, 也不做非盲测的口径挑选;
  * 本轮没有产出超过 v3.6 VSE (2/20) 的可部署策略。
"""
import os
import json

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "pusht_v37_diagnostics.json")

TUNE = [
    ("control_probe_follow.json", "FOLLOW", "解析跟随推控(无搜索)", 5),
    ("control_probe_rhc.json", "RHC_BASE", "策略参数搜索(无绕行)", 3),
    ("rhc_tune_A.json", "RHC_ORBIT", "绕行+跟随+参数搜索", 5),
    ("rhc_tune_B.json", "RHC_DETACH", "+软着陆脱离保持", 10),
    ("rhc_tune_C.json", "RHC_LAM8", "+coverage 权重 8", 10),
    ("rhc_tune_D.json", "RHC_NOANGLE", "去掉角度 shaping", 10),
    ("rhc_tune_E.json", "RHC_MAXCOV", "峰值 coverage 评分", 10),
    ("cem_tune_A.json", "CEM_SEQ", "CEM 分段动作序列优化", 3),
    ("geom_tune_A.json", "GEOM_VSE", "几何键检索(可部署)", 10),
    ("ego_tune_A.json", "EGO_VSE", "自我中心动作检索(可部署)", 10),
]


def J(name):
    p = os.path.join(PDIR, name)
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    conds = []
    for fn, label, desc, n_expect in TUNE:
        d = J(fn)
        if not d:
            conds.append(dict(label=label, description=desc, file=fn,
                              status="MISSING"))
            continue
        conds.append(dict(label=label, description=desc, file=fn,
                          status="OK", n_train_seeds=d.get("args", {}).get("seeds", []),
                          n=d.get("n_success", 0) if "success_rate" not in d
                          else round(d["success_rate"] * len(
                              (d.get("args", {}) or {}).get("seeds", []))),
                          success_rate=d.get("success_rate"),
                          mean_max_coverage=d.get("mean_max_coverage"),
                          elapsed_sec=d.get("elapsed_sec")))
    # 修正条数: 直接用 rows 长度
    for c, (fn, *_rest) in zip(conds, TUNE):
        d = J(fn)
        if d and c.get("status") == "OK":
            rows = d.get("rows") or d.get("results") or []
            c["n_episodes"] = len(rows) if isinstance(rows, list) else 0
            c["n_success"] = d.get("n_success", 0)

    pose = J("visual_pose_cal.json") or {}
    cliff = J("termination_cliff_audit.json") or {}

    out = dict(
        protocol=dict(
            development_seeds="5000..5009 (TRAIN only)",
            test_seeds="10000..10019 NOT re-evaluated in v3.7",
            primary_rule="step reward >= 0.90 for 5 consecutive steps (unchanged)",
            max_steps=300,
            why_no_new_test_eval=(
                "Test seeds were already used once in v3.6; re-evaluating newly "
                "developed conditions would not be a blind test. We therefore "
                "report only train-seed diagnostics and do NOT claim any new "
                "test-set success rate.")),
        conditions=conds,
        n_conditions=len(conds),
        # 只用 >=10 个训练初态的条件做汇总, 避免 1/3 这类小样本被当成"最好"
        best_train_success_rate=max(
            [c.get("success_rate", 0) or 0 for c in conds
             if c.get("status") == "OK" and (c.get("n_episodes") or 0) >= 10] + [0]),
        best_train_mean_max_coverage=max(
            [c.get("mean_max_coverage", 0) or 0 for c in conds
             if c.get("status") == "OK" and (c.get("n_episodes") or 0) >= 10] + [0]),
        small_sample_note=("RHC_BASE 1/3 and CEM_SEQ 0/3 use only 3 train seeds; "
                           "their rates are excluded from the best-case summary."),
        finding_1_visual_pose_correction=dict(
            source="scripts/52_pusht_visual_pose_cal.py -> visual_pose_cal.json",
            v36_claim="visual pose angle error median 1.463 rad, perception is unreliable",
            verdict="WRONG: it is a fixed ~pi/2 coordinate bias",
            n_valid=pose.get("n_valid"),
            raw_angle_median_abs=pose.get("raw_angle_offset_rad", {}).get("median_abs"),
            after_minus_pi2_median_abs=pose.get("after_minus_pi2", {}).get("median_abs"),
            position_error_median_px=pose.get("position_error_px", {}).get("median"),
            note=("The 45 px centroid offset is also systematic (T centroid vs "
                  "body origin), and the 2nd-moment principal axis is only "
                  "defined mod pi. v3.7 therefore keeps everything in image "
                  "coordinates with cos(2phi)/sin(2phi) rather than calibrating "
                  "into the body frame.")),
        finding_2_termination_cliff=dict(
            source="scripts/50_pusht_goal_geometry_audit.py -> termination_cliff_audit.json",
            source_facts=cliff.get("source_facts"),
            reward_rule=cliff.get("reward_rule"),
            termination_rule=cliff.get("termination_rule"),
            main_metric_coverage_band=cliff.get("main_metric_coverage_band"),
            v36_empirical_cases=cliff.get("v36_official_but_not_main"),
            n_cases=cliff.get("n_official_but_not_main"),
            verdict=("The primary metric requires holding coverage in "
                     "[0.855, 0.95); exceeding 0.95 terminates after ONE step. "
                     "A stronger controller can score LOWER. This is a metric "
                     "artifact and is reported alongside is_success, never used "
                     "to relax the pre-registered rule.")),
        finding_3_solvability_ceiling=dict(
            verdict=("Six families of controllers/representations were all "
                     "falsified on TRAIN seeds: none reached mean max coverage "
                     "0.70 (best 0.6832 from a 3-episode CEM pilot; 0.6706 among "
                     "conditions with >=10 episodes) or exceeded 1/10 primary "
                     "success. The bottleneck is long-horizon contact-rich "
                     "pushing from random initial states, not the visual "
                     "representation and not the expressiveness of the planner."),
            wall_mean_max_coverage=0.70,
            wall_note="hard line 0.70; observed ceiling 0.6832 (3-episode pilot)",
            best_deployable_v36="VSE 2/20 on test seeds (unchanged, still the best)"),
        honesty=dict(
            no_new_test_set_numbers=True,
            no_threshold_relaxation=True,
            no_seed_picking=True,
            all_negative_results_retained=True,
            corrected_a_v36_claim=True,
            discarded_artifact="The first version of the goal-geometry audit "
                               "produced self-contradictory numbers due to manual "
                               "pymunk body writes; it was removed and replaced "
                               "by a source-level + real-rollout audit."),
    )
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("[v37] conditions", len(conds),
          "best train SR", out["best_train_success_rate"],
          "best train mmc", out["best_train_mean_max_coverage"], flush=True)
    for c in conds:
        print("  ", c["label"], c.get("status"),
              c.get("n_success"), "/", c.get("n_episodes"),
              "mmc", c.get("mean_max_coverage"), flush=True)
    print("[v37] wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
