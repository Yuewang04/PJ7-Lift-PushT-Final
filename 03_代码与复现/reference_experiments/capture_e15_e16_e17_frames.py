#!/usr/bin/env python3
"""Capture synchronized 448x448 MuJoCo rollout frame bundles (.npz) for E15, E16, and E17."""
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
    os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

import numpy as np
import torch

REF_DIR = Path(__file__).resolve().parent
CODE_DIR = REF_DIR.parent
for _p in (str(CODE_DIR), str(REF_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from pj7.config import ACT_DIM, CAM_SIZE, CAMERA_MAIN, CAMERA_WRIST, CHUNK_LEN, COLOR_UNSEEN_SEEDS_50, MAX_STEPS  # noqa: E402
from pj7.envs import ZeroOracleEnvProxy, get_proprio_state, lift_metrics, pusht_metrics, set_cube_color, set_seed  # noqa: E402
from pj7.vision import COORD2_NP  # noqa: E402
from run_e10_sim2real_dr_rgbd import (  # noqa: E402
    E10_COLOR_MAP,
    UNSEEN_COLORS,
    depth_to_disparity_clip,
    make_lift_env_rgbd,
)
from run_e12_causal_rgbd import build_geo8_np  # noqa: E402
import run_e13_sym_cmd_rgbd as e13  # noqa: E402
import run_e14_pusht_dualstream as e14  # noqa: E402
import run_e15_self_certifying_routing as e15  # noqa: E402
import run_e16_world_action_model as e16  # noqa: E402
import run_e17_transfer_and_depth_anything as e17  # noqa: E402


def _render_rgb(env, cam: str, size: int = 448) -> np.ndarray:
    img = env.sim.render(width=size, height=size, camera_name=cam)
    return np.asarray(img[::-1], dtype=np.uint8).copy()


def _setup_lift_env(suite_idx: int, seed_idx: int, seed: int):
    env = make_lift_env_rgbd(camera_depths=True)
    env.reset()
    env.step(np.zeros(ACT_DIM, dtype=np.float32))
    env.hard_reset = False
    sim_m = env.sim.model
    av_cam_id = sim_m.camera_name2id(CAMERA_MAIN)
    cube_bid = sim_m.body_name2id("cube_main")
    orig_geoms = {
        gn: (sim_m.geom_name2id(gn), int(sim_m.geom_matid[sim_m.geom_name2id(gn)]),
             sim_m.geom_rgba[sim_m.geom_name2id(gn)].copy(), sim_m.geom_friction[sim_m.geom_name2id(gn)].copy())
        for gn in ("cube_g0", "cube_g0_vis", "table_visual", "table_collision", "floor")
    }
    e13._W13.update(
        env=env,
        proxy=ZeroOracleEnvProxy(env, allowed_prefixes=("robot0_", "agentview_image", "agentview_depth")),
        av_cam_id=av_cam_id, cube_bid=cube_bid, orig_geoms=orig_geoms,
        orig_cam_pos=sim_m.cam_pos[av_cam_id].copy(), orig_cam_quat=sim_m.cam_quat[av_cam_id].copy(),
        orig_light_pos=sim_m.light_pos.copy(), orig_light_diff=sim_m.light_diffuse.copy(),
        orig_light_amb=sim_m.light_ambient.copy(), orig_cube_mass=float(sim_m.body_mass[cube_bid]),
        znear=float(sim_m.vis.map.znear) * float(sim_m.stat.extent),
        zfar=float(sim_m.vis.map.zfar) * float(sim_m.stat.extent),
    )
    meta = e13._apply_e13_suite(suite_idx, seed_idx, seed)
    return env, e13._W13["proxy"], meta, e13._W13["znear"], e13._W13["zfar"]


def capture_e15(e13_ckpt: Path, e15_json: Path, cert_json: Path, out_npz: Path, dev_str: str = "cpu"):
    d = json.loads(e15_json.read_text(encoding="utf-8"))
    certs = json.loads(cert_json.read_text(encoding="utf-8"))
    dev = torch.device(dev_str if (dev_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    model, norm, _ = e13.load_e13_checkpoint(e13_ckpt, dev)

    # Pick paired seed for Scene 1 (f4_silent_depth_frozen: baseline 4% FAIL vs ours 92% PASS!)
    suite1 = "f4_silent_depth_frozen"
    r_base = {r["seed"]: r for r in d["lift"]["rows"]["baseline_e13c_std"][suite1]}
    r_ours = {r["seed"]: r for r in d["lift"]["rows"]["ours_e15_sc_pr_act"][suite1]}
    cand1 = [s for s in COLOR_UNSEEN_SEEDS_50 if r_ours[s]["success"] and not r_base[s]["success"]]
    seed1 = cand1[0] if cand1 else COLOR_UNSEEN_SEEDS_50[0]
    sidx1 = COLOR_UNSEEN_SEEDS_50.index(seed1)

    # Pick paired seed for Scene 2 (f7_dual_fault_safehold: ours triggers Safe-Hold, low disp)
    r7_ours = {r["seed"]: r for r in d["lift"]["rows"]["ours_e15_sc_pr_act"]["f7_dual_fault_safehold"]}
    r7_base = {r["seed"]: r for r in d["lift"]["rows"]["baseline_e13c_std"]["f7_dual_fault_safehold"]}
    cand2 = sorted(
        [s for s in COLOR_UNSEEN_SEEDS_50 if r7_ours[s]["safehold_triggered"]],
        key=lambda s: r7_base[s]["post_fault_disp_cm"] - r7_ours[s]["post_fault_disp_cm"],
        reverse=True,
    )
    seed2 = cand2[0] if cand2 else COLOR_UNSEEN_SEEDS_50[1]
    sidx2 = COLOR_UNSEEN_SEEDS_50.index(seed2)

    def _run_lift_ep(suite: str, seed_idx: int, seed: int, use_cert: bool):
        env, proxy, meta, zn, zf = _setup_lift_env(1, seed_idx, seed)
        obs_safe, cube0_z = meta["obs_safe"], meta["cube0_z"]
        rng = np.random.default_rng(seed * 211 + e15.LIFT_FAULT_SUITES.index(suite) * 4099)
        frozen_buf = {}
        router = e15.SelfCertifyingRouter(
            e15.NormalManifoldCertificate(certs["lift"]["rgb"]),
            e15.NormalManifoldCertificate(certs["lift"]["geo"]),
            use_stale_check=True,
            enable_safehold=True,
        ) if use_cert else None
        te = deque(maxlen=12)
        hold = 0
        ok_ep = False
        last_grip = -1.0
        prev_eef = np.asarray(obs_safe["robot0_eef_pos"], dtype=np.float32).copy()
        cum_disp = 0.0
        frames, lifts, disps, sh_flags, w_geos, scores_g = [], [], [], [], [], []

        max_t = 55 if suite == "f7_dual_fault_safehold" else MAX_STEPS
        for t in range(max_t):
            av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            wr = np.asarray(obs_safe["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            av_d = depth_to_disparity_clip(np.nan_to_num(np.asarray(obs_safe["agentview_depth"], dtype=np.float32), nan=1.0), CAMERA_MAIN, zn, zf)
            wr_d = depth_to_disparity_clip(np.nan_to_num(np.asarray(obs_safe["robot0_eye_in_hand_depth"], dtype=np.float32), nan=1.0), CAMERA_WRIST, zn, zf)
            av, wr, av_d, wr_d, _, _ = e15._inject_lift_fault(suite, t, av, wr, av_d, wr_d, rng, frozen_buf)
            eef = np.asarray(obs_safe["robot0_eef_pos"], dtype=np.float32)
            st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
            st_t = torch.from_numpy(st).float().unsqueeze(0).to(dev)
            rgb8 = np.concatenate([av, wr, COORD2_NP], axis=0).astype(np.float32)
            geo8 = build_geo8_np(av_d, wr_d)

            sh_now, wg_now, sg_now = False, 0.85, 0.0
            if not use_cert:
                with torch.no_grad():
                    pred, aux = model(torch.from_numpy(rgb8).unsqueeze(0).to(dev), torch.from_numpy(geo8).unsqueeze(0).to(dev), st_t)
                wg_now = float(aux["g_geo"].item())
                ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
                te.append((t, ch))
                acts_k = [c0[t - t0] for t0, c0 in te if 0 <= t - t0 < CHUNK_LEN]
                ws_k = np.asarray([math.exp(-0.025 * (t - t0)) for t0, _ in te if 0 <= t - t0 < CHUNK_LEN], dtype=np.float32)
                ws_k /= ws_k.sum()
                a = np.clip((np.stack(acts_k, axis=0) * ws_k[:, None]).sum(axis=0), -1.0, 1.0)
                last_grip = float(a[-1])
            else:
                pred_np, info = router.step_route(model, rgb8, geo8, rgb8[:6], geo8[:6], st_t, eef, dev)
                wg_now, sg_now, sh_now = info["w_geo"], info["score_g"], info["safehold"]
                if info["switched"]:
                    te.clear()
                if sh_now:
                    a = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, last_grip], dtype=np.float32)
                else:
                    ch = pred_np * norm["act_std"] + norm["act_mean"]
                    te.append((t, ch))
                    acts_k = [c0[t - t0] for t0, c0 in te if 0 <= t - t0 < CHUNK_LEN]
                    ws_k = np.asarray([math.exp(-0.025 * (t - t0)) for t0, _ in te if 0 <= t - t0 < CHUNK_LEN], dtype=np.float32)
                    ws_k /= ws_k.sum()
                    a = np.clip((np.stack(acts_k, axis=0) * ws_k[:, None]).sum(axis=0), -1.0, 1.0)
                    last_grip = float(a[-1])

            obs_safe, _, _, _ = proxy.step(a)
            cur_eef = np.asarray(obs_safe["robot0_eef_pos"], dtype=np.float32)
            if t >= 4:
                cum_disp += float(np.linalg.norm(cur_eef - prev_eef)) * 100.0
            prev_eef = cur_eef.copy()
            ok, hold, lift, _ = lift_metrics(env._get_observations(force_update=False), cube0_z, hold)
            if t % 2 == 0 or ok:
                frames.append(_render_rgb(env, CAMERA_MAIN, 448))
                lifts.append(float(lift))
                disps.append(float(cum_disp))
                sh_flags.append(bool(sh_now))
                w_geos.append(float(wg_now))
                scores_g.append(float(sg_now))
            if ok:
                ok_ep = True
                break
        env.close()
        return {
            "frames": np.asarray(frames, dtype=np.uint8),
            "lifts": np.asarray(lifts, dtype=np.float32),
            "disps": np.asarray(disps, dtype=np.float32),
            "sh": np.asarray(sh_flags, dtype=np.bool_),
            "w_geo": np.asarray(w_geos, dtype=np.float32),
            "score_g": np.asarray(scores_g, dtype=np.float32),
            "ok": ok_ep,
            "color": meta["color"],
        }

    s1_b = _run_lift_ep(suite1, sidx1, seed1, False)
    s1_o = _run_lift_ep(suite1, sidx1, seed1, True)
    s2_b = _run_lift_ep("f7_dual_fault_safehold", sidx2, seed2, False)
    s2_o = _run_lift_ep("f7_dual_fault_safehold", sidx2, seed2, True)
    out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out_npz,
        suite1=suite1, seed1=seed1, color1=s1_o["color"],
        s1_b_frames=s1_b["frames"], s1_b_lifts=s1_b["lifts"], s1_b_ok=s1_b["ok"],
        s1_o_frames=s1_o["frames"], s1_o_lifts=s1_o["lifts"], s1_o_ok=s1_o["ok"], s1_o_wgeo=s1_o["w_geo"],
        seed2=seed2, color2=s2_o["color"],
        s2_b_frames=s2_b["frames"], s2_b_disps=s2_b["disps"],
        s2_o_frames=s2_o["frames"], s2_o_disps=s2_o["disps"], s2_o_sh=s2_o["sh"],
    )
    print(f"[CAPTURE-E15] s1=#{seed1} base={s1_b['ok']} ours={s1_o['ok']} | s2=#{seed2} disp={s2_b['disps'][-1]:.1f}->{s2_o['disps'][-1]:.1f}cm", flush=True)


def capture_e16(work_e16: Path, e16_json: Path, out_npz: Path, dev_str: str = "cpu"):
    d = json.loads(e16_json.read_text(encoding="utf-8"))
    dev = torch.device(dev_str if (dev_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")

    # Capture headline Track A Lift 20-demo breakthrough (e16a_act_20d FAIL vs e16b_wam_act_20d PASS)
    ta = d["track_a_lift_20demos"]
    cand_pairs = []
    for cname in ("blue", "green", "yellow", "red"):
        ra = {r["seed"]: r for r in ta["rows"]["e16a_act_20d"]["color4"][cname]}
        rb = {r["seed"]: r for r in ta["rows"]["e16b_wam_act_20d"]["color4"][cname]}
        for s in COLOR_UNSEEN_SEEDS_50:
            if rb[s]["success"] and not ra[s]["success"]:
                cand_pairs.append((cname, s))
    if not cand_pairs:
        cand_pairs = [("blue", COLOR_UNSEEN_SEEDS_50[0])]

    steps_a = int(ta["train"]["e16b_wam_act_20d"]["steps"])
    ck_a = torch.load(str(work_e16 / f"e16a_act_20d_{steps_a}.pt"), map_location=dev, weights_only=False)
    ck_b = torch.load(str(work_e16 / f"e16b_wam_act_20d_{steps_a}.pt"), map_location=dev, weights_only=False)
    m_a = e16.WAMCoordConvACT(use_world_model=False).to(dev)
    m_a.load_state_dict(ck_a["model"]); m_a.eval()
    m_b = e16.WAMCoordConvACT(use_world_model=True).to(dev)
    m_b.load_state_dict(ck_b["model"]); m_b.eval()
    nm_a = {k: np.asarray(v, dtype=np.float32) for k, v in ck_a["norm"].items()}
    nm_b = {k: np.asarray(v, dtype=np.float32) for k, v in ck_b["norm"].items()}

    def _run_lift20(model, norm, cname: str, sd: int):
        env = make_lift_env_rgbd(camera_depths=False)
        env.reset()
        env.step(np.zeros(ACT_DIM, dtype=np.float32))
        env.hard_reset = False
        set_seed(env, sd)
        obs = env.reset()
        cube0_z = float(np.asarray(obs["cube_pos"])[2])
        if e16.COLOR4_RGBA[cname] is not None:
            set_cube_color(env, e16.COLOR4_RGBA[cname])
        env.sim.forward()
        proxy = ZeroOracleEnvProxy(env, allowed_prefixes=("robot0_", "agentview_image", "frontview_image"))
        obs_safe = proxy._filter(env._get_observations(force_update=True))
        te = deque(maxlen=12)
        hold = 0
        ok_ep = False
        frames, lifts = [], []
        for t in range(MAX_STEPS):
            av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            wr = np.asarray(obs_safe["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            rgb8 = np.concatenate([av, wr, COORD2_NP], axis=0).astype(np.float32)
            st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pred = model(torch.from_numpy(rgb8).unsqueeze(0).to(dev), torch.from_numpy(st).float().unsqueeze(0).to(dev))
            ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            te.append((t, ch))
            acts_k = [c0[t - t0] for t0, c0 in te if 0 <= t - t0 < CHUNK_LEN]
            ws_k = np.asarray([math.exp(-0.025 * (t - t0)) for t0, _ in te if 0 <= t - t0 < CHUNK_LEN], dtype=np.float32)
            ws_k /= ws_k.sum()
            a = np.clip((np.stack(acts_k, axis=0) * ws_k[:, None]).sum(axis=0), -1.0, 1.0)
            obs_safe, _, _, _ = proxy.step(a)
            ok, hold, lift, _ = lift_metrics(env._get_observations(force_update=False), cube0_z, hold)
            if t % 2 == 0 or ok:
                frames.append(_render_rgb(env, CAMERA_MAIN, 448))
                lifts.append(float(lift))
            if ok:
                ok_ep = True
                break
        env.close()
        return {"frames": np.asarray(frames, dtype=np.uint8), "lifts": np.asarray(lifts, dtype=np.float32), "ok": ok_ep}

    chosen_color, seed, ra, rb = cand_pairs[0][0], cand_pairs[0][1], None, None
    for cname, sd in cand_pairs[:10]:
        rb_try = _run_lift20(m_b, nm_b, cname, sd)
        if not rb_try["ok"]:
            continue
        ra_try = _run_lift20(m_a, nm_a, cname, sd)
        chosen_color, seed, ra, rb = cname, sd, ra_try, rb_try
        if not ra_try["ok"]:
            break
    if ra is None:
        ra = _run_lift20(m_a, nm_a, chosen_color, seed)
        rb = _run_lift20(m_b, nm_b, chosen_color, seed)
    out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out_npz,
        mode="lift_20d", tag=chosen_color, seed=seed,
        l_frames=ra["frames"], l_lifts=ra["lifts"], l_ok=ra["ok"],
        r_frames=rb["frames"], r_lifts=rb["lifts"], r_ok=rb["ok"],
    )
    print(f"[CAPTURE-E16] Lift20 {chosen_color} #{seed} bc={ra['ok']} wam={rb['ok']} -> {out_npz}", flush=True)


def capture_e17(work_e17: Path, e13_ckpt: Path, e17_json: Path, out_npz: Path, dev_str: str = "cuda:1"):
    """Capture 2-scene E17 bundle:
    Scene 1 (Part A): Frozen ResNet18 trainBN drift trap (28.0% FAIL) vs evalBN lock (55.3% PASS) on identical seed!
    Scene 2 (Part B): Monocular Depth-Anything-V2 PseudoGeo (34.7% FAIL + live DAv2 PiP) vs Hardware RGB-D E13c (98% PASS + hardware disp PiP)!
    """
    d = json.loads(e17_json.read_text(encoding="utf-8"))
    dev = torch.device(dev_str if (dev_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")

    # ---- Scene 1: Part A BN Drift Trap (e17c_frozen_trainbn FAIL vs e17b_frozen_evalbn PASS) ----
    steps_a = int(d["part_a_transfer_bn_audit"]["train"]["e17b_frozen_evalbn"]["steps"])
    m_tr, nm_tr = _load_e17a_ckpt(work_e17 / f"e17c_frozen_trainbn_{steps_a}.pt", dev)
    m_ev, nm_ev = _load_e17a_ckpt(work_e17 / f"e17b_frozen_evalbn_{steps_a}.pt", dev)
    cands_a = []
    for cname in ("blue", "green", "red", "yellow"):
        r_tr = {r["seed"]: r for r in d["part_a_transfer_bn_audit"]["rows"]["e17c_frozen_trainbn"]["color4"][cname]}
        r_ev = {r["seed"]: r for r in d["part_a_transfer_bn_audit"]["rows"]["e17b_frozen_evalbn"]["color4"][cname]}
        for s in COLOR_UNSEEN_SEEDS_50:
            if (not r_tr[s]["success"]) and r_ev[s]["success"]:
                cands_a.append((cname, s))

    def _run_e17a(model, norm, cname: str, seed: int):
        env = make_lift_env_rgbd(camera_depths=False)
        set_seed(env, seed)
        obs = env.reset()
        cube0_z = float(np.asarray(obs["cube_pos"])[2])
        if e17.COLOR4_RGBA[cname] is not None:
            set_cube_color(env, e17.COLOR4_RGBA[cname])
        env.sim.forward()
        proxy = ZeroOracleEnvProxy(env, allowed_prefixes=("robot0_", "agentview_image"))
        obs_safe = proxy._filter(env._get_observations(force_update=True))
        te = deque(maxlen=12)
        hold, ok_ep = 0, False
        frames, lifts = [], []
        for t in range(MAX_STEPS):
            av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            wr = np.asarray(obs_safe["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            img6 = np.concatenate([av, wr], axis=0).astype(np.float32)
            st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pred = model(torch.from_numpy(img6).unsqueeze(0).to(dev), torch.from_numpy(st).float().unsqueeze(0).to(dev))
            ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            te.append((t, ch))
            acts_k = [c0[t - t0] for t0, c0 in te if 0 <= t - t0 < CHUNK_LEN]
            ws_k = np.asarray([math.exp(-0.025 * (t - t0)) for t0, _ in te if 0 <= t - t0 < CHUNK_LEN], dtype=np.float32)
            ws_k /= ws_k.sum()
            a = np.clip((np.stack(acts_k, axis=0) * ws_k[:, None]).sum(axis=0), -1.0, 1.0)
            obs_safe, _, _, _ = proxy.step(a)
            ok, hold, lift, _ = lift_metrics(env._get_observations(force_update=False), cube0_z, hold)
            if t % 2 == 0 or ok:
                frames.append(_render_rgb(env, CAMERA_MAIN, 448))
                lifts.append(float(lift))
            if ok:
                ok_ep = True
                break
        env.close()
        return {"frames": np.asarray(frames, dtype=np.uint8), "lifts": np.asarray(lifts, dtype=np.float32), "ok": ok_ep}

    s1_color, s1_seed = cands_a[0] if cands_a else ("blue", COLOR_UNSEEN_SEEDS_50[0])
    s1_l, s1_r = None, None
    for cn, sd in cands_a[:10]:
        rl_t = _run_e17a(m_tr, nm_tr, cn, sd)
        rr_t = _run_e17a(m_ev, nm_ev, cn, sd)
        if (not rl_t["ok"]) and rr_t["ok"]:
            s1_color, s1_seed, s1_l, s1_r = cn, sd, rl_t, rr_t
            break
    if s1_l is None:
        s1_l = _run_e17a(m_tr, nm_tr, s1_color, s1_seed)
        s1_r = _run_e17a(m_ev, nm_ev, s1_color, s1_seed)

    # ---- Scene 2: Part B DAv2 Monocular Pseudo-Depth (FAIL + DAv2 PiP) vs Hardware RGB-D E13c (PASS + HW Disp PiP) ----
    e13_m, norm_e13, _ = e13.load_e13_checkpoint(e13_ckpt, dev)
    steps_b = int(d["part_b_depth_anything_v2"]["train"]["steps"])
    ck_pg = torch.load(str(work_e17 / f"e17g_dav2_pseudogeo_{steps_b}.pt"), map_location=dev, weights_only=False)
    pg_m = e13._ModalityPureACT(in_ch=8, state_dim=16, act_dim=ACT_DIM, chunk_len=CHUNK_LEN, hidden=192).to(dev)
    pg_m.load_state_dict(ck_pg["model"]); pg_m.eval()
    norm_pg = {k: np.asarray(v, dtype=np.float32) for k, v in ck_pg["norm"].items()}
    dav2 = e17.DepthAnythingV2Wrapper(dev, proc_size=140)

    r_pg = {r["seed"]: r for r in d["part_b_depth_anything_v2"]["rows"]["e17g_dav2_pseudogeo"]["s5_all_compound"]}
    cands_b = [s for s in COLOR_UNSEEN_SEEDS_50 if not r_pg[s]["success"]]

    def _run_e17b(seed: int, use_hw_rgbd: bool):
        seed_idx = COLOR_UNSEEN_SEEDS_50.index(seed)
        env, proxy, meta, zn, zf = _setup_lift_env(5, seed_idx, seed)
        obs_safe, cube0_z = meta["obs_safe"], meta["cube0_z"]
        te = deque(maxlen=12)
        hold, ok_ep = 0, False
        frames, lifts, pds_vis = [], [], []
        for t in range(MAX_STEPS):
            av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            wr = np.asarray(obs_safe["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            with torch.no_grad():
                if not use_hw_rgbd:
                    pair = torch.from_numpy(np.stack([av, wr], axis=0)).float().to(dev)
                    pds = dav2.predict_disparity_batch(pair).cpu().numpy()
                    pd_vis = (pds[0] * 255.0).clip(0, 255).astype(np.uint8)
                    geo8 = build_geo8_np(pds[0], pds[1])
                    st_pg = (get_proprio_state(obs_safe) - norm_pg["state_mean"]) / norm_pg["state_std"]
                    pred = pg_m(torch.from_numpy(geo8).unsqueeze(0).to(dev), torch.from_numpy(st_pg).float().unsqueeze(0).to(dev))
                    ch = pred[0].cpu().numpy() * norm_pg["act_std"] + norm_pg["act_mean"]
                else:
                    av_d = depth_to_disparity_clip(np.nan_to_num(np.asarray(obs_safe["agentview_depth"], dtype=np.float32), nan=1.0), CAMERA_MAIN, zn, zf)
                    wr_d = depth_to_disparity_clip(np.nan_to_num(np.asarray(obs_safe["robot0_eye_in_hand_depth"], dtype=np.float32), nan=1.0), CAMERA_WRIST, zn, zf)
                    pd_vis = (av_d * 255.0).clip(0, 255).astype(np.uint8)
                    rgb8 = np.concatenate([av, wr, COORD2_NP], axis=0).astype(np.float32)
                    geo8 = build_geo8_np(av_d, wr_d)
                    st_e = (get_proprio_state(obs_safe) - norm_e13["state_mean"]) / norm_e13["state_std"]
                    pred, _ = e13_m(torch.from_numpy(rgb8).unsqueeze(0).to(dev), torch.from_numpy(geo8).unsqueeze(0).to(dev), torch.from_numpy(st_e).float().unsqueeze(0).to(dev))
                    ch = pred[0].cpu().numpy() * norm_e13["act_std"] + norm_e13["act_mean"]
            te.append((t, ch))
            acts_k = [c0[t - t0] for t0, c0 in te if 0 <= t - t0 < CHUNK_LEN]
            ws_k = np.asarray([math.exp(-0.025 * (t - t0)) for t0, _ in te if 0 <= t - t0 < CHUNK_LEN], dtype=np.float32)
            ws_k /= ws_k.sum()
            a = np.clip((np.stack(acts_k, axis=0) * ws_k[:, None]).sum(axis=0), -1.0, 1.0)
            obs_safe, _, _, _ = proxy.step(a)
            ok, hold, lift, _ = lift_metrics(env._get_observations(force_update=False), cube0_z, hold)
            if t % 2 == 0 or ok:
                frames.append(_render_rgb(env, CAMERA_MAIN, 448))
                lifts.append(float(lift))
                pds_vis.append(pd_vis)
            if ok:
                ok_ep = True
                break
        env.close()
        return {"frames": np.asarray(frames, dtype=np.uint8), "lifts": np.asarray(lifts, dtype=np.float32),
                "pds": np.asarray(pds_vis, dtype=np.uint8), "ok": ok_ep, "color": meta["color"]}

    s2_seed = cands_b[0] if cands_b else COLOR_UNSEEN_SEEDS_50[0]
    s2_l, s2_r = None, None
    for sd in cands_b[:8]:
        rl_t = _run_e17b(sd, False)
        rr_t = _run_e17b(sd, True)
        if (not rl_t["ok"]) and rr_t["ok"]:
            s2_seed, s2_l, s2_r = sd, rl_t, rr_t
            break
    if s2_l is None:
        s2_l = _run_e17b(s2_seed, False)
        s2_r = _run_e17b(s2_seed, True)

    out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out_npz,
        s1_color=s1_color, s1_seed=s1_seed,
        s1_l_frames=s1_l["frames"], s1_l_lifts=s1_l["lifts"], s1_l_ok=s1_l["ok"],
        s1_r_frames=s1_r["frames"], s1_r_lifts=s1_r["lifts"], s1_r_ok=s1_r["ok"],
        s2_suite="s5_all_compound", s2_seed=s2_seed, s2_color=s2_r["color"],
        s2_l_frames=s2_l["frames"], s2_l_lifts=s2_l["lifts"], s2_l_ok=s2_l["ok"], s2_l_pds=s2_l["pds"],
        s2_r_frames=s2_r["frames"], s2_r_lifts=s2_r["lifts"], s2_r_ok=s2_r["ok"], s2_r_pds=s2_r["pds"],
    )
    print(f"[CAPTURE-E17] S1(BN) {s1_color}#{s1_seed} trainBN={s1_l['ok']} evalBN={s1_r['ok']} | S2(s5) {s2_r['color']}#{s2_seed} dav2={s2_l['ok']} hwE13c={s2_r['ok']} -> {out_npz}", flush=True)


def _load_e17a_ckpt(path: Path, dev: torch.device):
    ck = torch.load(str(path), map_location=dev, weights_only=False)
    m = e17.ResNet18DualCamACT(pretrained=False).to(dev)
    m.load_state_dict(ck["model"])
    m.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    return m, norm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--only", type=str, default="all")
    args = ap.parse_args()
    ev = args.root / "05_关键证据"
    vf = args.root / "_video_frames"
    if args.only in ("all", "e15"):
        capture_e15(
            args.root / "_work_e13/e13c_pr_dual_expert_14000.pt",
            ev / "ext_e15_self_certifying_routing.json",
            ev / "_e15_certificates.json",
            vf / "e15_frames.npz",
            dev_str="cpu",
        )
    if args.only in ("all", "e16"):
        capture_e16(
            args.root / "_work_e16",
            ev / "ext_e16_world_action_model.json",
            vf / "e16_frames.npz",
            dev_str="cpu",
        )
    if args.only in ("all", "e17"):
        capture_e17(
            args.root / "_work_e17",
            args.root / "_work_e13/e13c_pr_dual_expert_14000.pt",
            ev / "ext_e17_transfer_and_depth_anything.json",
            vf / "e17_frames.npz",
            dev_str="cuda:1",
        )


if __name__ == "__main__":
    main()
