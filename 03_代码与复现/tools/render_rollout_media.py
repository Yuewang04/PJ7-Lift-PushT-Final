#!/usr/bin/env python3
"""Render 2x Retina HD closed-loop MuJoCo telemetry animations (MP4 + crisp dither-free GIF + PNG posters) & 1250px clean scenes."""
from __future__ import annotations

import argparse
import gc
import os
import subprocess
import sys
from collections import deque
from pathlib import Path

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

TOOLS_DIR = Path(__file__).resolve().parent
CODE_DIR = TOOLS_DIR.parent
REPO_ROOT = CODE_DIR.parent
sys.path.insert(0, str(CODE_DIR))
sys.path.insert(0, str(CODE_DIR / "reference_experiments"))

from pj7.config import (  # noqa: E402
    CHUNK_LEN,
    CKPT_LIFT_COORDCONV,
    CKPT_LIFT_V456,
    CKPT_PUSHT_V448,
    CKPT_PUSHT_VIS_BRAKE,
    COLOR_MAP,
)
from pj7.envs import get_proprio_state, lift_metrics, make_lift_env, make_pusht_env, pusht_metrics, set_cube_color, set_seed  # noqa: E402
from pj7.ext_envs import (  # noqa: E402
    corrected_p0_disambig,
    make_clutter_lift_env,
    make_shape_lift_env,
    red_connected_components,
)
from pj7.models import load_act_checkpoint, load_vis_pusht_net  # noqa: E402
from pj7.vision import CalStaticTrackerV3, dual_cam_6ch, dual_cam_coord_8ch  # noqa: E402

OUT_ROLLOUTS = REPO_ROOT / "assets" / "rollouts"
OUT_POSTERS = OUT_ROLLOUTS / "posters"
OUT_SCENES = REPO_ROOT / "assets" / "clean_scenes"
OUT_VIDEOS = REPO_ROOT / "02_Pre汇报" / "demo_videos"
for _d in (OUT_ROLLOUTS, OUT_POSTERS, OUT_SCENES, OUT_VIDEOS):
    _d.mkdir(parents=True, exist_ok=True)

SCALE = 2
CANVAS_W = 1200
CANVAS_H = 900
GIF_W = 880
GIF_H = 660
HDR_H = 68
BODY_Y = 68
BODY_H = 692
HUD_Y = 760
HUD_H = 140
GAP = 8
# Swiss Gallery · Warm Alabaster Editorial Palette
NAVY = (244, 241, 235)       # #F4F1EB Warm Alabaster (header & gallery gutter)
NAVY_SUB = (250, 249, 246)   # #FAF9F6 Porcelain (panel strip)
NAVY_DARK = (237, 233, 225)  # #EDE9E1 Warm Linen (telemetry footer)
NAVY_CARD = (255, 255, 255)  # #FFFFFF Pure Paper Card (sparkline & info cards)
BORDER = (216, 210, 199)     # #D8D2C7 Architectural 1px Hairline
TEAL = (42, 107, 92)         # #2A6B5C Deep Botanical Forest-Sage (PASS / Primary)
TEAL_HI = (42, 107, 92)      # #2A6B5C Forest-Sage (high contrast on light)
STEEL = (56, 86, 112)        # #385670 Muted Nordic Slate (RUN / Secondary)
SKY = (76, 102, 126)         # #4C667E Editorial Slate-Blue (readable on light)
BRICK = (180, 78, 66)        # #B44E42 Matte Terracotta (FAIL / Alert)
BRICK_HI = (180, 78, 66)     # #B44E42 Terracotta (high contrast on light)
OCHRE = (176, 124, 48)       # #B07C30 Burnished Antique Brass (Caution / Brake)
INK = (26, 27, 30)           # #1A1B1E Obsidian Editorial Ink
WHITE = (255, 255, 255)      # #FFFFFF Pure White (for solid dark/mineral pills)
MUTED = (112, 108, 100)      # #706C64 Warm Stone Gray
TRACK_BG = (224, 219, 209)   # #E0DBD1 Recessed progress bar track

_FONT_CACHE: dict[tuple[int, bool], ImageFont.FreeTypeFont] = {}


def _S(v: int | float) -> int:
    return int(round(v * SCALE))


def _font(size: int, bold: bool = False):
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    candidates = (
        ["C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/seguisb.ttf", "C:/Windows/Fonts/msyh.ttc"]
        if bold
        else ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/segoeui.ttf"]
    )
    for fp in candidates:
        if os.path.exists(fp):
            try:
                f = ImageFont.truetype(fp, size=size)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                pass
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def _fit_text(draw: ImageDraw.ImageDraw, text: str, max_w: int, start_sz: int, bold: bool = True, min_sz: int = 14):
    for sz in range(start_sz, min_sz - 1, -1):
        fnt = _font(sz, bold=bold)
        bb = draw.textbbox((0, 0), text, font=fnt)
        if bb[2] - bb[0] <= max_w:
            return fnt, bb[2] - bb[0], bb[3] - bb[1]
    fnt = _font(min_sz, bold=bold)
    bb = draw.textbbox((0, 0), text, font=fnt)
    return fnt, bb[2] - bb[0], bb[3] - bb[1]


def _render_cam(env, cam_name: str, w: int = 960, h: int = 960) -> np.ndarray:
    img = env.sim.render(width=w, height=h, camera_name=cam_name)
    return np.asarray(img[::-1], dtype=np.uint8).copy()


def _render_cam_wide(
    env,
    cam_name: str,
    target_w: int,
    target_h: int,
    render_h: int = 640,
    fovy_override: float | None = None,
    pos_delta: tuple[float, float, float] | None = None,
    y_crop: tuple[float, float] = (0.0, 1.0),
) -> Image.Image:
    """Render MuJoCo camera directly at exact target aspect ratio (zero top/bottom vertical slicing)."""
    cid = env.sim.model.camera_name2id(cam_name)
    orig_fovy = float(env.sim.model.cam_fovy[cid])
    orig_pos = env.sim.model.cam_pos[cid].copy()
    try:
        if fovy_override is not None:
            env.sim.model.cam_fovy[cid] = float(fovy_override)
        if pos_delta is not None:
            env.sim.model.cam_pos[cid] = orig_pos + np.asarray(pos_delta, dtype=np.float64)
        if fovy_override is not None or pos_delta is not None:
            env.sim.forward()
        y0, y1 = y_crop
        eff_h = max(1, int(round(render_h / max(0.2, y1 - y0))))
        eff_w = max(64, int(round(render_h * (target_w / max(1, target_h)))))
        raw = _render_cam(env, cam_name, eff_w, eff_h)
    finally:
        if fovy_override is not None:
            env.sim.model.cam_fovy[cid] = orig_fovy
        if pos_delta is not None:
            env.sim.model.cam_pos[cid] = orig_pos
        if fovy_override is not None or pos_delta is not None:
            env.sim.forward()
    im = Image.fromarray(raw)
    if y_crop != (0.0, 1.0):
        im = im.crop((0, int(eff_h * y0), eff_w, int(eff_h * y1)))
    return im.resize((target_w, target_h), Image.Resampling.LANCZOS)


def _crop_to_aspect(im: Image.Image, target_w: int, target_h: int, box_frac=(0.06, 0.10, 0.94, 0.92)) -> Image.Image:
    w, h = im.size
    crop = im.crop((int(w * box_frac[0]), int(h * box_frac[1]), int(w * box_frac[2]), int(h * box_frac[3])))
    cw, ch = crop.size
    cur_r = cw / ch
    tgt_r = target_w / target_h
    if cur_r > tgt_r:
        new_w = int(ch * tgt_r)
        dx = (cw - new_w) // 2
        crop = crop.crop((dx, 0, dx + new_w, ch))
    elif cur_r < tgt_r:
        new_h = int(cw / tgt_r)
        dy = (ch - new_h) // 2
        crop = crop.crop((0, dy, cw, dy + new_h))
    return crop.resize((target_w, target_h), Image.Resampling.LANCZOS)


def _project_points(env, cam_name: str, pts_world: np.ndarray, w: int, h: int) -> np.ndarray:
    cid = env.sim.model.camera_name2id(cam_name)
    cpos = np.asarray(env.sim.data.cam_xpos[cid], dtype=np.float64)
    cmat = np.asarray(env.sim.data.cam_xmat[cid], dtype=np.float64).reshape(3, 3)
    fovy = float(env.sim.model.cam_fovy[cid])
    f = h / (2.0 * np.tan(np.deg2rad(fovy) / 2.0))
    uvs = []
    for p in pts_world:
        pc = cmat.T @ (np.asarray(p, dtype=np.float64) - cpos)
        d = max(-pc[2], 1e-4)
        u = w / 2.0 + f * pc[0] / d
        v = h / 2.0 - f * pc[1] / d
        uvs.append((u, v))
    return np.asarray(uvs, dtype=np.float64)


