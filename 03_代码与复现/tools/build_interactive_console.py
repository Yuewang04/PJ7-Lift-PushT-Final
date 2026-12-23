#!/usr/bin/env python3
"""Build a standalone Swiss-Academic HTML5 Interactive Defense Console from real E1-E17 & E8d JSONs."""
from __future__ import annotations

import json
import math
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
CODE_DIR = TOOLS_DIR.parent
REPO = CODE_DIR.parent
EV = REPO / "05_关键证据"
OUT_HTML = REPO / "02_Pre汇报" / "PJ7_交互式实验与答辩控制台.html"


def _load(name: str) -> dict:
    return json.loads((EV / name).read_text(encoding="utf-8"))


def _wilson(k: int, n: int, z: float = 1.96):
    p = k / n
    den = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / den
    return round(p * 100, 1), round(max(0.0, center - half) * 100, 1), round(min(1.0, center + half) * 100, 1)


def build_console():
    d_lift = _load("v456_blind_test.json")
    d_rand = _load("ext_lift_randinit_200.json")
    d_pt = _load("eval_pusht_single_v448.json")["results"]["act_pusht_v448_temp2_48k_h2"]
    d_pt200 = _load("ext_pusht_zero_reset_vis_recovery_200.json")["rows_71300_71499"]["v448_vis_brake"]
    d_v3 = _load("ext_lift_color_v3_coord_3seed.json")
    d_arch = _load("ext_lift_arch_benchmark_7models.json")["models"]
    d_probe = _load("ext_lift_representation_probe_7models.json")["models"]
    d_two_new = _load("ext_twoarm_handover_dual30_newband_60100.json")
    e10_path = EV / "ext_e10_sim2real_dr_rgbd.json"
    d_e10 = json.loads(e10_path.read_text(encoding="utf-8")) if e10_path.exists() else None
    e10_rgbd250 = [
        {
            "suite": r["suite"], "seed": r["seed"], "color": r.get("color", "-"),
            "success": bool(r["success"]), "steps": r["steps"], "max_lift": round(float(r.get("max_lift", 0.0)), 3),
        }
        for r in (d_e10.get("rows", []) if d_e10 else [])
        if r.get("model") == "dr_rgbd_10ch"
    ]
    xai_path = REPO / "assets" / "rollouts" / "xai_telemetry.json"
    d_xai = json.loads(xai_path.read_text(encoding="utf-8")) if xai_path.exists() else {"steps": []}
    e11_path = EV / "ext_e11_edge_deployment.json"
    d_e11 = json.loads(e11_path.read_text(encoding="utf-8")) if e11_path.exists() else None
    e11_rows = []
    e11_fp16_60 = []
    if d_e11:
        for vid in ("fp32_full", "strip_fp32", "strip_fp16", "strip_int8", "prune_20", "prune_35", "prune_50"):
            if vid in d_e11["summary"]:
                s = d_e11["summary"][vid]
                e11_rows.append({
                    "id": vid, "label": s["label"], "disk_mb": s["disk_mb"], "compression_x": s["compression_x"],
                    "mean_ms": s["mean_ms"], "hz": s["control_hz"], "l1": s["chunk_l1_drift"],
                    "lift_ok": s["lift_20"]["n_ok"], "c4_ok": s["coord4c_20"]["n_ok"], "pt_ok": s["pusht_20"]["n_ok"],
                    "tot_ok": s["overall"]["n_ok"], "tot_n": s["overall"]["n"], "tot_rate": round(s["overall"]["rate"] * 100.0, 1),
                    "p_mc": s["overall"]["p_mcnemar_vs_fp32"],
                })
        pe = d_e11.get("per_episode", {})
        for tkey, tlbl in (("lift_v456", "Lift v456"), ("coordconv_4c", "4色 CoordConv"), ("pusht_v448", "PushT v448")):
            fp16_list = pe.get(tkey, {}).get("strip_fp16", [])
            int8_list = pe.get(tkey, {}).get("strip_int8", [])
            for idx, r in enumerate(fp16_list):
                r8 = int8_list[idx] if idx < len(int8_list) else {}
                e11_fp16_60.append({
                    "task": tlbl, "seed": r["seed"], "color": r.get("color", "-"),
                    "success": bool(r["success"]), "steps": r["steps"],
                    "max_cov": r.get("max_cov"), "int8_ok": bool(r8.get("success", False)),
                })

    e12_path = EV / "ext_e12_causal_rgbd.json"
    d_e12 = json.loads(e12_path.read_text(encoding="utf-8")) if e12_path.exists() else None
    e12c_cmd350 = []
    if d_e12:
        e10_lk = {(r["suite"], r["seed"]): bool(r["success"]) for r in d_e12["rows"] if r["model"] == "e10_dr_rgbd_10ch"}
        for r in d_e12["rows"]:
            if r["model"] == "e12c_cmd_rgbd":
                e12c_cmd350.append({
                    "suite": r["suite"], "seed": r["seed"], "color": r.get("color", "-"),
                    "success": bool(r["success"]), "steps": r["steps"],
                    "max_lift": round(float(r.get("max_lift", 0.0)), 3),
                    "e10_ok": e10_lk.get((r["suite"], r["seed"]), False),
                })

    e13_path = EV / "ext_e13_sym_cmd_rgbd.json"
    d_e13 = json.loads(e13_path.read_text(encoding="utf-8")) if e13_path.exists() else None
    e13c_sym350 = []
    if d_e13 and "e13c_pr_dual_expert" in d_e13.get("rows", {}):
        e13b_rows = d_e13["rows"].get("e13b_sym_cmd_full", {})
        for sk, rlist in d_e13["rows"]["e13c_pr_dual_expert"].items():
            b_lk = {r["seed"]: bool(r["success"]) for r in e13b_rows.get(sk, [])}
            for r in rlist:
                e13c_sym350.append({
                    "suite": sk, "seed": r["seed"], "color": r.get("color", "-"),
                    "success": bool(r["success"]), "steps": r["steps"],
                    "max_lift": round(float(r.get("max_lift", 0.0)), 3),
                    "a_geo": round(float(r.get("mean_attn_geo", 0.0)) * 100.0, 1),
                    "e13b_ok": b_lk.get(r["seed"], False),
                })

    e14_path = EV / "ext_e14_pusht_dualstream.json"
    d_e14 = json.loads(e14_path.read_text(encoding="utf-8")) if e14_path.exists() else None
    e14b_pusht200 = []
    if d_e14 and "e14b_pusht_sym_act" in d_e14.get("rows", {}):
        e14a_rows = d_e14["rows"].get("e14a_pusht_early_act", {})
        for sk, rlist in d_e14["rows"]["e14b_pusht_sym_act"].items():
            a_lk = {r["seed"]: bool(r["success"]) for r in e14a_rows.get(sk, [])}
            for r in rlist:
                e14b_pusht200.append({
                    "suite": sk, "seed": r["seed"],
                    "success": bool(r["success"]), "steps": r["steps"],
                    "best_cov": round(float(r.get("best_cov", 0.0)), 3),
                    "early_ok": a_lk.get(r["seed"], False),
                })

    e8d_path = EV / "ext_e8d_twoarm_depth_servo.json"
    d_e8d = json.loads(e8d_path.read_text(encoding="utf-8")) if e8d_path.exists() else None
    e8d_twoarm60 = []
    if d_e8d:
        r1_lk = {r["seed"]: bool(r["success"]) for r in d_e8d.get("rows_1att", [])}
        for r in d_e8d.get("rows_dual", []):
            e8d_twoarm60.append({
                "seed": r["seed"], "success": bool(r["success"]),
                "ok_1att": r1_lk.get(r["seed"], False),
                "probes": r.get("probes_used", 1),
                "used_3d": bool(r.get("used_3d_aerial", False)),
                "abort": r.get("abort") or "PASS",
            })

    e15_path = EV / "ext_e15_self_certifying_routing.json"
    d_e15 = json.loads(e15_path.read_text(encoding="utf-8")) if e15_path.exists() else None
    e15_lift350 = []
    if d_e15:
        b_rows = d_e15["lift"]["rows"]["baseline_e13c_std"]
        for sk, rlist in d_e15["lift"]["rows"]["ours_e15_sc_pr_act"].items():
            b_lk = {r["seed"]: r for r in b_rows.get(sk, [])}
            for r in rlist:
                br = b_lk.get(r["seed"], {})
                e15_lift350.append({
                    "suite": sk, "seed": r["seed"], "color": r.get("color", "-"),
                    "success": bool(r["success"]) if sk != "f7_dual_fault_safehold" else bool(r.get("safehold_triggered", False)),
                    "steps": r["steps"],
                    "safehold": bool(r.get("safehold_triggered", False)),
                    "disp_cm": round(float(r.get("post_fault_disp_cm", 0.0)), 1),
                    "base_ok": bool(br.get("success", False)) if sk != "f7_dual_fault_safehold" else bool(br.get("safehold_triggered", False)),
                })

    e16_path = EV / "ext_e16_world_action_model.json"
    d_e16 = json.loads(e16_path.read_text(encoding="utf-8")) if e16_path.exists() else None
    e16_wam450 = []
    if d_e16:
        ta_rows = d_e16["track_a_lift_20demos"]["rows"]
        for grp in ("color4", "s5"):
            for sk, rlist in ta_rows["e16c_wam_act_rerank"][grp].items():
                bc_lk = {r["seed"]: bool(r["success"]) for r in ta_rows["e16a_act_20d"][grp].get(sk, [])}
                for r in rlist:
                    e16_wam450.append({
                        "suite": sk, "seed": r["seed"], "success": bool(r["success"]),
                        "steps": r["steps"], "bc_ok": bc_lk.get(r["seed"], False),
                    })

    e17_path = EV / "ext_e17_transfer_and_depth_anything.json"
    d_e17 = json.loads(e17_path.read_text(encoding="utf-8")) if e17_path.exists() else None
    e17_bn300 = []
    if d_e17:
        pa_rows = d_e17["part_a_transfer_bn_audit"]["rows"]
        for grp in ("color4", "hard"):
            for sk, rlist in pa_rows["e17b_frozen_evalbn"][grp].items():
                tr_lk = {r["seed"]: bool(r["success"]) for r in pa_rows["e17c_frozen_trainbn"][grp].get(sk, [])}
                ft_lk = {r["seed"]: bool(r["success"]) for r in pa_rows["e17e_full_ft_difflr"][grp].get(sk, [])}
                for r in rlist:
                    e17_bn300.append({
                        "suite": sk, "seed": r["seed"], "success": bool(r["success"]),
                        "trainbn_ok": tr_lk.get(r["seed"], False), "fullft_ok": ft_lk.get(r["seed"], False),
                    })

    wave3 = {"e15": [], "e15_pusht": [], "e16": [], "e17_a": [], "e17_b": [], "cpu_bench": {
        "e13c_ms": 24.24, "e13c_hz": 41.2, "e15_ms": 30.82, "e15_hz": 32.4, "e15_cert_ms": 4.90,
        "e16_base_ms": 17.53, "e16_base_hz": 57.0, "e16_rerank_ms": 60.90, "e16_rerank_hz": 16.4,
    }}
    if d_e15:
        s15 = d_e15["lift"]["summary"]
        for sk, lbl in [
            ("f1_clean_s5", "f1 干净复合"), ("f2_mid_depth_drop", "f2 深度归零"),
            ("f3_silent_depth_noise", "f3 深度强噪"), ("f4_silent_depth_frozen", "f4 深度冻帧"),
            ("f5_silent_rgb_corrupt", "f5 RGB噪点"), ("f6_silent_rgb_frozen", "f6 RGB冻帧"),
            ("f7_dual_fault_safehold", "f7 双盲悬停"),
        ]:
            is_f7 = sk == "f7_dual_fault_safehold"
            b0, b1, b2 = s15["baseline_e13c_std"][sk], s15["ablation_maha_only"][sk], s15["ours_e15_sc_pr_act"][sk]
            wave3["e15"].append({
                "key": sk, "label": lbl, "is_safehold": is_f7,
                "base": round((b0["safehold_rate"] if is_f7 else b0["rate"]) * 100.0, 1),
                "maha": round((b1["safehold_rate"] if is_f7 else b1["rate"]) * 100.0, 1),
                "ours": round((b2["safehold_rate"] if is_f7 else b2["rate"]) * 100.0, 1),
                "base_ok": b0["safehold_n"] if is_f7 else b0["n_ok"],
                "ours_ok": b2["safehold_n"] if is_f7 else b2["n_ok"],
                "n": b2["n"],
                "disp_base": round(float(b0.get("mean_post_fault_disp_cm", 0.0)), 2),
                "disp_ours": round(float(b2.get("mean_post_fault_disp_cm", 0.0)), 2),
            })
        sp15 = d_e15["pusht"]["summary"]
        for sk, lbl in [("pf1_clean", "pf1 干净"), ("pf2_silent_depth_noise", "pf2 深度强噪"),
                        ("pf3_silent_depth_frozen", "pf3 深度冻帧"), ("pf4_silent_rgb_corrupt", "pf4 RGB强噪")]:
            wave3["e15_pusht"].append({
                "label": lbl,
                "base": round(sp15["baseline_e14b_std"][sk]["rate"] * 100.0, 1),
                "ours": round(sp15["ours_e15_sc_pr_act"][sk]["rate"] * 100.0, 1),
                "base_ok": sp15["baseline_e14b_std"][sk]["n_ok"],
                "ours_ok": sp15["ours_e15_sc_pr_act"][sk]["n_ok"],
            })
    if d_e16:
        s16 = d_e16["track_a_lift_20demos"]["summary"]
        for grp, sk, lbl in [
            ("color4", "red", "红块"), ("color4", "blue", "蓝块"),
            ("color4", "green", "绿块"), ("color4", "yellow", "黄块"),
            ("s5", "s1_color_light", "s1 光照"), ("s5", "s2_cam_extrinsic", "s2 外参"),
            ("s5", "s3_table_albedo", "s3 桌面"), ("s5", "s4_phys_mass_fric", "s4 物理"),
            ("s5", "s5_all_compound", "s5 复合"),
        ]:
            a0, a1, a2 = s16["e16a_act_20d"][grp][sk], s16["e16b_wam_act_20d"][grp][sk], s16["e16c_wam_act_rerank"][grp][sk]
            wave3["e16"].append({
                "label": lbl, "grp": grp,
                "bc": round(a0["rate"] * 100.0, 1), "wam": round(a1["rate"] * 100.0, 1), "rerank": round(a2["rate"] * 100.0, 1),
                "bc_ok": a0["n_ok"], "wam_ok": a1["n_ok"], "rerank_ok": a2["n_ok"], "n": a2["n"],
            })
    if d_e17:
        tr17 = d_e17["part_a_transfer_bn_audit"]["train"]
        sa17 = d_e17["part_a_transfer_bn_audit"]["summary"]
        for vk, lbl in [
            ("e17c_frozen_trainbn", "冻结·trainBN(漂移)"),
            ("e17b_frozen_evalbn", "冻结·evalBN(锁定)"),
            ("e17d_partial_difflr", "部分解冻(L3-4)"),
            ("e17a_scratch_rn18", "随机从头训练"),
            ("e17e_full_ft_difflr", "全网差分微调"),
        ]:
            ov = sa17[vk]["overall_300"]
            wave3["e17_a"].append({
                "id": vk, "label": lbl, "rate": round(ov["rate"] * 100.0, 1),
                "n_ok": ov["n_ok"], "n": ov["n"],
                "bn_m": round(float(tr17[vk]["bn_mean_l2_drift"]), 2),
                "bn_v": round(float(tr17[vk]["bn_var_l2_drift"]), 2),
            })
        sb17 = d_e17["part_b_depth_anything_v2"]["summary"]
        e13_hw_ok = 146
        if d_e13 and "e13c_pr_dual_expert" in d_e13.get("rows", {}):
            e13_hw_ok = sum(
                1 for sk in ("s1_color_light", "s3_table_albedo", "s5_all_compound")
                for r in d_e13["rows"]["e13c_pr_dual_expert"].get(sk, []) if r.get("success")
            )
        for vk, lbl in [
            ("e17f_dav2_zeroshot_e13c", "DAv2 零样本"),
            ("e17g_dav2_pseudogeo", "DAv2 伪深度重训"),
            ("e17h_dav2_dual_rgbonly", "DAv2+RGB 双流"),
            ("e17_rgb_only_ref", "纯 RGB 专家对照"),
        ]:
            ov = sb17[vk]["sim2real_s1s3s5_150"]
            wave3["e17_b"].append({
                "id": vk, "label": lbl, "rate": round(ov["rate"] * 100.0, 1),
                "n_ok": ov["n_ok"], "n": ov["n"],
                "s6": round(sb17[vk]["s6_rgb_blackout"]["rate"] * 100.0, 1),
            })
        wave3["e17_b"].append({
            "id": "e13c_hw_rgbd", "label": "物理 RGB-D (E13c)",
            "rate": round(e13_hw_ok / 1.5, 1), "n_ok": e13_hw_ok, "n": 150, "s6": 96.0,
        })
        wave3["dav2_meta"] = {
            "hz": d_e17["part_b_depth_anything_v2"].get("dav2_2cam_hz", 74.5),
            "r_wrist": d_e17["part_b_depth_anything_v2"].get("dav2_gt_depth_corr_wrist", 0.6842),
            "r_agent": d_e17["part_b_depth_anything_v2"].get("dav2_gt_depth_corr_agentview", 0.0083),
        }

    payload = {
        "xai_steps": d_xai.get("steps", []),
        "e11_edge": e11_rows,
        "wave3": wave3,
        "lift_20": [
            {"seed": r["seed"], "success": r["success"], "steps": r["steps"], "max_lift": r.get("max_lift"), "max_hold": r.get("max_hold")}
            for r in d_lift["rollouts"]
        ],
        "lift_rand200": [
            {"seed": r["seed"], "success": r["success"], "steps": r["steps"], "max_lift": r.get("max_lift"), "failure": r.get("failure")}
            for r in d_rand["rollouts"]
        ],
        "pusht_20": [
            {"seed": r["seed"], "success": r["success"], "steps": r["steps"], "max_cov": r.get("max_cov"), "final_cov": r.get("final_cov"), "final_dist": r.get("final_dist"), "final_ang": r.get("final_ang")}
            for r in d_pt["rows"]
        ],
        "pusht_200": [
            {"seed": r["seed"], "success": r["success"], "steps": r["steps"], "max_cov": r.get("max_cov"), "final_cov": r.get("final_cov"), "braked": r.get("braked_steps", 0)}
            for r in d_pt200
        ],
        "twoarm_new30": [
            {"seed": r["seed"], "success": r.get("success", False), "profile": r.get("profile", "-"), "stage": r.get("stage", "-"), "h_rel": r.get("h_rel", "-")}
            for r in d_two_new["rows"]
        ],
        "e10_rgbd250": e10_rgbd250,
        "e11_fp16_60": e11_fp16_60,
        "e12c_cmd350": e12c_cmd350,
        "e13c_sym350": e13c_sym350,
        "e14b_pusht200": e14b_pusht200,
        "e8d_twoarm60": e8d_twoarm60,
        "e15_lift350": e15_lift350,
        "e16_wam450": e16_wam450,
        "e17_bn300": e17_bn300,
        "train_logs": {
            s: [{"step": x["step"], "l1": x["l1"], "kl": x["kl"]} for x in d_v3["details"][s]["train_log"]]
            for s in ("s1111", "s2222", "s3333")
        },
        "arch7": [
            {
                "id": k,
                "name": lbl,
                "total_ok": d_arch[k]["total_ok_200"],
                "rate": round(d_arch[k]["total_ok_200"] / 2.0, 1),
                "ci": _wilson(d_arch[k]["total_ok_200"], 200),
                "red": round(d_arch[k]["per_color"]["red"]["n_ok_50"] / 0.5, 1),
                "blue": round(d_arch[k]["per_color"]["blue"]["n_ok_50"] / 0.5, 1),
                "green": round(d_arch[k]["per_color"]["green"]["n_ok_50"] / 0.5, 1),
                "yellow": round(d_arch[k]["per_color"]["yellow"]["n_ok_50"] / 0.5, 1),
                "ood": round(d_arch[k]["ood_mean_50"] * 100, 1),
                "probe_mm": round(d_probe[k]["linear_probe_3d_cube"]["ood_mean_mm"], 2),
                "params_m": round(d_probe[k]["efficiency"]["params_m"], 2),
                "ms": round(d_probe[k]["efficiency"]["amortized_step_ms"], 2),
                "hz": round(d_probe[k]["efficiency"]["control_hz"], 1),
                "jerk": round(d_probe[k]["closed_loop"]["mean_jerk"], 3),
                "f_reach": d_arch[k]["failure_taxonomy_200"]["F1_reach_miss"],
                "f_slip": d_arch[k]["failure_taxonomy_200"]["F2_grasp_slip"],
                "f_short": d_arch[k]["failure_taxonomy_200"]["F3_lift_short"],
            }
            for k, lbl in [
                ("coordconv_act_v3", "CoordConv-ACT v3 (本文)"),
                ("resnet18_act", "ResNet18-ACT (GN)"),
                ("flow_matching", "Flow Matching (OT-CFM)"),
                ("diffusion_unet", "Diffusion Policy (DDIM-10)"),
                ("bc_spatial_mlp", "BC-SpatialMLP (单步)"),
                ("vit_act", "ViT-ACT (12×12 Patch)"),
                ("bc_lstm_gmm", "BC-LSTM-GMM"),
            ]
        ],
    }

    videos = [
        ("rollout_lift_dualcam", "main", "E1 · 必做 Lift 三视角同步闭环", "20/20 · 均 43.9 步", "Agentview + Sideview + 腕部相机三路同步回放，底栏实时绘制抬升高度 Δz(t) 突破 0.10 m 阈值过程。"),
        ("rollout_lift_progression", "main", "E1 · 无腕部抓空 vs 双目 16K 精准抓取", "同初态 seed 9000", "左栏剥离腕部近景仅靠单目抓空（Δz≈0），右栏完整双目 46 步抓起并稳定保持 10 步。"),
        ("rollout_pusht_visbrake", "main", "E3 · PushT 斜视 + 4× 透视正俯视双视角闭环", "19/20 · cov 89.2%", "右栏开启 4× 放大机械臂半透明 X-ray 透视视角，叠加 3D 绿色虚线目标槽与橙色 T 块实测轮廓及偏移矢。"),
        ("rollout_pusht_overshoot_rescue", "main", "E3 · 到位过冲陷阱 vs 视觉刹车救援 (4× 透视)", "未见 seed 71325", "4× 半透明透视清晰对比：左栏无刹车在撞偏旋转后跌出 85% 线（81.4%）；右栏 VisPushTNet 抬离锁稳 87.1%。"),
        ("rollout_color4_coordconv", "color", "E4 · 四色纯视觉零分割同步闭环", "552/600 = 92.0%", "8 通道 CoordConv-ACT 在未见 seed 9602 上零颜色阈值同步抓起红/蓝/绿/黄四色方块。"),
        ("rollout_lambertian_aug", "color", "E4 · 8ch CoordConv 与朗伯换色机理分解", "式 (2-3) 动态图解", "6 宫格实时展示双目原图、红块软掩码 α×P92、HSV 朗伯换色/灰度图、XY 网格与 32 步动作块波形。"),
        ("rollout_shape_transfer", "ext", "E6 · 跨几何形状三联同步迁移", "Cube / Cyl / Rect", "同栈 ShapeLiftEnv 下三类几何体（立方体 42mm / 圆柱体 R21 / 长方体 30×60）同步闭环抓取抬升。"),
        ("rollout_clutter_disambig", "ext", "E7 · 同色红诱饵：视觉劫持 vs 连通域消歧", "0/60 → 58/60", "准星标注实际视觉锁定位：左栏全局质心落两块之间抓空，右栏连通域中心最近准确锁定目标块。"),
        ("rollout_twoarm_handover", "ext", "E8 · 双臂 14-DoF 接力搬运全流程", "新带 28/30 = 93.3%", "全景 Agentview + 正视交接通道 Frontview + 顶视 Birdview 同步展现 4 阶段（握柄→避奇异翻转→交接咬合→臂1举升）。"),
        ("rollout_neural_attention", "xai", "创新 ① · 跨色梯度显著性与 Transformer 注意力归因", "XAI 机理透视", "实时展示输入梯度热图、解码器 6×6 空间注意力分布及 32×38 Query-Token 注意力矩阵动态演化。"),
        ("rollout_perturbation_recovery", "xai", "创新 ② / E9a+ · 突发外力推离 4.2 cm 闭环重追踪", "Soft-TE 60% vs TE12 13%", "t=8 突发外力推离未见蓝块 4.2 cm：左栏开环抓空，右栏闭环实时重定位抓起（E9a+ 定量 60.0%, p=1.2e-4）。"),
        ("rollout_sim2real_degradation", "xai", "创新 ③ / E9b · Sim-to-Real 暗光 0.55× + 高斯噪 σ=15 压测", "v456 0/30 vs CoordConv 86.7%", "同初态 seed 9602 实测退化相机输入对比：左栏红阈值 v456 崩盘抓空，右栏零分割 CoordConv-ACT 精准举起。"),
        ("rollout_e12_causal_rgbd", "xai", "强创新 ④ / E12 · 正交双流 CMD-RGBD-ACT 极寒与 0.0× 全黑断 RGB 压测", "5 套件 91.6% · 断 RGB 94%", "两幕同步实拍（seed 9600）：场景① 五重极寒暗桌面 E10(10%) 抓空 vs E12c(88%) 精准举升；场景② RGB 全黑归零 E10(22%) 失灵 vs E12c(94%) 依靠独立 3D 深度几何流稳健抓取。"),
        ("rollout_e13_sym_fault_tolerant", "xai", "强创新 ⑤ / E13 · 物理路由双专家 PR-CMD-RGBD-ACT 断深度 & 断 RGB 双幕实拍", "5.76M (-24%) · 7 套件 96.3% #1", "同初态未见绿块 seed 9602：场景① 深度全丢 D=0 下 E13b 共享解码器注意力锁死失败(22%) vs E13c 零参硬路由精准举升(90%)；场景② RGB 全黑 0.0× 下同套权重瞬切 Geo 专家举升(96%)。"),
        ("rollout_e14_pusht_dualstream", "xai", "强创新 ⑥ / E14 · PushT 跨任务双专家断深度零重置对比", "4.38M (-16%) · ACT +33.0 pp", "单局零重置未见 seed 71301（断深度 D=0）：早期融合 10ch(40%) 停在 59.8% 失败，物理路由双专家 PR-Dual-ACT(88%) 精准推入达标 89.1% PASS。"),
        ("rollout_e8d_twoarm_depth_servo", "ext", "强创新 ⑦ / E8d · 双臂 14-DoF 零特权 3D RGB-D 空中木柄闭环接力", "零权重 · 1-Att 51.7% / Dual 58.3%", "StrictZeroOracleRGBDProxy 物理隔离（零 .sim/零神经权重）：桌面圆柱射线内偏 3D SVD 定姿 + 空中木柄 R−B 3D 闭环追踪，seed 60100 一次流畅完成四阶段交接。"),
        ("rollout_e15_silent_fault_conformal", "xai", "强创新 ⑧ / E15 · 静默非零故障自认证路由与双盲共形安全悬停 SC-PR-ACT", "Lift 92.0% (+23.3pp) · Safe-Hold 100%", "两幕同步实拍（零故障标签/零重训冻结 E13c）：场景① 静默深度冻帧 f4 基线(4%) 撞空 vs SC-PR-ACT(92%) 时序锁存切换举升；场景② 双传感器同时故障 f7 100% 安全悬停（盲动 −95.5%）。"),
        ("rollout_e16_world_action_model", "xai", "强创新 ⑨ / E16 · 极小样本自监督潜空间世界动作模型 WAM-ACT (20 示范)", "零预训练 · 9/9 全涨 · 四色 +20.5 pp", "仅 20 条示范未见蓝块 seed 9604：左栏纯 BC(38.0%) 接触滑脱失败，右栏 WAM-ACT(JEPA-EMA+16D 接触本体+IDM, 58.5%, p=2.3e-9) 稳健抓取举升。"),
        ("rollout_e17_transfer_depth_anything", "xai", "强创新 ⑩ / E17 · 12-09 课堂 BN 漂移陷阱实证 & DAv2 零硬件深度对比", "evalBN 55.3% vs trainBN 28% · DAv2 74.5Hz", "双幕配对实拍（显式声明预训练源）：场景① 仅差一行 backbone.eval() 致 trainBN(28%) 漂移抓空 vs evalBN(55.3%) 稳健抬升；场景② 五重极寒 s5 下 DAv2 单目伪深度画中画(34.7%) vs 物理深度 E13c(98%)。"),
    ]

    figs_gallery = [
        ("fig0_system_architecture.png", "Fig 0 · 统一仿真栈、ZeroOracle 防火墙与 8ch CoordConv-ACT 架构"),
        ("fig1_lift_progression_and_democount.png", "Fig 1 · E1 Lift 演进与 E2 示范数量 20 vs 50 对照"),
        ("fig2_pusht_progression_and_zero_reset.png", "Fig 2 · E3 PushT 演进与严格零重置/重试并集区分"),
        ("fig3_color_invariance_v3.png", "Fig 3 · E4 纯视觉四色零分割泛化（3 种子 × 4 色 = 600 局）"),
        ("fig4_arch_benchmark_7models.png", "Fig 4 · E5 七大模仿学习架构受控横评（1,400 局 + 四色矩阵）"),
        ("fig5_mechanistic_probe_and_failures.png", "Fig 5 · E5 冻结编码器 3D 线性探针相关性与失败三分类"),
        ("fig6_pusht_cross_paradigm.png", "Fig 6 · E5c PushT 跨生成范式对照与闭环延迟"),
        ("fig7_shape_and_clutter.png", "Fig 7 · E6/E7 跨形状迁移与多物体干扰总览"),
        ("fig7a_shape_transfer.png", "Fig 7a · E6 跨形状配对迁移与 Cube/Rect 双向竞争反证"),
        ("fig7b_clutter_boundary.png", "Fig 7b · E7 多物体干扰单变量边界与同色消歧"),
        ("fig8_twoarm_breakthrough.png", "Fig 8 · E8 双臂接力零特权消融与特权控制栈对照"),
        ("fig9_training_dynamics_and_pareto.png", "Fig 9 · 3 种子收敛曲线与七架构精度–带宽–Jerk 帕累托前沿"),
        ("fig10_calibration_and_lambertian.png", "Fig 10 · VGE-Cal3 空间残差标定与朗伯光照匹配换色拆解"),
        ("fig11_rollout_distributions_and_margins.png", "Fig 11 · 各任务完成步数分布与 PushT 200 局相空间散点"),
        ("fig12_per_color_probe_and_twoarm_funnel.png", "Fig 12 · 分颜色 3D 探针拆解与双臂接力阶段留存对比"),
        ("fig13_neural_saliency_and_attention.png", "Fig 13 · 创新 ① 跨四色梯度显著性、交叉注意力与 VisPushTNet 梯度显著性"),
        ("fig14_action_chunk_and_perturbation.png", "Fig 14 · 创新 ② 动作块视野扇与突发 4.2 cm 外部推离闭环抗扰动对比"),
        ("fig15_paired_mechanism_filmstrips.png", "Fig 15 · 创新 ③ 三大配对失败机理与改进方案闭环实拍连续帧图谱"),
        ("fig16_adaptive_te_and_perturbation.png", "Fig 16 · E9a 重规划周期消融与 Adaptive-TE 0–4.2 cm 定量抗扰动突破曲线"),
        ("fig17_sim2real_degradation_and_ensemble.png", "Fig 17 · E9b/c++ Sim-to-Real 8 类传感器退化压力矩阵与滞回锁定 3-Seed 共识 (93.0%)"),
        ("fig18_pusht_sota_and_e10_dr_rgbd.png", "Fig 18 · E5c+/E3+ PushT 240 示范跨范式反超 (Flow 92.0%) 与 E10 全谱 DR + 3D RGB-D 压测 (183/250)"),
    ]
    if (REPO / "assets" / "pub_figs" / "fig19_edge_deployment_compression.png").exists():
        figs_gallery.append(("fig19_edge_deployment_compression.png", "Fig 19 · E11 边缘 CPU 零重训压缩/量化/剪枝闭环部署压测 (60 局配对 × 7 档)"))
    if (REPO / "assets" / "pub_figs" / "fig20_causal_rgbd_decoupling.png").exists():
        figs_gallery.append(("fig20_causal_rgbd_decoupling.png", "Fig 20 · E12 正交双流因果模态解耦 CMD-RGBD-ACT 7 套件 2,100 局全消融 (91.6% / 83.7%)"))
    if (REPO / "assets" / "pub_figs" / "fig21_e13_sym_cmd_rgbd.png").exists():
        figs_gallery.append(("fig21_e13_sym_cmd_rgbd.png", "Fig 21 · E13 物理路由双专家 PR-CMD-RGBD-ACT 双向容错与注意力劫持机理 (5.76M · 96.3% #1)"))
    if (REPO / "assets" / "pub_figs" / "fig22_e14_pusht_dualstream.png").exists():
        figs_gallery.append(("fig22_e14_pusht_dualstream.png", "Fig 22 · E14 PushT 跨任务跨范式双专家 RGB-D 800 局实测 (ACT 69.5% +33.0 pp / Flow 34.0%)"))
    if (REPO / "assets" / "pub_figs" / "fig23_e8d_twoarm_depth_servo.png").exists():
        figs_gallery.append(("fig23_e8d_twoarm_depth_servo.png", "Fig 23 · E8d 14-DoF 双臂零特权 3D RGB-D 空中木柄闭环接力 (1-Att 51.7% / Dual 58.3%)"))
    if (REPO / "assets" / "pub_figs" / "fig24_e15_silent_fault_conformal.png").exists():
        figs_gallery.append(("fig24_e15_silent_fault_conformal.png", "Fig 24 · E15 静默非零故障自认证路由与 Bonferroni 共形安全悬停 (1,450 局 · Lift 92% / Safe-Hold 100%)"))
    if (REPO / "assets" / "pub_figs" / "fig25_e16_world_action_model.png").exists():
        figs_gallery.append(("fig25_e16_world_action_model.png", "Fig 25 · E16 极小样本自监督世界动作模型 WAM-ACT (1,750 局 · 9/9 全涨 / 3D 探针机理 / 强 DR 边界)"))
    if (REPO / "assets" / "pub_figs" / "fig26_e17_transfer_depth_anything.png").exists():
        figs_gallery.append(("fig26_e17_transfer_depth_anything.png", "Fig 26 · E17 课堂迁移学习 BN 漂移陷阱实证 (p=2.1e-20) 与 Depth-Anything-V2 零硬件深度审计 (2,300 局)"))

    def _render_html(asset_prefix: str, video_prefix: str, pdf_href: str, is_pages: bool) -> str:
        cinema_cards_html = "\n".join(
            f"""      <div class="card media-card" data-cat="{cat}">
        <h3>{title} <span class="tag">{badge}</span></h3>
        <p class="sub">{desc}</p>
        <div class="media-wrap" onclick="openLightbox('{stem}')">
          <img class="m-gif" src="{asset_prefix}assets/rollouts/{stem}.webp" alt="{title}" />
          <video class="m-mp4" src="{video_prefix}{stem}.mp4" controls loop muted playsinline preload="metadata" style="display:none;max-width:100%;border-radius:6px;" onclick="event.stopPropagation()"></video>
        </div>
      </div>"""
            for stem, cat, title, badge, desc in videos
        )

        gallery_html = "\n".join(
            f"""      <div class="card" style="padding:16px 18px;">
        <div style="font-weight:700;font-size:17px;color:var(--navy);margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
          <span>{cap}</span>
          <span class="tag" style="cursor:pointer;" onclick="zoomGallery({idx})">🔍 点击全屏多级放大</span>
        </div>
        <img src="{asset_prefix}assets/pub_figs/{fn}" alt="{cap}" style="width:100%;border-radius:6px;border:1px solid var(--line);cursor:zoom-in;" onclick="zoomGallery({idx})" />
      </div>"""
            for idx, (fn, cap) in enumerate(figs_gallery)
        )
        e11_row_html = ""
        if e11_rows:
            r_fp16 = next((r for r in e11_rows if r["id"] == "strip_fp16"), None)
            r_int8 = next((r for r in e11_rows if r["id"] == "strip_int8"), None)
            r_p20 = next((r for r in e11_rows if r["id"] == "prune_20"), None)
            r_p35 = next((r for r in e11_rows if r["id"] == "prune_35"), None)
            if r_fp16 and r_int8 and r_p20 and r_p35:
                e11_row_html = (
                    f"<tr><td><strong>E11 (新)</strong></td>"
                    f"<td>纯 CPU 边缘零重训压缩：CVAE 死分支裁剪 + FP16 / INT8 / L1 剪枝</td>"
                    f"<td>3 任务配对 60 局 × 7 档 (360 局实测)</td>"
                    f"<td>Strip+FP16 <strong>{r_fp16['disk_mb']}MB ({r_fp16['compression_x']}×) · {r_fp16['hz']}Hz · {r_fp16['tot_ok']}/{r_fp16['tot_n']} ({r_fp16['tot_rate']}%)</strong></td>"
                    f"<td>INT8 总 {r_int8['tot_ok']}/{r_int8['tot_n']} 但 PushT 19→{r_int8['pt_ok']}/20 且 {r_int8['hz']}Hz 降速；剪枝相变 20%→{r_p20['tot_rate']}% / 35%→{r_p35['tot_rate']}% / 50%→0%</td></tr>"
                )
        e12_row_html = ""
        if d_e12:
            e12_row_html = (
                "<tr><td><strong>E12 (强创新)</strong></td>"
                "<td>正交双流因果模态解耦 CMD-RGBD-ACT（光度 8ch + 3D 表面斜率几何 8ch，6.92M）</td>"
                "<td>6 策略 × 7 套件 × 50 种子 (2,100 局实测)</td>"
                "<td>E12c 5 套件 <strong>229/250 (91.6%)</strong> · s3 <strong>96%</strong> · s5 <strong>88%</strong> · 断 RGB s6 <strong>94%</strong> · 总榜 <strong>293/350 (83.7%)</strong></td>"
                "<td>较 E10 <strong>+26.3 pp (p&lt;1e-16)</strong> 且省 8.7% 参数；披露 E12a 断深度 0% 与 E12d/e 强门控阴性边界 (23.4%–24.6%)</td></tr>"
                "<tr><td><strong>E13 (强创新)</strong></td>"
                "<td>物理路由双专家 PR-CMD-RGBD-ACT（减参 24.1% 至 5.76M，零 BCE 头）</td>"
                "<td>3 策略 × 7 套件 × 50 种子 (1,050 局实测)</td>"
                "<td>5 套件 <strong>244/250 (97.6%)</strong> · 断 RGB <strong>96%</strong> · 断深度 <strong>90%</strong> · 总榜 <strong>337/350 (96.3% #1)</strong></td>"
                "<td>诊断 E13a/b 共享解码器 86.5% 劫持；零参硬路由全 7 套件 ≥90% (p=1.1e-8 vs E12c)</td></tr>"
                "<tr><td><strong>E14 / E8d</strong></td>"
                "<td>PushT 跨任务跨范式双专家 (4.38M) &amp; 双臂 14-DoF 零特权 3D RGB-D 接力</td>"
                "<td>PushT 800 局零重置 · 双臂 60 局</td>"
                "<td>PR-Dual-ACT <strong>139/200 (69.5%, +33.0 pp)</strong> · E8d 零权重 <strong>1-Att 51.7% / Dual 58.3%</strong></td>"
                "<td>E14 p=7.4e-12（诚实界定 Flow 低区）；E8d p=0.017 vs E8，伪抓超时 done 11→1 (−91%)</td></tr>"
                "<tr><td><strong>E15 (新强创新)</strong></td>"
                "<td>静默非零故障自认证路由 + Bonferroni 共形安全悬停 SC-PR-ACT（零故障标签/零重训）</td>"
                "<td>Lift 1,050 局 + PushT 400 局 (1,450 局)</td>"
                "<td>Lift 6 套件 <strong>276/300 (92.0%, +23.3 pp)</strong> · f4 冻帧 <strong>4→92%</strong> · 双盲 Safe-Hold <strong>100%</strong></td>"
                "<td>Lift p=1.6e-16，盲动 52.7→2.4cm (−95.5%)；PushT 77.5→84.5% (p=0.0288, pf2 +36pp)</td></tr>"
                "<tr><td><strong>E16 (新强创新)</strong></td>"
                "<td>极小样本自监督潜空间世界动作模型 WAM-ACT（JEPA-EMA + 接触本体 + IDM + 循环重排）</td>"
                "<td>20 示范 Lift 1,350 局 + PushT 400 局 (1,750 局)</td>"
                "<td><strong>9/9 套件全涨</strong>：四色 <strong>38.0→58.5% (+20.5 pp)</strong> · Sim2Real <strong>32.8→44.0% (s4 +18pp)</strong></td>"
                "<td>p=2.3e-9 / 2.3e-4；静态 3D 探针 10.63→12.49mm 证动力学增益；Track B 界定 65% 仿射 DR 崩塌</td></tr>"
                "<tr><td><strong>E17 (课堂映射)</strong></td>"
                "<td>12-09 课堂迁移学习 BN 漂移陷阱实证 &amp; Depth-Anything-V2 零硬件深度审计（显式声明预训练源）</td>"
                "<td>五路迁移 1,500 局 + DAv2 800 局 (2,300 局)</td>"
                "<td>冻结 evalBN <strong>55.3%</strong> vs trainBN <strong>28.0% (−27.3 pp)</strong> · FullFT <strong>94.0% ≈ Scratch 93.3%</strong></td>"
                "<td>BN 陷阱 p=2.1e-20；DAv2 (74.5Hz) 腕 r=0.68 / 主视 r=0.01，双流 58% &lt; RGB 78% 诚实证伪</td></tr>"
            )
        n_figs = len(figs_gallery)
        page_mode_txt = "GitHub Pages 在线交互论文主页" if is_pages else "本地离线交互答辩控制台"
        return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>PJ7 交互式实验与答辩控制台 · 复旦大学《机器学习》</title>
