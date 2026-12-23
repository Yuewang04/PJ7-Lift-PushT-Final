#!/usr/bin/env python3
"""Static integrity audit: archived E1-E17 & E8d JSON evidence, zero hardcoded server paths, and Python syntax."""
from __future__ import annotations

import json
import py_compile
import statistics as st
from pathlib import Path

from .config import CKPT_LIFT_COORDCONV, CKPT_LIFT_V456, CKPT_PUSHT_V448, CKPT_PUSHT_VIS_BRAKE, EVIDENCE_DIR, PKG_DIR, REPO_ROOT


def _load(rel: str) -> dict:
    return json.loads((REPO_ROOT / rel).read_text(encoding="utf-8"))


def run_audit() -> int:
    print("=" * 68)
    print("  PJ7 Archived Evidence & Code Hygiene Audit (E1 - E17 & E8d)")
    print("=" * 68)

    # 1. Verify bundled checkpoints exist
    for ckpt in (CKPT_LIFT_V456, CKPT_LIFT_COORDCONV, CKPT_PUSHT_V448, CKPT_PUSHT_VIS_BRAKE):
        assert ckpt.is_file() and ckpt.stat().st_size > 100_000, f"Missing checkpoint: {ckpt}"
    print("[PASS] Bundled Checkpoints: all 4 flagship .pt weights present")

    # 2. Verify zero hardcoded absolute paths across ALL .py files in repository
    forbidden_tokens = ("/" + "personal/", "/" + "home/hjadmin", "C:" + "\\Users\\", "D:" + "\\机器学习")
    bad_paths = []
    all_py = sorted(
        p for p in REPO_ROOT.rglob("*.py")
        if ".git" not in p.parts and "__pycache__" not in p.parts
    )
    for py in all_py:
        txt = py.read_text(encoding="utf-8")
        if any(tok in txt for tok in forbidden_tokens):
            bad_paths.append(str(py.relative_to(REPO_ROOT)))
        py_compile.compile(str(py), doraise=True)
    assert not bad_paths, f"Hardcoded absolute paths found in repository Python files: {bad_paths}"
    print(f"[PASS] Full Repo Hygiene ({len(all_py)} .py files): zero hardcoded paths, all compile cleanly")

    # 3. Verify archived E1-E11 evidence JSONs
    checks = []

    d_lift = _load("05_关键证据/v456_blind_test.json")
    ok_lift = [r for r in d_lift["rollouts"] if r["success"]]
    checks.append(("E1 Lift Official Fixed Test (9000-9019)", len(ok_lift) == 20 and round(st.mean(r["steps"] for r in ok_lift), 1) == 43.9,
                   f"{len(ok_lift)}/20 (100.0%), mean={round(st.mean(r['steps'] for r in ok_lift), 1)} steps"))

    d_r77_v456 = _load("05_关键证据/ext_v456_3seed_stability.json")
    checks.append(("E1 Lift v456 3-Seed Unseen Stability (n=300)", d_r77_v456["mean_success_rate"] == 0.8 and d_r77_v456["per_seed"][0]["n_ok"] == 99,
                   f"mean=80.0% +/- {d_r77_v456['std_success_rate']*100:.1f}%, s1111=99/100"))

    d_dc = _load("05_关键证据/ext_democount_20v50.json")
    c20 = sum(r["k"] for r in d_dc["runs"] if r["mode"] == "call" and r["n_demo"] == 20)
    c50 = sum(r["k"] for r in d_dc["runs"] if r["mode"] == "call" and r["n_demo"] == 50)
    e2_scripts_ok = (REPO_ROOT / d_dc["protocol"]["training"]["script"]).is_file() and (REPO_ROOT / d_dc["protocol"]["evaluation"]["script"]).is_file()
    checks.append(("E2 Demo Count 20 vs 50 (11 cells, 9500-9519)", d_dc["n_groups"] == 11 and c20 == 32 and c50 == 46 and e2_scripts_ok,
                   f"visual 20={c20}/60 (53.3%) -> 50={c50}/60 (76.7%, +23.3 pp)"))

    d_pt = _load("05_关键证据/eval_pusht_single_v448.json")["results"]["act_pusht_v448_temp2_48k_h2"]
    ok_pt = [r for r in d_pt["rows"] if r["success"]]
    checks.append(("E3 PushT Official Fixed Test (10000-10019)", len(ok_pt) == 19 and round(st.mean(r["steps"] for r in ok_pt), 1) == 60.7,
                   f"{len(ok_pt)}/20 (95.0%), mean={round(st.mean(r['steps'] for r in ok_pt), 1)} steps"))

    d_pt_zr = _load("05_关键证据/ext_pusht_zero_reset_vis_recovery_200.json")
    checks.append(("E3 PushT Zero-Reset Visual Brake (n=200 & n=100)",
                   d_pt_zr["summary_71300_71499"]["v448_vis_brake"]["n_ok"] == 178
                   and d_pt_zr["summary_fresh_71500_71599"]["ens3_zero_reset"]["n_ok"] == 87,
                   "71300-71499: 176->178/200 (89.0%); fresh100: 84->87/100 (87.0%)"))

    d_r82 = _load("05_关键证据/ext_pusht_infer_sweep_71500_71699.json")
    checks.append(("E3 PushT R82 6-Config Sweep (Honest Negative)",
                   d_r82["summary"]["anchor_R1"]["n_ok"] == 165 and d_r82["summary"]["static_R3"]["n_ok"] == 174,
                   "165->174/200 (+4.5 pp, McNemar p=0.163 > 0.05 -> rejected)"))

    d_v3 = _load("05_关键证据/ext_lift_color_v3_coord_3seed.json")["summary_50"]
    checks.append(("E4 CoordConv-ACT v3 4-Color 3-Seed (n=600)",
                   d_v3["red"]["mean_rate"] == 0.9133 and d_v3["blue"]["mean_rate"] == 0.9133
                   and d_v3["green"]["mean_rate"] == 0.9133 and d_v3["yellow"]["mean_rate"] == 0.94,
                   "Red/Blue/Green=91.3%, Yellow=94.0% (overall 552/600 = 92.0%, std<=3.5%)"))

    d_arch = _load("05_关键证据/ext_lift_arch_benchmark_7models.json")["models"]
    d_probe = _load("05_关键证据/ext_lift_representation_probe_7models.json")
    d_pt_arch = _load("05_关键证据/ext_pusht_arch_compare_100.json")["paradigms"]
    checks.append(("E5 7-Arch Controlled Benchmark (n=1,400)",
                   (d_arch["coordconv_act_v3"]["total_ok_200"], d_arch["resnet18_act"]["total_ok_200"],
                    d_arch["flow_matching"]["total_ok_200"], d_arch["diffusion_unet"]["total_ok_200"],
                    d_arch["bc_spatial_mlp"]["total_ok_200"], d_arch["vit_act"]["total_ok_200"],
                    d_arch["bc_lstm_gmm"]["total_ok_200"]) == (181, 173, 169, 131, 99, 77, 55),
                   "Ours 90.5% > ResNet18 86.5% > Flow 84.5% > Diff 65.5% > MLP 49.5% > ViT 38.5% > LSTM 27.5%"))
    checks.append(("E5 3D Linear Probe & PushT Cross-Paradigm",
                   d_probe["pearson_r_ood_probe_mm_vs_succ_pct"] == -0.7368
                   and d_pt_arch["temporal_act_v448"]["vis_brake_71300_100"]["n_ok"] == 91
                   and d_pt_arch["flow_matching"]["standalone_71300_100"]["n_ok"] == 60
                   and d_pt_arch["diffusion_unet"]["standalone_71300_100"]["n_ok"] == 34,
                   "Pearson r=-0.7368; PushT ACT 89->91% > Flow 60% > Diffusion 34%"))

    d_rand = _load("05_关键证据/ext_lift_randinit_200.json")["summaries"]
    d_shape = _load("05_关键证据/ext_v482_shape_generality_paired.json")
    checks.append(("E6 Random Init & 3-Shape Transfer (n=200 & n=270)",
                   d_rand["n_success"] == 198 and d_shape["totals"]["new"] == 268 and d_shape["totals"]["n"] == 270,
                   "Lift randinit=198/200 (99.0%); Shape=268/270 (99.3%: cube 88, cyl 90, rect 90)"))

    d_multi = {g["tag"]: g["n_success"] for g in _load("05_关键证据/ext_v483_multi_hard.json")["groups"]}
    d_v486 = _load("05_关键证据/ext_v486_red_disambig.json")["result"]
    checks.append(("E7 Multi-Object Clutter & Same-Color Disambig",
                   d_multi["row_n2"] == 60 and d_multi["row_n3"] == 60 and d_multi["near_n3"] == 48
                   and d_multi["row_n2_red1"] == 0 and d_v486["n_success"] == 58,
                   "Far 60/60, Near 48/60, Same-color 0/60 -> v486 58/60 (96.7%)"))

    d_t_orig = _load("05_关键证据/ext_twoarm_handover_dual30_e2e.json")
    d_t_fresh = _load("05_关键证据/ext_twoarm_handover_dual30_newband_60100.json")
    d_t_zo = _load("05_关键证据/ext_twoarm_zero_oracle_vis_ml.json")
    checks.append(("E8 Two-Arm Control Stack & Zero-Oracle Visual ML",
                   d_t_orig["n_ok"] == 30 and d_t_fresh["n_ok"] == 28
                   and d_t_zo["eval_60100_60129_unseen30"]["vispose_chunk_bc"]["n_ok"] == 6
                   and d_t_zo["combined_60_summary"]["viskin_dual_2att_60"]["n_ok"] == 23,
                   "Control 58/60 (fresh 28/30); Zero-Oracle Neural 6/30, VisKin-Dual 23/60 (38.3%)"))

    d_e8b = _load("05_关键证据/ext_e8b_twoarm_zero_oracle_servo.json")
    checks.append(("E8b Zero-Oracle Cross-Section Servo (n=60)",
                   d_e8b["viskin_cross_1att"]["fresh_30"]["n_ok"] == 10
                   and d_e8b["viskin_cross_1att"]["combined_60"]["n_ok"] == 19
                   and d_e8b["viskin_cross_dual"]["fresh_30"]["n_ok"] == 12
                   and d_e8b["viskin_cross_dual"]["combined_60"]["n_ok"] == 25,
                   "1-Att fresh 5->10/30 (33.3%); Dual 25/60 (41.7%, p=0.727)"))

    d_e8c = _load("05_关键证据/ext_e8c_twoarm_eyeinhand_servo.json")
    checks.append(("E8c Eye-in-Hand Servo Honest Negative (n=60)",
                   d_e8c["viskin_eih_1att"]["combined_60"]["n_ok"] == 18
                   and d_e8c["viskin_eih_dual"]["combined_60"]["n_ok"] == 19,
                   "1-Att 18/60 (30.0%), Dual 19/60 (31.7%, p=0.070; proprio shortcut under ~22 deg drift)"))

    d_e9 = _load("05_关键证据/ext_e9_robustness_and_ensemble.json")
    d_e9p = _load("05_关键证据/ext_e9_plus_soft_te_and_medoid.json")
    d_e9c2 = _load("05_关键证据/ext_e9c_locked_consensus.json")
    checks.append(("E9 & E9+ Soft-TE, Sim-to-Real & Hyst-Medoid Consensus",
                   d_e9["e9a_horizon_ablation_50"]["adaptive_TE"]["n_ok"] == 44
                   and d_e9["e9a_perturbation_curve_30"]["3.5cm"]["adaptive_TE"]["n_ok"] == 23
                   and d_e9p["e9a_plus_soft_te"]["perturbation_30"]["1.5cm"]["n_ok"] == 29
                   and d_e9p["e9a_plus_soft_te"]["perturbation_30"]["4.2cm"]["n_ok"] == 18
                   and d_e9["e9b_sensor_degradation_30"]["models"]["coordconv_blue"]["dim_055"]["n_ok"] == 26
                   and d_e9["e9c_ensemble_and_uncertainty_200"]["overall_200"]["n_ok"] == 179
                   and d_e9p["e9c_plus_medoid_200"]["overall_200"]["n_ok"] == 177
                   and d_e9c2["test_200"]["overall_200"]["n_ok"] == 186,
                   "Soft-TE 1.5cm 29/30 & 4.2cm 18/30; E9b 86.7% vs 0/30; Hyst-Medoid 186/200 (93.0%, AUROC=0.709)"))

    d_e3p = _load("05_关键证据/ext_e3_plus_pusht_sota.json")
    checks.append(("E3+ & E5c+ PushT 240-Demo / 48K Cross-Paradigm Scaling",
                   d_e3p["e3_plus_act_v2"]["fixed_20_base"]["n_ok"] == 18
                   and d_e3p["e3_plus_act_v2"]["unseen_200_visbrake"]["n_ok"] == 172
                   and d_e3p["e5c_plus_full_strength_100"]["flow_exec4"]["n_ok"] == 92
                   and d_e3p["e5c_plus_full_strength_100"]["diff_r1_te_visbrake"]["n_ok"] == 40,
                   "ACT-v2 18/20 & 172/200 (86.0%); Flow exec4 92/100 (92.0%, 0 far) > Diff 36-40/100"))

    d_e10 = _load("05_关键证据/ext_e10_sim2real_dr_rgbd.json")
    s10 = d_e10["summary"]
    checks.append(("E10 Full-Spectrum DR & 3D RGB-D Sim-to-Real Stress Test (n=250)",
                   s10["frozen_e4"]["overall_250"]["n_ok"] == 122
                   and s10["dr_rgb_8ch"]["overall_250"]["n_ok"] == 147
                   and s10["dr_rgbd_10ch"]["overall_250"]["n_ok"] == 183
                   and s10["dr_rgbd_10ch"]["s3_table_albedo"]["n_ok"] == 25
                   and s10["dr_rgbd_10ch"]["s5_combined_extreme"]["n_ok"] == 23,
                   "E4 122/250 (48.8%) -> DR-8ch 147/250 (58.8%) -> DR-RGBD-10ch 183/250 (73.2%, s3 5x 50%, p=2e-6)"))

    d_e11 = _load("05_关键证据/ext_e11_edge_deployment.json")
    s11 = d_e11["summary"]
    checks.append(("E11 Zero-Retraining Edge CPU Compression & Closed-Loop (n=60 x 7)",
                   s11["fp32_full"]["overall"]["n_ok"] == 55
                   and s11["strip_fp32"]["chunk_max_drift"] == 0.0
                   and s11["strip_fp16"]["overall"]["n_ok"] == 55
                   and s11["strip_fp16"]["compression_x"] >= 2.3
                   and s11["strip_int8"]["pusht_20"]["n_ok"] == 15
                   and s11["prune_20"]["overall"]["n_ok"] == 52
                   and s11["prune_35"]["overall"]["n_ok"] == 43
                   and s11["prune_50"]["overall"]["n_ok"] == 0,
                   "Strip+FP16 13.03MB (2.33x, 154.4Hz) 55/60 (91.7%); INT8 PushT 19->15/20; Prune 20/35/50% -> 52/43/0"))

    d_e12 = _load("05_关键证据/ext_e12_causal_rgbd.json")
    s12 = d_e12["summary"]
    checks.append(("E12 Causal Modality-Decoupled Dual-Stream RGB-D ACT (n=2,100)",
                   d_e12["protocol"]["live_rollouts_executed"] == 2100
                   and s12["e10_dr_rgbd_10ch"]["e10_5suites_250"]["n_ok"] == 145
                   and s12["e10_dr_rgbd_10ch"]["overall_350"]["n_ok"] == 201
                   and s12["e12a_depth_only"]["e10_5suites_250"]["n_ok"] == 233
                   and s12["e12a_depth_only"]["s7_depth_dropout"]["n_ok"] == 0
                   and s12["e12b_early_moddrop"]["overall_350"]["n_ok"] == 245
                   and s12["e12c_cmd_rgbd"]["e10_5suites_250"]["n_ok"] == 229
                   and s12["e12c_cmd_rgbd"]["s3_table_albedo"]["n_ok"] == 48
                   and s12["e12c_cmd_rgbd"]["s5_combined_extreme"]["n_ok"] == 44
                   and s12["e12c_cmd_rgbd"]["s6_rgb_blackout"]["n_ok"] == 47
                   and s12["e12c_cmd_rgbd"]["overall_350"]["n_ok"] == 293
                   and s12["e12d_cmd_rgbd_v2"]["overall_350"]["n_ok"] == 82
                   and s12["e12e_cmd_rgbd_softgate"]["overall_350"]["n_ok"] == 86,
                   "CMD-RGBD-ACT (6.92M) 5-suite 145->229/250 (91.6%, s3 12%->96%, s5 10%->88%), s6 94%, 7-suite 293/350 (83.7% #1, p<1e-16)"))

    d_e13 = _load("05_关键证据/ext_e13_sym_cmd_rgbd.json")
    s13 = d_e13["summary"]
    checks.append(("E13 Bidirectional Fault-Tolerant PR-CMD-RGBD Dual-Expert (n=1,050)",
                   s13["e13a_sym_zerofill"]["overall_350"]["n_ok"] == 281
                   and s13["e13a_sym_zerofill"]["s7_depth_dropout"]["n_ok"] == 15
                   and s13["e13b_sym_cmd_full"]["overall_350"]["n_ok"] == 266
                   and s13["e13b_sym_cmd_full"]["s7_depth_dropout"]["n_ok"] == 11
                   and s13["e13c_pr_dual_expert"]["e10_5suites_250"]["n_ok"] == 244
                   and s13["e13c_pr_dual_expert"]["s6_rgb_blackout"]["n_ok"] == 48
                   and s13["e13c_pr_dual_expert"]["s7_depth_dropout"]["n_ok"] == 45
                   and s13["e13c_pr_dual_expert"]["overall_350"]["n_ok"] == 337,
                   "PR-CMD-RGBD (5.76M, -24.1%) 5-suite 244/250 (97.6%), s6=96%, s7=90% (+56pp vs E12c), 7-suite 337/350 (96.3%, p=1.1e-8)"))

    d_e14 = _load("05_关键证据/ext_e14_pusht_dualstream.json")
    s14 = d_e14["summary"]
    checks.append(("E14 PushT Cross-Task & Cross-Paradigm Dual-Expert RGB-D (n=800)",
                   s14["e14a_pusht_early_act"]["overall_200"]["n_ok"] == 73
                   and s14["e14b_pusht_sym_act"]["overall_200"]["n_ok"] == 139
                   and s14["e14b_pusht_sym_act"]["p1_clean"]["n_ok"] == 43
                   and s14["e14b_pusht_sym_act"]["p3_rgb_blackout"]["n_ok"] == 38
                   and s14["e14b_pusht_sym_act"]["p4_depth_dropout"]["n_ok"] == 44
                   and s14["e14c_pusht_early_flow"]["overall_200"]["n_ok"] == 66
                   and s14["e14d_pusht_sym_flow"]["overall_200"]["n_ok"] == 68,
                   "PR-Dual-ACT (4.38M, -16%) 73->139/200 (69.5%, +33.0pp, p=7.4e-12); Flow 66->68/200 (34.0%, p=0.871 low-step boundary)"))

    d_e8d = _load("05_关键证据/ext_e8d_twoarm_depth_servo.json")
    checks.append(("E8d TwoArm Zero-Oracle 3D RGB-D Wood-Handle Servo (n=60)",
                   d_e8d["e8d_rgbd_1att"]["fresh_30"]["n_ok"] == 15
                   and d_e8d["e8d_rgbd_1att"]["combined_60"]["n_ok"] == 31
                   and d_e8d["e8d_rgbd_dual"]["fresh_30"]["n_ok"] == 16
                   and d_e8d["e8d_rgbd_dual"]["combined_60"]["n_ok"] == 35,
                   "Zero-Oracle 3D RGB-D (0 neural weights): 1-Att 31/60 (51.7%, p=0.0075), Dual 35/60 (58.3%, p=0.0169 vs E8, p=0.0309 vs E8b)"))

    d_e15 = _load("05_关键证据/ext_e15_self_certifying_routing.json")
    s15l, s15p = d_e15["lift"]["summary"], d_e15["pusht"]["summary"]
    checks.append(("E15 Self-Certifying Silent-Fault Routing & Safe-Hold (n=1,450)",
                   s15l["baseline_e13c_std"]["task_6suites_300"]["n_ok"] == 206
                   and s15l["ablation_maha_only"]["task_6suites_300"]["n_ok"] == 230
                   and s15l["ours_e15_sc_pr_act"]["task_6suites_300"]["n_ok"] == 276
                   and s15l["ours_e15_sc_pr_act"]["f1_clean_s5"]["n_ok"] == 49
                   and s15l["ours_e15_sc_pr_act"]["f3_silent_depth_noise"]["n_ok"] == 44
                   and s15l["ours_e15_sc_pr_act"]["f4_silent_depth_frozen"]["n_ok"] == 46
                   and s15l["ours_e15_sc_pr_act"]["f7_dual_fault_safehold"]["safehold_n"] == 50
                   and s15p["baseline_e14b_std"]["overall_200"]["n_ok"] == 155
                   and s15p["ours_e15_sc_pr_act"]["overall_200"]["n_ok"] == 169
                   and s15p["ours_e15_sc_pr_act"]["pf2_silent_depth_noise"]["n_ok"] == 44,
                   "Lift 6-task 206->276/300 (92.0%, +23.3pp, p=1.57e-16), f7 Safe-Hold 50/50 (disp -95.5%); PushT 155->169/200 (84.5%, p=0.0288)"))

    d_e16 = _load("05_关键证据/ext_e16_world_action_model.json")
    s16a, s16b = d_e16["track_a_lift_20demos"]["summary"], d_e16["track_b_pusht_sim2real"]["summary"]
    checks.append(("E16 Self-Supervised Latent World-Action Model WAM-ACT (n=1,750)",
                   s16a["e16a_act_20d"]["color4"]["overall_200"]["n_ok"] == 76
                   and s16a["e16a_act_20d"]["s5"]["overall_250"]["n_ok"] == 82
                   and s16a["e16b_wam_act_20d"]["color4"]["overall_200"]["n_ok"] == 115
                   and s16a["e16b_wam_act_20d"]["s5"]["overall_250"]["n_ok"] == 109
                   and s16a["e16c_wam_act_rerank"]["color4"]["overall_200"]["n_ok"] == 117
                   and s16a["e16c_wam_act_rerank"]["s5"]["overall_250"]["n_ok"] == 110
                   and s16b["e16d_pusht_pr_act_dr"]["overall_200"]["n_ok"] == 73
                   and s16b["e16e_pusht_wam_pr"]["overall_200"]["n_ok"] == 63,
                   "20-demo Lift 9/9 improved: 4C 38.0%->58.5% (p=2.3e-9), S2R 32.8%->44.0% (p=2.3e-4); PushT 65% DR honest boundary 36.5%/31.5%"))

    d_e17 = _load("05_关键证据/ext_e17_transfer_and_depth_anything.json")
    s17a = d_e17["part_a_transfer_bn_audit"]["summary"]
    t17a = d_e17["part_a_transfer_bn_audit"]["train"]
    s17b = d_e17["part_b_depth_anything_v2"]["summary"]
    checks.append(("E17 Transfer Learning BN-Drift Trap & Depth-Anything-V2 Audit (n=2,300)",
                   s17a["e17a_scratch_rn18"]["overall_300"]["n_ok"] == 280
                   and s17a["e17b_frozen_evalbn"]["overall_300"]["n_ok"] == 166
                   and s17a["e17c_frozen_trainbn"]["overall_300"]["n_ok"] == 84
                   and s17a["e17d_partial_difflr"]["overall_300"]["n_ok"] == 272
                   and s17a["e17e_full_ft_difflr"]["overall_300"]["n_ok"] == 282
                   and t17a["e17b_frozen_evalbn"]["bn_mean_l2_drift"] == 0.0
                   and t17a["e17c_frozen_trainbn"]["bn_mean_l2_drift"] > 5.0
                   and s17b["e17_rgb_only_ref"]["sim2real_s1s3s5_150"]["n_ok"] == 117
                   and s17b["e17f_dav2_zeroshot_e13c"]["sim2real_s1s3s5_150"]["n_ok"] == 33
                   and s17b["e17g_dav2_pseudogeo"]["sim2real_s1s3s5_150"]["n_ok"] == 52
                   and s17b["e17h_dav2_dual_rgbonly"]["sim2real_s1s3s5_150"]["n_ok"] == 87,
                   "Part A: evalBN 55.3% vs trainBN 28.0% (-27.3pp, p=2.1e-20), FullFT 94.0%~=Scratch 93.3%; Part B: DAv2 74.5Hz honest boundary 22%->34.7%->58.0% < RGB 78%"))

    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
        if not ok:
            raise AssertionError(f"Audit mismatch: {name} -> {detail}")

    print("=" * 68)
    print(f"  ALL {len(checks)} E1-E17 & E8d EVIDENCE AUDITS & HYGIENE CHECKS PASSED!")
    print("=" * 68)
    return 0


if __name__ == "__main__":
    raise SystemExit(run_audit())
