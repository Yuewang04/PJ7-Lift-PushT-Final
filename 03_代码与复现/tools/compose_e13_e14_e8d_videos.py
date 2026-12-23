#!/usr/bin/env python3
"""Composite unified 1200x900 4:3 Retina MP4 + 880x660 GIF + PNG posters for E13, E14, and E8d
from high-res MuJoCo rollout frame bundles captured on GPU (`_video_frames/*.npz`).

Reuses exact header, panel, telemetry footer, and ffmpeg encoding helpers from `render_rollout_media.py`
so all 16 rollout animations share identical 1200x900 4:3 visual grammar and Microsoft YaHei Bold typography.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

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


def compose_e13(npz_path: Path, json_path: Path) -> None:
    from PIL import ImageDraw

    z = np.load(npz_path, allow_pickle=True)
    d = json.loads(json_path.read_text(encoding="utf-8"))
    sg = d["summary"]["e13c_pr_dual_expert"]
    sb = d["summary"]["e13b_sym_cmd_full"]
    seed = int(z["seed"])
    color = str(z["color"])
    b7_ok = bool(z["b7_ok"])
    b6_ok = bool(z["b6_ok"])
    r_b = sb["s7_depth_dropout"]["rate"] * 100.0
    r_7 = sg["s7_depth_dropout"]["rate"] * 100.0
    r_6 = sg["s6_rgb_blackout"]["rate"] * 100.0
    ov_r = sg["overall_350"]["rate"] * 100.0
    s5_r = sg["e10_5suites_250"]["rate"] * 100.0

    # Scene 1: s7 (D=0 Depth Dropout) — E13b Shared-Decoder Hijacking vs E13c Dual-Expert Hard Routing
    lf1, ll1 = z["a_frames"], z["a_lifts"].tolist()
    rf1, rl1 = z["b7_frames"], z["b7_lifts"].tolist()
    # Trim dead motionless tail so active grasping spans ~70% of Scene 1
    n_s1 = min(max(len(lf1), len(rf1)), max(len(rf1) + 14, 46))
    idxs1 = _sample_idx(n_s1, 24)

    # Scene 2: s6 (0.0x RGB Blackout) — Blacked-out RGB sensor monitor vs E13c Geo-Expert Hard Routing
    rf2, rl2 = z["b6_frames"], z["b6_lifts"].tolist()
    n_s2 = len(rf2)
    idxs2 = _sample_idx(n_s2, 22)

    frames = []
    # Build Scene 1 frames
    for idx_pos, k in enumerate(idxs1):
        li = min(k, len(lf1) - 1)
        ri = min(k, len(rf1) - 1)
        r_done = (ri >= len(rf1) - 1) and b7_ok
        is_end = idx_pos == len(idxs1) - 1
        im_l = _fit_panel(lf1[li])
        im_r = _fit_panel(rf1[ri])
        im_l = rrm._stamp_badge(
            im_l,
            ["E13b 共享解码 · " + ("D=0 失效" if is_end else "D=0 停滞"), f"Δz={ll1[li]:+.2f}m · a_geo=86.5% 锁死"],
            rrm.BRICK,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        im_r = rrm._stamp_badge(
            im_r,
            ["E13c 硬路由 · " + ("D=0 [PASS]" if r_done else "RGB专家接管"), f"Δz={rl1[ri]:+.2f}m · w_rgb=1.00 / w_geo=0.00"],
            rrm.TEAL if r_done else rrm.STEEL,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        p_l = rrm._panel_with_strip(
            im_l,
            f"E13b 共享解码 ({r_b:.0f}% · a_geo=86.5%) · Δz={ll1[li]:+.2f}m" + (" [FAIL]" if is_end else ""),
            dot_col=rrm.BRICK_HI,
            strip_h=44,
        )
        p_r = rrm._panel_with_strip(
            im_r,
            f"E13c 双专家硬路由 ({r_7:.0f}% · 5.76M) · Δz={rl1[ri]:+.2f}m" + (" [PASS]" if r_done else ""),
            dot_col=rrm.TEAL_HI,
            strip_h=44,
        )
        canvas = Image.new("RGB", (rrm.CANVAS_W, rrm.CANVAS_H), rrm.NAVY)
        badge = f"场景① 断深度 · {'PASS' if r_done else f'Step {k*2:02d}'}"
        canvas.paste(
            rrm._top_header(rrm.CANVAS_W, f"E13 · 物理路由双专家双向容错 · 场景① 断深度 D=0 ({color} #{seed})", badge, rrm.TEAL if r_done else rrm.OCHRE),
            (0, 0),
        )
        canvas.paste(p_l, (0, rrm.BODY_Y))
        canvas.paste(p_r, (604, rrm.BODY_Y))
        hud = rrm._telemetry_footer(
            rrm.CANVAS_W,
            "D=0 抬升对比：E13b 共享劫持(红) vs E13c 硬路由(青)",
            [("L", ll1[: li + 1], rrm.BRICK_HI), ("R", rl1[: ri + 1], rrm.TEAL_HI)],
            (-0.02, 0.24),
            0.10,
            "目标 0.10m",
            f"左 E13b Δz={ll1[li]:+.2f}m  |  右 E13c Δz={rl1[ri]:+.2f}m",
            f"5.76M · 无BCE · 7套件 {ov_r:.1f}% (s6 {r_6:.0f}% / s7 {r_7:.0f}%)",
            (idx_pos + 1) / len(idxs1),
            r_done,
            total_x=n_s1,
        )
        canvas.paste(hud, (0, rrm.HUD_Y))
        frames.append(canvas)
        if is_end:
            frames.extend([canvas] * 4)

    # Build Scene 2 frames (s6: 0.0x RGB Blackout -> E13c Geo-Expert 100% hard routing)
    black_feed = Image.new("RGB", (596, 648), (12, 16, 24))
    bd = ImageDraw.Draw(black_feed)
    bd.rectangle([28, 28, 568, 620], outline=(72, 86, 108), width=2)
    for y_pos, txt, col, sz in [
        (236, "RGB 相机输入：0.0× 全黑", (239, 98, 92), 30),
        (294, "std(RGB) = 0.000 < 1e-4  →  v_rgb = 0", (180, 198, 222), 21),
        (334, "零参物理硬路由瞬切至 Geo-Expert (w_geo=1.00)", (80, 212, 190), 21),
    ]:
        fnt, tw, _ = rrm._fit_text(bd, txt, max_w=500, start_sz=sz, bold=True, min_sz=16)
        bd.text(((596 - tw) // 2, y_pos), txt, fill=col, font=fnt)

    for idx_pos, k in enumerate(idxs2):
        ri = min(k, len(rf2) - 1)
        r_done = (ri >= len(rf2) - 1) and b6_ok
        is_end = idx_pos == len(idxs2) - 1
        im_l = rrm._stamp_badge(
            black_feed.copy(),
            ["s6 传感器故障 · 双目 RGB=0", "物理路由自动屏蔽死 RGB 流"],
            rrm.BRICK,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        im_r = _fit_panel(rf2[ri])
        im_r = rrm._stamp_badge(
            im_r,
            ["E13c 几何专家 · " + ("RGB=0 [PASS]" if r_done else "3D深度接管"), f"Δz={rl2[ri]:+.2f}m · w_geo=1.00 / w_rgb=0.00"],
            rrm.TEAL if r_done else rrm.STEEL,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        p_l = rrm._panel_with_strip(im_l, "实际网络 RGB 输入 (0.0× 全黑失效 · v_rgb=0)", dot_col=rrm.BRICK_HI, strip_h=44)
        p_r = rrm._panel_with_strip(
            im_r,
            f"E13c Geo专家实拍 ({r_6:.0f}% · 仅靠3D深度) · Δz={rl2[ri]:+.2f}m" + (" [PASS]" if r_done else ""),
            dot_col=rrm.TEAL_HI,
            strip_h=44,
        )
        canvas = Image.new("RGB", (rrm.CANVAS_W, rrm.CANVAS_H), rrm.NAVY)
        badge = f"场景② 断RGB · {'PASS' if r_done else f'Step {k*2:02d}'}"
        canvas.paste(
            rrm._top_header(rrm.CANVAS_W, f"E13 · 同套 5.76M 权重 · 场景② 断 RGB 0.0× ({color} #{seed})", badge, rrm.TEAL if r_done else rrm.OCHRE),
            (0, 0),
        )
        canvas.paste(p_l, (0, rrm.BODY_Y))
        canvas.paste(p_r, (604, rrm.BODY_Y))
        hud = rrm._telemetry_footer(
            rrm.CANVAS_W,
            "s6 全黑断 RGB 抬升曲线：E13c 几何专家硬路由 (青)",
            [("Geo", rl2[: ri + 1], rrm.TEAL_HI)],
            (-0.02, 0.24),
            0.10,
            "目标 0.10m",
            f"E13c (Geo-Expert) Δz={rl2[ri]:+.2f}m · w_geo=1.00",
            f"5套件 {s5_r:.1f}% · 7套件 {ov_r:.1f}% · p=1.1e-8 vs E12c",
            (idx_pos + 1) / len(idxs2),
            r_done,
            total_x=n_s2,
        )
        canvas.paste(hud, (0, rrm.HUD_Y))
        frames.append(canvas)
        if is_end:
            frames.extend([canvas] * 4)

    rrm._save_gif_and_mp4(frames, "rollout_e13_sym_fault_tolerant", fps=10, max_gif_frames=28)


def compose_e14(npz_path: Path, json_path: Path) -> None:
    z = np.load(npz_path, allow_pickle=True)
    d = json.loads(json_path.read_text(encoding="utf-8"))
    seed = int(z["seed"])
    suite = str(z["suite"])
    k_early = str(z["k_early"])
    k_sym = str(z["k_sym"])
    ef, ec, e_ok = z["e_frames"], z["e_covs"].tolist(), bool(z["e_ok"])
    sf, sc, s_ok = z["s_frames"], z["s_covs"].tolist(), bool(z["s_ok"])

    sm = d["summary"]
    re = sm[k_early][suite]["rate"] * 100.0
    rs = sm[k_sym][suite]["rate"] * 100.0
    ov_e = sm[k_early]["overall_200"]["rate"] * 100.0
    ov_s = sm[k_sym]["overall_200"]["rate"] * 100.0
    paradigm = "OT-CFM 流匹配" if "flow" in k_sym else "ACT 动作块"
    suite_map = {
        "p1_clean": "标准零重置",
        "p2_sim2real_dark_table": "暗桌 Sim2Real",
        "p3_rgb_blackout": "断 RGB 0.0×",
        "p4_depth_dropout": "断深度 D=0",
    }
    suite_cn = suite_map.get(suite, suite)

    n_tot = min(max(len(ef), len(sf)), max(len(sf) + 18, 60))
    idxs = _sample_idx(n_tot, 40)
    frames = []
    for idx_pos, k in enumerate(idxs):
        ei = min(k, len(ef) - 1)
        si = min(k, len(sf) - 1)
        s_done = (si >= len(sf) - 1) and s_ok
        is_end = idx_pos == len(idxs) - 1
        im_l = _fit_panel(ef[ei])
        im_r = _fit_panel(sf[si])
        im_l = rrm._stamp_badge(
            im_l,
            [f"早期融合 10ch · {paradigm}", f"覆盖率 {ec[ei]*100:.1f}% · 本套件 {re:.0f}%"],
            rrm.BRICK,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        im_r = rrm._stamp_badge(
            im_r,
            [f"本文双专家 · {paradigm}", f"覆盖率 {sc[si]*100:.1f}% · 本套件 {rs:.0f}%"],
            rrm.TEAL if s_done else rrm.STEEL,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        p_l = rrm._panel_with_strip(im_l, f"早期融合 ({re:.0f}%) · cov={ec[ei]*100:.0f}%" + (" [FAIL]" if is_end and not e_ok else ""), dot_col=rrm.BRICK_HI, strip_h=44)
        p_r = rrm._panel_with_strip(im_r, f"本文双专家 ({rs:.0f}%) · cov={sc[si]*100:.0f}%" + (" [PASS]" if s_done else ""), dot_col=rrm.TEAL_HI, strip_h=44)
        canvas = Image.new("RGB", (rrm.CANVAS_W, rrm.CANVAS_H), rrm.NAVY)
        badge = f"Step {k*2:02d} · {'PASS' if s_done else 'ZERO-RESET'}"
        canvas.paste(rrm._top_header(rrm.CANVAS_W, f"E14 · PushT 跨任务双流对比 ({suite_cn} · #{seed})", badge, rrm.TEAL if s_done else rrm.OCHRE), (0, 0))
        canvas.paste(p_l, (0, rrm.BODY_Y))
        canvas.paste(p_r, (604, rrm.BODY_Y))
        hud = rrm._telemetry_footer(
            rrm.CANVAS_W,
            "零重置覆盖率 cov(t)：早期融合(红) vs 双专家(青)",
            [("Early", ec[: ei + 1], rrm.BRICK_HI), ("PR-Dual", sc[: si + 1], rrm.TEAL_HI)],
            (0.0, 1.02),
            0.85,
            "达标 85%",
            f"早期 {ec[ei]*100:.1f}% (均{ov_e:.1f}%) | 双专家 {sc[si]*100:.1f}% (均{ov_s:.1f}%)",
            "减参 16% · 单局零重置 · ACT 69.5% vs 36.5% (p=7.4e-12)",
            (idx_pos + 1) / len(idxs),
            s_done,
            total_x=n_tot,
        )
        canvas.paste(hud, (0, rrm.HUD_Y))
        frames.append(canvas)
        if is_end:
            frames.extend([canvas] * 5)
    rrm._save_gif_and_mp4(frames, "rollout_e14_pusht_dualstream", fps=10, max_gif_frames=24)


def compose_e8d(npz_path: Path, json_path: Path) -> None:
    z = np.load(npz_path, allow_pickle=True)
    d = json.loads(json_path.read_text(encoding="utf-8"))
    seed = int(z["seed"])
    ok = bool(z["ok"])
    probes = int(z["probes"])
    av, fv = z["av_frames"], z["fv_frames"]
    g0s, g1s, hrels = z["g0s"].tolist(), z["g1s"].tolist(), z["hrels"].tolist()

    r1 = d["e8d_rgbd_1att"]["combined_60"]["rate"] * 100.0
    rd = d["e8d_rgbd_dual"]["combined_60"]["rate"] * 100.0
    n_tot = len(av)
    idxs = _sample_idx(n_tot, 42)
    frames = []
    for idx_pos, k in enumerate(idxs):
        is_end = idx_pos == len(idxs) - 1
        frac = k / max(n_tot - 1, 1)
        if frac < 0.25:
            stage_cn = "阶段1 · 桌面3D点云SVD + Arm0抓柄"
        elif frac < 0.55:
            stage_cn = "阶段2 · 空中木柄RGB-D追踪 + 翻转"
        elif frac < 0.80:
            stage_cn = f"阶段3 · 3D柄尾定位 + Arm1接力(#{probes})"
        else:
            stage_cn = "阶段4 · Arm0撤离 + Arm1举升" + (" [PASS]" if is_end and ok else "")

        im_l = _fit_panel(av[k])
        im_r = _fit_panel(fv[k])
        im_l = rrm._stamp_badge(
            im_l,
            ["agentview · 零特权 RGB-D", f"锤高 Δz={hrels[k]:+.2f}m · g0={g0s[k]*100:.1f}cm"],
            rrm.TEAL if (is_end and ok) else rrm.STEEL,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        im_r = rrm._stamp_badge(
            im_r,
            ["frontview · 空中木柄3D点云", f"Arm1 g1={g1s[k]*100:.1f}cm · 零训练权重"],
            rrm.TEAL if (is_end and ok) else rrm.STEEL,
            margin_scale=0.88,
            anchor="bottom_left",
        )
        p_l = rrm._panel_with_strip(im_l, f"agentview · {stage_cn}", dot_col=rrm.TEAL_HI, strip_h=44)
        p_r = rrm._panel_with_strip(im_r, f"frontview · 1-Att {r1:.1f}% / Dual {rd:.1f}%", dot_col=rrm.SKY, strip_h=44)
        canvas = Image.new("RGB", (rrm.CANVAS_W, rrm.CANVAS_H), rrm.NAVY)
        badge = f"#{seed} · {'ZERO-ORACLE PASS' if is_end and ok else '3D RGB-D SERVO'}"
        canvas.paste(rrm._top_header(rrm.CANVAS_W, "E8d · 双臂 14-DoF 零特权 3D RGB-D 闭环接力", badge, rrm.TEAL if (is_end and ok) else rrm.OCHRE), (0, 0))
        canvas.paste(p_l, (0, rrm.BODY_Y))
        canvas.paste(p_r, (604, rrm.BODY_Y))
        hud = rrm._telemetry_footer(
            rrm.CANVAS_W,
            "零特权 14-DoF 锤高 Δz(t) (无.sim / 零权重)",
            [("hammer_z", hrels[: k + 1], rrm.TEAL_HI)],
            (-0.05, 0.42),
            0.20,
            "接力走廊",
            stage_cn,
            f"60局: 1-Att {r1:.1f}% / Dual {rd:.1f}% (vs E8b 41.7%)",
            (idx_pos + 1) / len(idxs),
            is_end and ok,
            total_x=n_tot,
        )
        canvas.paste(hud, (0, rrm.HUD_Y))
        frames.append(canvas)
        if is_end:
            frames.extend([canvas] * 5)
    rrm._save_gif_and_mp4(frames, "rollout_e8d_twoarm_depth_servo", fps=10, max_gif_frames=24)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames-dir", type=Path, default=REPO_ROOT / "_video_frames")
    ap.add_argument("--which", choices=["e13", "e14", "e8d", "all"], default="all")
    args = ap.parse_args()
    if args.which in ("e8d", "all") and (args.frames_dir / "e8d_frames.npz").is_file():
        compose_e8d(args.frames_dir / "e8d_frames.npz", EV_DIR / "ext_e8d_twoarm_depth_servo.json")
    if args.which in ("e13", "all") and (args.frames_dir / "e13_frames.npz").is_file():
        compose_e13(args.frames_dir / "e13_frames.npz", EV_DIR / "ext_e13_sym_cmd_rgbd.json")
    if args.which in ("e14", "all") and (args.frames_dir / "e14_frames.npz").is_file():
        compose_e14(args.frames_dir / "e14_frames.npz", EV_DIR / "ext_e14_pusht_dualstream.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