def _draw_dashed_poly(draw: ImageDraw.ImageDraw, pts: list[tuple[float, float]], color, width: int = 6, dash: int = 14):
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        dist = float(np.hypot(x1 - x0, y1 - y0))
        if dist < 1:
            continue
        steps = max(1, int(dist // dash))
        for k in range(0, steps, 2):
            t0 = k / steps
            t1 = min(1.0, (k + 1) / steps)
            draw.line([(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0), (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)], fill=color, width=width)


def _overlay_pusht_target(im_rgb: np.ndarray, env, cam_name: str = "agentview") -> Image.Image:
    h, w = im_rgb.shape[:2]
    cx, cy, cz = 0.12, 0.0, 0.812
    poly_local = np.array([
        [-0.075, -0.014, 0.0],
        [+0.075, -0.014, 0.0],
        [+0.075, +0.014, 0.0],
        [+0.014, +0.014, 0.0],
        [+0.014, +0.110, 0.0],
        [-0.014, +0.110, 0.0],
        [-0.014, +0.014, 0.0],
        [-0.075, +0.014, 0.0],
    ])
    uv = _project_points(env, cam_name, poly_local + np.array([cx, cy, cz]), w, h)
    pil = Image.fromarray(im_rgb).convert("RGBA")
    ov = Image.new("RGBA", pil.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)
    poly = [(float(u), float(v)) for u, v in uv]
    draw.polygon(poly, fill=(42, 107, 92, 38))
    _draw_dashed_poly(draw, poly, (42, 107, 92, 235), width=max(4, w // 140), dash=max(10, w // 64))
    return Image.alpha_composite(pil, ov).convert("RGB")


_PUSHT_POLY_LOCAL = np.array([
    [-0.075, -0.014, 0.0],
    [+0.075, -0.014, 0.0],
    [+0.075, +0.014, 0.0],
    [+0.014, +0.014, 0.0],
    [+0.014, +0.110, 0.0],
    [-0.014, +0.110, 0.0],
    [-0.014, +0.014, 0.0],
    [-0.075, +0.014, 0.0],
], dtype=np.float64)


def _stamp_badge(
    im: Image.Image,
    lines: list[str],
    bg_col: tuple[int, int, int],
    margin_scale: float = 1.0,
    compact: bool = False,
    anchor: str = "top_left",
) -> Image.Image:
    out = im.copy()
    d = ImageDraw.Draw(out)
    w, h = out.size
    if compact:
        sz1 = max(17, min(21, int(round(h * 0.066 * margin_scale))))
        sz2 = max(14, min(18, int(round(h * 0.052 * margin_scale))))
        max_tw = int(w * 0.62)
        pad_x = 11
        pad_y = 7
    else:
        sz1 = max(20, min(27, int(round(w * 0.044 * margin_scale))))
        sz2 = max(16, min(21, int(round(w * 0.035 * margin_scale))))
        max_tw = int(w * 0.86)
        pad_x = max(13, w // 36)
        pad_y = max(8, w // 56)
    # Frosted Warm-Porcelain Editorial Badge with mineral left accent bar
    accent = bg_col
    if (accent[0] + accent[1] + accent[2]) > 580:
        accent = STEEL
    stripe_w = 5 if compact else 6
    stripe_gap = 9 if compact else 11
    boxes = []
    max_w_used = 0
    for li, txt in enumerate(lines):
        fnt, _, _ = _fit_text(d, txt, max_w=max_tw - 2 * pad_x - stripe_w - stripe_gap, start_sz=sz1 if li == 0 else sz2, bold=True, min_sz=13)
        bb = d.textbbox((0, 0), txt, font=fnt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        boxes.append((txt, fnt, th, bb[0], bb[1]))
        max_w_used = max(max_w_used, tw)
    line_gap = max(5, pad_y - 1)
    tot_h = 2 * pad_y + sum(b[2] for b in boxes) + line_gap * max(0, len(boxes) - 1)
    m_edge = 8 if compact else max(10, w // 42)
    bx0 = m_edge
    if anchor == "bottom_left":
        by1 = h - m_edge
        by0 = max(m_edge, by1 - tot_h)
    else:
        by0 = m_edge
        by1 = by0 + tot_h
    bx1 = min(w - m_edge, bx0 + max_w_used + 2 * pad_x + stripe_w + stripe_gap)
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    do = ImageDraw.Draw(ov)
    rad = 9 if compact else max(9, w // 44)
    do.rounded_rectangle([bx0, by0, bx1, by1], radius=rad, fill=(252, 251, 248, 240), outline=(210, 204, 193, 235), width=1)
    sx0 = bx0 + max(7, pad_x - 3)
    do.rounded_rectangle([sx0, by0 + 7, sx0 + stripe_w, by1 - 7], radius=2, fill=(accent[0], accent[1], accent[2], 245))
    out = Image.alpha_composite(out.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(out)
    yy = by0 + pad_y
    tx_start = sx0 + stripe_w + stripe_gap
    for li, (txt, fnt, th, x_off, y_off) in enumerate(boxes):
        d.text((tx_start - x_off, yy - y_off), txt, fill=INK if li == 0 else (92, 88, 82), font=fnt)
        yy += th + line_gap
    return out


def _render_pusht_xray_topdown(
    env,
    cov: float,
    dist: float,
    ang: float,
    hold: int,
    braked: bool = False,
    fail_tag: bool = False,
    w: int = 760,
    h: int = 760,
    target_w: int | None = None,
    target_h: int | None = None,
    box_frac: tuple[float, float, float, float] | None = None,
) -> Image.Image:
    """4x zoomed birdview with translucent ghost Panda arm + target T-slot + live orange T-block CAD outline + alignment vector."""
    bid = env.sim.model.camera_name2id("birdview")
    orig_pos = env.sim.model.cam_pos[bid].copy()
    orig_fovy = float(env.sim.model.cam_fovy[bid])
    arm_gids = [
        i for i in range(env.sim.model.ngeom)
        if ("robot0" in (env.sim.model.geom_id2name(i) or "") or "gripper0" in (env.sim.model.geom_id2name(i) or ""))
    ]
    orig_geom_rgba = {i: env.sim.model.geom_rgba[i].copy() for i in arm_gids}
    mat_ids = sorted({int(env.sim.model.geom_matid[i]) for i in arm_gids if int(env.sim.model.geom_matid[i]) >= 0})
    orig_mat_rgba = {m: env.sim.model.mat_rgba[m].copy() for m in mat_ids}
    try:
        env.sim.model.cam_pos[bid] = np.array([0.075, 0.0, 1.56], dtype=np.float64)
        env.sim.model.cam_fovy[bid] = 36.0
        for i in arm_gids:
            env.sim.model.geom_rgba[i, 3] = 0.16
        for m in mat_ids:
            env.sim.model.mat_rgba[m, 3] = 0.16
        env.sim.forward()
        rw = int(round(h * (target_w / target_h))) if (target_w and target_h) else w
        rgb = _render_cam(env, "birdview", rw, h)

        # Project Target T-slot + 2.5cm circle + Actual T-block outline + center alignment vector
        cx, cy, cz = 0.12, 0.0, 0.812
        uv_tgt = _project_points(env, "birdview", _PUSHT_POLY_LOCAL + np.array([cx, cy, cz]), rw, h)
        thetas = np.linspace(0.0, 2.0 * np.pi, 37)
        ring_pts = np.stack([cx + 0.025 * np.cos(thetas), cy + 0.025 * np.sin(thetas), np.full_like(thetas, cz)], axis=-1)
        uv_ring = _project_points(env, "birdview", ring_pts, rw, h)

        p = np.asarray(env.sim.data.body_xpos[env.cube_body_id], dtype=np.float64)
        q = np.asarray(env.sim.data.body_xquat[env.cube_body_id], dtype=np.float64)  # MuJoCo wxyz
        yaw = float(np.arctan2(2.0 * (q[0] * q[3] + q[1] * q[2]), 1.0 - 2.0 * (q[2] ** 2 + q[3] ** 2)))
        c_y, s_y = np.cos(yaw), np.sin(yaw)
        R = np.array([[c_y, -s_y, 0.0], [s_y, c_y, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
        blk_world = (_PUSHT_POLY_LOCAL @ R.T) + np.array([p[0], p[1], cz + 0.012])
        uv_blk = _project_points(env, "birdview", blk_world, rw, h)
        uv_ctr = _project_points(env, "birdview", np.array([[cx, cy, cz + 0.015], [p[0], p[1], cz + 0.015]]), rw, h)
    finally:
        env.sim.model.cam_pos[bid] = orig_pos
        env.sim.model.cam_fovy[bid] = orig_fovy
        for i, v in orig_geom_rgba.items():
            env.sim.model.geom_rgba[i] = v
        for m, v in orig_mat_rgba.items():
            env.sim.model.mat_rgba[m] = v
        env.sim.forward()

    pil = Image.fromarray(rgb).convert("RGBA")
    ov = Image.new("RGBA", pil.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    poly_tgt = [(float(u), float(v)) for u, v in uv_tgt]
    draw.polygon(poly_tgt, fill=(42, 107, 92, 46))
    _draw_dashed_poly(draw, poly_tgt, (42, 107, 92, 245), width=max(5, h // 150), dash=max(10, h // 56))
    ring_xy = [(float(u), float(v)) for u, v in uv_ring]
    _draw_dashed_poly(draw, ring_xy, (42, 107, 92, 175), width=max(3, h // 240), dash=max(7, h // 80))

    poly_blk = [(float(u), float(v)) for u, v in uv_blk]
    draw.polygon(poly_blk, outline=(198, 104, 48, 255), width=max(5, h // 155))

    aligned = (cov >= 0.85) and (dist <= 0.025) and (ang <= 0.25)
    t_u, t_v = float(uv_ctr[0, 0]), float(uv_ctr[0, 1])
    b_u, b_v = float(uv_ctr[1, 0]), float(uv_ctr[1, 1])
    vec_col = (42, 107, 92, 255) if aligned else (180, 78, 66, 255)
    draw.line([(b_u, b_v), (t_u, t_v)], fill=vec_col, width=max(4, h // 200))
    r_dot = max(6, h // 96)
    draw.ellipse([t_u - r_dot, t_v - r_dot, t_u + r_dot, t_v + r_dot], fill=(42, 107, 92, 255), outline=(255, 255, 255, 255), width=2)
    draw.ellipse([b_u - r_dot, b_v - r_dot, b_u + r_dot, b_v + r_dot], fill=(198, 104, 48, 255) if aligned else (180, 78, 66, 255), outline=(255, 255, 255, 255), width=2)

    out = Image.alpha_composite(pil, ov).convert("RGB")
    if target_w is not None and target_h is not None:
        out = out.resize((target_w, target_h), Image.Resampling.LANCZOS)
    ang_deg = float(np.degrees(ang))
    if hold >= 10:
        lines = [f"[达标] 已到位锁稳 · {cov*100:.1f}%", f"Δd={dist*100:.1f}cm(≤2.5) · Δθ={ang_deg:.1f}°"]
        bg = TEAL
    elif fail_tag:
        lines = [f"[失败] 撞偏出界 · {cov*100:.1f}%", f"Δd={dist*100:.1f}cm · 跌出85%达标线"]
        bg = BRICK
    elif braked:
        lines = [f"[刹车] 脉冲抬离 · {cov*100:.1f}%", f"Δd={dist*100:.1f}cm · Δθ={ang_deg:.1f}°"]
        bg = OCHRE
    elif aligned:
        lines = [f"[保持] {hold}/10 达标 · {cov*100:.1f}%", f"Δd={dist*100:.1f}cm · Δθ={ang_deg:.1f}°"]
        bg = TEAL
    else:
        lines = [f"推对齐中 · {cov*100:.1f}%", f"Δd={dist*100:.1f}cm · Δθ={ang_deg:.1f}°"]
        bg = STEEL
    return _stamp_badge(out, lines, bg, margin_scale=0.90)


def _fit_frontview(env, states, target_w: int, target_h: int, z0: float, base_delta=(-0.22, 0.0, 0.12)):
    """Tightest frontview FOV keeping every robot link (over all given states) and the tabletop cube inside the panel."""
    cid = env.sim.model.camera_name2id("frontview")
    orig_fovy = float(env.sim.model.cam_fovy[cid])
    orig_pos = env.sim.model.cam_pos[cid].copy()
    bids = [i for i in range(env.sim.model.nbody) if (env.sim.model.body_id2name(i) or "").startswith(("robot0_", "gripper0_"))]
    pts = []
    for s in states:
        env.sim.set_state_from_flattened(s)
        env.sim.forward()
        xyz = np.asarray(env.sim.data.body_xpos[bids], dtype=np.float64)
        top = xyz[int(np.argmax(xyz[:, 2]))].copy()
        top[2] += 0.08  # link mesh radius above its body frame
        cube = np.asarray(env.sim.data.body_xpos[env.cube_body_id], dtype=np.float64).copy()
        cube[2] = float(z0) - 0.03
        pts += [top, cube]
    pts = np.asarray(pts)
    best = 56.0
    try:
        env.sim.model.cam_pos[cid] = orig_pos + np.asarray(base_delta, dtype=np.float64)
        for fovy in np.arange(28.0, 64.0, 1.0):
            env.sim.model.cam_fovy[cid] = float(fovy)
            env.sim.forward()
            v = _project_points(env, "frontview", pts, target_w, target_h)[:, 1] / target_h
            if v.min() >= 0.05 and v.max() <= 0.95:
                best = float(fovy)
                break
    finally:
        env.sim.model.cam_fovy[cid] = orig_fovy
        env.sim.model.cam_pos[cid] = orig_pos
        env.sim.forward()
    print(f"[FIT] frontview fovy={best:.0f} for {target_w}x{target_h} over {len(states)} states")
    return best, tuple(base_delta)


def _render_lift_with_height_hud(
    env,
    z0: float,
    lift_m: float,
    hold: int,
    target_w: int,
    target_h: int,
    fail_tag: bool = False,
    cam_name: str = "frontview",
    box_frac: tuple[float, float, float, float] | None = None,
    render_sz: int = 720,
    reticle_3d: np.ndarray | None = None,
    reticle_good: bool = True,
    badge_extra: str | None = None,
    fovy_override: float | None = None,
    compact_badge: bool | None = None,
    pos_delta: tuple[float, float, float] | None = None,
    badge_anchor: str = "top_left",
) -> Image.Image:
    """Render side/front Lift view at exact panel aspect (zero vertical slicing) with clamped +10cm label and non-occluding badge."""
    if compact_badge is None:
        compact_badge = (target_h <= 340)
    cid = env.sim.model.camera_name2id(cam_name)
    orig_fovy = float(env.sim.model.cam_fovy[cid])
    orig_pos = env.sim.model.cam_pos[cid].copy()
    # Slightly wider FOV keeps both tabletop cube and +21cm lifted gripper centered with generous headroom
    use_fovy = fovy_override if fovy_override is not None else (50.0 if target_h <= 340 else 47.0)
    rh = render_sz
    rw = max(128, int(round(rh * (target_w / max(1, target_h)))))
    try:
        env.sim.model.cam_fovy[cid] = float(use_fovy)
        if pos_delta is not None:
            env.sim.model.cam_pos[cid] = orig_pos + np.asarray(pos_delta, dtype=np.float64)
        env.sim.forward()
        rgb = _render_cam(env, cam_name, rw, rh)
        cpos_cube = np.asarray(env.sim.data.body_xpos[env.cube_body_id], dtype=np.float64)
        cx, cy = float(cpos_cube[0]), float(cpos_cube[1])
        z_goal = float(z0) + 0.10
        z_now = float(z0) + max(0.0, float(lift_m))
        pts3d = np.array([
            [cx, cy - 0.12, z_goal],
            [cx, cy + 0.12, z_goal],
            [cx, cy, float(z0)],
            [cx, cy, z_now],
        ], dtype=np.float64)
        uv = _project_points(env, cam_name, pts3d, rw, rh)
        ruv = None
        if reticle_3d is not None:
            ruv = _project_points(env, cam_name, np.asarray(reticle_3d, dtype=np.float64).reshape(1, 3), rw, rh)[0]
    finally:
        env.sim.model.cam_fovy[cid] = orig_fovy
        if pos_delta is not None:
            env.sim.model.cam_pos[cid] = orig_pos
        env.sim.forward()

    pil = Image.fromarray(rgb).convert("RGBA")
    ov = Image.new("RGBA", pil.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    _draw_dashed_poly(draw, [(float(uv[0, 0]), float(uv[0, 1])), (float(uv[1, 0]), float(uv[1, 1]))], (42, 107, 92, 230), width=max(4, rh // 180), dash=max(8, rh // 60))
    g_col = (42, 107, 92, 255) if lift_m >= 0.10 else ((176, 124, 48, 245) if lift_m >= 0.02 else (180, 78, 66, 245))
    bx, by = float(uv[2, 0]), float(uv[2, 1])
    tx, ty = float(uv[3, 0]), float(uv[3, 1])
    # Draw height caliper beside cube so colored target cube stays 100% unobstructed
    off_x = max(30.0, rh * 0.11)
    vx = min(float(rw - 24), max(bx, tx) + off_x)
    lw_cal = max(4, rh // 160)
    if abs(ty - by) >= 4:
        draw.line([(vx, by), (vx, ty)], fill=g_col, width=lw_cal)
        draw.line([(bx + 10, by), (vx + 4, by)], fill=(120, 115, 108, 210), width=max(2, lw_cal - 1))
        draw.line([(tx + 10, ty), (vx + 4, ty)], fill=g_col, width=max(2, lw_cal - 1))
    r_dot = max(4, rh // 135)
    draw.ellipse([vx - r_dot, by - r_dot, vx + r_dot, by + r_dot], fill=(252, 251, 248, 245), outline=g_col, width=2)
    draw.ellipse([vx - r_dot, ty - r_dot, vx + r_dot, ty + r_dot], fill=g_col, outline=(255, 255, 255, 245), width=2)

    # Strictly clamp +10cm label inside panel horizontal bounds so it NEVER clips at right edge!
    lfnt = _font(max(22, int(round(rh * (0.044 if compact_badge else 0.036)))), True)
    bb_l = draw.textbbox((0, 0), "+10cm线", font=lfnt)
    tw_l, th_l = bb_l[2] - bb_l[0], bb_l[3] - bb_l[1]
    lx = float(max(uv[0, 0], uv[1, 0])) + 8
    lx = max(12.0, min(lx, float(rw - tw_l - 18)))
    ly = float(uv[1, 1]) - th_l // 2 - 2
    ly = max(12.0, min(ly, float(rh - th_l - 14)))
    draw.rounded_rectangle([lx - 8, ly - 5, lx + tw_l + 9, ly + th_l + 7], radius=7, fill=(252, 251, 248, 240), outline=(42, 107, 92, 220), width=2)
    draw.text((lx - bb_l[0], ly - bb_l[1]), "+10cm线", fill=(32, 88, 75, 255), font=lfnt)

    if ruv is not None:
        rx, ry = float(ruv[0]), float(ruv[1])
        rcol = (42, 107, 92, 255) if reticle_good else (180, 78, 66, 255)
        rr = max(20, rh // 28)
        draw.ellipse([rx - rr, ry - rr, rx + rr, ry + rr], outline=(255, 255, 255, 255), width=max(5, rh // 125))
        draw.ellipse([rx - rr, ry - rr, rx + rr, ry + rr], outline=rcol, width=max(3, rh // 190))
        cr = rr + max(8, rh // 90)
        draw.line([(rx - cr, ry), (rx + cr, ry)], fill=rcol, width=max(3, rh // 190))
        draw.line([(rx, ry - cr), (rx, ry + cr)], fill=rcol, width=max(3, rh // 190))

    comp = Image.alpha_composite(pil, ov).convert("RGB")
    out = comp.resize((target_w, target_h), Image.Resampling.LANCZOS)

    if compact_badge:
        if hold >= 10:
            lines = [f"[达标] +{lift_m*100:.0f}cm (10/10)"]
            bg = TEAL
        elif fail_tag:
            lines = [f"[失败] 抓空 {lift_m*100:+.0f}cm"]
            bg = BRICK
        elif lift_m >= 0.10:
            lines = [f"[保持] {hold}/10 (+{lift_m*100:.0f}cm)"]
            bg = TEAL
        else:
            lines = [f"Δz={lift_m*100:+.1f}cm"]
            bg = STEEL
    else:
        if hold >= 10:
            lines = [f"[达标] 已举起 +{lift_m*100:.0f}cm ({hold}/10)"]
            bg = TEAL
        elif fail_tag:
            lines = [f"[失败] 抓空 Δz={lift_m*100:+.0f}cm"]
            bg = BRICK
        elif lift_m >= 0.10:
            lines = [f"[保持] {hold}/10 (+{lift_m*100:.0f}cm)"]
            bg = TEAL
        else:
            lines = [f"Δz = {lift_m*100:+.1f}cm"]
            bg = STEEL
    if badge_extra:
        lines.append(badge_extra)
        if fail_tag:
            bg = BRICK
    return _stamp_badge(out, lines, bg, margin_scale=0.92, compact=compact_badge, anchor=badge_anchor)


def _top_header(w: int, title: str, status_txt: str, status_bg=STEEL) -> Image.Image:
    h = HDR_H
    bar = Image.new("RGB", (w, h), NAVY)
    d = ImageDraw.Draw(bar)
    pfnt, ptw, pth = _fit_text(d, status_txt, max_w=280, start_sz=25, bold=True, min_sz=18)
    pw = ptw + 32
    px0 = w - pw - 18
    pill_h = pth + 16
    py0 = (h - pill_h) // 2
    d.rounded_rectangle([px0, py0, w - 18, py0 + pill_h], radius=pill_h // 2, fill=status_bg)
    pbb = d.textbbox((0, 0), status_txt, font=pfnt)
    d.text((px0 + 16 - pbb[0], py0 + (pill_h - (pbb[3] - pbb[1])) // 2 - pbb[1]), status_txt, fill=WHITE, font=pfnt)

    avail_w = px0 - 38
    tfnt, ttw, tth = _fit_text(d, title, max_w=avail_w, start_sz=31, bold=True, min_sz=21)
    assert 20 + ttw + 14 <= px0, f"Header overlap: {20 + ttw} vs {px0}"
    tbb = d.textbbox((0, 0), title, font=tfnt)
    d.text((22 - tbb[0], (h - (tbb[3] - tbb[1])) // 2 - tbb[1]), title, fill=INK, font=tfnt)
    d.line([(0, h - 1), (w, h - 1)], fill=BORDER, width=1)
    return bar


def _panel_with_strip(img: Image.Image, strip_txt: str, strip_bg=NAVY_SUB, dot_col=None, strip_h: int = 44) -> Image.Image:
    sh = strip_h
    w, ih = img.size
    out = Image.new("RGB", (w, sh + ih), strip_bg)
    out.paste(img, (0, sh))
    d = ImageDraw.Draw(out)
    x_text = 16
    if dot_col is not None:
        r = 5
        d.ellipse([16, sh // 2 - r, 16 + 2 * r, sh // 2 + r], fill=dot_col)
        x_text = 16 + 2 * r + 10
    start_sz = 24 if sh >= 44 else (22 if sh >= 40 else 20)
    fnt, _, _ = _fit_text(d, strip_txt, max_w=w - x_text - 12, start_sz=start_sz, bold=True, min_sz=15)
    bb = d.textbbox((0, 0), strip_txt, font=fnt)
    d.text((x_text - bb[0], (sh - (bb[3] - bb[1])) // 2 - bb[1]), strip_txt, fill=INK, font=fnt)
    d.line([(0, sh - 1), (w, sh - 1)], fill=BORDER, width=1)
    return out


def _telemetry_footer(
    w: int,
    spark_title: str,
    series: list[tuple[str, list[float], tuple[int, int, int]]],
    y_range: tuple[float, float],
    goal_y: float | None,
    goal_lbl: str,
    metric_line1: str,
    metric_line2: str,
    progress: float,
    ok: bool,
    fail: bool = False,
    total_x: int | None = None,
) -> Image.Image:
    """140px 4:3 HD Swiss-Gallery Warm Alabaster telemetry dashboard."""
    h = HUD_H
    bar = Image.new("RGB", (w, h), NAVY_DARK)
    d = ImageDraw.Draw(bar)
    d.line([(0, 0), (w, 0)], fill=BORDER, width=1)

    split_x = int(w * 0.58)
    sx0, sy0, sx1, sy1 = 16, 12, split_x - 14, h - 12
    d.rounded_rectangle([sx0, sy0, sx1, sy1], radius=10, fill=NAVY_CARD, outline=BORDER, width=1)
    goal_reserve = 165 if goal_lbl else 16
    sfnt, _, _ = _fit_text(d, spark_title, max_w=(sx1 - sx0 - goal_reserve - 16), start_sz=22, bold=True, min_sz=13)
    d.text((sx0 + 14, sy0 + 7), spark_title, fill=INK, font=sfnt)
    if goal_lbl:
        gfnt, gtw, _ = _fit_text(d, goal_lbl, max_w=160, start_sz=20, bold=True, min_sz=15)
        d.text((sx1 - gtw - 14, sy0 + 8), goal_lbl, fill=TEAL, font=gfnt)

    px0, py0, px1, py1 = sx0 + 18, sy0 + 44, sx1 - 18, sy1 - 14
    ylo, yhi = y_range
    y_span = max(yhi - ylo, 1e-6)
    ylo_p = ylo - 0.08 * y_span
    yhi_p = yhi + 0.06 * y_span

    def _y(val: float) -> float:
        frac = (val - ylo_p) / max(yhi_p - ylo_p, 1e-6)
        return py1 - max(0.0, min(1.0, frac)) * (py1 - py0)

    if goal_y is not None:
        gy = _y(goal_y)
        for dx in range(px0, px1, 16):
            d.line([(dx, gy), (min(px1, dx + 9), gy)], fill=(124, 168, 156), width=2)

    n_max = max([len(vals) for _, vals, _ in series] + [2])
    denom_x = max(1, (total_x - 1) if total_x else (n_max - 1))
    for _, vals, col in series:
        if len(vals) == 1:
            xx, yy = px0, _y(vals[0])
            d.ellipse([xx - 5, yy - 5, xx + 5, yy + 5], fill=col)
        elif len(vals) >= 2:
            pts = [(px0 + (k / max(1, denom_x)) * (px1 - px0), _y(v)) for k, v in enumerate(vals)]
            d.line(pts, fill=col, width=3)
            lx, ly = pts[-1]
            d.ellipse([lx - 5, ly - 5, lx + 5, ly + 5], fill=col, outline=WHITE, width=2)

    rx0, rx1 = split_x + 10, w - 20
    rmax = rx1 - rx0
    f1, _, _ = _fit_text(d, metric_line1, max_w=rmax, start_sz=25, bold=True, min_sz=13)
    f2, _, _ = _fit_text(d, metric_line2, max_w=rmax, start_sz=20, bold=True, min_sz=11)
    d.text((rx0, 13), metric_line1, fill=INK, font=f1)
    m2_col = TEAL if ok else (BRICK if fail else STEEL)
    d.text((rx0, 50), metric_line2, fill=m2_col, font=f2)

    pby0, pby1 = 96, 114
    d.rounded_rectangle([rx0, pby0, rx1, pby1], radius=9, fill=TRACK_BG, outline=BORDER, width=1)
    pw = int((rx1 - rx0 - 2) * max(0.0, min(1.0, progress)))
    pfill = TEAL if ok else (BRICK if fail else STEEL)
    if pw >= 10:
        d.rounded_rectangle([rx0 + 1, pby0 + 1, rx0 + 1 + pw, pby1 - 1], radius=8, fill=pfill)
    return bar


def _save_gif_and_mp4(
    frames: list[Image.Image],
    stem: str,
    fps: int = 12,
    hold_end_ms: int = 1400,
    gif_width: int = GIF_W,
    max_gif_frames: int = 26,
    max_gif_mb: float = 2.85,
):
    """Export unified 1200x900 4:3 lossless poster + H.264 MP4 and uniform 880x660 crisp GIF (<=2.85 MB for reliable GitHub rendering)."""
    assert frames, f"No frames to save for {stem}"
    fw, fh = frames[0].size
    assert (fw, fh) == (CANVAS_W, CANVAS_H), f"{stem}: expected {CANVAS_W}x{CANVAS_H}, got {fw}x{fh}"

    poster_path = OUT_POSTERS / f"{stem}.png"
    frames[-1].save(str(poster_path), optimize=True)

    # Uniformly cap GIF frames so every GIF is fast-loading & never drops on GitHub CDN
    gif_src = frames
    if len(gif_src) > max_gif_frames:
        pick = sorted(set(int(round(i * (len(gif_src) - 1) / (max_gif_frames - 1))) for i in range(max_gif_frames)))
        gif_src = [gif_src[i] for i in pick]

    gh = GIF_H if gif_width == GIF_W else int(round(fh * (gif_width / fw)))
    gif_path = OUT_ROLLOUTS / f"{stem}.gif"

    def _encode_gif(src_list: list[Image.Image], n_colors: int, gif_fps: float) -> int:
        imgs = [f.resize((gif_width, gh), Image.Resampling.LANCZOS) for f in src_list]
        p_frames = [f.quantize(colors=n_colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE) for f in imgs]
        frame_ms = max(60, int(round(1000.0 / gif_fps)))
        durations = [frame_ms] * max(0, len(p_frames) - 1) + [hold_end_ms]
        p_frames[0].save(
            str(gif_path),
            save_all=True,
            append_images=p_frames[1:],
            duration=durations,
            loop=0,
            optimize=True,
        )
        return gif_path.stat().st_size

    gif_fps = max(8.0, min(12.0, fps * (len(gif_src) / max(1, len(frames)))))
    sz_bytes = _encode_gif(gif_src, 192, gif_fps)
    if sz_bytes > max_gif_mb * 1024 * 1024:
        sz_bytes = _encode_gif(gif_src, 128, gif_fps)
    if sz_bytes > max_gif_mb * 1024 * 1024 and len(gif_src) > 20:
        pick2 = sorted(set(int(round(i * (len(gif_src) - 1) / 19)) for i in range(20)))
        gif_src2 = [gif_src[i] for i in pick2]
        sz_bytes = _encode_gif(gif_src2, 128, max(8.0, gif_fps * 0.85))
    if sz_bytes > max_gif_mb * 1024 * 1024:
        sz_bytes = _encode_gif(gif_src[:20] if len(gif_src) > 20 else gif_src, 96, max(8.0, gif_fps * 0.85))

    try:
        import cv2

        mp4_path = OUT_VIDEOS / f"{stem}.mp4"
        vw = None
        for codec in ("avc1", "mp4v"):
            cand = cv2.VideoWriter(str(mp4_path), cv2.VideoWriter_fourcc(*codec), float(fps), (fw, fh))
            if cand.isOpened():
                vw = cand
                break
        if vw is not None:
            hold_n = max(1, int(round(fps * (hold_end_ms / 1000.0))))
            for f in frames + [frames[-1]] * (hold_n - 1):
                vw.write(np.asarray(f.convert("RGB"))[:, :, ::-1])
            vw.release()
    except Exception:
        pass
    print(f"[MEDIA-HD] {stem}: MP4 {fw}x{fh} | GIF {gif_width}x{gh} ({sz_bytes / 1024:.1f} KB, {len(gif_src)}/{len(frames)} frames)", flush=True)


def _sample_indices(n: int, stride: int = 2) -> list[int]:
    idxs = list(range(0, n, stride))
    if (n - 1) not in idxs:
        idxs.append(n - 1)
    return idxs


def _te_eval_action(te_buf, t: int, model, norm, obs, dev) -> np.ndarray:
    img = dual_cam_coord_8ch(obs)
    st = (get_proprio_state(obs) - norm["state_mean"]) / norm["state_std"]
    with torch.no_grad():
        pred, _ = model(
            torch.from_numpy(img).float().unsqueeze(0).to(dev),
            torch.from_numpy(st).float().unsqueeze(0).to(dev),
            training=False,
        )
    ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
    te_buf.append((t, ch))
    acts_k, ws_k = [], []
    for st_t, c in te_buf:
        idx = t - st_t
        if 0 <= idx < CHUNK_LEN:
            acts_k.append(c[idx])
            ws_k.append(np.exp(-0.025 * idx))
    ws = np.asarray(ws_k, dtype=np.float32)
    ws /= ws.sum()
    return np.clip((np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0), -1.0, 1.0)


# ==================== 1. E1 LIFT TRIPLE-VIEW + 1250x1000 SCENES ====================
def render_lift_and_scenes(dev: torch.device):
    model, norm, _ = load_act_checkpoint(CKPT_LIFT_V456, dev)
    env = make_lift_env(dual_cam=True)
    set_seed(env, 9000)
    obs = env.reset()
    tracker = CalStaticTrackerV3()
    z0 = float(np.asarray(obs["cube_pos"])[2])
    hold = 0
    recs = []
    for t in range(100):
        lift_now = float(np.asarray(obs["cube_pos"])[2] - z0)
        grip = float(np.sum(np.abs(obs["robot0_gripper_qpos"])))
        recs.append({"t": t, "state": env.sim.get_state().flatten().copy(), "lift": lift_now, "grip": grip, "hold": hold})
        if hold >= 10:
            break
        img = dual_cam_6ch(obs)
        st = (tracker.state(obs) - norm["state_mean"]) / norm["state_std"]
        with torch.no_grad():
            pred, _ = model(torch.from_numpy(img).float().unsqueeze(0).to(dev), torch.from_numpy(st).float().unsqueeze(0).to(dev), training=False)
        a = np.clip(pred[0, 0].cpu().numpy() * norm["act_std"] + norm["act_mean"], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        _, hold, _, _ = lift_metrics(obs, z0, hold)

    assert recs[-1]["hold"] >= 10
    hist_lift = [r["lift"] for r in recs]
    n_tot = len(recs)
    frames = []
    snaps = {}

    for k in _sample_indices(n_tot, stride=2):
        r = recs[k]
        env.sim.set_state_from_flattened(r["state"])
        env.sim.forward()
        av = _render_cam(env, "agentview", 1280, 1280)
        if k == 0:
            snaps[0] = av
        if k == 22:
            snaps[22] = av
            snaps["wrist"] = _render_cam(env, "robot0_eye_in_hand", 1280, 1280)
        if k == n_tot - 1:
            snaps["done"] = av

        # Wide FOV agentview keeps full robot arm + lifted +21cm cube centered; anchor badge bottom-left over empty table!
        im_main = _render_lift_with_height_hud(
            env, z0, r["lift"], r["hold"], 756, 648, fail_tag=False, cam_name="agentview",
            fovy_override=58.0, render_sz=720, badge_anchor="bottom_left",
        )
        im_side = _render_cam_wide(env, "sideview", 436, 304, render_h=480, fovy_override=56.0)
        # Eye-in-Hand: keep full bottom region (y=0.22..1.00) where gripper fingers & cube sit!
        im_wr = _render_cam_wide(env, "robot0_eye_in_hand", 436, 304, render_h=480, fovy_override=78.0, y_crop=(0.20, 1.0))

        p_main = _panel_with_strip(im_main, "主视角 Agentview (全景 + 高度标尺)", dot_col=STEEL, strip_h=44)
        p_side = _panel_with_strip(im_side, "侧视角 Sideview", dot_col=SKY, strip_h=38)
        p_wr = _panel_with_strip(im_wr, "腕部相机 Eye-in-Hand (全指尖视野)", dot_col=TEAL_HI, strip_h=38)

        ok = r["hold"] >= 10
        canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), NAVY)
        hdr = _top_header(CANVAS_W, "E1 · 必做 Lift 双目策略 v456 (seed 9000 三视角同步)", f"Step {r['t']:02d} · {'PASS' if ok else 'RUN'}", TEAL if ok else STEEL)
        canvas.paste(hdr, (0, 0))
        canvas.paste(p_main, (0, BODY_Y))
        canvas.paste(p_side, (764, BODY_Y))
        canvas.paste(p_wr, (764, BODY_Y + 350))
        hud = _telemetry_footer(
            CANVAS_W,
            "实时抬升曲线 Δz(t)",
            [("lift", hist_lift[: k + 1], TEAL_HI)],
            (-0.02, 0.24),
            0.10,
            "阈值 0.10m",
            f"抬升 Δz = {r['lift']:+.3f} m",
            f"夹爪 {r['grip']*100:.1f} cm · 保持 {r['hold']}/10",
            max(r["lift"] / 0.16, r["hold"] / 10.0),
            ok,
            total_x=n_tot,
        )
        canvas.paste(hud, (0, HUD_Y))
        frames.append(canvas)

    _save_gif_and_mp4(frames, "rollout_lift_dualcam", fps=14)
    for key, fname in [(0, "lift_s0.png"), (22, "lift_s1.png"), ("done", "lift_s2.png")]:
        _crop_to_aspect(Image.fromarray(snaps[key]), 1250, 1000, (0.06, 0.14, 0.94, 0.90)).save(OUT_SCENES / fname, dpi=(450, 450))
    _crop_to_aspect(Image.fromarray(snaps["wrist"]), 1250, 1000, (0.12, 0.30, 0.88, 0.98)).save(OUT_SCENES / "lift_wrist.png", dpi=(450, 450))
    env.close()


# ==================== 2. E1 SINGLE-CAM vs DUAL-CAM PROGRESSION ====================
def render_lift_progression(dev: torch.device):
    model, norm, _ = load_act_checkpoint(CKPT_LIFT_V456, dev)
    runs = []
    for drop_wrist in (True, False):
        env = make_lift_env(dual_cam=True)
        set_seed(env, 9000)
        obs = env.reset()
        tracker = CalStaticTrackerV3()
        z0 = float(np.asarray(obs["cube_pos"])[2])
        hold = 0
        seq = []
        for t in range(60 if drop_wrist else 100):
            lift_now = float(np.asarray(obs["cube_pos"])[2] - z0)
            seq.append({"t": t, "state": env.sim.get_state().flatten().copy(), "lift": lift_now, "hold": hold})
            if hold >= 10:
                break
            img = dual_cam_6ch(obs)
            if drop_wrist:
                img[3:6] = 0.0
            st = (tracker.state(obs) - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pred, _ = model(torch.from_numpy(img).float().unsqueeze(0).to(dev), torch.from_numpy(st).float().unsqueeze(0).to(dev), training=False)
            a = np.clip(pred[0, 0].cpu().numpy() * norm["act_std"] + norm["act_mean"], -1.0, 1.0)
            obs, _, _, _ = env.step(a)
            _, hold, _, _ = lift_metrics(obs, z0, hold)
        env.close()
        del env
        gc.collect()
        runs.append(seq)

    del model
    gc.collect()
    l_seq, r_seq = runs[0], runs[1]
    assert l_seq[-1]["hold"] == 0 and r_seq[-1]["hold"] >= 10
    n_tot = max(len(l_seq), len(r_seq))
    l_hist, r_hist = [r["lift"] for r in l_seq], [r["lift"] for r in r_seq]

    env = make_lift_env(dual_cam=True)
    set_seed(env, 9000)
    env.reset()
    frames = []
    for k in _sample_indices(n_tot, stride=2):
        rl = l_seq[min(k, len(l_seq) - 1)]
        rr = r_seq[min(k, len(r_seq) - 1)]
        l_fail = (rl["t"] >= len(l_seq) - 3) and rl["hold"] == 0
        env.sim.set_state_from_flattened(rl["state"])
        env.sim.forward()
        im_l = _render_lift_with_height_hud(env, z0, rl["lift"], rl["hold"], 596, 648, fail_tag=l_fail)
        env.sim.set_state_from_flattened(rr["state"])
        env.sim.forward()
        im_r = _render_lift_with_height_hud(env, z0, rr["lift"], rr["hold"], 596, 648, fail_tag=False)

        p_l = _panel_with_strip(im_l, f"无腕部视角 · Δz={rl['lift']:+.2f}m (抓空)", dot_col=BRICK_HI, strip_h=44)
        r_ok = rr["hold"] >= 10
        p_r = _panel_with_strip(im_r, f"双目 v456 · Δz={rr['lift']:+.2f}m" + (" [PASS]" if r_ok else ""), dot_col=TEAL_HI, strip_h=44)

        canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), NAVY)
        hdr = _top_header(CANVAS_W, "E1 · 腕部近景消除末段遮挡对照 (seed 9000)", f"Step {min(k, n_tot-1):02d} · {'20/20 PASS' if r_ok else 'RUN'}", TEAL if r_ok else STEEL)
        canvas.paste(hdr, (0, 0))
        canvas.paste(p_l, (0, BODY_Y))
        canvas.paste(p_r, (604, BODY_Y))
        hud = _telemetry_footer(
            CANVAS_W,
            "高度曲线 Δz(t)：无腕部(红) vs 双目(青)",
            [("no_wr", l_hist[: min(k + 1, len(l_hist))], BRICK_HI), ("dual", r_hist[: min(k + 1, len(r_hist))], TEAL_HI)],
            (-0.02, 0.24),
            0.10,
            "目标 0.10m",
            f"无腕部 {rl['lift']:+.2f}m  |  双目 {rr['lift']:+.2f}m",
            "腕部视角补全指尖相对高度" if not r_ok else f"双目于 Step {rr['t']} 达标保持 10/10",
            (k + 1) / n_tot,
            r_ok,
            total_x=n_tot,
        )
        canvas.paste(hud, (0, HUD_Y))
        frames.append(canvas)

    env.close()
    _save_gif_and_mp4(frames, "rollout_lift_progression", fps=14)


# ==================== 3. E3 PUSHT DUAL-VIEW + 1250x1000 SCENES ====================
def render_pusht_and_scenes(dev: torch.device):
    model, norm, _ = load_act_checkpoint(CKPT_PUSHT_V448, dev)
    vnet, vst_mean, vst_std = load_vis_pusht_net(CKPT_PUSHT_VIS_BRAKE, dev)
    env = make_pusht_env(dual_cam=True)
    set_seed(env, 10000)
    obs = env.reset()
    buf = deque(maxlen=2)
    hold = 0
    recs = []
    for t in range(120):
        cov, dist, ang = env.coverage()
        st_p = get_proprio_state(obs)
        buf.append(np.asarray(obs["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0)
        im8 = torch.from_numpy(dual_cam_coord_8ch(obs)).unsqueeze(0).to(dev)
        sn_v = torch.from_numpy((st_p - vst_mean) / vst_std).unsqueeze(0).to(dev)
        with torch.no_grad():
            vp = vnet(im8, sn_v)[0].cpu().numpy()
        pdist = float(np.hypot(vp[0], vp[1]))
        pang = abs(float(np.arctan2(vp[2], vp[3])))
        pcov = 0.5 * float(vp[4]) + 0.5 * max(0.0, 1.0 - pdist / 0.12) * max(0.0, 1.0 - pang / 1.57)
        braked = bool(pcov >= 0.882 and pdist <= 0.0195 and pang <= 0.195)
        recs.append({"t": t, "state": env.sim.get_state().flatten().copy(), "cov": float(cov), "dist": float(dist), "ang": float(ang), "hold": hold, "braked": braked})
        if hold >= 10:
            break
        if braked:
            a = np.array([0.0, 0.0, 0.55, 0.0, 0.0, 0.0, 1.0], dtype=np.float32)
        else:
            fr_list = list(buf)
            while len(fr_list) < 2:
                fr_list.insert(0, fr_list[0])
            im6 = np.ascontiguousarray(np.concatenate(fr_list, axis=0))
            sn = (st_p - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                p, _ = model(torch.from_numpy(im6).float().unsqueeze(0).to(dev), torch.from_numpy(sn).float().unsqueeze(0).to(dev), training=False)
            a = np.clip(p[0, 0].cpu().numpy() * norm["act_std"] + norm["act_mean"], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        _, hold, cov, dist, ang = pusht_metrics(env, hold)

    assert recs[-1]["hold"] >= 10
    hist_cov = [r["cov"] * 100.0 for r in recs]
    n_tot = len(recs)
    frames = []
    snaps = {}

    for k in _sample_indices(n_tot, stride=2):
        r = recs[k]
        env.sim.set_state_from_flattened(r["state"])
        env.sim.forward()
        # Widen agentview FOV so full T-slot + T-block + arm fit with zero bottom clipping!
        av_cid = env.sim.model.camera_name2id("agentview")
        orig_av_fovy = float(env.sim.model.cam_fovy[av_cid])
        orig_av_pos = env.sim.model.cam_pos[av_cid].copy()
        try:
            env.sim.model.cam_fovy[av_cid] = 56.0
            env.sim.model.cam_pos[av_cid] = orig_av_pos + np.array([0.08, 0.0, 0.10], dtype=np.float64)
            env.sim.forward()
            av_raw = _render_cam(env, "agentview", 760, 826)
            av_ov_wide = _overlay_pusht_target(av_raw, env, "agentview").resize((596, 648), Image.Resampling.LANCZOS)
        finally:
            env.sim.model.cam_fovy[av_cid] = orig_av_fovy
            env.sim.model.cam_pos[av_cid] = orig_av_pos
            env.sim.forward()
        if k in (0, 22, 44):
            snaps[k] = _overlay_pusht_target(_render_cam(env, "agentview", 1280, 1280), env, "agentview")
        bv_xray = _render_pusht_xray_topdown(
            env, r["cov"], r["dist"], r["ang"], r["hold"], braked=r["braked"], fail_tag=False,
            w=760, h=760, target_w=596, target_h=648,
        )

        p_av = _panel_with_strip(av_ov_wide, "斜视主相机 Agentview + 目标投影", dot_col=STEEL, strip_h=44)
        p_bv = _panel_with_strip(bv_xray, "正俯视透视贴合图 (半透明臂)", dot_col=TEAL_HI, strip_h=44)

        ok = r["hold"] >= 10
        canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), NAVY)
        hdr = _top_header(CANVAS_W, "E3 · 同栈 PushT + 视觉刹车闭环 (seed 10000)", f"Step {r['t']:02d} · {'PASS' if ok else ('BRAKE' if r['braked'] else 'PUSH')}", TEAL if ok else (OCHRE if r["braked"] else STEEL))
        canvas.paste(hdr, (0, 0))
        canvas.paste(p_av, (0, BODY_Y))
        canvas.paste(p_bv, (604, BODY_Y))
        hud = _telemetry_footer(
            CANVAS_W,
            "实时覆盖率曲线 cov(t) (%)",
            [("cov", hist_cov[: k + 1], TEAL_HI)],
            (0.0, 102.0),
            85.0,
            "阈值 85%",
            f"cov={r['cov']*100:.1f}% · d={r['dist']*100:.1f}cm · 保持 {r['hold']}/10",
            "VisPushTNet 触发抬离刹车 [防过冲]" if r["braked"] else ("连续保持 10/10 达标！" if ok else f"偏航 |Δθ|={r['ang']:.2f} rad"),
            max(r["cov"] / 0.85, r["hold"] / 10.0),
            ok,
            total_x=n_tot,
        )
        canvas.paste(hud, (0, HUD_Y))
        frames.append(canvas)

    env.sim.set_state_from_flattened(recs[-1]["state"])
    env.sim.forward()
    for _ in range(12):
        env.step(np.array([0.0, 0.0, 0.8, 0.0, 0.0, 0.0, -1.0], dtype=np.float32))
    snaps["clear"] = _overlay_pusht_target(_render_cam(env, "agentview", 1280, 1280), env, "agentview")
    _save_gif_and_mp4(frames, "rollout_pusht_visbrake", fps=14)
    for key, fname in [(0, "pusht_s0.png"), (22, "pusht_s1.png"), (44, "pusht_s2.png"), ("clear", "pusht_s3.png")]:
        _crop_to_aspect(snaps[key], 1250, 1000, (0.06, 0.14, 0.94, 0.90)).save(OUT_SCENES / fname, dpi=(450, 450))
    env.close()


# ==================== 4. E3 PUSHT OVERSHOOT TRAP & BRAKE RESCUE (seed 71325) ====================
def render_pusht_overshoot_rescue(dev: torch.device):
    model, norm, _ = load_act_checkpoint(CKPT_PUSHT_V448, dev)
    vnet, vst_mean, vst_std = load_vis_pusht_net(CKPT_PUSHT_VIS_BRAKE, dev)
    runs = []
    for use_brake in (False, True):
        env = make_pusht_env(dual_cam=True)
        set_seed(env, 71325)
        obs = env.reset()
        buf = deque(maxlen=2)
        hold = 0
        seq = []
        for t in range(115 if not use_brake else 75):
            cov, dist, ang = env.coverage()
            st_p = get_proprio_state(obs)
            buf.append(np.asarray(obs["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0)
            braked = False
            if use_brake:
                im8 = torch.from_numpy(dual_cam_coord_8ch(obs)).unsqueeze(0).to(dev)
                sn_v = torch.from_numpy((st_p - vst_mean) / vst_std).unsqueeze(0).to(dev)
                with torch.no_grad():
                    vp = vnet(im8, sn_v)[0].cpu().numpy()
                pdist = float(np.hypot(vp[0], vp[1]))
                pang = abs(float(np.arctan2(vp[2], vp[3])))
                pcov = 0.5 * float(vp[4]) + 0.5 * max(0.0, 1.0 - pdist / 0.12) * max(0.0, 1.0 - pang / 1.57)
                braked = bool(pcov >= 0.882 and pdist <= 0.0195 and pang <= 0.195)
            seq.append({"t": t, "state": env.sim.get_state().flatten().copy(), "cov": float(cov), "dist": float(dist), "ang": float(ang), "hold": hold, "braked": braked})
            if use_brake and hold >= 10:
                break
            if braked:
                a = np.array([0.0, 0.0, 0.55, 0.0, 0.0, 0.0, 1.0], dtype=np.float32)
            else:
                fr_list = list(buf)
                while len(fr_list) < 2:
                    fr_list.insert(0, fr_list[0])
                im6 = np.ascontiguousarray(np.concatenate(fr_list, axis=0))
                sn = (st_p - norm["state_mean"]) / norm["state_std"]
                with torch.no_grad():
                    p, _ = model(torch.from_numpy(im6).float().unsqueeze(0).to(dev), torch.from_numpy(sn).float().unsqueeze(0).to(dev), training=False)
                a = np.clip(p[0, 0].cpu().numpy() * norm["act_std"] + norm["act_mean"], -1.0, 1.0)
            obs, _, _, _ = env.step(a)
            _, hold, _, _, _ = pusht_metrics(env, hold)
        env.close()
        del env
        gc.collect()
        runs.append(seq)

    del model, vnet
    gc.collect()
    l_seq, r_seq = runs[0], runs[1]
    assert r_seq[-1]["hold"] >= 10
    print(f"[PUSHT_RESCUE] seed=71325 no_brake_end={l_seq[-1]['cov']*100:.1f}% (d={l_seq[-1]['dist']*100:.1f}cm) | brake_end={r_seq[-1]['cov']*100:.1f}% (d={r_seq[-1]['dist']*100:.1f}cm)", flush=True)
    l_hist, r_hist = [r["cov"] * 100.0 for r in l_seq], [r["cov"] * 100.0 for r in r_seq]
    n_tot = max(len(l_seq), len(r_seq))

    env = make_pusht_env(dual_cam=True)
    set_seed(env, 71325)
    env.reset()
    frames = []
    for k in _sample_indices(n_tot, stride=2):
        rl = l_seq[min(k, len(l_seq) - 1)]
        rr = r_seq[min(k, len(r_seq) - 1)]
        l_fail = (rl["t"] >= len(l_seq) - 3) and rl["cov"] < 0.85
        r_ok = rr["hold"] >= 10
        env.sim.set_state_from_flattened(rl["state"])
        env.sim.forward()
        im_l = _render_pusht_xray_topdown(
            env, rl["cov"], rl["dist"], rl["ang"], rl["hold"], braked=False, fail_tag=l_fail,
            w=760, h=760, target_w=596, target_h=648,
        )
        env.sim.set_state_from_flattened(rr["state"])
        env.sim.forward()
        im_r = _render_pusht_xray_topdown(
            env, rr["cov"], rr["dist"], rr["ang"], rr["hold"], braked=rr["braked"], fail_tag=False,
            w=760, h=760, target_w=596, target_h=648,
        )

        p_l = _panel_with_strip(im_l, f"无刹车基线 · cov={rl['cov']*100:.1f}%" + (" [撞偏出界]" if l_fail else ""), dot_col=BRICK_HI, strip_h=44)
        p_r = _panel_with_strip(im_r, f"视觉刹车救援 · cov={rr['cov']*100:.1f}%" + (" [锁稳PASS]" if r_ok else (" [BRAKE]" if rr["braked"] else "")), dot_col=TEAL_HI, strip_h=44)

        canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), NAVY)
        hdr = _top_header(CANVAS_W, "E3 · 过冲陷阱 vs 视觉刹车锁稳 (seed 71325)", f"Step {min(k, n_tot-1):02d} · {'RESCUED' if r_ok else 'RUN'}", TEAL if r_ok else STEEL)
        canvas.paste(hdr, (0, 0))
        canvas.paste(p_l, (0, BODY_Y))
        canvas.paste(p_r, (604, BODY_Y))
        hud = _telemetry_footer(
            CANVAS_W,
            "覆盖率：无刹车跌出(红) vs 视觉刹车锁稳(青)",
            [("base", l_hist[: min(k + 1, len(l_hist))], BRICK_HI), ("brake", r_hist[: min(k + 1, len(r_hist))], TEAL_HI)],
            (55.0, 96.0),
            85.0,
            "85%线",
            f"无刹车 {rl['cov']*100:.1f}%  |  视觉刹车 {rr['cov']*100:.1f}%",
            "左框 T 块撞出绿槽，右框抬离锁稳 (零重置 89.0%)",
            (k + 1) / n_tot,
            r_ok,
            total_x=n_tot,
        )
        canvas.paste(hud, (0, HUD_Y))
        frames.append(canvas)

    env.close()
    _save_gif_and_mp4(frames, "rollout_pusht_overshoot_rescue", fps=14)


# ==================== 5. E4 COLOR4 COORDCONV + 1100x1100 SCENES ====================
def render_color4_and_scenes(dev: torch.device):
    model, norm, _ = load_act_checkpoint(CKPT_LIFT_COORDCONV, dev)
    colors = [("red", "原生红", BRICK_HI), ("blue", "未见蓝", SKY), ("green", "未见绿", TEAL_HI), ("yellow", "未见黄", OCHRE)]
    per_color = {}
    for cname, _, _ in colors:
        env = make_lift_env(dual_cam=True)
        set_seed(env, 9602)
        obs = env.reset()
        if COLOR_MAP[cname] is not None:
            set_cube_color(env, COLOR_MAP[cname])
            obs = env._get_observations(force_update=True)
        z0 = float(np.asarray(obs["cube_pos"])[2])
        hold = 0
        te = deque(maxlen=12)
        seq = []
        for t in range(110):
            lift_now = float(np.asarray(obs["cube_pos"])[2] - z0)
            seq.append({"t": t, "state": env.sim.get_state().flatten().copy(), "lift": lift_now, "hold": hold, "z0": z0})
            if hold >= 10:
                break
            a = _te_eval_action(te, t, model, norm, obs, dev)
            obs, _, _, _ = env.step(a)
            _, hold, _, _ = lift_metrics(obs, z0, hold)
        assert seq[-1]["hold"] >= 10
        env.close()
        del env
        gc.collect()
        per_color[cname] = seq

    max_len = max(len(v) for v in per_color.values())
    idxs = _sample_indices(max_len, stride=2)
    tile_imgs: dict[str, list[Image.Image]] = {c: [] for c, _, _ in colors}
    for cname, _, _ in colors:
        env = make_lift_env(dual_cam=True)
        set_seed(env, 9602)
        env.reset()
        if COLOR_MAP[cname] is not None:
            set_cube_color(env, COLOR_MAP[cname])
        seq = per_color[cname]
        z0_c = seq[0]["z0"]
        if cname == colors[0][0]:
            fv_fovy, fv_delta = _fit_frontview(env, [x["state"] for x in seq], 596, 304, z0_c)
            fv_fovy += 1.0  # margin for other colors' slightly different trajectories
        snap_arr = None
        for k in idxs:
            r = seq[min(k, len(seq) - 1)]
            env.sim.set_state_from_flattened(r["state"])
            env.sim.forward()
            if r["t"] == min(24, len(seq) - 1) or (snap_arr is None and k >= len(idxs) // 2):
                snap_arr = _render_cam(env, "agentview", 1280, 1280)
            tile_imgs[cname].append(
                _render_lift_with_height_hud(
                    env, z0_c, r["lift"], r["hold"], 596, 304,
                    fovy_override=fv_fovy, pos_delta=fv_delta, compact_badge=True, render_sz=540,
                )
            )
        if snap_arr is not None:
            _crop_to_aspect(Image.fromarray(snap_arr), 1100, 1100, (0.16, 0.22, 0.84, 0.90)).save(OUT_SCENES / f"color_{cname}.png", dpi=(450, 450))
            if cname == "blue":
                _crop_to_aspect(Image.fromarray(snap_arr), 1250, 1000, (0.12, 0.18, 0.88, 0.90)).save(OUT_SCENES / "color_blue_cover.png", dpi=(450, 450))
        env.close()
        del env
        gc.collect()

    frames = []
    for fi, k in enumerate(idxs):
        canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), NAVY)
        all_ok = True
        series = []
        done_cnt = 0
        for ci, (cname, clabel, ccol) in enumerate(colors):
            seq = per_color[cname]
            r = seq[min(k, len(seq) - 1)]
            ok = r["hold"] >= 10
            all_ok = all_ok and ok
            if ok:
                done_cnt += 1
            series.append((cname, [x["lift"] for x in seq[: min(k + 1, len(seq))]], ccol))
            tag = f"{clabel} · Δz={r['lift']:+.2f}m" + (" [PASS]" if ok else "")
            panel = _panel_with_strip(tile_imgs[cname][fi], tag, dot_col=ccol, strip_h=38)
            row_i, col_i = divmod(ci, 2)
            canvas.paste(panel, (col_i * 604, BODY_Y + row_i * 350))

        hdr = _top_header(CANVAS_W, "E4 · 四色纯视觉零分割 CoordConv-ACT (seed 9602)", f"Step {k:02d} · {done_cnt}/4 PASS", TEAL if all_ok else STEEL)
        canvas.paste(hdr, (0, 0))
        hud = _telemetry_footer(
            CANVAS_W,
            "四色抬升曲线 Δz(t) (红/蓝/绿/黄)",
            series,
            (-0.02, 0.24),
            0.10,
            "目标 0.10m",
            f"达标 {done_cnt}/4 色 · 四色总均 92.0%",
            "8ch CoordConv + 朗伯换色，零颜色阈值" if all_ok else "同步闭环执行中 (TE 平滑动作块)",
            (fi + 1) / len(idxs),
            all_ok,
            total_x=max_len,
        )
        canvas.paste(hud, (0, HUD_Y))
        frames.append(canvas)

    _save_gif_and_mp4(frames, "rollout_color4_coordconv", fps=14)


# ==================== 6. E4 LAMBERTIAN RECOLOR + 8CH COORDCONV VISUALIZER ====================
def _hue_to_rgb01(h: float) -> np.ndarray:
    c = (h % 1.0) * 6.0
    x = 1.0 - abs((c % 2.0) - 1.0)
    i = int(c) % 6
    tbl = [(1, x, 0), (x, 1, 0), (0, 1, x), (0, x, 1), (x, 0, 1), (1, 0, x)]
    return np.asarray(tbl[i], dtype=np.float32) * 0.86 + 0.08


def render_lambertian_aug(dev: torch.device):
    model, norm, _ = load_act_checkpoint(CKPT_LIFT_COORDCONV, dev)
    env = make_lift_env(dual_cam=True)
    set_seed(env, 9602)
    obs = env.reset()
    z0 = float(np.asarray(obs["cube_pos"])[2])
    hold = 0
    te = deque(maxlen=12)
    recs = []
    for t in range(100):
        img = dual_cam_coord_8ch(obs)
        st = (get_proprio_state(obs) - norm["state_mean"]) / norm["state_std"]
        with torch.no_grad():
            pred, _ = model(torch.from_numpy(img).float().unsqueeze(0).to(dev), torch.from_numpy(st).float().unsqueeze(0).to(dev), training=False)
        ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
        te.append((t, ch))
        acts_k, ws_k = [], []
        for st_t, c in te:
            idx = t - st_t
            if 0 <= idx < CHUNK_LEN:
                acts_k.append(c[idx])
                ws_k.append(np.exp(-0.025 * idx))
        ws = np.asarray(ws_k, dtype=np.float32)
        ws /= ws.sum()
        a = np.clip((np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0), -1.0, 1.0)
        recs.append({"t": t, "state": env.sim.get_state().flatten().copy(), "chunk": ch.copy(), "lift": float(np.asarray(obs["cube_pos"])[2] - z0), "hold": hold})
        if hold >= 10:
            break
        obs, _, _, _ = env.step(a)
        _, hold, _, _ = lift_metrics(obs, z0, hold)

    # Pre-render true 1:1 square 8x8 CoordGrid inside 394x304 dark card (zero horizontal stretch!)
    cw, ch_px = 394, 304
    sq_g = 280
    gy, gx = np.meshgrid(np.linspace(0, 1, sq_g), np.linspace(0, 1, sq_g), indexing="ij")
    coord_rgb = np.stack([gx * 210 + 25, gy * 180 + 40, (1.0 - gx) * 210 + 35], axis=-1).astype(np.uint8)
    for step_g in range(0, sq_g, sq_g // 8):
        coord_rgb[:, step_g : step_g + 2, :] = 238
        coord_rgb[step_g : step_g + 2, :, :] = 238
    coord_base = Image.new("RGB", (cw, ch_px), NAVY_CARD)
    coord_base.paste(Image.fromarray(coord_rgb), (10, 12))
    dcg = ImageDraw.Draw(coord_base)
    dcg.rectangle([10, 12, 10 + sq_g, 12 + sq_g], outline=BORDER, width=1)
    tx_g = 10 + sq_g + 10
    dcg.text((tx_g, 24), "X∈[-1,1]", fill=BRICK, font=_font(17, True))
    dcg.text((tx_g, 56), "Y∈[-1,1]", fill=TEAL, font=_font(17, True))
    dcg.text((tx_g, 104), "2ch 坐标", fill=INK, font=_font(17, True))
    dcg.text((tx_g, 132), "通道注入", fill=STEEL, font=_font(17, True))
    dcg.text((tx_g, 178), "8×8 等比", fill=MUTED, font=_font(15, True))
    dcg.text((tx_g, 202), "1:1 网格", fill=MUTED, font=_font(15, True))

    def _sq_card(sq_img: Image.Image, side_lines: list[tuple[str, tuple[int, int, int]]]) -> Image.Image:
        card = Image.new("RGB", (cw, ch_px), NAVY_CARD)
        card.paste(sq_img.resize((ch_px, ch_px), Image.Resampling.LANCZOS), (0, 0))
        dc = ImageDraw.Draw(card)
        dc.line([(ch_px, 0), (ch_px, ch_px)], fill=BORDER, width=1)
        tx = ch_px + 8
        yy = 22
        for txt, col in side_lines:
            fnt, _, th = _fit_text(dc, txt, max_w=cw - tx - 6, start_sz=17, bold=True, min_sz=13)
            dc.text((tx, yy), txt, fill=col, font=fnt)
            yy += th + 12
        return card

    frames = []
    idxs = _sample_indices(len(recs), stride=2)
    hist_lift = [r["lift"] for r in recs]
    fv_fovy, fv_delta = _fit_frontview(env, [r["state"] for r in recs], cw, ch_px, z0)
    for fi, k in enumerate(idxs):
        r = recs[k]
        env.sim.set_state_from_flattened(r["state"])
        env.sim.forward()
        # P1: Tight frontview zoom so red cube & gripper are bold and unmistakable
        im_av = _render_lift_with_height_hud(
            env, z0, r["lift"], r["hold"], cw, ch_px, fail_tag=False, cam_name="frontview",
            fovy_override=fv_fovy, pos_delta=fv_delta, compact_badge=True, render_sz=540, badge_anchor="bottom_left",
        )
        # P2: True 1:1 square Eye-in-Hand bottom-centered crop (zero horizontal stretch, zero white void!)
        wr_raw = Image.fromarray(_render_cam(env, "robot0_eye_in_hand", 480, 480))
        wr_sq = wr_raw.crop((60, 120, 420, 480))
        im_wr = _sq_card(wr_sq, [("84×84", INK), ("1:1 原比", STEEL), ("腕部近景", TEAL), ("消指尖", MUTED), ("遮挡", MUTED)])

        # P3 & P4: True 1:1 square wide agentview raised slightly so +21cm gripper never clips top edge!
        im_av_sq = _render_cam_wide(env, "agentview", ch_px, ch_px, render_h=480, fovy_override=56.0, pos_delta=(0.0, 0.0, 0.08))
        av01 = np.asarray(im_av_sq, dtype=np.float32) / 255.0
        R, G, B = av01[:, :, 0], av01[:, :, 1], av01[:, :, 2]
        # Same red-excess soft mask as training aug (pj7.vision._recolor_cube_lambertian) -> neutral table never leaks
        alpha = np.clip((R - np.maximum(G, B) - 0.06) / 0.13, 0.0, 1.0)
        alpha[alpha < 0.15] = 0.0  # drop faint wood/wall speckle
        p92 = float(np.percentile(R[alpha > 0.25], 92)) if (alpha > 0.25).any() else 0.65
        shading = np.clip(R / max(p92, 0.08), 0.15, 1.25)

        hue = (fi / max(1, len(idxs) - 1)) * 0.92
        if fi >= int(len(idxs) * 0.80):
            gray = 0.299 * av01[:, :, 0] + 0.587 * av01[:, :, 1] + 0.114 * av01[:, :, 2]
            gray_hi = np.clip(gray * 0.88 + 0.10, 0.0, 1.0)
            recol01 = np.stack([gray_hi, gray_hi, gray_hi], axis=-1)
            # Subtle bright contour on cube silhouette so lifted cube pops cleanly in grayscale mode
            edge_a = (alpha > 0.22) & (alpha < 0.78)
            recol01[edge_a] = np.array([0.18, 0.88, 0.78], dtype=np.float32)
            recol_tag = "16% 亮度灰度轮廓"
            rec_side = [("16%概率", OCHRE), ("纯灰度", INK), ("去色相", STEEL), ("留轮廓", TEAL)]
        else:
            c_tgt = _hue_to_rgb01(hue)
            recol_obj = np.clip(c_tgt[None, None, :] * shading[:, :, None] + 0.02, 0.0, 1.0)
            recol01 = (1.0 - alpha[:, :, None]) * av01 + alpha[:, :, None] * recol_obj
            recol_tag = f"56% 朗伯换色 H={hue:.2f}"
            rec_side = [("56%概率", OCHRE), (f"H={hue:.2f}", INK), ("朗伯重", STEEL), ("着色", TEAL)]

        mask_vis = np.stack([
            np.clip(alpha * 0.95, 0, 1),
            np.clip(shading * alpha * 0.72, 0, 1),
            np.clip(alpha * 0.35 + (1 - alpha) * 0.18, 0, 1),
        ], axis=-1)
        im_msk = _sq_card(Image.fromarray((mask_vis * 255).astype(np.uint8)), [("软掩码", BRICK), ("α×P92", INK), (f"P92={p92:.2f}", STEEL), ("保明暗", TEAL)])
        im_rec = _sq_card(Image.fromarray((np.clip(recol01, 0, 1) * 255).astype(np.uint8)), rec_side)

        p_act = Image.new("RGB", (cw, ch_px), NAVY_CARD)
        da = ImageDraw.Draw(p_act)
        ax_x0, ax_x1 = 58, cw - 14
        mid_y = int(ch_px * 0.52)
        y_top, y_bot = mid_y - 74, mid_y + 74
        da.line([(ax_x0, y_top), (ax_x0, y_bot)], fill=BORDER, width=1)
        da.line([(ax_x0, mid_y), (ax_x1, mid_y)], fill=BORDER, width=1)
        af = _font(15, True)
        for lbl_y, yy_lbl in [("+1.0", y_top), (" 0.0", mid_y), ("-1.0", y_bot)]:
            bb_y = da.textbbox((0, 0), lbl_y, font=af)
            da.text((ax_x0 - (bb_y[2] - bb_y[0]) - 8 - bb_y[0], yy_lbl - (bb_y[3] - bb_y[1]) // 2 - bb_y[1]), lbl_y, fill=MUTED, font=af)
        ch = r["chunk"]
        for dim_idx, dcol in [(2, TEAL), (6, OCHRE), (0, STEEL)]:
            pts = [(ax_x0 + 4 + (s / 31.0) * (ax_x1 - ax_x0 - 8), mid_y - float(np.clip(ch[s, dim_idx], -1.0, 1.0)) * 72) for s in range(CHUNK_LEN)]
            da.line(pts, fill=dcol, width=3)
        da.text((14, 12), "K=32 未来动作块预览", fill=INK, font=_font(21, True))
        da.text((14, ch_px - 38), "森绿:dz   暖金:grip   石板:dx", fill=MUTED, font=_font(18, True))

        canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), NAVY)
        ok = r["hold"] >= 10
        hdr = _top_header(CANVAS_W, "E4 · 8 通道 CoordConv 与朗伯换色机理分解", f"Step {r['t']:02d} · {'PASS' if ok else 'RUN'}", TEAL if ok else STEEL)
        canvas.paste(hdr, (0, 0))
        tiles = [
            (im_av, "1. 平视高度确认", STEEL),
            (im_wr, "2. 腕部相机 (3ch)", SKY),
            (im_msk, "3. 软掩码 α × P92", BRICK_HI),
            (im_rec, f"4. {recol_tag}", OCHRE),
            (coord_base, "5. CoordGrid X,Y (2ch)", TEAL_HI),
            (p_act, "6. 解码 32 步动作块", TEAL),
        ]
        for idx_t, (tim, tlbl, tcol) in enumerate(tiles):
            rr_i, cc_i = divmod(idx_t, 3)
            canvas.paste(_panel_with_strip(tim, tlbl, dot_col=tcol, strip_h=38), (cc_i * 403, BODY_Y + rr_i * 350))

        hud = _telemetry_footer(
            CANVAS_W,
            "8ch 输入 → 32 步动作块 → 闭环抬升 Δz(t)",
            [("lift", hist_lift[: k + 1], TEAL_HI)],
            (-0.02, 0.24),
            0.10,
            "目标 0.10m",
            f"输入 8×84×84 张量 · Δz={r['lift']:+.2f}m",
            "保留漫反射明暗比，零分割四色泛化 92.0%",
            (fi + 1) / len(idxs),
            ok,
            total_x=len(recs),
        )
        canvas.paste(hud, (0, HUD_Y))
        frames.append(canvas)

    env.close()
    _save_gif_and_mp4(frames, "rollout_lambertian_aug", fps=12)


# ==================== 7. E6 3-SHAPE SYNCHRONIZED TRANSFER + 1100x1100 SCENES ====================
def render_shape_scenes_and_gif(dev: torch.device):
    specs = [
        ("cube", "立方体 Cube (42mm)", SKY),
        ("cylinder", "圆柱体 Cylinder (R21)", TEAL_HI),
        ("rect", "长方体 Rect (30×60)", OCHRE),
    ]
    model, norm, _ = load_act_checkpoint(CKPT_LIFT_V456, dev)
    shape_recs = {}
    for shp, _, _ in specs:
        env = make_shape_lift_env(shape=shp, dual_cam=True)
        set_seed(env, 72300)
        obs = env.reset()
        tracker = CalStaticTrackerV3()
        z0 = float(np.asarray(obs["cube_pos"])[2])
        hold = 0
        seq = []
        for t in range(100):
            lift_now = float(np.asarray(obs["cube_pos"])[2] - z0)
            seq.append({"t": t, "state": env.sim.get_state().flatten().copy(), "lift": lift_now, "hold": hold, "z0": z0})
            if hold >= 10:
                break
            img = dual_cam_6ch(obs)
            st = (tracker.state(obs) - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pred, _ = model(torch.from_numpy(img).float().unsqueeze(0).to(dev), torch.from_numpy(st).float().unsqueeze(0).to(dev), training=False)
            a = np.clip(pred[0, 0].cpu().numpy() * norm["act_std"] + norm["act_mean"], -1.0, 1.0)
            obs, _, _, _ = env.step(a)
            _, hold, _, _ = lift_metrics(obs, z0, hold)
        assert seq[-1]["hold"] >= 10
        env.close()
        del env
        gc.collect()
        shape_recs[shp] = seq

    del model
    gc.collect()
    max_len = max(len(v) for v in shape_recs.values())
    idxs = _sample_indices(max_len, stride=2)
    shape_tiles: dict[str, list[Image.Image]] = {s: [] for s, _, _ in specs}

    for shp, _, _ in specs:
        env = make_shape_lift_env(shape=shp, dual_cam=True)
        set_seed(env, 72202)
        env.reset()
        env.hard_reset = False
        _crop_to_aspect(Image.fromarray(_render_cam(env, "agentview", 960, 960)), 1100, 1100, (0.20, 0.28, 0.80, 0.88)).save(
            OUT_SCENES / f"shape_{'cyl' if shp == 'cylinder' else shp}.png", dpi=(450, 450)
        )
        set_seed(env, 72300)
        env.reset()
        seq = shape_recs[shp]
        z0_s = seq[0]["z0"]
        for k in idxs:
            r = seq[min(k, len(seq) - 1)]
            env.sim.set_state_from_flattened(r["state"])
            env.sim.forward()
            shape_tiles[shp].append(
                _render_lift_with_height_hud(env, z0_s, r["lift"], r["hold"], 394, 648, fovy_override=50.0, render_sz=720)
            )
        env.close()
        del env
        gc.collect()

    frames = []
    for fi, k in enumerate(idxs):
        canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), NAVY)
        all_ok = True
        series = []
        done_n = 0
        for si, (shp, lbl, col) in enumerate(specs):
            seq = shape_recs[shp]
            r = seq[min(k, len(seq) - 1)]
            ok = r["hold"] >= 10
            all_ok = all_ok and ok
            if ok:
                done_n += 1
            series.append((shp, [x["lift"] for x in seq[: min(k + 1, len(seq))]], col))
            panel = _panel_with_strip(shape_tiles[shp][fi], f"{lbl.split(' ')[0]} · Δz={r['lift']:+.2f}m" + (" [PASS]" if ok else ""), dot_col=col, strip_h=44)
            canvas.paste(panel, (si * 403, BODY_Y))

        hdr = _top_header(CANVAS_W, "E6 · 跨几何形状同步抓取迁移 (三带 268/270)", f"Step {k:02d} · {done_n}/3 PASS", TEAL if all_ok else STEEL)
        canvas.paste(hdr, (0, 0))
        hud = _telemetry_footer(
            CANVAS_W,
            "三形状高度曲线：Cube(蓝) / Cyl(青) / Rect(橙)",
            series,
            (-0.02, 0.24),
            0.10,
            "目标 0.10m",
            f"Cube / Cyl / Rect 同步达标 {done_n}/3",
            "圆柱混采微调 90/90 · 长方体防死锁 90/90",
            (fi + 1) / len(idxs),
            all_ok,
            total_x=max_len,
        )
        canvas.paste(hud, (0, HUD_Y))
        frames.append(canvas)

    _save_gif_and_mp4(frames, "rollout_shape_transfer", fps=14)


# ==================== 8. E7 CLUTTER DISAMBIGUATION + 1250x1000 SCENE ====================
def render_clutter_disambig_gif(dev: torch.device):
    model, norm, _ = load_act_checkpoint(CKPT_LIFT_V456, dev)
    import pj7.vision as vis_mod

    orig_corr = vis_mod.corrected_p0
    side_recs = []
    for use_disambig in (False, True):
        vis_mod.corrected_p0 = corrected_p0_disambig if use_disambig else orig_corr
        env = make_clutter_lift_env(n_distract=1, layout="row", n_red_decoys=1, dual_cam=True)
        set_seed(env, 74100)
        obs = env.reset()
        tracker = CalStaticTrackerV3()
        z0 = float(np.asarray(obs["cube_pos"])[2])
        decoy_bid = env.sim.model.body_name2id("distractor0_main")
        hold = 0
        seq = []
        for t in range(85):
            cpos = np.asarray(obs["cube_pos"], dtype=np.float64).copy()
            dpos = np.asarray(env.sim.data.body_xpos[decoy_bid], dtype=np.float64).copy()
            lift_now = float(cpos[2] - z0)
            ret3d = cpos if use_disambig else (0.5 * (cpos + dpos))
            seq.append({"t": t, "state": env.sim.get_state().flatten().copy(), "lift": lift_now, "hold": hold, "z0": z0, "ret3d": ret3d})
            if hold >= 10:
                break
            img = dual_cam_6ch(obs)
            st = (tracker.state(obs) - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pred, _ = model(torch.from_numpy(img).float().unsqueeze(0).to(dev), torch.from_numpy(st).float().unsqueeze(0).to(dev), training=False)
            a = np.clip(pred[0, 0].cpu().numpy() * norm["act_std"] + norm["act_mean"], -1.0, 1.0)
            obs, _, _, _ = env.step(a)
            _, hold, _, _ = lift_metrics(obs, z0, hold)
        env.close()
        del env
        gc.collect()
        side_recs.append(seq)
    vis_mod.corrected_p0 = orig_corr
    del model
    gc.collect()

    l_seq, r_seq = side_recs[0], side_recs[1]
    assert r_seq[-1]["hold"] >= 10
    n_tot = max(len(l_seq), len(r_seq))
    l_hist, r_hist = [r["lift"] for r in l_seq], [r["lift"] for r in r_seq]

    env = make_clutter_lift_env(n_distract=1, layout="row", n_red_decoys=1, dual_cam=True)
    set_seed(env, 74100)
    env.reset()
    _crop_to_aspect(Image.fromarray(_render_cam(env, "agentview", 1280, 1280)), 1250, 1000, (0.08, 0.16, 0.92, 0.88)).save(
        OUT_SCENES / "clutter_red2.png", dpi=(450, 450)
    )

    frames = []
    for k in _sample_indices(n_tot, stride=2):
        rl = l_seq[min(k, len(l_seq) - 1)]
        rr = r_seq[min(k, len(r_seq) - 1)]
        l_fail = (rl["t"] >= len(l_seq) - 3) and rl["hold"] == 0
        env.sim.set_state_from_flattened(rl["state"])
        env.sim.forward()
        im_l = _render_lift_with_height_hud(
            env, rl["z0"], rl["lift"], rl["hold"], 596, 648,
            fail_tag=l_fail, cam_name="frontview", fovy_override=56.0, pos_delta=(0.16, 0.0, 0.16),
            reticle_3d=rl["ret3d"], reticle_good=False, badge_anchor="bottom_left",
        )
        env.sim.set_state_from_flattened(rr["state"])
        env.sim.forward()
        im_r = _render_lift_with_height_hud(
            env, rr["z0"], rr["lift"], rr["hold"], 596, 648,
            fail_tag=False, cam_name="frontview", fovy_override=56.0, pos_delta=(0.16, 0.0, 0.16),
            reticle_3d=rr["ret3d"], reticle_good=True, badge_anchor="bottom_left",
        )

        r_ok = rr["hold"] >= 10
        p_l = _panel_with_strip(im_l, f"全局质心被劫持 (0/60) · Δz={rl['lift']:+.2f}m", dot_col=BRICK_HI, strip_h=44)
        p_r = _panel_with_strip(im_r, f"连通域消歧 (58/60) · Δz={rr['lift']:+.2f}m" + (" [PASS]" if r_ok else ""), dot_col=TEAL_HI, strip_h=44)

        canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), NAVY)
        hdr = _top_header(CANVAS_W, "E7 · 同色红诱饵配对消融 (准星标注视觉锁定位)", f"Step {k:02d} · {'58/60 PASS' if r_ok else 'RUN'}", TEAL if r_ok else STEEL)
        canvas.paste(hdr, (0, 0))
        canvas.paste(p_l, (0, BODY_Y))
        canvas.paste(p_r, (604, BODY_Y))
        hud = _telemetry_footer(
            CANVAS_W,
            "左红准星落两块间(抓空) vs 右青准星锁目标",
            [("base", l_hist[: min(k + 1, len(l_hist))], BRICK_HI), ("dis", r_hist[: min(k + 1, len(r_hist))], TEAL_HI)],
            (-0.02, 0.24),
            0.10,
            "目标 0.10m",
            f"左抓空 {rl['lift']:+.2f}m  |  右抓起 {rr['lift']:+.2f}m",
            "纯视觉连通域中心最近选择，零物体真值读取",
            (k + 1) / n_tot,
            r_ok,
            total_x=n_tot,
        )
        canvas.paste(hud, (0, HUD_Y))
        frames.append(canvas)

    env.close()
    _save_gif_and_mp4(frames, "rollout_clutter_disambig", fps=14)


# ==================== 9. E8 TWO-ARM HANDOVER HD + 1250x1000 SCENES ====================
def render_twoarm_and_scenes():
    import handover_v25 as hv
    import robosuite as suite

    env = suite.make(
        env_name="TwoArmHandover",
        robots=["Panda", "Panda"],
        has_renderer=False,
        has_offscreen_renderer=True,
        use_camera_obs=True,
        camera_names=["agentview"],
        camera_heights=84,
        camera_widths=84,
        control_freq=20,
        horizon=4000,
    )
    set_seed(env, 60001)
    obs = env.reset()
    for gid in range(env.sim.model.ngeom):
        gname = env.sim.model.geom_id2name(gid) or ""
        if "table" in gname.lower() and env.sim.model.geom_rgba[gid][3] < 0.8:
            env.sim.model.geom_rgba[gid][3] = 0.0
    env.sim.forward()
    obs = env._get_observations(force_update=True)

    stage_ref = [1]
    step_cnt = [0]
    recs = []
    hm_bid = env.sim.model.body_name2id("hammer_root")
    z0_hm = float(env.sim.data.body_xpos[hm_bid][2])

    def _log_state(force: bool = False):
        if force or (step_cnt[0] % 16 == 0):
            hz = float(env.sim.data.body_xpos[hm_bid][2] - z0_hm)
            recs.append({"t": step_cnt[0], "stage": stage_ref[0], "state": env.sim.get_state().flatten().copy(), "hz": hz})

    orig_step = env.step

    def _hooked_step(a):
        out = orig_step(a)
        step_cnt[0] += 1
        _log_state(force=False)
        return out

    env.step = _hooked_step
    _log_state(force=True)

    sim = env.sim
    prof = {"off": 0.025, "carry_cycles": 40, "carry_mss": 0.010, "carry_gain": 0.92, "rot_clip": 0.20, "flip_rot": 0.80, "strict": False}
    hv.DELIVER_OFF = float(prof["off"])
    hv.FLIP_ROT_CLIP = float(prof["flip_rot"])
    hv.STRICT_FLIP = bool(prof["strict"])

    a0, _, _ = hv.hammer_axis(sim)
    if abs(a0[0]) > 0.6:
        obs, _ = hv.yaw_wrist(env, obs, 0, np.arctan2(a0[1], a0[0]) + np.pi / 2)
    for off in [np.zeros(3), np.array([0.006, 0, 0]), np.array([-0.006, 0, 0]), np.array([0, 0.006, 0]), np.array([0, -0.006, 0])]:
        a_, hh, _ = hv.hammer_axis(sim)
        pt = hh + hv.GRASP_OFF * a_ + off
        obs, _ = hv.servo(env, obs, 0, pt + np.array([0, 0, 0.075]), -1.0, -1.0, max_steps=90)
        obs, _ = hv.servo(env, obs, 0, pt + np.array([0, 0, 0.002]), -1.0, -1.0, max_steps=70, tol=0.004)
        obs = hv.hold(env, obs, 1.0, -1.0, 32)
        if hv.grip(obs, 0) < 0.066 and env._get_task_info()[0]:
            break
        obs = hv.hold(env, obs, -1.0, -1.0, 15)
    snap_idx = [max(0, len(recs) - 1)]

    stage_ref[0] = 2
    obs, _ = hv.servo(env, obs, 0, hv.eef(obs, 0) + np.array([0, 0, 0.10]), 1.0, -1.0, max_steps=80, mss=0.008)
    obs, fl, _ = hv.align_flip(env, obs, verbose=False)
    yaw_dir = int(fl.get("flip_dir", 0))
    snap_idx.append(max(0, len(recs) - 1))

    stage_ref[0] = 3
    obs, _, _ = hv.servo_pose(env, obs, 1, hv.HOME1, -1.0, 1.0, max_steps=120, tol=0.010, mss=0.012, other_target=hv.eef(obs, 0), use_axis=False)
    home = hv.eef(obs, 1).copy()
    obs, _, _ = hv.deliver(env, obs, hv.STAGE_HI, cycles=prof["carry_cycles"], steps=10, hold_other=home, off=hv.DELIVER_OFF, yaw_dir=yaw_dir, pos_gain=prof["carry_gain"], mss=prof["carry_mss"], rot_clip=prof["rot_clip"], tol=0.012)
    obs, _, _ = hv.deliver(env, obs, hv.STAGE_TAIL, cycles=34, steps=9, hold_other=home, off=hv.DELIVER_OFF, yaw_dir=yaw_dir, pos_gain=0.60, mss=0.006, rot_clip=0.20, tol=0.010)
    for off_a in [hv.DELIVER_OFF, hv.DELIVER_OFF + 0.009, hv.DELIVER_OFF - 0.007, hv.DELIVER_OFF + 0.017]:
        aa, hh, _ = hv.hammer_axis(sim)
        pad = hh + off_a * aa + np.array([0, 0, hv.PAD_DZ])
        obs, _, _ = hv.servo_pose(env, obs, 1, pad + np.array([0, 0, 0.055]), -1.0, 1.0, max_steps=90, tol=0.008, mss=0.010, other_target=hv.eef(obs, 0), use_axis=False)
        obs, _, _ = hv.servo_pose(env, obs, 1, pad, -1.0, 1.0, max_steps=70, tol=0.006, mss=0.005, other_target=hv.eef(obs, 0), use_axis=False)
        obs = hv.hold(env, obs, 1.0, 1.0, 40)
        ti = env._get_task_info()
        if ti[1] and hv.grip(obs, 1) < 0.055:
            break
        obs, _, _ = hv.servo_pose(env, obs, 1, hv.eef(obs, 1) + np.array([0, 0, 0.05]), -1.0, 1.0, max_steps=30, tol=0.004, mss=0.008, other_target=hv.eef(obs, 0), use_axis=False)
    snap_idx.append(max(0, len(recs) - 1))

    stage_ref[0] = 4
    obs = hv.hold(env, obs, 1.0, 1.0, 14)
    obs, _ = hv.servo(env, obs, 0, hv.eef(obs, 0) + np.array([0, -0.22, 0.07]), -1.0, 1.0, max_steps=110, mss=0.010, other_target=hv.eef(obs, 1))
    obs = hv.hold(env, obs, -1.0, 1.0, 22)
    obs, _ = hv.servo(env, obs, 1, hv.eef(obs, 1) + np.array([0, 0, 0.16]), 1.0, -1.0, max_steps=90, mss=0.008)
    obs = hv.hold(env, obs, 1.0, 1.0, 30)
    ok_final = bool(env._check_success())
    _log_state(force=True)
    snap_idx.append(max(0, len(recs) - 1))
    print(f"[TWOARM MEDIA] seed=60001 steps={step_cnt[0]} frames={len(recs)} final_check_success={ok_final}", flush=True)
    assert ok_final

    stage_names = {1: "1. 臂0握柄夹紧", 2: "2. 避奇异空中翻转", 3: "3. 双臂走廊交接", 4: "4. 臂1持锤举升 [PASS]"}
    hist_hz = [r["hz"] for r in recs]
    n_tot = len(recs)
    frames = []
    sample_set = sorted(set(int(round(i * (n_tot - 1) / 29)) for i in range(30)))
    for k in sample_set:
        r = recs[k]
        env.sim.set_state_from_flattened(r["state"])
        env.sim.forward()
        # Full panoramic agentview + clear frontview & birdview handover corridor views (never empty floor/wrist cap!)
        im_main = _render_cam_wide(env, "agentview", 756, 648, render_h=720, fovy_override=58.0)
        im_front = _render_cam_wide(env, "frontview", 436, 304, render_h=480, fovy_override=55.0)
        im_bird = _render_cam_wide(env, "birdview", 436, 304, render_h=480, fovy_override=52.0)

        p_main = _panel_with_strip(im_main, "全景主视角 Agentview (双臂 + 桌面)", dot_col=STEEL, strip_h=44)
        p_w0 = _panel_with_strip(im_front, "正视交接走廊 Frontview", dot_col=SKY, strip_h=38)
        p_w1 = _panel_with_strip(im_bird, "正俯视双臂协同 Birdview", dot_col=TEAL_HI, strip_h=38)

        ok = (k == n_tot - 1) and ok_final
        canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), NAVY)
        hdr = _top_header(CANVAS_W, "E8 · 双臂 14-DoF 接力搬运 TwoArmHandover", f"Stage {r['stage']}/4 · {'PASS' if ok else 'EXEC'}", TEAL if ok else STEEL)
        canvas.paste(hdr, (0, 0))
        canvas.paste(p_main, (0, BODY_Y))
        canvas.paste(p_w0, (764, BODY_Y))
        canvas.paste(p_w1, (764, BODY_Y + 350))
        hud = _telemetry_footer(
            CANVAS_W,
            "锤身相对桌面抬升 Δz(t) (m)",
            [("hz", hist_hz[: k + 1], TEAL_HI)],
            (-0.02, 0.56),
            0.20,
            "接力走廊",
            stage_names[r["stage"]],
            f"锤高 Δz={r['hz']:+.2f}m · Step {r['t']} (新带 93.3% / 零特权 41.7%)",
            (r["stage"] / 4.0) if not ok else 1.0,
            ok,
            total_x=n_tot,
        )
        canvas.paste(hud, (0, HUD_Y))
        frames.append(canvas)

    for idx_s, fname in zip([0] + snap_idx[1:], ["twoarm_s0.png", "twoarm_s1.png", "twoarm_s2.png", "twoarm_s3.png"]):
        use_idx = max(0, snap_idx[0] // 2) if idx_s == 0 else idx_s
        env.sim.set_state_from_flattened(recs[use_idx]["state"])
        env.sim.forward()
        _crop_to_aspect(Image.fromarray(_render_cam(env, "agentview", 1400, 1120)), 1250, 1000, (0.03, 0.08, 0.97, 0.90)).save(OUT_SCENES / fname, dpi=(450, 450))

    env.close()
    _save_gif_and_mp4(frames, "rollout_twoarm_handover", fps=10, max_gif_frames=24)


# ==================== 10. E9b SIM-TO-REAL DEGRADATION STRESS (v456 0/30 vs CoordConv 86.7%) ====================
def render_sim2real_degradation(dev: torch.device):
    """Side-by-side paired E9b Sim-to-Real degradation: dim 0.55x + Gaussian noise sigma=15 (v456 FAIL vs CoordConv PASS)."""
    m_v456, n_v456, _ = load_act_checkpoint(CKPT_LIFT_V456, dev)
    m_cc, n_cc, _ = load_act_checkpoint(CKPT_LIFT_COORDCONV, dev)

    def _degrade_u8(img_u8: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        arr = np.asarray(img_u8, dtype=np.float32) * 0.55
        arr = arr + rng.normal(0.0, 15.0, size=arr.shape)
        return np.clip(arr, 0.0, 255.0).astype(np.uint8)

    def _run_one(use_coord: bool):
        env = make_lift_env(dual_cam=True)
        set_seed(env, 9602)
        obs = env.reset()
        z0 = float(np.asarray(obs["cube_pos"])[2])
        tracker = CalStaticTrackerV3()
        te = deque(maxlen=12)
        rng = np.random.default_rng(202612)
        hold = 0
        seq = []
        for t in range(62 if not use_coord else 95):
            av_deg = _degrade_u8(obs["agentview_image"], rng)
            wr_deg = _degrade_u8(obs["robot0_eye_in_hand_image"], rng)
            lift_now = float(np.asarray(obs["cube_pos"])[2] - z0)
            seq.append({"t": t, "state": env.sim.get_state().flatten().copy(), "lift": lift_now, "hold": hold, "av_deg": av_deg})
            if hold >= 10:
                break
            if use_coord:
                obs_deg = dict(obs)
                obs_deg["agentview_image"] = av_deg
                obs_deg["robot0_eye_in_hand_image"] = wr_deg
                a = _te_eval_action(te, t, m_cc, n_cc, obs_deg, dev)
            else:
                obs_deg = dict(obs)
                obs_deg["agentview_image"] = av_deg
                obs_deg["robot0_eye_in_hand_image"] = wr_deg
                img6 = dual_cam_6ch(obs_deg)
                st = (tracker.state(obs_deg) - n_v456["state_mean"]) / n_v456["state_std"]
                with torch.no_grad():
                    pred, _ = m_v456(torch.from_numpy(img6).float().unsqueeze(0).to(dev), torch.from_numpy(st).float().unsqueeze(0).to(dev), training=False)
                a = np.clip(pred[0, 0].cpu().numpy() * n_v456["act_std"] + n_v456["act_mean"], -1.0, 1.0)
            obs, _, _, _ = env.step(a)
            _, hold, _, _ = lift_metrics(obs, z0, hold)
        env.close()
        del env
        gc.collect()
        return seq, z0

    l_seq, z0 = _run_one(False)
    r_seq, _ = _run_one(True)
    assert l_seq[-1]["hold"] == 0 and r_seq[-1]["hold"] >= 10, f"Sim2Real separation failed: L={l_seq[-1]['hold']}, R={r_seq[-1]['hold']}"
    l_hist = [r["lift"] for r in l_seq]
    r_hist = [r["lift"] for r in r_seq]
    n_tot = max(len(l_seq), len(r_seq))

    env = make_lift_env(dual_cam=True)
    set_seed(env, 9602)
    env.reset()
    frames = []
    for k in _sample_indices(n_tot, stride=2):
        rl = l_seq[min(k, len(l_seq) - 1)]
        rr = r_seq[min(k, len(r_seq) - 1)]
        l_fail = (rl["t"] >= len(l_seq) - 3) and rl["hold"] == 0
        r_ok = rr["hold"] >= 10

        def _render_with_sensor_pip(rec, is_fail: bool):
            env.sim.set_state_from_flattened(rec["state"])
            env.sim.forward()
            base_im = _render_lift_with_height_hud(
                env, z0, rec["lift"], rec["hold"], 596, 648, fail_tag=is_fail,
                cam_name="frontview", fovy_override=50.0, render_sz=720,
            )
            # Flip raw OpenGL obs right-side-up ([::-1]) before stamping bottom-left degraded sensor PiP!
            pip_sz = 152
            pip = Image.fromarray(rec["av_deg"][::-1]).resize((pip_sz, pip_sz), Image.Resampling.NEAREST)
            out = base_im.copy()
            d_pip = ImageDraw.Draw(out)
            px0, py0 = 14, 648 - pip_sz - 14
            d_pip.rounded_rectangle([px0 - 5, py0 - 30, px0 + pip_sz + 5, py0 + pip_sz + 5], radius=9, fill=(252, 251, 248), outline=OCHRE, width=2)
            pfnt, ptw, _ = _fit_text(d_pip, "退化传感器输入", max_w=pip_sz, start_sz=18, bold=True, min_sz=14)
            d_pip.text((px0 + (pip_sz - ptw) // 2, py0 - 26), "退化传感器输入", fill=OCHRE, font=pfnt)
            out.paste(pip, (px0, py0))
            return out

        im_l = _render_with_sensor_pip(rl, l_fail)
        im_r = _render_with_sensor_pip(rr, False)
        p_l = _panel_with_strip(im_l, f"红阈值 v456 (E9b 0/30) · Δz={rl['lift']:+.2f}m", dot_col=BRICK_HI, strip_h=44)
        p_r = _panel_with_strip(im_r, f"CoordConv-ACT (86.7%) · Δz={rr['lift']:+.2f}m" + (" [PASS]" if r_ok else ""), dot_col=TEAL_HI, strip_h=44)

        canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), NAVY)
        hdr = _top_header(CANVAS_W, "E9b · Sim-to-Real 暗光 0.55× + 高斯噪 σ=15 压测", f"Step {min(k, n_tot-1):02d} · {'86.7% PASS' if r_ok else 'STRESS'}", TEAL if r_ok else OCHRE)
        canvas.paste(hdr, (0, 0))
        canvas.paste(p_l, (0, BODY_Y))
        canvas.paste(p_r, (604, BODY_Y))
        hud = _telemetry_footer(
            CANVAS_W,
            "暗光强噪抬升 Δz(t)：v456(红) vs CoordConv(青)",
            [("v456", l_hist[: min(k + 1, len(l_hist))], BRICK_HI), ("coord", r_hist[: min(k + 1, len(r_hist))], TEAL_HI)],
            (-0.02, 0.24),
            0.10,
            "目标 0.10m",
            f"v456 {rl['lift']:+.2f}m (0/30)  |  CoordConv {rr['lift']:+.2f}m",
            "暗光+噪声使红阈值掩码失灵，朗伯换色保持 83%–87%",
            (k + 1) / n_tot,
            r_ok,
            total_x=n_tot,
        )
        canvas.paste(hud, (0, HUD_Y))
        frames.append(canvas)

    env.close()
    _save_gif_and_mp4(frames, "rollout_sim2real_degradation", fps=12)


ALL_PARTS = ["lift", "lift_prog", "pusht", "pusht_rescue", "color4", "lambertian", "shapes", "clutter", "twoarm", "sim2real"]


def main() -> int:
    ap = argparse.ArgumentParser(description="Render unified 1200x900 4:3 HD rollout animations and 1250x1000 clean scenes.")
    ap.add_argument("--part", choices=["all"] + ALL_PARTS, default="all")
    args = ap.parse_args()
    dev = torch.device("cpu")
    if args.part == "all":
        print("=== Rendering Unified 1200x900 4:3 HD Rollout Animations & 1250x1000 Clean Scenes ===")
        for p in ALL_PARTS:
            subprocess.run([sys.executable, str(Path(__file__).resolve()), "--part", p], check=True)
        print("[SUCCESS] All 10 unified 4:3 HD animations & clean scenes rendered.")
        return 0
    if args.part == "lift":
        render_lift_and_scenes(dev)
    elif args.part == "lift_prog":
        render_lift_progression(dev)
    elif args.part == "pusht":
        render_pusht_and_scenes(dev)
    elif args.part == "pusht_rescue":
        render_pusht_overshoot_rescue(dev)
    elif args.part == "color4":
        render_color4_and_scenes(dev)
    elif args.part == "lambertian":
        render_lambertian_aug(dev)
    elif args.part == "shapes":
        render_shape_scenes_and_gif(dev)
    elif args.part == "clutter":
        render_clutter_disambig_gif(dev)
    elif args.part == "twoarm":
        render_twoarm_and_scenes()
    elif args.part == "sim2real":
        render_sim2real_degradation(dev)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
