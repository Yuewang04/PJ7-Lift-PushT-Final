#!/usr/bin/env python3
"""Capture synchronized 480x480 MuJoCo rollout frame bundles (.npz) for E13, E14, and E8d.

Runs on GPU/EGL right after E13, E14, and E8d complete so local Windows can composite
pixel-identical 1200x900 4:3 Retina MP4 + 880x660 GIF + PNG posters using Microsoft YaHei Bold.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import deque
from pathlib import Path

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")

import numpy as np
import torch

REF_DIR = Path(__file__).resolve().parent
CODE_DIR = REF_DIR.parent
REPO_ROOT = CODE_DIR.parent
for _p in (str(CODE_DIR), str(REF_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from pj7.config import ACT_DIM, CAM_SIZE, CAMERA_MAIN, CAMERA_WRIST, CHUNK_LEN, MAX_STEPS  # noqa: E402
from pj7.envs import ZeroOracleEnvProxy, get_proprio_state, lift_metrics, pusht_metrics, set_cube_color, set_seed  # noqa: E402
from run_e12_causal_rgbd import (  # noqa: E402
    COLOR_UNSEEN_SEEDS_50,
    COORD2_NP,
    E10_COLOR_MAP,
    UNSEEN_COLORS,
    _FLOOR_PALETTES,
    _TABLE_PALETTES,
    _quat_mul,
    build_geo8_np,
    depth_to_disparity_clip,
    make_lift_env_rgbd,
)
import run_e13_sym_cmd_rgbd as e13  # noqa: E402
import run_e14_pusht_dualstream as e14  # noqa: E402
import run_e8d_twoarm_depth_servo as e8d  # noqa: E402


def _render_rgb(env, cam: str, size: int = 448) -> np.ndarray:
    img = env.sim.render(width=size, height=size, camera_name=cam)
    return np.asarray(img[::-1], dtype=np.uint8).copy()


def capture_e13(work_dir: Path, e13_json: Path, out_npz: Path, dev_str: str = "cpu") -> None:
    d = json.loads(e13_json.read_text(encoding="utf-8"))
    k_bad = "e13b_sym_cmd_full"
    k_good = "e13c_pr_dual_expert" if "e13c_pr_dual_expert" in d["rows"] else "e13a_sym_zerofill"
    rows_a = {r["seed"]: r for r in d["rows"][k_bad]["s7_depth_dropout"]}
    rows_b = {r["seed"]: r for r in d["rows"][k_good]["s7_depth_dropout"]}
    rows_b6 = {r["seed"]: r for r in d["rows"][k_good]["s6_rgb_blackout"]}
    cand = [s for s in COLOR_UNSEEN_SEEDS_50 if rows_b[s]["success"] and rows_b6[s]["success"] and not rows_a[s]["success"]]
    if not cand:
        cand = [s for s in COLOR_UNSEEN_SEEDS_50 if rows_b[s]["success"] and rows_b6[s]["success"]]
    if not cand:
        cand = [COLOR_UNSEEN_SEEDS_50[0]]
    seed = cand[0]
    seed_idx = COLOR_UNSEEN_SEEDS_50.index(seed)
    steps_ckpt = int(d["protocol"]["steps"])
    dev = torch.device(dev_str if (dev_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    m_a, norm_a, _ = e13.load_e13_checkpoint(work_dir / f"{k_bad}_{steps_ckpt}.pt", dev)
    m_b, norm_b, _ = e13.load_e13_checkpoint(work_dir / f"{k_good}_{steps_ckpt}.pt", dev)

    def _run_ep(model, norm, suite_idx: int):
        env = make_lift_env_rgbd(camera_depths=True)
        env.reset()
        env.step(np.zeros(ACT_DIM, dtype=np.float32))
        env.hard_reset = False
        sim_m = env.sim.model
        zn = float(sim_m.vis.map.znear) * float(sim_m.stat.extent)
        zf = float(sim_m.vis.map.zfar) * float(sim_m.stat.extent)
        set_seed(env, seed)
        obs = env.reset()
        cube0_z = float(np.asarray(obs["cube_pos"])[2])
        eff_rng_idx = 1 if suite_idx == 7 else suite_idx
        rng = np.random.default_rng(seed * 97 + eff_rng_idx * 1009)
        cname = UNSEEN_COLORS[seed_idx % len(UNSEEN_COLORS)]
        if E10_COLOR_MAP[cname] is not None:
            set_cube_color(env, E10_COLOR_MAP[cname])
        if suite_idx in (1, 5, 7):
            sim_m.light_pos[0] = sim_m.light_pos[0] + rng.uniform([-0.70, -0.70, -0.25], [0.70, 0.70, 0.45])
            sim_m.light_diffuse[0] = np.clip(rng.uniform(0.38, 1.15, size=3), 0.25, 1.2)
            sim_m.light_ambient[0] = rng.uniform(0.0, 0.22, size=3)
        env.sim.forward()
        proxy = ZeroOracleEnvProxy(env, allowed_prefixes=("robot0_", "agentview_image", "agentview_depth"))
        obs_safe = proxy._filter(env._get_observations(force_update=True))
        te = deque(maxlen=12)
        hold = 0
        ok_ep = False
        frames, lifts, grs, ggs, ars, ags = [], [], [], [], [], []
        for t in range(MAX_STEPS):
            av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            wr = np.asarray(obs_safe["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            if suite_idx == 6:
                av.fill(0.0)
                wr.fill(0.0)
            if suite_idx == 7:
                av_d = np.zeros((CAM_SIZE, CAM_SIZE), dtype=np.float32)
                wr_d = np.zeros((CAM_SIZE, CAM_SIZE), dtype=np.float32)
            else:
                av_d = depth_to_disparity_clip(
                    np.nan_to_num(np.asarray(obs_safe["agentview_depth"], dtype=np.float32), nan=1.0), CAMERA_MAIN, zn, zf
                )
                wr_d = depth_to_disparity_clip(
                    np.nan_to_num(np.asarray(obs_safe["robot0_eye_in_hand_depth"], dtype=np.float32), nan=1.0), CAMERA_WRIST, zn, zf
                )
            st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
            rgb8 = np.concatenate([av, wr, COORD2_NP], axis=0).astype(np.float32)
            geo8 = build_geo8_np(av_d, wr_d)
            with torch.no_grad():
                pred, aux = model(
                    torch.from_numpy(rgb8).float().unsqueeze(0).to(dev),
                    torch.from_numpy(geo8).float().unsqueeze(0).to(dev),
                    torch.from_numpy(st).float().unsqueeze(0).to(dev),
                    return_attn=True,
                )
            ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            te.append((t, ch))
            acts_k, ws_k = [], []
            for st_t0, c0 in te:
                dt = t - st_t0
                if 0 <= dt < CHUNK_LEN:
                    acts_k.append(c0[dt])
                    ws_k.append(math.exp(-0.025 * dt))
            ws = np.asarray(ws_k, dtype=np.float32)
            ws /= ws.sum()
            a = np.clip((np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0), -1.0, 1.0)
            obs_safe, _, _, _ = proxy.step(a)
            raw_obs = env._get_observations(force_update=False)
            ok, hold, lift, _ = lift_metrics(raw_obs, cube0_z, hold)
            if t % 2 == 0 or ok:
                frames.append(_render_rgb(env, CAMERA_MAIN, 448))
                lifts.append(float(lift))
                grs.append(float(aux["g_rgb"].item()))
                ggs.append(float(aux["g_geo"].item()))
                ars.append(float(aux["attn_rgb"].item()))
                ags.append(float(aux["attn_geo"].item()))
            if ok:
                ok_ep = True
                break
        env.close()
        return {
            "frames": np.asarray(frames, dtype=np.uint8),
            "lifts": np.asarray(lifts, dtype=np.float32),
            "g_rgb": np.asarray(grs, dtype=np.float32),
            "g_geo": np.asarray(ggs, dtype=np.float32),
            "a_rgb": np.asarray(ars, dtype=np.float32),
            "a_geo": np.asarray(ags, dtype=np.float32),
            "ok": ok_ep,
            "color": cname,
        }

    ra = _run_ep(m_a, norm_a, 7)
    rb7 = _run_ep(m_b, norm_b, 7)
    rb6 = _run_ep(m_b, norm_b, 6)
    np.savez_compressed(
        out_npz,
        seed=seed,
        color=rb7["color"],
        a_frames=ra["frames"], a_lifts=ra["lifts"], a_ok=ra["ok"],
        b7_frames=rb7["frames"], b7_lifts=rb7["lifts"], b7_ok=rb7["ok"],
        b7_argb=rb7["a_rgb"], b7_ageo=rb7["a_geo"],
        b6_frames=rb6["frames"], b6_lifts=rb6["lifts"], b6_ok=rb6["ok"],
        b6_argb=rb6["a_rgb"], b6_ageo=rb6["a_geo"],
    )
    print(f"[CAPTURE-E13] seed={seed} ({rb7['color']}) a_s7={ra['ok']} b_s7={rb7['ok']} b_s6={rb6['ok']} -> {out_npz}", flush=True)


def capture_e14(work_dir: Path, e14_json: Path, out_npz: Path, dev_str: str = "cuda:0") -> None:
    d = json.loads(e14_json.read_text(encoding="utf-8"))
    # Compare best Dual-Stream vs matched Early-Fusion on p2_sim2real_dark_table (or p3_rgb_blackout)
    sm = d["summary"]
    use_flow = sm["e14d_pusht_sym_flow"]["overall_200"]["rate"] >= sm["e14b_pusht_sym_act"]["overall_200"]["rate"]
    k_early = "e14c_pusht_early_flow" if use_flow else "e14a_pusht_early_act"
    k_sym = "e14d_pusht_sym_flow" if use_flow else "e14b_pusht_sym_act"

    # Prioritize statistically dominant fault-tolerant suites (p4 D=0: 40%->88%, p3 RGB=0: 38%->76%, p1 clean: 38%->86%)
    chosen_suite, chosen_idx, cand = "p4_depth_dropout", 4, []
    for sk_try, sidx_try in [("p4_depth_dropout", 4), ("p3_rgb_blackout", 3), ("p1_clean", 1), ("p2_sim2real_dark_table", 2)]:
        re_s = {r["seed"]: r for r in d["rows"][k_early][sk_try]}
        rs_s = {r["seed"]: r for r in d["rows"][k_sym][sk_try]}
        c_try = [s for s in e14.SEEDS_PUSHT_50 if rs_s[s]["success"] and not re_s[s]["success"]]
        if c_try:
            chosen_suite, chosen_idx, cand = sk_try, sidx_try, c_try
            break
    seed = cand[0] if cand else e14.SEEDS_PUSHT_50[0]
    steps_ckpt = int(d["protocol"]["steps"])
    dev = torch.device(dev_str if torch.cuda.is_available() else "cpu")

    def _run_one(mk: str, suite_idx: int):
        ck = torch.load(str(work_dir / f"{mk}_{steps_ckpt}.pt"), map_location=dev, weights_only=False)
        model = e14.build_e14_model(mk).to(dev)
        model.load_state_dict(ck["model"])
        model.eval()
        norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
        is_flow = bool(ck["config"]["is_flow"])
        is_sym = bool(ck["config"]["is_sym"])

        env = e14.make_pusht_env_rgbd(camera_depths=True)
        env.reset()
        env.step(np.zeros(ACT_DIM, dtype=np.float32))
        env.hard_reset = False
        sim_m = env.sim.model
        zn = float(sim_m.vis.map.znear) * float(sim_m.stat.extent)
        zf = float(sim_m.vis.map.zfar) * float(sim_m.stat.extent)
        av_cam_id = sim_m.camera_name2id(CAMERA_MAIN)
        cube_bid = sim_m.body_name2id("cube_main")
        set_seed(env, seed)
        env.reset()
        if suite_idx == 2:
            rng = np.random.default_rng(seed * 131 + 2027)
            t_col = _TABLE_PALETTES[int(rng.integers(0, len(_TABLE_PALETTES)))].copy()
            t_col[:3] = np.clip(t_col[:3] + rng.uniform(-0.04, 0.04, size=3), 0.06, 0.90)
            f_col = _FLOOR_PALETTES[int(rng.integers(0, len(_FLOOR_PALETTES)))].copy()
            for gn, col in (("table_visual", t_col), ("floor", f_col)):
                gid = sim_m.geom_name2id(gn)
                sim_m.geom_matid[gid] = -1
                sim_m.geom_rgba[gid] = col
            sim_m.light_pos[0] = sim_m.light_pos[0] + rng.uniform([-0.65, -0.65, -0.22], [0.65, 0.65, 0.40])
            sim_m.light_diffuse[0] = np.clip(rng.uniform(0.42, 1.12, size=3), 0.28, 1.18)
            sim_m.light_ambient[0] = rng.uniform(0.0, 0.20, size=3)
            dpos = rng.uniform([-0.025, -0.025, -0.018], [0.025, 0.025, 0.018])
            sim_m.cam_pos[av_cam_id] = sim_m.cam_pos[av_cam_id] + dpos
            axis = rng.normal(size=3)
            axis /= max(np.linalg.norm(axis), 1e-8)
            ang = float(rng.uniform(-np.deg2rad(3.2), np.deg2rad(3.2)))
            dq = np.array([math.cos(ang / 2.0), *(math.sin(ang / 2.0) * axis)], dtype=np.float64)
            q_new = _quat_mul(dq, sim_m.cam_quat[av_cam_id])
            sim_m.cam_quat[av_cam_id] = q_new / max(np.linalg.norm(q_new), 1e-8)
            sim_m.body_mass[cube_bid] *= float(rng.uniform(0.65, 1.75))
            env.sim.forward()

        proxy = ZeroOracleEnvProxy(env, allowed_prefixes=("robot0_", "agentview_image", "agentview_depth"))
        obs_safe = proxy._filter(env._get_observations(force_update=True))
        prev_av = prev_d = None
        te = deque(maxlen=12)
        flow_buf, flow_ptr = None, 0
        gen = torch.Generator(device=dev).manual_seed(seed * 17 + suite_idx)
        hold = 0
        ok_ep = False
        frames, covs = [], []
        for t in range(MAX_STEPS):
            av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            if suite_idx == 3:
                av.fill(0.0)
            av_d = depth_to_disparity_clip(
                np.nan_to_num(np.asarray(obs_safe["agentview_depth"], dtype=np.float32), nan=1.0), CAMERA_MAIN, zn, zf
            )
            if prev_av is None:
                prev_av, prev_d = av.copy(), av_d.copy()
            st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
            st_t = torch.from_numpy(st).float().unsqueeze(0).to(dev)
            if is_flow:
                if flow_buf is None or flow_ptr >= 4:
                    with torch.no_grad():
                        if is_sym:
                            rgb8 = np.concatenate([prev_av, av, COORD2_NP], axis=0).astype(np.float32)
                            geo8 = build_geo8_np(prev_d, av_d)
                            ps, _ = model.sample(torch.from_numpy(rgb8).float().unsqueeze(0).to(dev),
                                                 torch.from_numpy(geo8).float().unsqueeze(0).to(dev), st_t, 6, gen)
                        else:
                            i10 = np.concatenate([prev_av, av, prev_d[None], av_d[None], COORD2_NP], axis=0).astype(np.float32)
                            ps = model.sample(torch.from_numpy(i10).float().unsqueeze(0).to(dev), st_t, 6, gen)
                    flow_buf = ps[0].cpu().numpy() * norm["act_scale"] + norm["act_center"]
                    flow_ptr = 0
                a = np.clip(flow_buf[flow_ptr], -1.0, 1.0)
                flow_ptr += 1
            else:
                with torch.no_grad():
                    if is_sym:
                        rgb8 = np.concatenate([prev_av, av, COORD2_NP], axis=0).astype(np.float32)
                        geo8 = build_geo8_np(prev_d, av_d)
                        pr, _ = model(torch.from_numpy(rgb8).float().unsqueeze(0).to(dev),
                                      torch.from_numpy(geo8).float().unsqueeze(0).to(dev), st_t)
                    else:
                        i10 = np.concatenate([prev_av, av, prev_d[None], av_d[None], COORD2_NP], axis=0).astype(np.float32)
                        pr = model(torch.from_numpy(i10).float().unsqueeze(0).to(dev), st_t)
                ch = pr[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
                te.append((t, ch))
                acts_k, ws_k = [], []
                for st_t0, c0 in te:
                    dt = t - st_t0
                    if 0 <= dt < CHUNK_LEN:
                        acts_k.append(c0[dt])
                        ws_k.append(math.exp(-0.025 * dt))
                ws = np.asarray(ws_k, dtype=np.float32)
                ws /= ws.sum()
                a = np.clip((np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0), -1.0, 1.0)
            prev_av, prev_d = av, av_d
            obs_safe, _, _, _ = proxy.step(a)
            done, hold, cov, _, _ = pusht_metrics(env, hold)
            if t % 2 == 0 or done:
                frames.append(_render_rgb(env, CAMERA_MAIN, 448))
                covs.append(float(cov))
            if done:
                ok_ep = True
                break
        env.close()
        return np.asarray(frames, dtype=np.uint8), np.asarray(covs, dtype=np.float32), ok_ep

    fe, ce, oke = _run_one(k_early, chosen_idx)
    fs, cs, oks = _run_one(k_sym, chosen_idx)
    np.savez_compressed(
        out_npz,
        seed=seed, suite=chosen_suite, k_early=k_early, k_sym=k_sym,
        e_frames=fe, e_covs=ce, e_ok=oke,
        s_frames=fs, s_covs=cs, s_ok=oks,
    )
    print(f"[CAPTURE-E14] seed={seed} suite={chosen_suite} {k_early}={oke} vs {k_sym}={oks} -> {out_npz}", flush=True)


def capture_e8d(e8d_json: Path, out_npz: Path) -> None:
    d = json.loads(e8d_json.read_text(encoding="utf-8"))
    # Pick an unseen seed (60100-60129) where E8d 1-Att succeeded with probes_used=1 & used_3d_aerial=True (prefer 60102 or 60100!)
    ok_rows = [r for r in d["rows_1att"] if r["seed"] >= 60100 and r["success"] and r.get("used_3d_aerial")]
    pref = [r for r in ok_rows if r["seed"] in (60102, 60100, 60101, 60104, 60108)]
    row = pref[0] if pref else (ok_rows[0] if ok_rows else d["rows_1att"][0])
    seed = int(row["seed"])

    env = e8d.make_rgbd_twoarm_env(seed, horizon=4000)
    calib = e8d.calibrate_static_cell_cameras(env)
    e8d.set_twoarm_seed(env, seed)

    # Record every 14th step high-res agentview + frontview while running pure zero-oracle E8d!
    av_frames, fv_frames, g0s, g1s, hrels = [], [], [], [], []
    step_cnt = [0]

    class _RecProxy(e8d.StrictZeroOracleRGBDProxy):
        def step(self, action):
            obs, done = super().step(action)
            step_cnt[0] += 1
            if obs is not None and (step_cnt[0] % 14 == 0):
                av_frames.append(_render_rgb(env, "agentview", 448))
                fv_frames.append(_render_rgb(env, "frontview", 448))
                g0s.append(float(e8d.grip(obs, 0)))
                g1s.append(float(e8d.grip(obs, 1)))
                ti = env._get_task_info()
                hrels.append(float(ti[2] - ti[3]))
            return obs, done

    proxy = _RecProxy(env)
    tracker = e8d.PointCloudHammerTracker(calib)
    res = e8d.run_e8d_attempt(proxy, tracker, e8d.PROFILES[0])
    ok = bool(env._check_success())
    av_frames.append(_render_rgb(env, "agentview", 448))
    fv_frames.append(_render_rgb(env, "frontview", 448))
    ti = env._get_task_info()
    g0s.append(g0s[-1] if g0s else 0.0)
    g1s.append(g1s[-1] if g1s else 0.0)
    hrels.append(float(ti[2] - ti[3]))
    env.close()

    np.savez_compressed(
        out_npz,
        seed=seed, ok=ok, probes=int(res.get("probes_used", 1)),
        av_frames=np.asarray(av_frames, dtype=np.uint8),
        fv_frames=np.asarray(fv_frames, dtype=np.uint8),
        g0s=np.asarray(g0s, dtype=np.float32),
        g1s=np.asarray(g1s, dtype=np.float32),
        hrels=np.asarray(hrels, dtype=np.float32),
    )
    print(f"[CAPTURE-E8d] seed={seed} ok={ok} n_frames={len(av_frames)} -> {out_npz}", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--which", choices=["e13", "e14", "e8d", "all"], default="all")
    ap.add_argument("--out-dir", type=Path, default=REPO_ROOT / "_video_frames")
    ap.add_argument("--device", default="cuda:0")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.which in ("e8d", "all"):
        capture_e8d(REPO_ROOT / "05_关键证据/ext_e8d_twoarm_depth_servo.json", args.out_dir / "e8d_frames.npz")
    if args.which in ("e13", "all"):
        capture_e13(REPO_ROOT / "_work_e13", REPO_ROOT / "05_关键证据/ext_e13_sym_cmd_rgbd.json", args.out_dir / "e13_frames.npz", args.device)
    if args.which in ("e14", "all"):
        capture_e14(REPO_ROOT / "_work_e14", REPO_ROOT / "05_关键证据/ext_e14_pusht_dualstream.json", args.out_dir / "e14_frames.npz", args.device)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