<style>
  :root {{
    --navy: #1A1B1E; --steel: #385670; --teal: #2A6B5C; --brick: #B44E42;
    --ochre: #B07C30; --ink: #2B2C30; --muted: #706C64; --line: #DDD8CE;
    --bg: #F5F3EE; --card: #FFFFFF;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: "Microsoft YaHei", "Segoe UI", system-ui, sans-serif; background: var(--bg); color: var(--ink); line-height: 1.60; font-size: 16px; }}
  header {{ background: #FAF9F6; color: var(--navy); padding: 24px 32px; border-top: 4px solid var(--teal); border-bottom: 1px solid var(--line); }}
  header .eyebrow {{ font-size: 13.5px; letter-spacing: 1.6px; color: var(--teal); font-weight: 700; }}
  header h1 {{ margin: 5px 0 6px; font-size: 28px; color: var(--navy); letter-spacing: -0.2px; }}
  header p {{ margin: 0; color: var(--muted); font-size: 15.5px; }}
  .hero-actions {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 14px; align-items: center; }}
  .hero-btn {{ display: inline-flex; align-items: center; gap: 6px; padding: 7px 16px; border-radius: 99px; font-size: 14px; font-weight: 700; text-decoration: none; cursor: pointer; border: 1px solid #D1CABE; background: #FFFFFF; color: var(--navy); transition: .15s; }}
  .hero-btn.primary {{ background: var(--teal); border-color: var(--teal); color: #FFFFFF; }}
  .hero-btn:hover {{ background: var(--navy); border-color: var(--navy); color: #FFFFFF; }}
  .hero-chip {{ font-size: 13px; padding: 5px 12px; border-radius: 99px; background: #EAF2EF; color: var(--teal); font-weight: 700; border: 1px solid #C6DDD6; }}
  .qa-search {{ width: 100%; max-width: 540px; padding: 10px 15px; border: 1.5px solid #C8C1B4; border-radius: 8px; font-size: 16px; margin-bottom: 14px; background: #FFFFFF; }}
  .kpi-bar {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; max-width: 1460px; margin: 18px auto 0; padding: 0 24px; }}
  .kpi {{ background: var(--card); border: 1px solid var(--line); border-top: 3px solid var(--teal); border-radius: 10px; padding: 14px 18px; }}
  .kpi .v {{ font-size: 28px; font-weight: 800; color: var(--navy); }}
  .kpi .l {{ font-size: 15px; color: var(--muted); }}
  nav.tabs {{ max-width: 1460px; margin: 18px auto 0; padding: 0 24px; display: flex; gap: 8px; flex-wrap: wrap; }}
  nav.tabs button {{ border: 1px solid var(--line); background: #FAF9F6; color: var(--navy); padding: 10px 18px; border-radius: 8px; cursor: pointer; font-weight: 700; font-size: 15.5px; transition: .15s; }}
  nav.tabs button.active {{ background: var(--navy); color: #FFFFFF; border-color: var(--navy); }}
  main {{ max-width: 1460px; margin: 16px auto 40px; padding: 0 24px; }}
  .panel {{ display: none; }}
  .panel.active {{ display: block; }}
  .toolbar {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 14px; background: #FFFFFF; border: 1px solid var(--line); padding: 11px 16px; border-radius: 10px; }}
  .filter-group {{ display: flex; gap: 8px; flex-wrap: wrap; }}
  .pill-btn {{ border: 1px solid var(--line); background: #F5F3EE; color: var(--navy); padding: 6px 14px; border-radius: 99px; font-size: 14px; font-weight: 700; cursor: pointer; }}
  .pill-btn.active {{ background: var(--teal); color: #FFFFFF; border-color: var(--teal); }}
  .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(560px, 1fr)); gap: 22px; }}
  .grid-1 {{ display: grid; grid-template-columns: 1fr; gap: 24px; max-width: 1180px; margin: 0 auto; }}
  .live-bar {{ max-width: 1460px; margin: 14px auto 0; padding: 0 24px; }}
  .live-inner {{ background: #EFECE5; color: var(--navy); border-radius: 10px; padding: 12px 18px; display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; border: 1px solid var(--line); }}
  .live-inner .live-title {{ font-weight: 800; font-size: 15px; color: var(--navy); }}
  .live-btn {{ border: 1px solid #C8C1B4; background: #FFFFFF; color: var(--navy); padding: 6px 13px; border-radius: 99px; font-size: 13.5px; font-weight: 700; cursor: pointer; transition: .15s; }}
  .live-btn:hover {{ background: var(--teal); border-color: var(--teal); color: #FFFFFF; }}
  .gal-grid.one-col {{ display: grid; grid-template-columns: 1fr; gap: 24px; max-width: 1320px; margin: 0 auto; }}
  .gal-grid.two-col {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(580px, 1fr)); gap: 20px; }}
  .card {{ background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 18px; box-shadow: 0 1px 4px rgba(26,27,30,.04); }}
  .card h3 {{ margin: 0 0 8px; font-size: 19.5px; color: var(--navy); display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }}
  .card p.sub {{ margin: 0 0 12px; font-size: 15.5px; color: var(--muted); }}
  .media-wrap {{ text-align: center; background: #F4F1EB; border: 1px solid var(--line); border-radius: 8px; padding: 6px; cursor: zoom-in; }}
  .media-wrap img {{ max-width: 100%; border-radius: 5px; display: inline-block; }}
  .tag {{ display: inline-block; font-size: 14px; font-weight: 700; padding: 4px 11px; border-radius: 99px; background: #EAF2EF; color: var(--teal); white-space: nowrap; }}
  .viz-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(440px, 1fr)); gap: 20px; }}
  .svg-box {{ position: relative; background: #FAF9F6; border: 1px solid var(--line); border-radius: 8px; padding: 8px; }}
  #tooltip {{ position: fixed; display: none; background: rgba(26,27,30,0.95); color: #FAF9F6; font-size: 14.5px; padding: 9px 13px; border-radius: 6px; pointer-events: none; z-index: 9999; box-shadow: 0 4px 14px rgba(0,0,0,.18); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 15.5px; margin-top: 10px; }}
  th {{ background: #282A2E; color: #FAF9F6; text-align: left; padding: 10px 12px; cursor: pointer; }}
  td {{ padding: 9px 12px; border-bottom: 1px solid #EAE6DE; }}
  tr:nth-child(even) td {{ background: #FAF9F6; }}
  tr.fail td {{ background: #F9F1EF !important; color: #963B30; font-weight: 600; }}
  select, input {{ padding: 8px 12px; border: 1px solid var(--line); border-radius: 6px; font-size: 15.5px; background: #FFFFFF; }}
  .calc-box {{ display: flex; gap: 12px; flex-wrap: wrap; align-items: center; background: #F5F3EE; border: 1px solid var(--line); padding: 14px 16px; border-radius: 8px; margin-top: 12px; font-size: 15.5px; }}
  details.qa {{ background: #FFFFFF; border: 1px solid var(--line); border-left: 4px solid var(--teal); border-radius: 8px; padding: 15px 18px; margin-bottom: 12px; }}
  details.qa summary {{ font-weight: 700; color: var(--navy); cursor: pointer; font-size: 17.5px; }}
  details.qa p {{ margin: 10px 0 0; font-size: 16px; color: var(--ink); line-height: 1.68; }}
  .modal {{ position: fixed; inset: 0; background: rgba(20,21,24,.82); display: none; align-items: center; justify-content: center; z-index: 9998; padding: 18px; }}
  .modal.open {{ display: flex; }}
  .modal-inner {{ background: #fff; border-radius: 10px; max-width: 96vw; max-height: 94vh; width: auto; padding: 16px 20px; text-align: center; position: relative; display: flex; flex-direction: column; }}
  #lb-body {{ overflow: auto; max-width: 93vw; max-height: 80vh; padding: 4px; }}
  .modal-inner img, .modal-inner video {{ border-radius: 6px; }}
  .modal-inner img.z-fit, .modal-inner video {{ max-width: 91vw; max-height: 78vh; width: auto; height: auto; }}
  .modal-inner img.z-150 {{ width: 1600px; max-width: none; max-height: none; }}
  .modal-inner img.z-220 {{ width: 2350px; max-width: none; max-height: none; }}
  footer {{ text-align: center; font-size: 13.5px; color: var(--muted); padding: 20px; border-top: 1px solid var(--line); }}
</style>
</head>
<body>
<header>
  <div class="eyebrow">FUDAN UNIVERSITY · ICE50015.02 MACHINE LEARNING · PJ7 · {page_mode_txt}</div>
  <h1>机器人模仿学习：Lift 与推 T 闭环控制 · 在线交互论文主页与答辩控制台</h1>
  <p>统一 robosuite 1.5.2 + MuJoCo 3.3.7 物理仿真栈 · 19 支统一 2× Retina (1440×880) 无遮挡闭环动画 · {n_figs} 幅 450 DPI 科研图 · E1–E17 &amp; E8d 全量交互式实测分析台</p>
  <div class="hero-actions">
    <a class="hero-btn primary" href="https://github.com/Yuewang04/PJ7-Lift-PushT-Final" target="_blank" rel="noopener">GitHub 代码与权重</a>
    <a class="hero-btn" href="{pdf_href}" target="_blank" rel="noopener">答辩 PPT（16 页）</a>
    <button class="hero-btn" id="btn-bib" onclick="copyBibtex()">📋 复制 BibTeX 引用</button>
    <span class="hero-chip">E1–E16 Zero Pretrain · E17 Declared</span>
    <span class="hero-chip">ZeroOracleEnvProxy</span>
    <span class="hero-chip">E1–E17 + E8d · 47 Offline CI Tests</span>
  </div>
</header>

<section class="kpi-bar">
  <div class="kpi"><div class="v">20 / 20 (100%)</div><div class="l">E1 必做 Lift · E3 PushT 19/20 (零重置 89%)</div></div>
  <div class="kpi"><div class="v">96.3% #1</div><div class="l">E13 双向容错双专家 337/350 (5.76M 减参 24%)</div></div>
  <div class="kpi"><div class="v">92.0% · 100%</div><div class="l">E15 静默故障自认证 (+23.3pp) · 双盲 Safe-Hold</div></div>
  <div class="kpi"><div class="v">+20.5 pp · 9/9</div><div class="l">E16 20示范世界模型 WAM-ACT (四色 38→58.5%)</div></div>
  <div class="kpi"><div class="v">58.3% · p=2.1e-20</div><div class="l">E8d 双臂零特权 35/60 · E17 课堂 BN 陷阱实证</div></div>
</section>

<section class="live-bar">
  <div class="live-inner">
    <span class="live-title">⚡ 1 分钟答辩现场互动演示（一键直达）</span>
    <div class="filter-group">
      <button class="live-btn" onclick="runLiveDemo('xai')">① 播放 XAI 6×6 注意力与显著性实测 (t=0→47)</button>
      <button class="live-btn" onclick="runLiveDemo('stats')">② 一键验算核心 McNemar / Wilson 显著性</button>
      <button class="live-btn" onclick="runLiveDemo('bonus')">③ 聚焦 E9–E17 强创新压测视频</button>
      <button class="live-btn" onclick="runLiveDemo('e11')">④ Soft-TE 调参器 &amp; E11 边缘 CPU 量化实测</button>
      <button class="live-btn" onclick="runLiveDemo('wave3')">⑤ E15–E17 强创新交互大屏 (含实测 CPU 延迟)</button>
    </div>
  </div>
</section>

<nav class="tabs">
  <button class="active" onclick="showTab(0, this)">1. 实时闭环仿真剧场 (19 支统一 4:3 GIF / MP4)</button>
  <button onclick="showTab(1, this)">2. 交互式 SVG 可视分析与 XAI 探针大屏</button>
  <button onclick="showTab(2, this)">3. 逐局种子账本与统计检验器</button>
  <button onclick="showTab(3, this)">4. 全套 450 DPI 科研图表画廊与答辩 Q&amp;A</button>
</nav>

<main>
  <!-- TAB 1: 12 ANIMATIONS -->
  <section class="panel active" id="tab-0">
    <div class="toolbar">
      <div class="filter-group">
        <button class="pill-btn active" onclick="filterMedia('all', this)">全部 19 支统一 4:3 动画</button>
        <button class="pill-btn" onclick="filterMedia('main', this)">必做与选做 (E1 / E3)</button>
        <button class="pill-btn" onclick="filterMedia('color', this)">四色与换色机理 (E4)</button>
        <button class="pill-btn" onclick="filterMedia('ext', this)">三项拓展 (E6–E8)</button>
        <button class="pill-btn" onclick="filterMedia('xai', this)">XAI / E9–E17 强创新与课堂审计</button>
      </div>
      <div class="filter-group">
        <button class="pill-btn active" id="btn-mcol-1" onclick="setMediaCols(1)">单列大图直读</button>
        <button class="pill-btn" id="btn-mcol-2" onclick="setMediaCols(2)">双列对比</button>
        <button class="pill-btn active" id="btn-gif" onclick="setPlaybackMode('gif')">循环 GIF</button>
        <button class="pill-btn" id="btn-mp4" onclick="setPlaybackMode('mp4')">1440×880 Retina MP4</button>
      </div>
    </div>
    <div id="media-grid" class="grid-1">
{cinema_cards_html}
    </div>
  </section>

  <!-- TAB 2: INTERACTIVE SVG ANALYTICS -->
  <section class="panel" id="tab-1">
    <div class="viz-grid">
      <div class="card">
        <h3>七大架构五维能力交互雷达</h3>
        <p class="sub">勾选模型实时叠加五维对比（红块 / OOD 三色 / 3D 定位精度 / 控制带宽 / 动作平稳度）。</p>
        <div id="radar-checks" style="display:flex;flex-wrap:wrap;gap:10px;margin-bottom:10px;font-size:14px;"></div>
        <div class="svg-box"><svg id="svg-radar" viewBox="0 0 420 330" width="100%"></svg></div>
      </div>

      <div class="card">
        <h3>PushT 200 局零重置相空间散点（71300–71499）</h3>
        <p class="sub">悬停散点查看具体 seed、最高/终局覆盖率与视觉刹车触发步数；右下红区为到位过冲陷阱。</p>
        <div class="svg-box"><svg id="svg-phase" viewBox="0 0 420 330" width="100%"></svg></div>
      </div>

      <div class="card" style="grid-column: 1 / -1;">
        <h3>创新 XAI · 交互式步进注意力网格与 K=24 未来动作块时间轴探针（未见蓝块 seed 9602）</h3>
        <p class="sub">拖动时间步滑块查看 CoordConv-ACT 在接近、夹持与抬升全周期的 6×6 空间注意力热力图、视觉/本体注意力权重分配及预测 dz 动作块。</p>
        <div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:10px;">
          <label>物理步 t：<input id="xai-slider" type="range" min="0" max="47" value="18" oninput="renderXaiStep(+this.value)" style="width:260px;" /></label>
          <button class="pill-btn active" id="btn-xai-play" onclick="toggleXaiPlay()">▶ 播放步进注意力实测</button>
          <span id="xai-meta" style="font-weight:700;color:var(--navy);font-size:15px;"></span>
        </div>
        <div class="grid-2" style="grid-template-columns: 0.7fr 1.3fr;">
          <div class="svg-box"><svg id="svg-xai-grid" viewBox="0 0 240 240" width="100%"></svg></div>
          <div class="svg-box"><svg id="svg-xai-chunk" viewBox="0 0 460 240" width="100%"></svg></div>
        </div>
      </div>

      <div class="card" style="grid-column: 1 / -1;">
        <h3>CoordConv-ACT 3 训练种子收敛轨迹与 7 架构排序明细表</h3>
        <p class="sub">左侧切换观察 s1111/s2222/s3333 L1 收敛轨迹；右侧点击表头对七大架构多维指标排序。</p>
        <div class="grid-2" style="grid-template-columns: 1fr 1.6fr;">
          <div>
            <div style="margin-bottom:8px;">
              <button class="pill-btn active" onclick="drawTrainCurve('all', this)">3 种子叠加</button>
              <button class="pill-btn" onclick="drawTrainCurve('s1111', this)">s1111</button>
              <button class="pill-btn" onclick="drawTrainCurve('s2222', this)">s2222</button>
              <button class="pill-btn" onclick="drawTrainCurve('s3333', this)">s3333</button>
            </div>
            <div class="svg-box"><svg id="svg-train" viewBox="0 0 420 260" width="100%"></svg></div>
          </div>
          <div style="overflow-x:auto;">
            <table id="arch-table">
              <thead>
                <tr>
                  <th onclick="sortArch('name')">架构名称</th>
                  <th onclick="sortArch('rate')">四色总均 (%)</th>
                  <th onclick="sortArch('probe_mm')">3D 探针 ↓</th>
                  <th onclick="sortArch('hz')">带宽 Hz ↑</th>
                  <th onclick="sortArch('jerk')">Jerk ↓</th>
                  <th>失败 (偏离/滑脱/不足)</th>
                </tr>
              </thead>
              <tbody></tbody>
            </table>
          </div>
        </div>
      </div>

      <div class="card" style="grid-column: 1 / -1;">
        <h3>深度创新延展总表（E8b–E8d · E9–E17 全套强创新与课堂映射）</h3>
        <p class="sub">汇总全部深度创新实验的核心实测结果、配对 McNemar 精确检验与诚实阴性边界。</p>
        <table>
          <thead>
            <tr><th>实验编号</th><th>研究课题与机制突破</th><th>受控评测规模</th><th>核心实测结果</th><th>统计检验 / 关键结论</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>E8b / E8c</strong></td><td>双臂零特权跨截面触觉伺服 &amp; 32D 本体捷径诊断</td><td>原带+新带 n=60</td><td>CrossServo-Dual <strong>25/60 (41.7%)</strong> · 1-Att 新带 5→10/30</td><td>E8b p=0.727 诚实未显著；E8c 19/60 (31.7%) 定位本体捷径</td></tr>
            <tr><td><strong>E9a / E9a+</strong></td><td>Adaptive-TE 与连续 Soft-Adaptive-TE 突发抗扰动</td><td>无扰动 n=50 · 5 幅度 n=150</td><td>1.5cm <strong>96.7%</strong> · 4.2cm <strong>60.0% (18/30)</strong> vs TE12 13.3%</td><td>4.2cm <strong>+46.7 pp, p=1.2e-4</strong>；Jerk 降至 0.093</td></tr>
            <tr><td><strong>E9b</strong></td><td>Sim-to-Real 8 类光照/噪声/遮挡传感器退化压测</td><td>8 退化 × 30 局 (n=240)</td><td>CoordConv 暗光/强噪 <strong>83.3%–86.7%</strong> vs v456 <strong>0/30</strong></td><td>+83.3–86.7 pp；如实披露 TT-Norm 强光伤害 (p=0.0063)</td></tr>
            <tr><td><strong>E9c++</strong></td><td>3 种子滞回锁定共识（解决均值模糊与帧切换抖动）</td><td>4 色 × 50 局 (n=200)</td><td><strong>186/200 (93.0%)</strong> · σ₁₆ AUROC=<strong>0.709</strong> · Top80% <strong>96.3%</strong></td><td>超越 Mean (89.5%)、Frame-Medoid (88.5%) 与单模均值 (92.0%)</td></tr>
            <tr><td><strong>E3+ / E5c+</strong></td><td>PushT 240 示范 / 48K 步跨生成范式大样本缩放</td><td>严格零重置 n=100 / 200</td><td>Flow Matching <strong>92/100 (92.0%, 64.1 Hz)</strong> · ACT-v2 86%</td><td>240 示范下直线流场实现跨范式反超 (vs DDIM 40%, p&lt;1e-6)</td></tr>
            <tr><td><strong>E10</strong></td><td>五重全谱域随机化 + 3D RGB-D（CVAE z=0 根治捷径）</td><td>5 套件 × 50 局 (n=250)</td><td>E4 48.8% → DR-8ch 58.8% → <strong>DR-RGBD-10ch 73.2% (183/250)</strong></td><td>阻断 KL=0.541 捷径；未见桌面 <strong>10%→50% (5×, p=2e-6)</strong></td></tr>
            {e11_row_html}
            {e12_row_html}
          </tbody>
        </table>
      </div>

      <div class="card" style="grid-column: 1 / -1;" id="wave3-playground">
        <h3>强创新交互大屏 · E15 静默故障自认证 / E16 20示范世界模型 / E17 12-09 BN 陷阱与 DAv2 审计</h3>
        <p class="sub">切换下方模块并悬停任意柱条查看精确胜率、配对对照与实测纯 CPU（4 线程）延迟；全部数值直读自 <code>05_关键证据/ext_e15..e17.json</code>。</p>
        <div class="filter-group" style="margin-bottom:10px;">
          <button class="pill-btn active" id="btn-w3-e15" onclick="drawWave3('e15', this)">E15 · 静默故障自认证 &amp; Safe-Hold (1,450 局)</button>
          <button class="pill-btn" id="btn-w3-e16" onclick="drawWave3('e16', this)">E16 · 20 示范 WAM-ACT 9 套件全涨 (1,750 局)</button>
          <button class="pill-btn" id="btn-w3-e17" onclick="drawWave3('e17', this)">E17 · 12-09 课堂 BN 陷阱 &amp; DAv2 边界 (2,300 局)</button>
        </div>
        <div class="svg-box"><svg id="svg-wave3" viewBox="0 0 980 310" width="100%"></svg></div>
        <div id="wave3-summary" style="margin-top:10px;padding:10px 14px;background:#F5F3EE;border-left:4px solid var(--teal);border-radius:6px;font-size:14.5px;color:var(--navy);"></div>
      </div>

      <div class="card" style="grid-column: 1 / -1;" id="e11-playground">
        <h3>交互式机理实验室 · Soft-Adaptive-TE 遗忘曲线调参器 &amp; E11 纯 CPU 边缘部署实测</h3>
        <p class="sub">左侧拖动 (τ₀, γ) 实时观察 E9a+ 连续软遗忘因子 f(s) = exp(−γ·max(0, s−τ₀)) 对突发推离的响应曲线；右侧展示 E11 真实 MuJoCo 60 局配对压缩/量化/剪枝压测结果。</p>
        <div class="grid-2" style="grid-template-columns: 1fr 1.25fr;">
          <div>
            <div style="display:flex;gap:14px;flex-wrap:wrap;align-items:center;margin-bottom:8px;font-size:14px;">
              <label>死区阈值 τ₀ = <strong id="tau-val">0.34</strong> <input id="tau-sl" type="range" min="0.10" max="0.60" step="0.02" value="0.34" oninput="drawSoftTe()" style="width:130px;" /></label>
              <label>衰减斜率 γ = <strong id="gam-val">8.0</strong> <input id="gam-sl" type="range" min="1.0" max="16.0" step="0.5" value="8.0" oninput="drawSoftTe()" style="width:130px;" /></label>
              <button class="pill-btn" onclick="resetSoftTe()">恢复 DEV 最优 (0.34, 8.0)</button>
            </div>
            <div class="svg-box"><svg id="svg-softte" viewBox="0 0 430 250" width="100%"></svg></div>
          </div>
          <div>
            <div class="svg-box"><svg id="svg-e11" viewBox="0 0 500 250" width="100%"></svg></div>
            <div id="e11-table-wrap" style="overflow-x:auto;margin-top:8px;"></div>
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- TAB 3: PER-SEED LEDGER & STATS -->
  <section class="panel" id="tab-2">
    <div class="card">
      <h3>全仓库冻结测试与泛化逐局账本（共 2,840 条实测记录 · E1–E17 &amp; E8d 全覆盖）</h3>
      <p class="sub">可按数据集与成功/失败状态筛选逐局日志（含 E10–E14、E8d、E15 静默故障 350 局、E16 世界模型 450 局与 E17 迁移 BN 陷阱 300 局），并用下方 Wilson 95% CI 与 McNemar 精确检验器现场复算。</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center;">
        <label>数据集：
          <select id="ds-select" onchange="renderSeedTable()">
            <option value="lift_20">E1 Lift 固定测试 (9000–9019, 20/20)</option>
            <option value="lift_rand200">E6 Lift 随机初态 200 局 (70000–70199, 198/200)</option>
            <option value="pusht_20" selected>E3 PushT 固定测试 (10000–10019, 19/20)</option>
            <option value="pusht_200">E3 PushT 视觉刹车零重置 (71300–71499, 178/200)</option>
            <option value="twoarm_new30">E8 双臂控制栈未见新带 (60100–60129, 28/30)</option>
            <option value="e10_rgbd250">E10 全谱 DR + 3D RGB-D 五重压测 (183/250)</option>
            <option value="e11_fp16_60">E11 纯 CPU Strip+FP16 三任务配对 (55/60 · 附 INT8 对照)</option>
            <option value="e12c_cmd350">E12 正交双流 CMD-RGBD-ACT 七套件配对 (293/350 · 附 E10 对照)</option>
            <option value="e13c_sym350">E13 物理路由双专家 PR-CMD-RGBD 七套件配对 (337/350 · 96.3% #1)</option>
            <option value="e14b_pusht200">E14 PushT 跨任务 PR-Dual-ACT 零重置四套件 (139/200 · +33.0 pp)</option>
            <option value="e8d_twoarm60">E8d 双臂 14-DoF 零特权 3D RGB-D 闭环接力 (Dual 35/60 · 1-Att 31/60)</option>
            <option value="e15_lift350">E15 静默非零故障自认证路由 SC-PR-ACT (Lift 6套件 276/300 · f7 Safe-Hold 50/50)</option>
            <option value="e16_wam450">E16 20示范世界动作模型 WAM-ACT+重排 (全 9 套件 227/450 · 附纯 BC 对照)</option>
            <option value="e17_bn300">E17 课堂迁移学习 BN 漂移陷阱配对 (evalBN 166/300 vs trainBN 84/300)</option>
          </select>
        </label>
        <label>状态筛选：
          <select id="st-filter" onchange="renderSeedTable()">
            <option value="all">显示全部局</option>
            <option value="fail">仅查看失败局</option>
            <option value="ok">仅查看成功局</option>
          </select>
        </label>
      </div>
      <div id="seed-table-wrap" style="max-height:380px;overflow-y:auto;margin-top:8px;"></div>

      <div class="calc-box">
        <strong>Wilson 95% CI 验算：</strong>
        k <input id="wk" type="number" value="19" style="width:70px" />
        n <input id="wn" type="number" value="20" style="width:70px" />
        <button onclick="calcWilson()" style="padding:6px 12px;background:var(--teal);color:#fff;border:none;border-radius:6px;cursor:pointer;font-weight:700;">计算 CI</button>
        <span id="w-out" style="font-weight:700;color:var(--navy);"></span>
      </div>
      <div class="calc-box">
        <strong>McNemar 精确双尾检验：</strong>
        n10 <input id="m10" type="number" value="14" style="width:70px" />
        n01 <input id="m01" type="number" value="0" style="width:70px" />
        <button onclick="calcMcNemar()" style="padding:6px 12px;background:var(--steel);color:#fff;border:none;border-radius:6px;cursor:pointer;font-weight:700;">计算精确 p</button>
        <span id="m-out" style="font-weight:700;color:var(--navy);"></span>
      </div>
      <div class="calc-box" style="background:#EAF2EF;">
        <strong>答辩现场一键预设验算：</strong>
        <button class="pill-btn" onclick="presetStat(18,30,14,0)">E9a+ Soft-TE 4.2cm (18/30, +14/-0)</button>
        <button class="pill-btn" onclick="presetStat(25,50,20,0)">E10 未见桌面 RGB-D (25/50, +20/-0)</button>
        <button class="pill-btn" onclick="presetStat(58,60,58,0)">E7 同色消歧 (58/60, +58/-0)</button>
        <button class="pill-btn" onclick="presetStat(186,200,11,4)">E9c++ 滞回共识 vs Mean (186/200)</button>
        <button class="pill-btn" onclick="presetStat(43,60,1,13)">E11 L1 剪枝 35% 退化 (43/60, +1/-13)</button>
        <button class="pill-btn" onclick="presetStat(48,50,42,0)">E12 未见桌面双流 s3 (48/50 vs E10 6/50)</button>
        <button class="pill-btn" onclick="presetStat(44,50,39,0)">E12 五重极寒双流 s5 (44/50 vs E10 5/50)</button>
        <button class="pill-btn" onclick="presetStat(46,50,44,0)">E15 静默深度冻帧 f4 (46/50 vs 基线 2/50)</button>
        <button class="pill-btn" onclick="presetStat(117,200,45,4)">E16 20示范 WAM 四色 (117/200 vs BC 76/200)</button>
        <button class="pill-btn" onclick="presetStat(166,300,90,8)">E17 冻结 evalBN vs trainBN (166 vs 84/300)</button>
      </div>
    </div>
  </section>

  <!-- TAB 4: 22 FIGURES GALLERY & Q&A -->
  <section class="panel" id="tab-3">
    <div class="card" style="margin-bottom:18px;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:14px;">
        <h3 style="margin:0;">全套 450 DPI 大字号出版级科研组图（共 {n_figs} 幅 · 支持多级缩放）</h3>
        <div class="filter-group">
          <button class="pill-btn active" id="btn-gal-1" onclick="setGalleryCols(1)">单列超清大图（默认 · 字迹直读）</button>
          <button class="pill-btn" id="btn-gal-2" onclick="setGalleryCols(2)">双列紧凑总览</button>
        </div>
      </div>
      <div id="gal-grid" class="gal-grid one-col">
{gallery_html}
      </div>
    </div>
    <div class="card" style="margin-bottom:14px;">
      <h3 style="margin-bottom:8px;">答辩 Q&amp;A 一秒关键词检索（覆盖 E1–E17 &amp; E8d 方法、统计与负结果）</h3>
      <input class="qa-search" id="qa-search" type="search" placeholder="输入关键词过滤：如 静默故障 / 共形 / 世界模型 / BN漂移 / DAv2 / 双流 / 深度 / Flow / 量化..." oninput="filterQA(this.value)" />
    </div>
    <details class="qa" open>
      <summary>Q1. 为什么 7.58M 的 CoordConv-ACT (90.5%) 优于 2.3 倍参数量的 ResNet18-ACT (86.5%)？</summary>
      <p>84×84 图像经 ResNet18 五次下采样后仅剩 3×3 空间网格，损失了亚厘米级指尖对准精度；CoordConv-ACT 保留 6×6 网格并显式拼接归一化 (X, Y) 坐标通道，OOD 3D 探针误差从 6.07 mm 降至 4.90 mm，抓取滑脱减少 7 局。</p>
    </details>
    <details class="qa">
      <summary>Q2. 为什么 Flow Matching 的 3D 探针更准 (3.56 mm)，闭环成功率 (84.5%) 却低于 CoordConv-ACT (90.5%)？</summary>
      <p>Flow Matching 采用 6 步 ODE 采样（12.1 ms/步）并开环执行 4 步动作块，接触期反馈滞后，导致抓取滑脱（27 局 vs 17 局）与动作抖动（Jerk 0.177 vs 0.121）高于每步重规划叠加指数衰减时序集成的 ACT。</p>
    </details>
    <details class="qa">
      <summary>Q3. 为什么 PushT 坚持报告 176→178/200 (89%)，而不是多回合重试并集 196/200 (98%)？</summary>
      <p>审计发现 196/200 属于失败后调用 env.reset() 切换重规划周期的多回合重试并集；真实部署只能单回合零重置执行，因此分开报告并如实定位出 13/24 失败局同源于达标后未停手的到位过冲。</p>
    </details>
    <details class="qa">
      <summary>Q4. 什么是 Cube 与 Rect 的双向表征竞争？</summary>
      <p>三形状直接混池使 Cube 跌至 13/30；反向给 Cube 增补 30 条示范（v485）在全新带 72600 上又使 Rect 从 29/30 跌至 21/30（Rect − 8 局；三形状合计 88→81/90，净降 7 局），双向证实两者竞争共享容量，故保留分形状微调与 25 步防死锁保护。</p>
    </details>
    <details class="qa">
      <summary>Q5. 双臂接力为什么纯像素端到端策略全 0/30？零特权方法怎么跑通？</summary>
      <p>14-DoF 长程交接在 N=50–200 下复合误差剧烈且严禁读取 .sim；解耦为“视觉位姿估计 + 运动学/Chunk 策略”后，纯神经 VisPoseChunkNet 达 6/30（Arm0 86.7%），VisKin-Dual 两批达 23/60 (38.3%)；E8b 引入 CrossServo 截面触觉伺服后 1-Att 新带由 5/30 倍增至 10/30 (33.3%, p=0.0625)，Dual 达 25/60 (41.7%, p=0.727 诚实未显著，瓶颈在 18/60 臂 0 抓空与 11/60 伪抓)。</p>
    </details>
    <details class="qa">
      <summary>Q6. E7 多物体同色干扰如何做到零真值消歧并确认 48/60 边界？</summary>
      <p>推理侧使用视觉连通域标记选取离中心最近红块，同色组由 0/60 升至 58/60 (96.7%, p=6.9e-18)；对贴近 48/60 尝试抹绿在新带 74200 仅 49→50/60 (p=1.0)，确认其为当前视觉范式的真实边界。</p>
    </details>
    <details class="qa">
      <summary>Q7. 新增的 E9/E9+/E9c++（Soft-TE、Sim-to-Real 与滞回锁定 3-Seed 共识）取得了哪些突破？</summary>
      <p>① 固定 TE(12) 在突发 3.5/4.2 cm 推离跌至 36.7%/13.3%，Hard Adaptive-TE (τ_xy*=0.42) 无扰动 88.0%、扰动升至 76.7%/53.3%，Soft-Adaptive-TE (τ0=0.34, γ=8.0) 在 1.5/4.2 cm 进一步达 96.7%/60.0% (p=1.2e-4)；② 暗光强噪下红分割 v456 崩至 0/30，CoordConv-ACT 稳居 83.3%–86.7%；③ 线性均值 (89.5%) 与帧级 Medoid (88.5%) 因均值模糊或频繁切模均低于单种子均值 92.0%，E9c++ 提出 3 步滞回锁定共识（切模仅 0.415 次/局）将盲测 200 局推升至 186/200 (93.0%, 四色 92%–94%), σ_16 AUROC 跃升至 0.709，Top 80% 达 96.3% (154/160)。</p>
    </details>
    <details class="qa">
      <summary>Q8. E5c+/E3+ PushT 240 示范扩容、E10 全谱 DR+RGB-D 与 E8c 腕部伺服带来了哪些新发现？</summary>
      <p>① PushT 扩容至 240 示范 / 48K 步时，OT-CFM Flow Matching 从 60.0% 跃升至 92/100 (92.0%, 0 远距失败, 64.1 Hz)，反超 ACT-v2 (86.0%–89.0%) 与 Diffusion (36%–40%, p&lt;1e-6)；② E10 五重 Sim-to-Real 压测揭示强 DR 下 CVAE 潜变量捷径塌缩（KL=0.541→45/250），改为 z=0 确定性前向后 DR-8ch 升至 147/250 (58.8%)，引入双目真实深度视差构成 DR-RGBD-10ch 达 183/250 (73.2%, 未见桌面由 10% 升至 50%, p=2e-6)；③ E8c 双臂腕部伺服诚实披露 31.7% (19/60, p=0.070) 阴性发现，定位了 32D 本体特征过拟合至标准位姿的捷径风险。</p>
    </details>
    <details class="qa">
      <summary>Q9. E11 边缘 CPU 部署与零重训压缩/量化/剪枝发现了什么工程与科学结论？</summary>
      <p>① 推理期 z=0 下，ACT 的 CVAE 后验编码器与线性头（1.08M 参数，占 14.3%）完全不参与前向，移除后位级等价（max_diff = 0.0，55/60 完全不变）；② 叠加 FP16 磁盘存储将权重从 30.36 MB 压至 13.03 MB（2.33× 压缩，动作块 L1 漂移仅 0.00027），纯 CPU 4 线程达 154.4 Hz（单线程亦达 71.0 Hz，超 20 Hz 真机实时线 3.5×–7.7×）且 60 局配对闭环零掉点（55/60 = 91.7%, p = 1.0）；③ 诚实发现 PyTorch 动态 INT8 因 MultiheadAttention.in_proj_weight 为裸 Parameter 未量化且须关闭 MHA fastpath，4 线程吞吐反降 14.1%（139.9 vs 162.8 Hz），且 55/60 均值掩盖了非抓持精密任务 PushT 由 19/20 跌至 15/20 (−20 pp) 的量化漂移风险；④ L1 全局幅度剪枝暴露陡峭闭环相变：20% 轻降 52/60 (86.7%, p=0.375) → 35% 显著退化 43/60 (71.7%, p=0.0018，纯视觉四色跌至 10/20) → 50% 三任务全线崩盘 0/60 (0.0%, p&lt;1e-16)。</p>
    </details>
    <details class="qa">
      <summary>Q10. ZeroOracleEnvProxy 拦住了 .sim 和物体位姿，为什么 E8c 仍出现 32D 本体捷径？</summary>
      <p>零特权合规不等于免疫捷径学习：ZeroOracleEnvProxy 严格阻断 .sim 与含 cube/hammer 键，只放行真机编码器可合法读取的 robot0_/robot1_ 本体状态；但训练集中 Arm 0 总沿标准路径递送，网络直接记忆了低维 robot0_eef_pos 到标准交接点的映射，面对约 22° 初抓偏转即外推失真。该机理与 E10 的 CVAE 潜变量捷径共同说明“低维捷径会抢占视觉几何梯度”。</p>
    </details>
    <details class="qa">
      <summary>Q11. E12 正交双流 CMD-RGBD-ACT 凭什么参数更轻（6.92M &lt; 7.58M）却将 Sim-to-Real 从 58.0% 推至 91.6%？</summary>
      <p>① E10 早期融合在第一层 Conv2d(10,64) 把 RGB 与深度混卷，高对比度桌面 RGB 梯度劫持深度特征（光度捷径），致使未见桌面 s3 跌至 12%、五重极寒 s5 跌至 10%、全黑断 RGB s6 仅 22%；② E12c 在架构层彻底正交分离光度流 [RGB, X, Y] 与显式 3D 表面斜率几何流 [d, ∂x d, ∂y d, X, Y]（零 CVAE 死分支，参数反减 651K），结合深度平面纹理 DR 与对称模态丢弃一致性损失 L_cons，在同 50 示范 / 12K 步下实现 5 套件 229/250 (91.6%, s3 96%, s5 88%, p&lt;1e-16)、断 RGB s6 47/50 (94%)、7 套件总榜 293/350 (83.7%)；③ 同轮严格单变量消融证明：仅加训练技巧（E12b 早期融合+ModDrop）仅达 67.2%/70.0%（外参 s2 跌至 52%），纯几何 E12a 虽在 5 套件达 93.2% 但在断深度 s7 全崩 0/50（E12c 保留 34%），而外加 BCE 硬/软门控（E12d/E12e）虽能实现 0%/99% 路由切换，却因小样本多任务干扰使闭环跌至 23.4%–24.6%（诚实记录为阴性边界）。</p>
    </details>
    <details class="qa">
      <summary>Q12. E13 为何反减 24.1% 参数（5.76M）就能攻克 E12c 断深度短板并把 7 套件总榜推至 96.3%？</summary>
      <p>① E13a/b（700 局）首先定位出共享 Transformer 解码器中的「跨模态注意力劫持」：即使彻底移除 BCE 门控并加 [MASK_GEO] 令牌，高信噪比几何流仍在断深度 s7 锁死 86.5% 的交叉注意力，导致 s7 仅剩 22%–30%；② E13c (PR-CMD-RGBD-ACT) 将 CNN 干与 Transformer 编码-解码器彻底解耦为两个紧凑模态纯净专家（Geo-Expert + RGB-Expert，总参仅 5.76M &lt; 7.58M），并采用零参数物理活性硬路由（std(raw6) &gt; 1e-4）：断 RGB 时 100% 切至 Geo 专家（s6 达 48/50 = 96%），断深度时 100% 切至 RGB 专家（s7 达 45/50 = 90%, +56pp vs E12c, p=2.5e-7），双传感器均活时由 3K 参数几何锚定头融合使 5 套件跃升至 244/250 (97.6%)，7 套件总榜 337/350 (96.3%, p=1.1e-8 vs E12c)。</p>
    </details>
    <details class="qa">
      <summary>Q13. E14 在 PushT 跨任务跨范式（ACT × Flow Matching）实测中发现了什么规律与边界？</summary>
      <p>① 在 120 示范 / 12K 步、4 套件 × 50 种子 = 800 局严格单局零重置下，物理路由双专家 PR-Dual-ACT（4.38M，较早期融合 5.23M 减参 16.2%）四套件总均由 73/200 (36.5%) 飙升至 139/200 (69.5%, +33.0 pp, p=7.38e-12)，p1 标准 38→86%、p3 断 RGB 38→76%、p4 断深度 40→88%；② 同时诚实呈现两条边界：p2 暗桌+2.8 cm 外参平移下平均 T-覆盖率高出 +7.8 pp（80.0% vs 72.3%）但 85% 达标率持平（28% vs 30%）；Flow Matching 在 120 示范/12K 步重度 DR 下尚处低区（33%→34%, p=0.871），与 E5c+ 的 240 示范/48K 步缩放门槛高度一致。</p>
    </details>
    <details class="qa">
      <summary>Q14. E8d 如何在零 .sim、零神经权重、零训练数据下把双臂零特权从 41.7% 推至 58.3%？</summary>
      <p>针对 E8b 2D 截面积难以感知空中 20°–55° 翻转滑移与 E8c 32D 本体捷径两大痛点，E8d 在 StrictZeroOracleRGBDProxy 隔离下采用两阶段纯 3D RGB-D 几何闭环：① 桌面阶段用多视角点云 + 垂直轴圆柱射线内偏修正 (+15 mm) + 木柄 SVD 定姿（轴误差 0.2°–0.7°，位置 &lt; 4 mm）；② 空中翻转交接阶段利用木柄 R−B 色度与白臂/金属锤头的显著分离，实时执行空中 3D 点云木柄追踪（激活率 50/60 = 83%）。结果：零重试单次尝试 1-Att 达 31/60 (51.7%, 新带 15/30, p=0.0063 vs E8)，双配置 Dual 达 35/60 (58.3%, p=0.0169 vs E8, p=0.0309 vs E8b)，伪抓超时 done 由 11→1 (−91%)，空中脱手由 6→1 (−83%)。</p>
    </details>
    <details class="qa">
      <summary>Q15. E15 自认证路由 SC-PR-ACT 如何在零故障标签、零重训下解决强噪与冻帧等非零静默故障？</summary>
      <p>E13c/E14b 的 std(raw6)&gt;1e-4 只能捕获全黑/全零硬死机，强阳光高频噪点与驱动冻帧均满足 std≫1e-4 从而毒化控制。E15 SC-PR-ACT 直接冻结 E13c (5.76M) / E14b (4.38M) 权重：① 仅用正常示范拟合潜空间正则化马氏距离 d_M + 输入高频拉普拉斯残差 s_HF，并在 n_cal=40 条独立干净闭环上做 Bonferroni 有限样本共形校准（单步误报联合上界 2/41=4.88% &lt; 5%）；② 叠加跨模态运动-视觉时序锁存（末端位移 &gt;2 mm 且传感器连续 2 步静止即锁存冻帧）；③ 双流均认证失效时立即触发零增量 Safe-Hold。1,450 局实测：Lift 6 套件由 68.7% 升至 92.0% (+23.3 pp, p=1.57e-16；f1 干净 98% 零掉点，f3 强噪 28→88%，f4 冻帧 4→92%)，双盲 f7 Safe-Hold 0→100% 且盲动 52.7→2.4 cm (−95.5%)；冻结迁移 PushT 77.5→84.5% (p=0.0288, pf2 52→88%)；纯 CPU 4 线程实测完整步长 30.82 ms (32.4 Hz，证书数学开销仅 4.90 ms，相对 E13c 24.24 ms / 41.2 Hz 仅增 +6.58 ms，远超 20 Hz 实时线)。</p>
    </details>
    <details class="qa">
      <summary>Q16. E16 WAM-ACT 为何仅用 20 示范零预训练就能 9/9 全涨，且静态首帧 3D 探针反比纯 BC 更高？</summary>
      <p>WAM-ACT（6.49M vs 纯 BC 6.04M，100% 零外部预训练）将 JEPA-EMA 多步潜世界模型（h=4,8 余弦损失）、未来 16D 接触本体预测与逆向动力学 IDM 联合引入小样本训练，并在测试期执行零特权前-逆循环一致性动作块重排（M=5）。Track A 20 示范 Lift 1,350 局实测 9/9 套件单调全涨：四色 38.0%→58.5% (+20.5 pp, p=2.3e-9)、Sim2Real 32.8%→44.0% (p=2.3e-4，质量/摩擦偏移 s4 暴涨 +18 pp)、全 9 套件 35.1%→50.4%。静态首帧 3D 探针反由 10.63 mm 升至 12.49 mm，定量证实增益来自「跨步接触动力学演化表征」而非静态坐标记忆；纯 CPU 4 线程实测基础 WAM-ACT 推理仅 17.53 ms (57.0 Hz，2.85× 实时线)，M=5 循环重排为 60.90 ms (16.4 Hz)；Track B 400 局 PushT 同时诚实揭示激进 65%/±6.2% 无标定 2D 平移 DR 会破坏 2.5 cm 平面标定（由 E14b 69.5% 塌缩至 36.5%/31.5%）。</p>
    </details>
    <details class="qa">
      <summary>Q17. E17 紧扣 12-09 课堂讲授：冻结骨干忘锁 BN 危害多大？Depth-Anything-V2 能否替代物理深度相机？</summary>
      <p>E17 是全项目唯一显式使用并声明外部预训练权重（IMAGENET1K_V1 &amp; Depth-Anything-V2-Small）的横向边界审计（共 2,300 局）：① Part A 1,500 局精准复现课堂 12-09 警示——冻结 ImageNet ResNet18 骨干却保持默认 .train() 导致 BN 统计量漂移 (7.01, 26.73)，闭环总均由 evalBN 166/300 (55.3%) 暴跌至 84/300 (28.0%, −27.3 pp, p=2.10e-20)；同时全网微调 94.0% 与随机从头训练 93.3% (p=0.815) 统计持平，反证 E1–E16 零预训练路线无精度损失；② Part B 800 局洁净评测 Depth-Anything-V2-Small (24.8M, 13.42 ms / 74.5 Hz)：虽在近景腕部相机与真实视差强相关 (r=+0.684)，但在低纹理平桌主视角相关性归零 (r=0.0083)，致零样本 22.0%、重训伪深度 34.7%、双流 58.0% 均显著低于纯 RGB 78.0% (p=2.8e-6) 与硬件 E13c 97.3%，且 s6 RGB=0 必然受物理上限封顶——严密证明物理 3D 深度传感器不可替代。</p>
    </details>
  </section>
</main>

<div id="tooltip"></div>
<div class="modal" id="lightbox" onclick="closeLightbox()">
  <div class="modal-inner" onclick="event.stopPropagation()">
    <div id="lb-title" style="font-weight:700;font-size:17px;color:var(--navy);margin-bottom:10px;"></div>
    <div id="lb-body"></div>
    <div style="margin-top:12px;display:flex;justify-content:center;gap:8px;flex-wrap:wrap;">
      <button class="pill-btn" id="lb-prev" onclick="stepGallery(-1)">◀ 上一幅</button>
      <button class="pill-btn active" id="z-btn-fit" onclick="setZoom('z-fit')">适应屏幕</button>
      <button class="pill-btn" id="z-btn-150" onclick="setZoom('z-150')">150% 放大阅读</button>
      <button class="pill-btn" id="z-btn-220" onclick="setZoom('z-220')">220% 超清原图</button>
      <button class="pill-btn" id="lb-next" onclick="stepGallery(1)">下一幅 ▶</button>
      <button class="pill-btn" style="background:var(--navy);color:#fff;border-color:var(--navy);" onclick="closeLightbox()">关闭 (ESC)</button>
    </div>
  </div>
</div>

<footer>复旦大学《机器学习》（ICE50015.02）期末课程设计 · 选题 07（PJ7） · 离线交互分析台 · 数据源：<code>05_关键证据/*.json</code></footer>

<script>
const DATA = {json.dumps(payload, ensure_ascii=False)};
const FIG_PREFIX = {json.dumps(f"{asset_prefix}assets/pub_figs/")};
const GIF_PREFIX = {json.dumps(f"{asset_prefix}assets/rollouts/")};
const VIDEO_PREFIX = {json.dumps(video_prefix)};
const tip = document.getElementById('tooltip');

function copyBibtex() {{
  const bib = `@misc{{pj7_lift_pusht_2026,\\n  title={{Robotic Imitation Learning for Lift and PushT: Unified Simulation, Pure-Vision Generalization, and E1-E17 Empirical Study}},\\n  author={{Group 15, Machine Learning (ICE50015.02), Fudan University}},\\n  year={{2026}},\\n  howpublished={{\\\\url{{https://github.com/Yuewang04/PJ7-Lift-PushT-Final}}}}\\n}}`;
  navigator.clipboard?.writeText(bib).then(() => {{
    const b = document.getElementById('btn-bib');
    b.textContent = '✓ 已复制 BibTeX';
    setTimeout(() => b.textContent = '📋 复制 BibTeX 引用', 1800);
  }}).catch(() => alert(bib));
}}

function filterQA(q) {{
  const kw = (q || '').trim().toLowerCase();
  document.querySelectorAll('details.qa').forEach(el => {{
    const hit = !kw || el.textContent.toLowerCase().includes(kw);
    el.style.display = hit ? 'block' : 'none';
    if (kw && hit) el.open = true;
  }});
}}

function showTab(idx, btn) {{
  document.querySelectorAll('.panel').forEach((p, i) => p.classList.toggle('active', i === idx));
  document.querySelectorAll('nav.tabs button').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
}}

function filterMedia(cat, btn) {{
  btn.parentElement.querySelectorAll('.pill-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('.media-card').forEach(c => {{
    c.style.display = (cat === 'all' || c.dataset.cat === cat) ? 'block' : 'none';
  }});
}}

function setMediaCols(cols) {{
  const g = document.getElementById('media-grid');
  g.className = cols === 1 ? 'grid-1' : 'grid-2';
  document.getElementById('btn-mcol-1').classList.toggle('active', cols === 1);
  document.getElementById('btn-mcol-2').classList.toggle('active', cols === 2);
}}

let xaiTimer = null;
function toggleXaiPlay() {{
  const btn = document.getElementById('btn-xai-play');
  const sl = document.getElementById('xai-slider');
  if (xaiTimer) {{
    clearInterval(xaiTimer); xaiTimer = null;
    btn.textContent = '▶ 播放步进注意力实测';
    return;
  }}
  btn.textContent = '⏸ 暂停步进';
  let v = 0;
  sl.value = v; renderXaiStep(v);
  xaiTimer = setInterval(() => {{
    v = (v + 1) % Math.max(1, DATA.xai_steps.length);
    sl.value = v; renderXaiStep(v);
  }}, 180);
}}

function presetStat(k, n, m10, m01) {{
  document.getElementById('wk').value = k;
  document.getElementById('wn').value = n;
  document.getElementById('m10').value = m10;
  document.getElementById('m01').value = m01;
  calcWilson(); calcMcNemar();
}}

function runLiveDemo(kind) {{
  const tabs = document.querySelectorAll('nav.tabs button');
  if (kind === 'xai') {{
    showTab(1, tabs[1]);
    document.getElementById('xai-slider').scrollIntoView({{behavior:'smooth', block:'center'}});
    if (!xaiTimer) toggleXaiPlay();
  }} else if (kind === 'stats') {{
    showTab(2, tabs[2]);
    presetStat(18, 30, 14, 0);
    document.getElementById('m-out').scrollIntoView({{behavior:'smooth', block:'center'}});
  }} else if (kind === 'bonus') {{
    showTab(0, tabs[0]);
    const btns = document.querySelectorAll('#tab-0 .filter-group .pill-btn');
    filterMedia('xai', btns[4]);
  }} else if (kind === 'e11') {{
    showTab(1, tabs[1]);
    document.getElementById('e11-playground').scrollIntoView({{behavior:'smooth', block:'center'}});
  }} else if (kind === 'wave3') {{
    showTab(1, tabs[1]);
    drawWave3('e15', document.getElementById('btn-w3-e15'));
    document.getElementById('wave3-playground').scrollIntoView({{behavior:'smooth', block:'center'}});
  }}
}}

function setPlaybackMode(mode) {{
  const bg = document.getElementById('btn-gif'), bm = document.getElementById('btn-mp4');
  if (bg) bg.classList.toggle('active', mode === 'gif');
  if (bm) bm.classList.toggle('active', mode === 'mp4');
  document.querySelectorAll('.media-wrap').forEach(w => {{
    const g = w.querySelector('.m-gif'), v = w.querySelector('.m-mp4');
    if (g) g.style.display = mode === 'gif' ? 'inline-block' : 'none';
    if (v) v.style.display = mode === 'mp4' ? 'inline-block' : 'none';
    if (mode === 'mp4' && v) v.play().catch(() => {{}});
  }});
}}

const GALLERY_ITEMS = {json.dumps(figs_gallery, ensure_ascii=False)};
let curGalIdx = -1;
let curZoomCls = 'z-fit';

function setGalleryCols(cols) {{
  const g = document.getElementById('gal-grid');
  g.className = cols === 1 ? 'gal-grid one-col' : 'gal-grid two-col';
  document.getElementById('btn-gal-1').classList.toggle('active', cols === 1);
  document.getElementById('btn-gal-2').classList.toggle('active', cols === 2);
}}

function setZoom(cls) {{
  curZoomCls = cls;
  const img = document.querySelector('#lb-body img');
  if (img) img.className = cls;
  ['fit', '150', '220'].forEach(k => {{
    const b = document.getElementById('z-btn-' + k);
    if (b) b.classList.toggle('active', cls === 'z-' + k);
  }});
}}

function openLightbox(stem) {{
  curGalIdx = -1;
  document.getElementById('lb-prev').style.display = 'none';
  document.getElementById('lb-next').style.display = 'none';
  const mp4Active = !GIF_PREFIX || document.getElementById('btn-mp4').classList.contains('active');
  document.getElementById('lb-title').textContent = stem;
  document.getElementById('lb-body').innerHTML = mp4Active
    ? `<video src="${{VIDEO_PREFIX}}${{stem}}.mp4" controls autoplay loop muted playsinline></video>`
    : `<img class="${{curZoomCls}}" src="${{GIF_PREFIX}}${{stem}}.webp" />`;
  document.getElementById('lightbox').classList.add('open');
}}
function zoomGallery(idx) {{
  curGalIdx = (idx + GALLERY_ITEMS.length) % GALLERY_ITEMS.length;
  const [fn, cap] = GALLERY_ITEMS[curGalIdx];
  document.getElementById('lb-prev').style.display = 'inline-block';
  document.getElementById('lb-next').style.display = 'inline-block';
  document.getElementById('lb-title').textContent = `${{cap}}  (${{curGalIdx + 1}} / ${{GALLERY_ITEMS.length}})`;
  document.getElementById('lb-body').innerHTML = `<img class="${{curZoomCls}}" src="${{FIG_PREFIX}}${{fn}}" />`;
  document.getElementById('lightbox').classList.add('open');
}}
function stepGallery(delta) {{
  if (curGalIdx >= 0) zoomGallery(curGalIdx + delta);
}}
function closeLightbox() {{
  document.getElementById('lightbox').classList.remove('open');
  document.getElementById('lb-body').innerHTML = '';
}}
document.addEventListener('keydown', e => {{
  if (e.key === 'Escape') closeLightbox();
  else if (document.getElementById('lightbox').classList.contains('open') && curGalIdx >= 0) {{
    if (e.key === 'ArrowLeft') stepGallery(-1);
    if (e.key === 'ArrowRight') stepGallery(1);
  }}
}});

// ==================== RADAR CHART ====================
const RADAR_COLS = ['#2A6B5C', '#385670', '#B07C30', '#B44E42', '#706C64', '#78668A', '#2C353D'];
let radarSel = new Set(['coordconv_act_v3', 'resnet18_act', 'flow_matching', 'diffusion_unet']);

function initRadarChecks() {{
  const box = document.getElementById('radar-checks');
  box.innerHTML = DATA.arch7.map((m, idx) => `
    <label style="display:flex;align-items:center;gap:4px;cursor:pointer;">
      <input type="checkbox" ${{radarSel.has(m.id) ? 'checked' : ''}} onchange="toggleRadar('${{m.id}}', this.checked)" />
      <span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:${{RADAR_COLS[idx]}};"></span>
      <span>${{m.name.split(' (')[0]}}</span>
    </label>`).join('');
  drawRadar();
}}
function toggleRadar(id, on) {{ if (on) radarSel.add(id); else radarSel.delete(id); drawRadar(); }}

function drawRadar() {{
  const svg = document.getElementById('svg-radar');
  const cx = 210, cy = 168, R = 100;
  const axes = [
    {{lbl: '原生红 (%)', fn: m => m.red}},
    {{lbl: 'OOD三色 (%)', fn: m => m.ood}},
    {{lbl: '3D几何精度', fn: m => Math.max(0, 100 - m.probe_mm * 4.2)}},
    {{lbl: '控制带宽', fn: m => Math.min(100, m.hz / 3.5)}},
    {{lbl: '动作平稳度', fn: m => Math.max(0, 100 - m.jerk * 360)}},
  ];
  let out = '';
  for (const ring of [25, 50, 75, 100]) {{
    const rr = R * ring / 100;
    const pts = axes.map((_, i) => {{
      const a = -Math.PI/2 + i * 2*Math.PI / 5;
      return `${{(cx + rr*Math.cos(a)).toFixed(1)}},${{(cy + rr*Math.sin(a)).toFixed(1)}}`;
    }}).join(' ');
    out += `<polygon points="${{pts}}" fill="none" stroke="#EAE6DE" stroke-width="1"/>`;
  }}
  axes.forEach((ax, i) => {{
    const a = -Math.PI/2 + i * 2*Math.PI / 5;
    const x2 = cx + R*Math.cos(a), y2 = cy + R*Math.sin(a);
    const lx = cx + (R + 34)*Math.cos(a), ly = cy + (R + 22)*Math.sin(a);
    out += `<line x1="${{cx}}" y1="${{cy}}" x2="${{x2.toFixed(1)}}" y2="${{y2.toFixed(1)}}" stroke="#D8D2C7" stroke-width="1"/>`;
    out += `<text x="${{lx.toFixed(1)}}" y="${{ly.toFixed(1)}}" text-anchor="middle" dominant-baseline="middle" font-size="14.5" font-weight="700" fill="#1A1B1E">${{ax.lbl}}</text>`;
  }});
  DATA.arch7.forEach((m, idx) => {{
    if (!radarSel.has(m.id)) return;
    const col = RADAR_COLS[idx];
    const pts = axes.map((ax, i) => {{
      const v = Math.max(5, Math.min(100, ax.fn(m))) / 100 * R;
      const a = -Math.PI/2 + i * 2*Math.PI / 5;
      return `${{(cx + v*Math.cos(a)).toFixed(1)}},${{(cy + v*Math.sin(a)).toFixed(1)}}`;
    }}).join(' ');
    out += `<polygon points="${{pts}}" fill="${{col}}" fill-opacity="0.14" stroke="${{col}}" stroke-width="2.2"/>`;
  }});
  svg.innerHTML = out;
}}

// ==================== PUSHT 200 PHASE SCATTER ====================
function drawPhaseScatter() {{
  const svg = document.getElementById('svg-phase');
  const padL = 50, padR = 16, padT = 18, padB = 42, W = 420, H = 330;
  const x0 = 0.55, x1 = 1.01, y0 = 0.55, y1 = 1.01;
  const sx = v => padL + (v - x0) / (x1 - x0) * (W - padL - padR);
  const sy = v => H - padB - (v - y0) / (y1 - y0) * (H - padT - padB);
  let out = `<rect x="${{sx(0.85).toFixed(1)}}" y="${{sy(0.85).toFixed(1)}}" width="${{(sx(1.01)-sx(0.85)).toFixed(1)}}" height="${{(sy(0.55)-sy(0.85)).toFixed(1)}}" fill="#F9F1EF"/>`;
  out += `<text x="${{sx(0.93).toFixed(1)}}" y="${{sy(0.60).toFixed(1)}}" text-anchor="middle" font-size="14" font-weight="700" fill="#B44E42">到位过冲陷阱区</text>`;
  for (const t of [0.6, 0.7, 0.8, 0.9, 1.0]) {{
    out += `<line x1="${{padL}}" y1="${{sy(t).toFixed(1)}}" x2="${{W-padR}}" y2="${{sy(t).toFixed(1)}}" stroke="#EAE6DE"/>`;
    out += `<text x="${{padL-6}}" y="${{sy(t).toFixed(1)}}" text-anchor="end" dominant-baseline="middle" font-size="13.5" fill="#57534C">${{t.toFixed(1)}}</text>`;
    out += `<text x="${{sx(t).toFixed(1)}}" y="${{H-padB+17}}" text-anchor="middle" font-size="13.5" fill="#57534C">${{t.toFixed(1)}}</text>`;
  }}
  out += `<line x1="${{sx(0.85).toFixed(1)}}" y1="${{padT}}" x2="${{sx(0.85).toFixed(1)}}" y2="${{H-padB}}" stroke="#2A6B5C" stroke-dasharray="4,3"/>`;
  out += `<line x1="${{padL}}" y1="${{sy(0.85).toFixed(1)}}" x2="${{W-padR}}" y2="${{sy(0.85).toFixed(1)}}" stroke="#2A6B5C" stroke-dasharray="4,3"/>`;
  for (const r of DATA.pusht_200) {{
    const col = r.success ? '#2A6B5C' : (r.max_cov >= 0.85 ? '#B44E42' : '#706C64');
    out += `<circle cx="${{sx(r.max_cov).toFixed(1)}}" cy="${{sy(r.final_cov).toFixed(1)}}" r="${{r.success ? 3.4 : 4.4}}" fill="${{col}}" fill-opacity="0.78" stroke="#fff" stroke-width="0.6" data-seed="${{r.seed}}" data-steps="${{r.steps}}" data-mc="${{r.max_cov}}" data-fc="${{r.final_cov}}" data-br="${{r.braked}}" data-ok="${{r.success}}" onmousemove="showPtTip(evt, this)" onmouseleave="hideTip()"/>`;
  }}
  out += `<text x="${{(padL+W-padR)/2}}" y="${{H-5}}" text-anchor="middle" font-size="14.5" font-weight="700" fill="#1A1B1E">max_cov (局中最高覆盖率)</text>`;
  out += `<text x="14" y="${{(padT+H-padB)/2}}" text-anchor="middle" transform="rotate(-90 14 ${{(padT+H-padB)/2}})" font-size="14.5" font-weight="700" fill="#1A1B1E">final_cov</text>`;
  svg.innerHTML = out;
}}
function showPtTip(evt, el) {{
  const d = el.dataset;
  tip.style.display = 'block';
  tip.style.left = (evt.clientX + 12) + 'px';
  tip.style.top = (evt.clientY - 12) + 'px';
  tip.innerHTML = `<strong>seed ${{d.seed}}</strong> (${{d.ok === 'true' ? '✓ 成功' : '✗ 失败'}})<br>steps=${{d.steps}} · 刹车=${{d.br}} 步<br>max_cov=${{d.mc}} → final=${{d.fc}}`;
}}
function hideTip() {{ tip.style.display = 'none'; }}

// ==================== 3-SEED TRAIN CURVE ====================
function drawTrainCurve(mode, btn) {{
  if (btn) {{
    btn.parentElement.querySelectorAll('.pill-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  }}
  const svg = document.getElementById('svg-train');
  const padL = 50, padR = 16, padT = 16, padB = 38, W = 420, H = 260;
  const sx = s => padL + (s / 12000) * (W - padL - padR);
  const sy = l => H - padB - ((Math.log10(Math.max(0.015, l)) - Math.log10(0.015)) / (Math.log10(4.0) - Math.log10(0.015))) * (H - padT - padB);
  let out = '';
  for (const lv of [0.02, 0.05, 0.1, 0.5, 2.0]) {{
    out += `<line x1="${{padL}}" y1="${{sy(lv).toFixed(1)}}" x2="${{W-padR}}" y2="${{sy(lv).toFixed(1)}}" stroke="#EAE6DE"/>`;
    out += `<text x="${{padL-6}}" y="${{sy(lv).toFixed(1)}}" text-anchor="end" dominant-baseline="middle" font-size="13" fill="#57534C">${{lv}}</text>`;
  }}
  for (const st of [0, 3000, 6000, 9000, 12000]) {{
    out += `<text x="${{sx(st).toFixed(1)}}" y="${{H-padB+17}}" text-anchor="middle" font-size="13" fill="#57534C">${{st/1000}}K</text>`;
  }}
  const cols = {{s1111: '#2A6B5C', s2222: '#385670', s3333: '#B07C30'}};
  const keys = mode === 'all' ? ['s1111', 's2222', 's3333'] : [mode];
  for (const sk of keys) {{
    const pts = DATA.train_logs[sk].map(r => `${{sx(r.step).toFixed(1)}},${{sy(r.l1).toFixed(1)}}`).join(' ');
    out += `<polyline points="${{pts}}" fill="none" stroke="${{cols[sk]}}" stroke-width="2.2"/>`;
    for (const r of DATA.train_logs[sk]) {{
      out += `<circle cx="${{sx(r.step).toFixed(1)}}" cy="${{sy(r.l1).toFixed(1)}}" r="3" fill="${{cols[sk]}}"/>`;
    }}
  }}
  out += `<text x="${{(padL+W-padR)/2}}" y="${{H-4}}" text-anchor="middle" font-size="14" font-weight="700" fill="#1A1B1E">训练步数 (L1 动作块损失对数曲线)</text>`;
  svg.innerHTML = out;
}}

// ==================== TABLES & CALCULATORS ====================
function renderSeedTable() {{
  const key = document.getElementById('ds-select').value;
  const filt = document.getElementById('st-filter').value;
  const rows = DATA[key].filter(r => filt === 'all' || (filt === 'ok' ? r.success : !r.success));
  let html = '<table><thead><tr>';
  if (key === 'lift_20' || key === 'lift_rand200') html += '<th>Seed</th><th>结果</th><th>步数</th><th>最大抬升 (m)</th><th>诊断/保持</th></tr></thead><tbody>';
  else if (key === 'pusht_20' || key === 'pusht_200') html += '<th>Seed</th><th>结果</th><th>步数</th><th>局中最高 cov</th><th>终局 cov</th><th>说明 / 刹车步数</th></tr></thead><tbody>';
  else if (key === 'e10_rgbd250') html += '<th>压测套件</th><th>Seed</th><th>方块颜色</th><th>结果</th><th>步数</th><th>最大抬升 (m)</th></tr></thead><tbody>';
  else if (key === 'e11_fp16_60') html += '<th>任务</th><th>Seed</th><th>颜色/cov</th><th>Strip+FP16</th><th>步数</th><th>Dynamic INT8 对照</th></tr></thead><tbody>';
  else if (key === 'e12c_cmd350') html += '<th>压测套件</th><th>Seed</th><th>方块颜色</th><th>CMD-RGBD-ACT</th><th>步数</th><th>最大抬升 (m)</th><th>E10 基线对照</th></tr></thead><tbody>';
  else if (key === 'e13c_sym350') html += '<th>压测套件</th><th>Seed</th><th>方块颜色</th><th>PR-CMD 双专家</th><th>步数</th><th>最大抬升 (m)</th><th>Geo 路由%</th><th>E13b 共享对照</th></tr></thead><tbody>';
  else if (key === 'e14b_pusht200') html += '<th>PushT 套件</th><th>Seed</th><th>PR-Dual-ACT</th><th>步数</th><th>峰值 cov</th><th>Early-ACT 对照</th></tr></thead><tbody>';
  else if (key === 'e8d_twoarm60') html += '<th>Seed</th><th>Dual 3D 接力</th><th>1-Att 零重试</th><th>微探次数</th><th>空中 3D 激活</th><th>终止状态</th></tr></thead><tbody>';
  else if (key === 'e15_lift350') html += '<th>静默故障套件</th><th>Seed</th><th>方块颜色</th><th>SC-PR-ACT (含SafeHold)</th><th>步数</th><th>双盲盲动(cm)</th><th>E13c 基线对照</th></tr></thead><tbody>';
  else if (key === 'e16_wam450') html += '<th>20示范套件</th><th>Seed</th><th>WAM-ACT+重排</th><th>步数</th><th>纯 BC 基线对照</th></tr></thead><tbody>';
  else if (key === 'e17_bn300') html += '<th>评测套件</th><th>Seed</th><th>冻结 evalBN</th><th>冻结 trainBN (漂移)</th><th>全网微调 FullFT</th></tr></thead><tbody>';
  else html += '<th>Seed</th><th>结果</th><th>命中分支</th><th>结束阶段</th><th>Arm1 独立抬升 h_rel</th></tr></thead><tbody>';

  for (const r of rows) {{
    const cls = r.success ? '' : ' class="fail"';
    if (key === 'lift_20' || key === 'lift_rand200') {{
      html += `<tr${{cls}}><td>${{r.seed}}</td><td>${{r.success ? '✓ 成功' : '✗ 失败'}}</td><td>${{r.steps}}</td><td>${{r.max_lift}}</td><td>${{r.max_hold ?? r.failure ?? '-'}}</td></tr>`;
    }} else if (key === 'pusht_20') {{
      html += `<tr${{cls}}><td>${{r.seed}}</td><td>${{r.success ? '✓ 成功' : '✗ 失败 (过冲)'}}</td><td>${{r.steps}}</td><td>${{r.max_cov}}</td><td>${{r.final_cov}}</td><td>dist=${{r.final_dist}}m / |Δθ|=${{r.final_ang}}</td></tr>`;
    }} else if (key === 'pusht_200') {{
      html += `<tr${{cls}}><td>${{r.seed}}</td><td>${{r.success ? '✓ 成功' : '✗ 失败'}}</td><td>${{r.steps}}</td><td>${{r.max_cov}}</td><td>${{r.final_cov}}</td><td>刹车触发 ${{r.braked}} 步</td></tr>`;
    }} else if (key === 'e10_rgbd250') {{
      html += `<tr${{cls}}><td>${{r.suite}}</td><td>${{r.seed}}</td><td>${{r.color}}</td><td>${{r.success ? '✓ 成功' : '✗ 失败'}}</td><td>${{r.steps}}</td><td>${{r.max_lift}}</td></tr>`;
    }} else if (key === 'e11_fp16_60') {{
      const meta = r.max_cov != null ? `cov=${{r.max_cov}}` : r.color;
      html += `<tr${{cls}}><td>${{r.task}}</td><td>${{r.seed}}</td><td>${{meta}}</td><td>${{r.success ? '✓ 成功' : '✗ 失败'}}</td><td>${{r.steps}}</td><td>${{r.int8_ok ? '✓ INT8 成功' : '✗ INT8 失败'}}</td></tr>`;
    }} else if (key === 'e12c_cmd350') {{
      html += `<tr${{cls}}><td>${{r.suite}}</td><td>${{r.seed}}</td><td>${{r.color}}</td><td>${{r.success ? '✓ 成功' : '✗ 失败'}}</td><td>${{r.steps}}</td><td>${{r.max_lift}}</td><td>${{r.e10_ok ? '✓ E10 成功' : '✗ E10 失败'}}</td></tr>`;
    }} else if (key === 'e13c_sym350') {{
      html += `<tr${{cls}}><td>${{r.suite}}</td><td>${{r.seed}}</td><td>${{r.color}}</td><td>${{r.success ? '✓ 成功' : '✗ 失败'}}</td><td>${{r.steps}}</td><td>${{r.max_lift}}</td><td>${{r.a_geo}}%</td><td>${{r.e13b_ok ? '✓ E13b 成功' : '✗ E13b 失败'}}</td></tr>`;
    }} else if (key === 'e14b_pusht200') {{
      html += `<tr${{cls}}><td>${{r.suite}}</td><td>${{r.seed}}</td><td>${{r.success ? '✓ 成功' : '✗ 失败'}}</td><td>${{r.steps}}</td><td>${{r.best_cov}}</td><td>${{r.early_ok ? '✓ Early 成功' : '✗ Early 失败'}}</td></tr>`;
    }} else if (key === 'e8d_twoarm60') {{
      html += `<tr${{cls}}><td>${{r.seed}}</td><td>${{r.success ? '✓ Dual 成功' : '✗ Dual 失败'}}</td><td>${{r.ok_1att ? '✓ 1-Att 成功' : '✗ 1-Att 失败'}}</td><td>${{r.probes}}</td><td>${{r.used_3d ? '✓ 3D追踪' : '-'}}</td><td>${{r.abort}}</td></tr>`;
    }} else if (key === 'e15_lift350') {{
      const resLbl = r.suite === 'f7_dual_fault_safehold' ? (r.safehold ? '✓ Safe-Hold 触发' : '✗ 未触发') : (r.success ? '✓ 成功' : '✗ 失败');
      const baseLbl = r.suite === 'f7_dual_fault_safehold' ? (r.base_ok ? '✓ 触发' : '✗ 盲动') : (r.base_ok ? '✓ E13c 成功' : '✗ E13c 失败');
      html += `<tr${{cls}}><td>${{r.suite}}</td><td>${{r.seed}}</td><td>${{r.color}}</td><td>${{resLbl}}</td><td>${{r.steps}}</td><td>${{r.disp_cm}} cm</td><td>${{baseLbl}}</td></tr>`;
    }} else if (key === 'e16_wam450') {{
      html += `<tr${{cls}}><td>${{r.suite}}</td><td>${{r.seed}}</td><td>${{r.success ? '✓ WAM 成功' : '✗ WAM 失败'}}</td><td>${{r.steps}}</td><td>${{r.bc_ok ? '✓ BC 成功' : '✗ BC 失败'}}</td></tr>`;
    }} else if (key === 'e17_bn300') {{
      html += `<tr${{cls}}><td>${{r.suite}}</td><td>${{r.seed}}</td><td>${{r.success ? '✓ evalBN 成功' : '✗ evalBN 失败'}}</td><td>${{r.trainbn_ok ? '✓ trainBN 成功' : '✗ trainBN 崩塌'}}</td><td>${{r.fullft_ok ? '✓ FullFT 成功' : '✗ FullFT 失败'}}</td></tr>`;
    }} else {{
      html += `<tr${{cls}}><td>${{r.seed}}</td><td>${{r.success ? '✓ 成功' : '✗ 失败'}}</td><td>${{r.profile}}</td><td>${{r.stage}}</td><td>${{r.h_rel}}</td></tr>`;
    }}
  }}
  html += '</tbody></table>';
  document.getElementById('seed-table-wrap').innerHTML = html;
}}

function calcWilson() {{
  const k = +document.getElementById('wk').value, n = +document.getElementById('wn').value, z = 1.96;
  if (n <= 0 || k < 0 || k > n) {{ document.getElementById('w-out').textContent = '输入无效'; return; }}
  const p = k / n, den = 1 + z*z/n, c = (p + z*z/(2*n))/den, h = z*Math.sqrt((p*(1-p)+z*z/(4*n))/n)/den;
  document.getElementById('w-out').textContent = `${{(p*100).toFixed(1)}}%  [95% CI: ${{(Math.max(0,c-h)*100).toFixed(1)}}%, ${{(Math.min(1,c+h)*100).toFixed(1)}}%]`;
}}

function calcMcNemar() {{
  const a = +document.getElementById('m10').value, b = +document.getElementById('m01').value, n = a + b;
  if (n === 0) {{ document.getElementById('m-out').textContent = 'p = 1.0000 (无差异对)'; return; }}
  const m = Math.min(a, b);
  let comb = 1, sum = 1;
  for (let i = 1; i <= m; i++) {{ comb = comb * (n - i + 1) / i; sum += comb; }}
  const p = Math.min(1, 2 * sum * Math.pow(0.5, n));
  document.getElementById('m-out').textContent = `精确双尾 p = ${{p < 0.001 ? p.toExponential(2) : p.toFixed(4)}} (${{p < 0.05 ? '显著 p < 0.05' : '不显著 p ≥ 0.05'}})`;
}}

let archSortAsc = false;
function renderArch(rows) {{
  document.querySelector('#arch-table tbody').innerHTML = rows.map(r => `<tr>
    <td><strong>${{r.name}}</strong></td>
    <td><strong>${{r.rate.toFixed(1)}}%</strong> (${{r.total_ok}}/200)</td>
    <td>${{r.probe_mm.toFixed(2)}} mm</td>
    <td>${{r.hz}} Hz</td>
    <td>${{r.jerk}}</td>
    <td>${{r.f_reach}} / ${{r.f_slip}} / ${{r.f_short}}</td>
  </tr>`).join('');
}}
function sortArch(field) {{
  archSortAsc = !archSortAsc;
  const sorted = [...DATA.arch7].sort((a, b) => archSortAsc ? (a[field] > b[field] ? 1 : -1) : (a[field] < b[field] ? 1 : -1));
  renderArch(sorted);
}}

function renderXaiStep(idx) {{
  if (!DATA.xai_steps || !DATA.xai_steps.length) return;
  const i = Math.max(0, Math.min(DATA.xai_steps.length - 1, idx));
  const st = DATA.xai_steps[i];
  document.getElementById('xai-meta').textContent = `Step ${{st.t}} | 抬升 Δz=${{st.lift >= 0 ? '+' : ''}}${{st.lift.toFixed(3)}} m | 夹爪 ${{st.grip_cm}} cm | 视觉网格权重 ${{st.attn_vis}}% vs 本体 ${{st.attn_prop}}%`;
  // 6x6 heatmap
  const flat = st.vis_grid.flat();
  const mn = Math.min(...flat), mx = Math.max(...flat, mn + 1e-6);
  let gSvg = '';
  for (let r = 0; r < 6; r++) {{
    for (let c = 0; c < 6; c++) {{
      const v = (st.vis_grid[r][c] - mn) / (mx - mn);
      const R = Math.round(22 + v * 205), G = Math.round(43 + v * 165), B = Math.round(73 + (1 - v) * 85);
      gSvg += `<rect x="${{12 + c*36}}" y="${{12 + r*36}}" width="34" height="34" rx="4" fill="rgb(${{R}},${{G}},${{B}})"/>`;
      gSvg += `<text x="${{29 + c*36}}" y="${{34 + r*36}}" text-anchor="middle" font-size="11.2" font-weight="700" fill="${{v>0.55?'#2C353D':'#fff'}}">${{(st.vis_grid[r][c]*100).toFixed(1)}}</text>`;
    }}
  }}
  document.getElementById('svg-xai-grid').innerHTML = gSvg;

  // 24-step chunk dz waveform
  const padL = 48, padR = 16, padT = 22, padB = 38, W = 460, H = 240;
  const sx = k => padL + (k / 23) * (W - padL - padR);
  const sy = v => H - padB - ((Math.max(-1, Math.min(1, v)) + 1) / 2) * (H - padT - padB);
  let cSvg = `<line x1="${{padL}}" y1="${{sy(0).toFixed(1)}}" x2="${{W-padR}}" y2="${{sy(0).toFixed(1)}}" stroke="#A39E93" stroke-dasharray="4,3"/>`;
  const pts = st.chunk_dz.map((v, k) => `${{sx(k).toFixed(1)}},${{sy(v).toFixed(1)}}`).join(' ');
  cSvg += `<polyline points="${{pts}}" fill="none" stroke="#2A6B5C" stroke-width="2.8"/>`;
  st.chunk_dz.forEach((v, k) => {{ cSvg += `<circle cx="${{sx(k).toFixed(1)}}" cy="${{sy(v).toFixed(1)}}" r="3.2" fill="#1A1B1E"/>`; }});
  cSvg += `<text x="${{padL-6}}" y="${{sy(1).toFixed(1)}}" text-anchor="end" font-size="12" fill="#57534C">+1.0</text>`;
  cSvg += `<text x="${{padL-6}}" y="${{sy(0).toFixed(1)}}" text-anchor="end" font-size="12" fill="#57534C">0.0</text>`;
  cSvg += `<text x="${{padL-6}}" y="${{sy(-1).toFixed(1)}}" text-anchor="end" font-size="12" fill="#57534C">-1.0</text>`;
  cSvg += `<text x="${{(padL+W-padR)/2}}" y="${{H-5}}" text-anchor="middle" font-size="12.8" font-weight="700" fill="#1A1B1E">当前解码动作块未来垂直增量 dz[0..23] (负=下降接近 · 正=抬升)</text>`;
  document.getElementById('svg-xai-chunk').innerHTML = cSvg;
}}

function resetSoftTe() {{
  document.getElementById('tau-sl').value = 0.34;
  document.getElementById('gam-sl').value = 8.0;
  drawSoftTe();
}}

function drawSoftTe() {{
  const tau0 = +document.getElementById('tau-sl').value;
  const gam = +document.getElementById('gam-sl').value;
  document.getElementById('tau-val').textContent = tau0.toFixed(2);
  document.getElementById('gam-val').textContent = gam.toFixed(1);
  const svg = document.getElementById('svg-softte');
  const padL = 48, padR = 16, padT = 18, padB = 38, W = 430, H = 250;
  const sx = s => padL + (s / 1.0) * (W - padL - padR);
  const sy = f => H - padB - f * (H - padT - padB);
  let out = `<rect x="${{padL}}" y="${{padT}}" width="${{(sx(tau0)-padL).toFixed(1)}}" height="${{H-padT-padB}}" fill="#EAF2EF" fill-opacity="0.65"/>`;
  out += `<text x="${{((padL+sx(tau0))/2).toFixed(1)}}" y="${{padT+16}}" text-anchor="middle" font-size="11" font-weight="700" fill="#2A6B5C">零误触发死区</text>`;
  for (const fv of [0.0, 0.25, 0.5, 0.75, 1.0]) {{
    out += `<line x1="${{padL}}" y1="${{sy(fv).toFixed(1)}}" x2="${{W-padR}}" y2="${{sy(fv).toFixed(1)}}" stroke="#EAE6DE"/>`;
    out += `<text x="${{padL-6}}" y="${{sy(fv).toFixed(1)}}" text-anchor="end" dominant-baseline="middle" font-size="11" fill="#57534C">${{fv.toFixed(2)}}</text>`;
  }}
  for (const sv of [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]) {{
    out += `<text x="${{sx(sv).toFixed(1)}}" y="${{H-padB+16}}" text-anchor="middle" font-size="11" fill="#57534C">${{sv.toFixed(1)}}</text>`;
  }}
  let pts = [];
  for (let i = 0; i <= 100; i++) {{
    const s = i / 100.0;
    const f = Math.exp(-gam * Math.max(0, s - tau0));
    pts.push(`${{sx(s).toFixed(1)}},${{sy(f).toFixed(1)}}`);
  }}
  out += `<polyline points="${{pts.join(' ')}}" fill="none" stroke="#1A1B1E" stroke-width="2.6"/>`;
  // Hard Adaptive-TE step reference at 0.42
  out += `<polyline points="${{sx(0).toFixed(1)}},${{sy(1).toFixed(1)}} ${{sx(0.42).toFixed(1)}},${{sy(1).toFixed(1)}} ${{sx(0.42).toFixed(1)}},${{sy(0).toFixed(1)}} ${{sx(1).toFixed(1)}},${{sy(0).toFixed(1)}}" fill="none" stroke="#B44E42" stroke-width="1.6" stroke-dasharray="5,4"/>`;
  const fPush = Math.exp(-gam * Math.max(0, 0.60 - tau0));
  out += `<circle cx="${{sx(0.60).toFixed(1)}}" cy="${{sy(fPush).toFixed(1)}}" r="4.8" fill="#2A6B5C" stroke="#fff" stroke-width="1.2"/>`;
  out += `<text x="${{sx(0.62).toFixed(1)}}" y="${{Math.max(padT+28, sy(fPush)-6).toFixed(1)}}" font-size="11.5" font-weight="700" fill="#2A6B5C">突发扰动 s=0.60 → f=${{fPush.toFixed(2)}}</text>`;
  out += `<text x="${{(padL+W-padR)/2}}" y="${{H-5}}" text-anchor="middle" font-size="12" font-weight="700" fill="#1A1B1E">相邻两步动作块平面新息 s_xy (红虚线: Hard τ=0.42)</text>`;
  svg.innerHTML = out;
}}

function drawE11Panel() {{
  const svg = document.getElementById('svg-e11');
  const wrap = document.getElementById('e11-table-wrap');
  const rows = DATA.e11_edge || [];
  if (!rows.length) {{
    svg.innerHTML = `<text x="250" y="125" text-anchor="middle" font-size="14" fill="#706C64">E11 边缘量化实测数据尚未加载</text>`;
    return;
  }}
  const padL = 44, padR = 16, padT = 20, padB = 46, W = 500, H = 250;
  const bw = (W - padL - padR) / rows.length;
  const sy = p => H - padB - (p / 105.0) * (H - padT - padB);
  let out = '';
  for (const pv of [0, 25, 50, 75, 100]) {{
    out += `<line x1="${{padL}}" y1="${{sy(pv).toFixed(1)}}" x2="${{W-padR}}" y2="${{sy(pv).toFixed(1)}}" stroke="#EAE6DE"/>`;
    out += `<text x="${{padL-6}}" y="${{sy(pv).toFixed(1)}}" text-anchor="end" dominant-baseline="middle" font-size="11" fill="#57534C">${{pv}}%</text>`;
  }}
  rows.forEach((r, i) => {{
    const x = padL + i * bw + bw * 0.18;
    const w = bw * 0.64;
    const y = sy(r.tot_rate);
    const col = r.id === 'strip_fp16' ? '#2A6B5C' : (r.id === 'strip_int8' ? '#B07C30' : (r.tot_rate < 60 ? '#B44E42' : '#385670'));
    out += `<rect x="${{x.toFixed(1)}}" y="${{y.toFixed(1)}}" width="${{w.toFixed(1)}}" height="${{(sy(0)-y).toFixed(1)}}" rx="4" fill="${{col}}"/>`;
    out += `<text x="${{(x+w/2).toFixed(1)}}" y="${{(y-5).toFixed(1)}}" text-anchor="middle" font-size="11" font-weight="700" fill="#1A1B1E">${{r.tot_rate}}%</text>`;
    const shortLbl = r.id.replace('fp32_full','FP32').replace('strip_fp32','Strip').replace('strip_fp16','FP16').replace('strip_int8','INT8').replace('prune_','P');
    out += `<text x="${{(x+w/2).toFixed(1)}}" y="${{H-padB+15}}" text-anchor="middle" font-size="11" font-weight="700" fill="#1A1B1E">${{shortLbl}}</text>`;
    out += `<text x="${{(x+w/2).toFixed(1)}}" y="${{H-padB+30}}" text-anchor="middle" font-size="10" fill="#706C64">${{r.disk_mb}}MB</text>`;
  }});
  svg.innerHTML = out;
  wrap.innerHTML = `<table><thead><tr><th>方案</th><th>体积</th><th>CPU Hz</th><th>Lift/20</th><th>4C/20</th><th>PushT/20</th><th>合计/60</th></tr></thead><tbody>` +
    rows.map(r => `<tr><td><strong>${{r.label}}</strong></td><td>${{r.disk_mb}}MB (${{r.compression_x}}×)</td><td>${{r.hz}} Hz</td><td>${{r.lift_ok}}/20</td><td>${{r.c4_ok}}/20</td><td>${{r.pt_ok}}/20</td><td><strong>${{r.tot_ok}}/${{r.tot_n}} (${{r.tot_rate}}%)</strong></td></tr>`).join('') +
    `</tbody></table>`;
}}

function showWave3Tip(evt, el) {{
  tip.style.display = 'block';
  tip.style.left = (evt.clientX + 12) + 'px';
  tip.style.top = (evt.clientY - 12) + 'px';
  tip.innerHTML = decodeURIComponent(el.dataset.tip || '');
}}

function drawWave3(mode, btn) {{
  if (btn) {{
    btn.parentElement.querySelectorAll('.pill-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  }}
  const svg = document.getElementById('svg-wave3');
  const sum = document.getElementById('wave3-summary');
  const w3 = DATA.wave3 || {{}};
  const cpu = w3.cpu_bench || {{}};
  const W = 980, H = 310, padL = 54, padR = 24, padT = 40, padB = 56;
  const sy = p => H - padB - (p / 105.0) * (H - padT - padB);
  let out = '';
  for (const pv of [0, 25, 50, 75, 100]) {{
    out += `<line x1="${{padL}}" y1="${{sy(pv).toFixed(1)}}" x2="${{W-padR}}" y2="${{sy(pv).toFixed(1)}}" stroke="#EAE6DE"/>`;
    out += `<text x="${{padL-8}}" y="${{sy(pv).toFixed(1)}}" text-anchor="end" dominant-baseline="middle" font-size="12" fill="#57534C">${{pv}}%</text>`;
  }}
  if (mode === 'e15') {{
    const rows = w3.e15 || [];
    const gw = (W - padL - padR) / Math.max(1, rows.length);
    out += `<rect x="${{padL}}" y="8" width="14" height="12" rx="2" fill="#A39E93"/><text x="${{padL+19}}" y="18" font-size="12.5" font-weight="700" fill="#1A1B1E">E13c 仅 std 基线 (68.7%)</text>`;
    out += `<rect x="${{padL+205}}" y="8" width="14" height="12" rx="2" fill="#B07C30"/><text x="${{padL+224}}" y="18" font-size="12.5" font-weight="700" fill="#1A1B1E">消融: 仅马氏距离 (76.7%)</text>`;
    out += `<rect x="${{padL+415}}" y="8" width="14" height="12" rx="2" fill="#2A6B5C"/><text x="${{padL+434}}" y="18" font-size="12.5" font-weight="700" fill="#1A1B1E">E15 SC-PR-ACT 完整自认证 (92.0% · f7 Safe-Hold 100%)</text>`;
    rows.forEach((r, i) => {{
      const x0 = padL + i * gw + gw * 0.10, bw = gw * 0.24;
      const vals = [[r.base, '#A39E93', 'E13c 基线'], [r.maha, '#B07C30', '仅马氏距离'], [r.ours, '#2A6B5C', 'SC-PR-ACT']];
      vals.forEach(([v, col, nm], j) => {{
        const x = x0 + j * (bw + 3), y = sy(v);
        const extra = r.is_safehold ? `<br>双盲后盲动: 基线 ${{r.disp_base}} cm → SC-PR-ACT ${{r.disp_ours}} cm (−95.5%)` : `<br>胜率对比: 基线 ${{r.base_ok}}/${{r.n}} → SC-PR-ACT ${{r.ours_ok}}/${{r.n}}`;
        const h = `<strong>${{r.label}} · ${{nm}}</strong><br>指标: <strong>${{v}}%</strong>${{extra}}`;
        out += `<rect x="${{x.toFixed(1)}}" y="${{y.toFixed(1)}}" width="${{bw.toFixed(1)}}" height="${{(sy(0)-y).toFixed(1)}}" rx="3" fill="${{col}}" style="cursor:pointer;" onmousemove="showWave3Tip(evt, this)" data-tip="${{encodeURIComponent(h)}}" onmouseleave="hideTip()"/>`;
        if (j === 2 || (j === 0 && Math.abs(r.ours - r.base) >= 12)) {{
          out += `<text x="${{(x+bw/2).toFixed(1)}}" y="${{(y-5).toFixed(1)}}" text-anchor="middle" font-size="11.5" font-weight="700" fill="${{j===2?'#2A6B5C':'#57534C'}}">${{v}}%</text>`;
        }}
      }});
      out += `<text x="${{(x0 + bw*1.5 + 3).toFixed(1)}}" y="${{H-padB+18}}" text-anchor="middle" font-size="12.5" font-weight="700" fill="#1A1B1E">${{r.label}}</text>`;
      if (r.is_safehold) out += `<text x="${{(x0 + bw*1.5 + 3).toFixed(1)}}" y="${{H-padB+34}}" text-anchor="middle" font-size="11" fill="#B44E42">(Safe-Hold率)</text>`;
    }});
    sum.innerHTML = `<strong>E15 核心结论与实测纯 CPU 延迟：</strong>Lift 6 任务套件 <strong>206→276/300 (68.7%→92.0%, +23.3 pp, p=1.57e-16)</strong>，f4 深度冻帧 <strong>4%→92%</strong>，f7 双盲安全悬停 <strong>0%→100% (盲动 52.7→2.4 cm, −95.5%)</strong>；PushT 跨任务 <strong>77.5%→84.5% (p=0.0288, pf2 52%→88%)</strong>。纯 CPU 4 线程完整步长 <strong>${{cpu.e15_ms}} ms (${{cpu.e15_hz}} Hz)</strong>（证书数学开销仅 <strong>${{cpu.e15_cert_ms}} ms</strong>，对比 E13c ${{cpu.e13c_ms}} ms / ${{cpu.e13c_hz}} Hz，稳定超 20 Hz 实时线）。`;
  }} else if (mode === 'e16') {{
    const rows = w3.e16 || [];
    const gw = (W - padL - padR) / Math.max(1, rows.length);
    out += `<rect x="${{padL}}" y="8" width="14" height="12" rx="2" fill="#A39E93"/><text x="${{padL+19}}" y="18" font-size="12.5" font-weight="700" fill="#1A1B1E">20 示范纯 BC (35.1%)</text>`;
    out += `<rect x="${{padL+185}}" y="8" width="14" height="12" rx="2" fill="#385670"/><text x="${{padL+204}}" y="18" font-size="12.5" font-weight="700" fill="#1A1B1E">WAM-ACT 基础前向 (49.8%)</text>`;
    out += `<rect x="${{padL+395}}" y="8" width="14" height="12" rx="2" fill="#2A6B5C"/><text x="${{padL+414}}" y="18" font-size="12.5" font-weight="700" fill="#1A1B1E">WAM-ACT + M=5 循环重排 (50.4% · 9/9 全涨)</text>`;
    rows.forEach((r, i) => {{
      const x0 = padL + i * gw + gw * 0.10, bw = gw * 0.24;
      const vals = [[r.bc, '#A39E93', '纯 BC'], [r.wam, '#385670', 'WAM-ACT'], [r.rerank, '#2A6B5C', 'WAM+重排']];
      vals.forEach(([v, col, nm], j) => {{
        const x = x0 + j * (bw + 2.5), y = sy(v);
        const delta = (r.rerank - r.bc).toFixed(1);
        const h = `<strong>${{r.label}} · ${{nm}}</strong><br>成功率: <strong>${{v}}%</strong> (BC ${{r.bc_ok}}/${{r.n}} → WAM+重排 ${{r.rerank_ok}}/${{r.n}}, +${{delta}} pp)`;
        out += `<rect x="${{x.toFixed(1)}}" y="${{y.toFixed(1)}}" width="${{bw.toFixed(1)}}" height="${{(sy(0)-y).toFixed(1)}}" rx="3" fill="${{col}}" style="cursor:pointer;" onmousemove="showWave3Tip(evt, this)" data-tip="${{encodeURIComponent(h)}}" onmouseleave="hideTip()"/>`;
        if (j === 2) out += `<text x="${{(x+bw/2).toFixed(1)}}" y="${{(y-5).toFixed(1)}}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#2A6B5C">${{v}}%</text>`;
        if (j === 0) out += `<text x="${{(x+bw/2).toFixed(1)}}" y="${{(y-5).toFixed(1)}}" text-anchor="middle" font-size="10.5" fill="#706C64">${{v}}%</text>`;
      }});
      out += `<text x="${{(x0 + bw*1.5 + 2.5).toFixed(1)}}" y="${{H-padB+18}}" text-anchor="middle" font-size="12.5" font-weight="700" fill="#1A1B1E">${{r.label}}</text>`;
      out += `<text x="${{(x0 + bw*1.5 + 2.5).toFixed(1)}}" y="${{H-padB+34}}" text-anchor="middle" font-size="11" fill="#2A6B5C">+${{(r.rerank-r.bc).toFixed(0)}}pp</text>`;
    }});
    sum.innerHTML = `<strong>E16 核心结论与实测纯 CPU 延迟：</strong>100% 零外部预训练、仅 20 示范下 <strong>9/9 套件单调全涨</strong>（四色 <strong>38.0%→58.5%, +20.5 pp, p=2.33e-9</strong>；Sim2Real <strong>32.8%→44.0%, p=2.34e-4</strong>，s4 物理质量/摩擦 +18 pp）；静态首帧 3D 探针 <strong>10.63→12.49 mm</strong> 证动力学增益。纯 CPU 4 线程基础前向 <strong>${{cpu.e16_base_ms}} ms (${{cpu.e16_base_hz}} Hz)</strong>，M=5 循环重排 <strong>${{cpu.e16_rerank_ms}} ms (${{cpu.e16_rerank_hz}} Hz)</strong>；Track B 400 局同步诚实界定 PushT 65% 无标定仿射 DR 崩塌边界 (69.5%→36.5%/31.5%)。`;
  }} else {{
    const rowsA = w3.e17_a || [], rowsB = w3.e17_b || [], dm = w3.dav2_meta || {{}};
    const midX = 505;
    out += `<text x="${{(padL+midX-20)/2}}" y="20" text-anchor="middle" font-size="13.5" font-weight="800" fill="#1A1B1E">Part A · 12-09 课堂迁移学习与 BN 漂移陷阱 (n=300/档)</text>`;
    out += `<text x="${{(midX+20+W-padR)/2}}" y="20" text-anchor="middle" font-size="13.5" font-weight="800" fill="#1A1B1E">Part B · Depth-Anything-V2 vs 物理深度 (s1+s3+s5, n=150)</text>`;
    out += `<line x1="${{midX}}" y1="12" x2="${{midX}}" y2="${{H-padB+10}}" stroke="#D8D2C7" stroke-dasharray="5,4"/>`;
    const gwA = (midX - 24 - padL) / Math.max(1, rowsA.length);
    rowsA.forEach((r, i) => {{
      const x = padL + i * gwA + gwA * 0.18, w = gwA * 0.64, y = sy(r.rate);
      const col = r.id === 'e17c_frozen_trainbn' ? '#B44E42' : (r.id === 'e17b_frozen_evalbn' ? '#B07C30' : (r.id === 'e17e_full_ft_difflr' ? '#2A6B5C' : '#385670'));
      const h = `<strong>${{r.label}}</strong><br>300 局总均: <strong>${{r.rate}}%</strong> (${{r.n_ok}}/${{r.n}})<br>BN 统计量漂移 L2: mean=${{r.bn_m}}, var=${{r.bn_v}}`;
      out += `<rect x="${{x.toFixed(1)}}" y="${{y.toFixed(1)}}" width="${{w.toFixed(1)}}" height="${{(sy(0)-y).toFixed(1)}}" rx="4" fill="${{col}}" style="cursor:pointer;" onmousemove="showWave3Tip(evt, this)" data-tip="${{encodeURIComponent(h)}}" onmouseleave="hideTip()"/>`;
      out += `<text x="${{(x+w/2).toFixed(1)}}" y="${{(y-5).toFixed(1)}}" text-anchor="middle" font-size="11.5" font-weight="700" fill="${{col}}">${{r.rate}}%</text>`;
      out += `<text x="${{(x+w/2).toFixed(1)}}" y="${{H-padB+18}}" text-anchor="middle" font-size="11" font-weight="700" fill="#1A1B1E">${{r.label.split('(')[0]}}</text>`;
      out += `<text x="${{(x+w/2).toFixed(1)}}" y="${{H-padB+33}}" text-anchor="middle" font-size="10" fill="#706C64">BNΔ=${{r.bn_m}}</text>`;
    }});
    const gwB = (W - padR - (midX + 24)) / Math.max(1, rowsB.length);
    rowsB.forEach((r, i) => {{
      const x = midX + 24 + i * gwB + gwB * 0.18, w = gwB * 0.64, y = sy(r.rate);
      const col = r.id === 'e13c_hw_rgbd' ? '#2A6B5C' : (r.id === 'e17_rgb_only_ref' ? '#385670' : '#B44E42');
      const h = `<strong>${{r.label}}</strong><br>Sim2Real (s1+s3+s5): <strong>${{r.rate}}%</strong> (${{r.n_ok}}/${{r.n}})<br>s6 全黑 RGB=0: <strong>${{r.s6}}%</strong>`;
      out += `<rect x="${{x.toFixed(1)}}" y="${{y.toFixed(1)}}" width="${{w.toFixed(1)}}" height="${{(sy(0)-y).toFixed(1)}}" rx="4" fill="${{col}}" style="cursor:pointer;" onmousemove="showWave3Tip(evt, this)" data-tip="${{encodeURIComponent(h)}}" onmouseleave="hideTip()"/>`;
      out += `<text x="${{(x+w/2).toFixed(1)}}" y="${{(y-5).toFixed(1)}}" text-anchor="middle" font-size="11.5" font-weight="700" fill="${{col}}">${{r.rate}}%</text>`;
      out += `<text x="${{(x+w/2).toFixed(1)}}" y="${{H-padB+18}}" text-anchor="middle" font-size="11" font-weight="700" fill="#1A1B1E">${{r.label.replace(' (E13c)','')}}</text>`;
      out += `<text x="${{(x+w/2).toFixed(1)}}" y="${{H-padB+33}}" text-anchor="middle" font-size="10" fill="#706C64">s6=${{r.s6}}%</text>`;
    }});
    sum.innerHTML = `<strong>E17 课堂映射与诚实边界（显式声明预训练源 IMAGENET1K_V1 / Depth-Anything-V2-Small）：</strong>Part A 冻结骨干忘写 <code>backbone.eval()</code> 导致 BN 漂移 (7.01, 26.73)，总均 <strong>55.3%→28.0% (−27.3 pp, p=2.10e-20)</strong>，且 FullFT 94.0% ≈ Scratch 93.3% (p=0.815)；Part B DAv2 (<strong>${{dm.hz}} Hz</strong>) 与真实视差相关在近景腕部 <strong>r=${{dm.r_wrist}}</strong>、平桌主视仅 <strong>r=${{dm.r_agent}}</strong>，双流 58.0% 显著低于纯 RGB 78.0% (p=2.83e-6) 与硬件 E13c 97.3%，严谨证伪单目模型替代物理 3D 深度。`;
  }}
  svg.innerHTML = out;
}}

initRadarChecks();
drawPhaseScatter();
drawTrainCurve('all');
drawWave3('e15');
drawSoftTe();
drawE11Panel();
if (DATA.xai_steps && DATA.xai_steps.length) {{
  document.getElementById('xai-slider').max = DATA.xai_steps.length - 1;
  renderXaiStep(Math.min(18, DATA.xai_steps.length - 1));
}}
renderSeedTable();
calcWilson();
calcMcNemar();
renderArch(DATA.arch7);
</script>
</body>
</html>
"""

    OUT_HTML.write_text(_render_html("../", "demo_videos/", "PJ7_期末答辩汇报.pptx", False), encoding="utf-8")
    print("[SUCCESS] Generated offline defense console ->", OUT_HTML)


if __name__ == "__main__":
    build_console()
