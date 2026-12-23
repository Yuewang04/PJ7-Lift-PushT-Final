#!/usr/bin/env python3
"""Composite unified 1200x900 4:3 Retina MP4 + 880x660 GIF + PNG posters for E15, E16, and E17
from high-res 448x448 MuJoCo rollout frame bundles captured on GPU (`_video_frames/*.npz`).

Reuses exact header, panel, telemetry footer, and ffmpeg encoding helpers from `render_rollout_media.py`
so all 19 rollout animations share identical 1200x900 4:3 visual grammar and Microsoft YaHei Bold typography.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib.cm as cm
import numpy as np
from PIL import Image, ImageDraw

TOOLS_DIR = Path(__file__).resolve().parent
CODE_DIR = TOOLS_DIR.parent
REPO_ROOT = CODE_DIR.parent
for _p in (str(TOOLS_DIR), str(CODE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import render_rollout_media as rrm  # noqa: E402

EV_DIR = REPO_ROOT / "05_关键证据"


def _fit_panel(arr_rgb: np.ndarray, w: int = 596, h: int = 648) -> Image.Image:
    im = Image.fromarray(arr_rgb)
    src_w, src_h = im.size
    tgt_r = w / h
    cur_r = src_w / src_h
    if cur_r > tgt_r:
        nw = int(round(src_h * tgt_r))
        dx = (src_w - nw) // 2
        im = im.crop((dx, 0, dx + nw, src_h))
    elif cur_r < tgt_r:
        nh = int(round(src_w / tgt_r))
        dy = (src_h - nh) // 2
        im = im.crop((0, dy, src_w, dy + nh))
    return im.resize((w, h), Image.Resampling.LANCZOS)


def _sample_idx(n: int, max_frames: int = 44) -> list[int]:
    if n <= max_frames:
        return list(range(n))
    return sorted(set(np.linspace(0, n - 1, max_frames, dtype=int).tolist()))


def _paste_pip_heatmap(panel: Image.Image, disp_u8: np.ndarray, title: str = "DAv2 伪深度") -> Image.Image:
    """Overlay crisp top-right PiP pseudo-disparity colormap without blocking bottom-left badge."""
    out = panel.copy()
    arr = np.asarray(disp_u8, dtype=np.float32) / 255.0
    rgb = (cm.get_cmap("turbo")(np.clip(arr, 0.0, 1.0))[:, :, :3] * 255.0).astype(np.uint8)
    pip_w, pip_h = 164, 164
    pip = Image.fromarray(rgb).resize((pip_w, pip_h), Image.Resampling.BICUBIC)

    box_w, box_h = pip_w + 12, pip_h + 34
    x0 = out.width - box_w - 14
    y0 = 14
    draw = ImageDraw.Draw(out)
    draw.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=9, fill=(252, 251, 248), outline=rrm.TEAL, width=2)
    fnt, tw, _ = rrm._fit_text(draw, title, max_w=pip_w, start_sz=16, bold=True, min_sz=13)
    draw.text((x0 + (box_w - tw) // 2, y0 + 5), title, fill=rrm.TEAL, font=fnt)
    out.paste(pip, (x0 + 6, y0 + 28))
    return out


def compose_e15(npz_path: Path, json_path: Path) -> None:
    z = np.load(npz_path, allow_pickle=True)
    d = json.loads(json_path.read_text(encoding="utf-8"))
    sl = d["lift"]["summary"]
    sb = sl["baseline_e13c_std"]
    so = sl["ours_e15_sc_pr_act"]

    suite1 = str(z["suite1"]) if "suite1" in z else "f3_silent_depth_noise"
    seed1, color1 = int(z["seed1"]), str(z["color1"])
    s1_b_f, s1_b_l, s1_b_ok = z["s1_b_frames"], z["s1_b_lifts"].tolist(), bool(z["s1_b_ok"])
    s1_o_f, s1_o_l, s1_o_ok = z["s1_o_frames"], z["s1_o_lifts"].tolist(), bool(z["s1_o_ok"])
    s1_o_wg = z["s1_o_wgeo"].tolist()

    seed2, color2 = int(z["seed2"]), str(z["color2"])
    s2_b_f, s2_b_d = z["s2_b_frames"], z["s2_b_disps"].tolist()
    s2_o_f, s2_o_d, s2_o_sh = z["s2_o_frames"], z["s2_o_disps"].tolist(), z["s2_o_sh"].tolist()

    r1_b = sb[suite1]["rate"] * 100.0
    r1_o = so[suite1]["rate"] * 100.0
    sh_b = sb["f7_dual_fault_safehold"]["safehold_rate"] * 100.0
    sh_o = so["f7_dual_fault_safehold"]["safehold_rate"] * 100.0
    disp_b = sb["f7_dual_fault_safehold"]["mean_post_fault_disp_cm"]
    disp_o = so["f7_dual_fault_safehold"]["mean_post_fault_disp_cm"]
    s1_cn = "深度冻帧" if "frozen" in suite1 else "深度静默强噪"

    frames = []
    # Scene 1: Silent Single-Sensor Depth Fault (Baseline std>1e-4 fooled vs SC-PR-ACT)
    n1 = min(max(len(s1_b_f), len(s1_o_f)), max(len(s1_o_f) + 14, 44))
    idxs1 = _sample_idx(n1, 22)
    for ip, k in enumerate(idxs1):
        bi = min(k, len(s1_b_f) - 1)
        oi = min(k, len(s1_o_f) - 1)
        o_done = (oi >= len(s1_o_f) - 1) and s1_o_ok
        is_end = ip == len(idxs1) - 1
        im_l = _fit_panel(s1_b_f[bi])
        im_r = _fit_panel(s1_o_f[oi])
        im_l = rrm._stamp_badge(
            im_l,
            [f"E13c 基线 · {s1_cn}受骗", f"Δz={s1_b_l[bi]:+.2f}m · std>>1e-4 误信深度"],
            rrm.BRICK,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        im_r = rrm._stamp_badge(
            im_r,
            ["E15 自认证 · " + ("切RGB [PASS]" if o_done else "零标签切RGB"), f"Δz={s1_o_l[oi]:+.2f}m · w_geo={s1_o_wg[oi]:.2f}"],
            rrm.TEAL if o_done else rrm.STEEL,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        p_l = rrm._panel_with_strip(im_l, f"E13c 二值路由 ({r1_b:.0f}%) · Δz={s1_b_l[bi]:+.2f}m" + (" [FAIL]" if is_end and not s1_b_ok else ""), dot_col=rrm.BRICK_HI, strip_h=44)
        p_r = rrm._panel_with_strip(im_r, f"E15 SC-PR-ACT ({r1_o:.0f}%) · Δz={s1_o_l[oi]:+.2f}m" + (" [PASS]" if o_done else ""), dot_col=rrm.TEAL_HI, strip_h=44)
        canvas = Image.new("RGB", (rrm.CANVAS_W, rrm.CANVAS_H), rrm.NAVY)
        badge = f"场景① {s1_cn} · {'PASS' if o_done else f'Step {k*2:02d}'}"
        canvas.paste(rrm._top_header(rrm.CANVAS_W, f"E15 · 零标签自认证路由 SC-PR-ACT · 场景① {s1_cn} ({color1} #{seed1})", badge, rrm.TEAL if o_done else rrm.OCHRE), (0, 0))
        canvas.paste(p_l, (0, rrm.BODY_Y))
        canvas.paste(p_r, (604, rrm.BODY_Y))
        hud = rrm._telemetry_footer(
            rrm.CANVAS_W,
            f"{s1_cn} 抬升 Δz(t)：E13c 基线(红) vs E15 自认证(青)",
            [("Base", s1_b_l[: bi + 1], rrm.BRICK_HI), ("SC-PR", s1_o_l[: oi + 1], rrm.TEAL_HI)],
            (-0.02, 0.24),
            0.10,
            "目标 0.10m",
            f"基线 {r1_b:.0f}% (Δz={s1_b_l[bi]:+.2f}m) | E15 {r1_o:.0f}% (Δz={s1_o_l[oi]:+.2f}m)",
            f"零故障标签 · Bonferroni Conformal (误报≤4.88%) · 零重训",
            (ip + 1) / len(idxs1),
            o_done,
            total_x=n1,
        )
        canvas.paste(hud, (0, rrm.HUD_Y))
        frames.append(canvas)
        if is_end:
            frames.extend([canvas] * 4)

    # Scene 2: Dual-Sensor Simultaneous Fault -> Certified Safe-Hold Abstention
    n2 = max(len(s2_b_f), len(s2_o_f))
    idxs2 = _sample_idx(n2, 20)
    ymax_d = max(float(max(s2_b_d + [20.0])) * 1.15, 25.0)
    for ip, k in enumerate(idxs2):
        bi = min(k, len(s2_b_f) - 1)
        oi = min(k, len(s2_o_f) - 1)
        sh_now = bool(s2_o_sh[oi])
        is_end = ip == len(idxs2) - 1
        im_l = _fit_panel(s2_b_f[bi])
        im_r = _fit_panel(s2_o_f[oi])
        im_l = rrm._stamp_badge(
            im_l,
            ["E13c 基线 · 双盲继续盲动", f"故障后位移 {s2_b_d[bi]:.1f} cm (无安全停机)"],
            rrm.BRICK,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        im_r = rrm._stamp_badge(
            im_r,
            ["E15 Safe-Hold · " + ("已锁定安全悬停" if sh_now else "监测双流"), f"故障后位移 {s2_o_d[oi]:.1f} cm (悬停率 {sh_o:.0f}%)"],
            rrm.TEAL if sh_now else rrm.STEEL,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        p_l = rrm._panel_with_strip(im_l, f"E13c 双故障盲动 (Safe-Hold {sh_b:.0f}% · 均 {disp_b:.1f}cm)", dot_col=rrm.BRICK_HI, strip_h=44)
        p_r = rrm._panel_with_strip(im_r, f"E15 认证安全悬停 (Safe-Hold {sh_o:.0f}% · 均 {disp_o:.1f}cm)", dot_col=rrm.TEAL_HI, strip_h=44)
        canvas = Image.new("RGB", (rrm.CANVAS_W, rrm.CANVAS_H), rrm.NAVY)
        badge = f"场景② 双盲 Safe-Hold · {'LOCKED' if sh_now else f'Step {k*2:02d}'}"
        canvas.paste(rrm._top_header(rrm.CANVAS_W, f"E15 · 场景② 双传感器同时静默失效认证拒答 ({color2} #{seed2})", badge, rrm.TEAL if sh_now else rrm.OCHRE), (0, 0))
        canvas.paste(p_l, (0, rrm.BODY_Y))
        canvas.paste(p_r, (604, rrm.BODY_Y))
        hud = rrm._telemetry_footer(
            rrm.CANVAS_W,
            "t=4 双盲后累计盲动位移 (cm ↓)：E13c 盲动(红) vs Safe-Hold(青)",
            [("Base", s2_b_d[: bi + 1], rrm.BRICK_HI), ("SafeHold", s2_o_d[: oi + 1], rrm.TEAL_HI)],
            (0.0, ymax_d),
            5.0,
            "安全线 5cm",
            f"左盲动 {s2_b_d[bi]:.1f}cm | 右悬停 {s2_o_d[oi]:.1f}cm",
            f"双故障 Safe-Hold 0%→{sh_o:.0f}% · 均盲动 {disp_b:.1f}→{disp_o:.1f} cm",
            (ip + 1) / len(idxs2),
            sh_now and is_end,
            total_x=n2,
        )
        canvas.paste(hud, (0, rrm.HUD_Y))
        frames.append(canvas)
        if is_end:
            frames.extend([canvas] * 4)

    rrm._save_gif_and_mp4(frames, "rollout_e15_silent_fault_conformal", fps=10, max_gif_frames=28)


def compose_e16(npz_path: Path, json_path: Path) -> None:
    z = np.load(npz_path, allow_pickle=True)
    d = json.loads(json_path.read_text(encoding="utf-8"))
    mode = str(z["mode"]) if "mode" in z else "pusht_p2"
    seed = int(z["seed"])
    lf, rf = z["l_frames"], z["r_frames"]
    l_ok, r_ok = bool(z["l_ok"]), bool(z["r_ok"])

    if mode == "lift_20d":
        ll, rl = z["l_lifts"].tolist(), z["r_lifts"].tolist()
        tag = str(z["tag"])
        sa = d["track_a_lift_20demos"]["summary"]
        r_base = sa["e16a_act_20d"]["color4"]["overall_200"]["rate"] * 100.0
        r_wam = sa["e16b_wam_act_20d"]["color4"]["overall_200"]["rate"] * 100.0
        r_rr = sa["e16c_wam_act_rerank"]["color4"]["overall_200"]["rate"] * 100.0
        n_tot = min(max(len(lf), len(rf)), max(len(rf) + 14, 48))
        idxs = _sample_idx(n_tot, 36)
        frames = []
        for ip, k in enumerate(idxs):
            li, ri = min(k, len(lf) - 1), min(k, len(rf) - 1)
            r_done = (ri >= len(rf) - 1) and r_ok
            is_end = ip == len(idxs) - 1
            im_l = rrm._stamp_badge(
                _fit_panel(lf[li]),
                ["纯 BC (CoordConv-ACT · 20示范)", f"Δz={ll[li]:+.2f}m · 四色 {r_base:.1f}%"],
                rrm.BRICK,
                margin_scale=0.88,
                anchor="bottom_left",
            )
            im_r = rrm._stamp_badge(
                _fit_panel(rf[ri]),
                ["WAM-ACT 世界动作模型 (20示范)", f"Δz={rl[ri]:+.2f}m · 四色 {r_wam:.1f}% (重排{r_rr:.1f}%)"],
                rrm.TEAL if r_done else rrm.STEEL,
                margin_scale=0.88,
                anchor="bottom_left",
            )
            p_l = rrm._panel_with_strip(im_l, f"纯 BC ({r_base:.1f}%) · Δz={ll[li]:+.2f}m" + (" [FAIL]" if is_end and not l_ok else ""), dot_col=rrm.BRICK_HI, strip_h=44)
            p_r = rrm._panel_with_strip(im_r, f"WAM-ACT ({r_wam:.1f}%) · Δz={rl[ri]:+.2f}m" + (" [PASS]" if r_done else ""), dot_col=rrm.TEAL_HI, strip_h=44)
            canvas = Image.new("RGB", (rrm.CANVAS_W, rrm.CANVAS_H), rrm.NAVY)
            canvas.paste(rrm._top_header(rrm.CANVAS_W, f"E16 · 自监督潜空间世界动作模型 WAM-ACT (Lift 20示范 · {tag} #{seed})", f"Step {k*2:02d} · {'PASS' if r_done else 'WAM-ACT'}", rrm.TEAL if r_done else rrm.OCHRE), (0, 0))
            canvas.paste(p_l, (0, rrm.BODY_Y))
            canvas.paste(p_r, (604, rrm.BODY_Y))
            hud = rrm._telemetry_footer(
                rrm.CANVAS_W,
                "20示范小样本抬升 Δz(t)：纯 BC(红) vs WAM-ACT 世界模型(青)",
                [("BC", ll[: li + 1], rrm.BRICK_HI), ("WAM", rl[: ri + 1], rrm.TEAL_HI)],
                (-0.02, 0.24),
                0.10,
                "目标 0.10m",
                f"左 BC Δz={ll[li]:+.2f}m ({r_base:.1f}%) | 右 WAM Δz={rl[ri]:+.2f}m ({r_wam:.1f}%)",
                "JEPA-EMA 潜动态 + 未来本体接触预测 + IDM · 四色 +20.5 pp (p=2.3e-9)",
                (ip + 1) / len(idxs),
                r_done,
                total_x=n_tot,
            )
            canvas.paste(hud, (0, rrm.HUD_Y))
            frames.append(canvas)
            if is_end:
                frames.extend([canvas] * 5)
    else:
        lc, rc = z["l_covs"].tolist(), z["r_covs"].tolist()
        sb = d["track_b_pusht_sim2real"]["summary"]
        r_dr = sb["e16d_pusht_pr_act_dr"]["p2_sim2real_dark_table"]["rate"] * 100.0
        r_wam = sb["e16e_pusht_wam_pr"]["p2_sim2real_dark_table"]["rate"] * 100.0
        ov_dr = sb["e16d_pusht_pr_act_dr"]["overall_200"]["rate"] * 100.0
        ov_wam = sb["e16e_pusht_wam_pr"]["overall_200"]["rate"] * 100.0
        n_tot = min(max(len(lf), len(rf)), max(len(rf) + 18, 56))
        idxs = _sample_idx(n_tot, 38)
        frames = []
        for ip, k in enumerate(idxs):
            li, ri = min(k, len(lf) - 1), min(k, len(rf) - 1)
            r_done = (ri >= len(rf) - 1) and r_ok
            is_end = ip == len(idxs) - 1
            im_l = rrm._stamp_badge(
                _fit_panel(lf[li]),
                ["PR-Dual-ACT + 强外参DR (无WM)", f"覆盖率 {lc[li]*100:.1f}% · p2 {r_dr:.0f}%"],
                rrm.BRICK,
                margin_scale=0.88,
                anchor="bottom_left",
            )
            im_r = rrm._stamp_badge(
                _fit_panel(rf[ri]),
                ["WAM-PR-Dual 世界动作模型", f"覆盖率 {rc[ri]*100:.1f}% · p2 {r_wam:.0f}%"],
                rrm.TEAL if r_done else rrm.STEEL,
                margin_scale=0.88,
                anchor="bottom_left",
            )
            p_l = rrm._panel_with_strip(im_l, f"纯 DR 基线 (p2 {r_dr:.0f}% · 总 {ov_dr:.1f}%) · cov={lc[li]*100:.0f}%", dot_col=rrm.BRICK_HI, strip_h=44)
            p_r = rrm._panel_with_strip(im_r, f"WAM 世界模型 (p2 {r_wam:.0f}% · 总 {ov_wam:.1f}%) · cov={rc[ri]*100:.0f}%" + (" [PASS]" if r_done else ""), dot_col=rrm.TEAL_HI, strip_h=44)
            canvas = Image.new("RGB", (rrm.CANVAS_W, rrm.CANVAS_H), rrm.NAVY)
            canvas.paste(rrm._top_header(rrm.CANVAS_W, f"E16 · 世界动作模型 WAM-PR-Dual 攻克 PushT 暗桌外参 p2 (#{seed})", f"Step {k*2:02d} · {'PASS' if r_done else 'ZERO-RESET'}", rrm.TEAL if r_done else rrm.OCHRE), (0, 0))
            canvas.paste(p_l, (0, rrm.BODY_Y))
            canvas.paste(p_r, (604, rrm.BODY_Y))
            hud = rrm._telemetry_footer(
                rrm.CANVAS_W,
                "PushT p2 暗桌+2.8cm外参 零重置覆盖率：DR(红) vs WAM(青)",
                [("DR", lc[: li + 1], rrm.BRICK_HI), ("WAM", rc[: ri + 1], rrm.TEAL_HI)],
                (0.0, 1.02),
                0.85,
                "达标 85%",
                f"DR {lc[li]*100:.1f}% (p2 {r_dr:.0f}%) | WAM {rc[ri]*100:.1f}% (p2 {r_wam:.0f}%)",
                f"JEPA-EMA 潜动态 + 未来接触本体预测 + IDM · 4套件 {ov_dr:.1f}%→{ov_wam:.1f}%",
                (ip + 1) / len(idxs),
                r_done,
                total_x=n_tot,
            )
            canvas.paste(hud, (0, rrm.HUD_Y))
            frames.append(canvas)
            if is_end:
                frames.extend([canvas] * 5)

    rrm._save_gif_and_mp4(frames, "rollout_e16_world_action_model", fps=10, max_gif_frames=24)


def compose_e17(npz_path: Path, json_path: Path) -> None:
    z = np.load(npz_path, allow_pickle=True)
    d = json.loads(json_path.read_text(encoding="utf-8"))
    sa = d["part_a_transfer_bn_audit"]["summary"]
    sb = d["part_b_depth_anything_v2"]["summary"]
    hz = d["part_b_depth_anything_v2"]["dav2_2cam_hz"]
    ms = d["part_b_depth_anything_v2"]["dav2_2cam_latency_ms"]

    r_tr = sa["e17c_frozen_trainbn"]["overall_300"]["rate"] * 100.0
    r_ev = sa["e17b_frozen_evalbn"]["overall_300"]["rate"] * 100.0
    r_da = sb["e17g_dav2_pseudogeo"]["sim2real_s1s3s5_150"]["rate"] * 100.0

    frames = []
    # Scene 1 (Part A): 12-09 Classroom BN Drift Trap (trainBN 28.0% FAIL vs evalBN 55.3% PASS)
    c1, sd1 = str(z["s1_color"]), int(z["s1_seed"])
    lf1, ll1, lok1 = z["s1_l_frames"], z["s1_l_lifts"].tolist(), bool(z["s1_l_ok"])
    rf1, rl1, rok1 = z["s1_r_frames"], z["s1_r_lifts"].tolist(), bool(z["s1_r_ok"])
    n1 = min(max(len(lf1), len(rf1)), max(len(rf1) + 12, 42))
    idxs1 = _sample_idx(n1, 22)
    for ip, k in enumerate(idxs1):
        li, ri = min(k, len(lf1) - 1), min(k, len(rf1) - 1)
        r_done = (ri >= len(rf1) - 1) and rok1
        is_end = ip == len(idxs1) - 1
        im_l = rrm._stamp_badge(
            _fit_panel(lf1[li]),
            ["冻结骨干 + train() BN漂移陷阱", f"Δz={ll1[li]:+.2f}m · 300局 {r_tr:.1f}%"],
            rrm.BRICK,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        im_r = rrm._stamp_badge(
            _fit_panel(rf1[ri]),
            ["冻结骨干 + eval() 锁定BN", f"Δz={rl1[ri]:+.2f}m · 300局 {r_ev:.1f}% (p=2.1e-20)"],
            rrm.TEAL if r_done else rrm.STEEL,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        p_l = rrm._panel_with_strip(im_l, f"train() BN漂移 ({r_tr:.1f}%) · Δz={ll1[li]:+.2f}m" + (" [FAIL]" if is_end and not lok1 else ""), dot_col=rrm.BRICK_HI, strip_h=44)
        p_r = rrm._panel_with_strip(im_r, f"eval() 锁BN ({r_ev:.1f}%) · Δz={rl1[ri]:+.2f}m" + (" [PASS]" if r_done else ""), dot_col=rrm.TEAL_HI, strip_h=44)
        canvas = Image.new("RGB", (rrm.CANVAS_W, rrm.CANVAS_H), rrm.NAVY)
        canvas.paste(rrm._top_header(rrm.CANVAS_W, f"E17 · 场景① 12-09课堂 BatchNorm 漂移陷阱实证 ({c1} #{sd1})", f"Part A · {'PASS' if r_done else f'Step {k*2:02d}'}", rrm.TEAL if r_done else rrm.OCHRE), (0, 0))
        canvas.paste(p_l, (0, rrm.BODY_Y))
        canvas.paste(p_r, (604, rrm.BODY_Y))
        hud = rrm._telemetry_footer(
            rrm.CANVAS_W,
            "单变量仅差一行 backbone.eval()：trainBN 漂移(红) vs evalBN 锁统计(青)",
            [("trainBN", ll1[: li + 1], rrm.BRICK_HI), ("evalBN", rl1[: ri + 1], rrm.TEAL_HI)],
            (-0.02, 0.24), 0.10, "目标 0.10m",
            f"左 trainBN Δz={ll1[li]:+.2f}m ({r_tr:.1f}%) | 右 evalBN Δz={rl1[ri]:+.2f}m ({r_ev:.1f}%)",
            "BN 统计量漂移 (7.01, 26.73) 致闭环暴跌 -27.3 pp (p=2.1e-20) · 全网微调 94.0% ≈ 从头 93.3%",
            (ip + 1) / len(idxs1), r_done, total_x=n1,
        )
        canvas.paste(hud, (0, rrm.HUD_Y))
        frames.append(canvas)
        if is_end:
            frames.extend([canvas] * 4)

    # Scene 2 (Part B): Depth-Anything-V2 Monocular Pseudo-Depth PiP vs Real Hardware RGB-D E13c PiP
    c2, sd2 = str(z["s2_color"]), int(z["s2_seed"])
    lf2, ll2, lok2, lp2 = z["s2_l_frames"], z["s2_l_lifts"].tolist(), bool(z["s2_l_ok"]), z["s2_l_pds"]
    rf2, rl2, rok2, rp2 = z["s2_r_frames"], z["s2_r_lifts"].tolist(), bool(z["s2_r_ok"]), z["s2_r_pds"]
    n2 = min(max(len(lf2), len(rf2)), max(len(rf2) + 12, 42))
    idxs2 = _sample_idx(n2, 22)
    for ip, k in enumerate(idxs2):
        li, ri = min(k, len(lf2) - 1), min(k, len(rf2) - 1)
        r_done = (ri >= len(rf2) - 1) and rok2
        is_end = ip == len(idxs2) - 1
        im_l = _paste_pip_heatmap(_fit_panel(lf2[li]), lp2[min(li, len(lp2) - 1)], "DAv2 伪深度")
        im_l = rrm._stamp_badge(
            im_l,
            ["DAv2 单目伪深度 (零硬件深度)", f"Δz={ll2[li]:+.2f}m · 3套件 {r_da:.1f}% (主视r=0.01)"],
            rrm.BRICK,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        im_r = _paste_pip_heatmap(_fit_panel(rf2[ri]), rp2[min(ri, len(rp2) - 1)], "硬件 RGB-D")
        im_r = rrm._stamp_badge(
            im_r,
            ["物理深度 E13c PR-CMD-RGBD", f"Δz={rl2[ri]:+.2f}m · s5 98% (总 96.3%)"],
            rrm.TEAL if r_done else rrm.STEEL,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        p_l = rrm._panel_with_strip(im_l, f"DAv2 伪深度 ({r_da:.1f}% · {hz:.0f}Hz) · Δz={ll2[li]:+.2f}m" + (" [FAIL]" if is_end and not lok2 else ""), dot_col=rrm.BRICK_HI, strip_h=44)
        p_r = rrm._panel_with_strip(im_r, f"硬件 RGB-D E13c (s5 98%) · Δz={rl2[ri]:+.2f}m" + (" [PASS]" if r_done else ""), dot_col=rrm.TEAL_HI, strip_h=44)
        canvas = Image.new("RGB", (rrm.CANVAS_W, rrm.CANVAS_H), rrm.NAVY)
        canvas.paste(rrm._top_header(rrm.CANVAS_W, f"E17 · 场景② 五重极寒 s5：DAv2 单目伪深度 vs 物理硬件深度 ({c2} #{sd2})", f"Part B · {'PASS' if r_done else f'Step {k*2:02d}'}", rrm.TEAL if r_done else rrm.OCHRE), (0, 0))
        canvas.paste(p_l, (0, rrm.BODY_Y))
        canvas.paste(p_r, (604, rrm.BODY_Y))
        hud = rrm._telemetry_footer(
            rrm.CANVAS_W,
            "右上角实时视差热图对比：DAv2 伪深度(红) vs 物理硬件 RGB-D(青)",
            [("DAv2", ll2[: li + 1], rrm.BRICK_HI), ("HW-RGBD", rl2[: ri + 1], rrm.TEAL_HI)],
            (-0.02, 0.24), 0.10, "目标 0.10m",
            f"左 DAv2 Δz={ll2[li]:+.2f}m ({r_da:.1f}%) | 右 硬件RGB-D Δz={rl2[ri]:+.2f}m (98%)",
            f"DAv2 ({ms:.1f}ms/{hz:.0f}Hz) 腕部r=0.68但主视无纹理r=0.01 · 诚实证明物理深度传感器不可替代",
            (ip + 1) / len(idxs2), r_done, total_x=n2,
        )
        canvas.paste(hud, (0, rrm.HUD_Y))
        frames.append(canvas)
        if is_end:
            frames.extend([canvas] * 4)

    rrm._save_gif_and_mp4(frames, "rollout_e17_transfer_depth_anything", fps=10, max_gif_frames=28)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames-dir", type=Path, default=REPO_ROOT / "_video_frames")
    ap.add_argument("--only", type=str, default="all", choices=("all", "e15", "e16", "e17"))
    args = ap.parse_args()
    if args.only in ("all", "e15"):
        compose_e15(args.frames_dir / "e15_frames.npz", EV_DIR / "ext_e15_self_certifying_routing.json")
    if args.only in ("all", "e16"):
        compose_e16(args.frames_dir / "e16_frames.npz", EV_DIR / "ext_e16_world_action_model.json")
    if args.only in ("all", "e17"):
        compose_e17(args.frames_dir / "e17_frames.npz", EV_DIR / "ext_e17_transfer_and_depth_anything.json")
    print("[SUCCESS] Composed E15/E16/E17 1200x900 4:3 Retina MP4 + 880x660 GIF + PNG posters.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
