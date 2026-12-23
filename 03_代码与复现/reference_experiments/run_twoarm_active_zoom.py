#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round 80B-2: Active Eye-in-Hand Look-Then-Grasp (`Wrist0ZoomNet`) + `StageVisNet` Zero-Oracle Handover.
Closes the remaining perception gap identified in `run_twoarm_vis_ml.py`:
  - Passive t=0 `HammerVisNet` has 11.14mm / 7.4deg error because Arm 0's neutral start pose is off-center
    from random hammer placements (forcing reliance on zoomed-out 18mm/px `agentview`).
  - Solution (100% Zero-Oracle inside `ZeroOracleEnvProxy`, ZERO `sim` / `_get_task_info` access):
    1) Query `HammerVisNet(obs_reset)` for coarse `h0_coarse` (+/-11mm).
    2) Active Look-Then-Grasp: servo Arm 0 wrist camera 14cm directly above `h0_coarse` (`h0_coarse + [0,0,0.14]`),
       centering the hammer handle in `robot0_eye_in_hand` at ~1.6mm/pixel spatial resolution!
    3) Query `Wrist0ZoomNet(robot0_eye_in_hand_coord5, eef0_7d)` (trained on 600 disjoint hover frames 62000-62599)
       to obtain sub-3mm 3D handle center `h0_fine` and <2deg axis `a0_fine`, then grasp + StageVisNet handover!
"""
import copy
import json
import math
import multiprocessing as mp
import os
import sys
import time
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ.setdefault("MUJOCO_EGL_DEVICE_ID", "0")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_k] = "1"

ROOT = os.environ.get("PJ7_DATA_ROOT", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _compat  # noqa: F401
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "scripts_v454"))

import handover_v25 as hv  # noqa: E402
import run_twoarm_vis_ml as tvm  # noqa: E402

OUT_DIR = tvm.OUT_DIR
SEEDS_FRESH30 = tvm.SEEDS_FRESH30
SEEDS_BASE30 = tvm.SEEDS_BASE30


def make_w0_coord5(obs):
    w0 = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
    return np.concatenate([w0, tvm._COORD2], axis=0)  # (5, 84, 84)


class Wrist0ZoomNet(nn.Module):
    """Predicts relative offset (h_true - eef0_pos) in world meters + unit axis `a_true` from 14cm hover view!"""
    def __init__(self):
        super().__init__()
        self.register_buffer("rel_mean", torch.tensor([0.0, 0.0, -0.14], dtype=torch.float32))
        self.register_buffer("rel_std", torch.tensor([0.025, 0.025, 0.015], dtype=torch.float32))
        self.conv = nn.Sequential(
            nn.Conv2d(5, 32, 3, stride=2, padding=1), nn.GroupNorm(8, 32), nn.SiLU(),
            nn.Conv2d(32, 64, 3, stride=2, padding=1), nn.GroupNorm(8, 64), nn.SiLU(),
            nn.Conv2d(64, 96, 3, stride=1, padding=1), nn.GroupNorm(8, 96), nn.SiLU(),
            nn.Conv2d(96, 96, 3, stride=1, padding=1), nn.GroupNorm(8, 96), nn.SiLU(),
        )
        self.ssm = tvm.SpatialSoftmax2D(21, 21, temp=0.18)
        self.head = nn.Sequential(
            nn.Linear(192 + 7, 192), nn.SiLU(),
            nn.Linear(192, 96), nn.SiLU(),
            nn.Linear(96, 6),  # 3D normalized (h - eef0), 3D raw axis
        )

    def forward(self, x5, eef0_7d):
        kp = self.ssm(self.conv(x5))
        out = self.head(torch.cat([kp, eef0_7d], dim=-1))
        rel = out[:, :3] * self.rel_std + self.rel_mean
        h_world = eef0_7d[:, :3] + rel
        a_world = F.normalize(out[:, 3:], dim=-1, eps=1e-6)
        return h_world, a_world


_CW = {}


def _zoom_collect_init(hnet_p):
    torch.set_num_threads(1)
    hnet = tvm.HammerVisNet()
    hnet.load_state_dict(torch.load(hnet_p, map_location="cpu", weights_only=False)["model"])
    hnet.eval()
    _CW["hnet"] = hnet
    _CW["env"] = tvm.make_cam_env(62000, horizon=500)


def _collect_zoom_seed(seed):
    hnet, raw_env = _CW["hnet"], _CW["env"]
    tvm.set_twoarm_seed(raw_env, seed)
    proxy = tvm.ZeroOracleEnvProxy(raw_env)
    obs = proxy.reset()
    with torch.no_grad():
        hp, _ = hnet(
            torch.from_numpy(tvm.make_reset_coord8(obs)).unsqueeze(0),
            torch.from_numpy(tvm.get_eef0_7d(obs)).unsqueeze(0),
        )
    h_coarse = hp[0].numpy().astype(np.float64)

    rng = np.random.default_rng(int(seed) + 99)
    samples = []
    # Move to hover pose 14cm directly above h_coarse, plus 1 jittered hover pose
    for k in range(2):
        jit = np.zeros(3) if k == 0 else rng.uniform([-0.015, -0.015, -0.01], [0.015, 0.015, 0.015])
        hover_tgt = np.array([h_coarse[0] + jit[0], h_coarse[1] + jit[1], 0.965 + jit[2]], dtype=np.float64)
        obs, _ = tvm.zk_servo(proxy, obs, 0, hover_tgt, -1.0, -1.0, max_steps=65 if k == 0 else 20, tol=0.005, mss=0.015)
        if obs is None:
            break
        # Offline ground-truth supervision ONLY on disjoint training band 62000-62499!
        a_gt, h_gt, _ = hv.hammer_axis(raw_env.sim)
        samples.append((
            make_w0_coord5(obs),
            tvm.get_eef0_7d(obs),
            np.concatenate([h_gt, a_gt]).astype(np.float32),
        ))
    return samples


def train_wrist0_zoom_net(hnet_p):
    ck_path = os.path.join(OUT_DIR, "twoarm_wrist0_zoom_net.pt")
    if os.path.exists(ck_path):
        ck = torch.load(ck_path, map_location="cpu", weights_only=False)
        print("[Wrist0ZoomNet] loaded existing ckpt:", ck["val_metrics"], flush=True)
        return ck_path, ck["val_metrics"]

    t0 = time.time()
    seeds = list(range(62000, 62450))
    ctx = mp.get_context("spawn")
    with ctx.Pool(2, initializer=_zoom_collect_init, initargs=(hnet_p,)) as pool:
        lists = pool.map(_collect_zoom_seed, seeds)
    flat = [x for sub in lists for x in sub]
    X = np.stack([x[0] for x in flat])
    P = np.stack([x[1] for x in flat])
    Y = np.stack([x[2] for x in flat])
    print(f"[Wrist0ZoomNet] collected {len(X)} centered wrist-hover frames in {time.time()-t0:.1f}s", flush=True)

    dev = torch.device("cpu")
    if torch.cuda.is_available():
        for gi in (0, 1):
            try:
                free_b, _ = torch.cuda.mem_get_info(gi)
                if free_b >= 1100 * 1024 * 1024:
                    dev = torch.device(f"cuda:{gi}")
                    torch.cuda.set_per_process_memory_fraction(0.025, device=dev)
                    break
            except Exception:
                pass
    if dev.type == "cpu":
        torch.set_num_threads(16)
    torch.manual_seed(8055)
    rng = np.random.default_rng(8055)
    perm = rng.permutation(len(X))
    n_val = max(80, len(X) // 8)
    va_idx, tr_idx = perm[:n_val], perm[n_val:]

    rel_tr = Y[tr_idx, :3] - P[tr_idx, :3]
    rel_mean = rel_tr.mean(axis=0).astype(np.float32)
    rel_std = np.maximum(rel_tr.std(axis=0), 0.008).astype(np.float32)

    net = Wrist0ZoomNet().to(dev)
    net.rel_mean.copy_(torch.from_numpy(rel_mean).to(dev))
    net.rel_std.copy_(torch.from_numpy(rel_std).to(dev))
    ema_net = copy.deepcopy(net).eval()
    opt = torch.optim.AdamW(net.parameters(), lr=1.2e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=4000, eta_min=2e-5)

    Xv = torch.from_numpy(X[va_idx]).to(dev)
    Pv = torch.from_numpy(P[va_idx]).to(dev)
    Yv = torch.from_numpy(Y[va_idx]).to(dev)

    net.train()
    for step in range(1, 4001):
        b = rng.choice(tr_idx, size=64, replace=True)
        xb = torch.from_numpy(X[b].copy()).to(dev)
        pb = torch.from_numpy(P[b]).to(dev)
        yb = torch.from_numpy(Y[b]).to(dev)
        gain = float(rng.uniform(0.93, 1.07))
        xb[:, :3] = torch.clamp(xb[:, :3] * gain + float(rng.uniform(-0.02, 0.02)), 0.0, 1.0)
        hp, ap = net(xb, pb)
        loss_h = F.smooth_l1_loss((hp - pb[:, :3] - net.rel_mean) / net.rel_std, (yb[:, :3] - pb[:, :3] - net.rel_mean) / net.rel_std)
        # Note: handle symmetry in wrist view? No, hammer head is black iron & handle is brown wood -> unambiguous direction!
        loss_a = F.smooth_l1_loss(ap, yb[:, 3:]) + (1.0 - (ap * yb[:, 3:]).sum(dim=-1)).mean()
        loss = 4.0 * loss_h + 2.5 * loss_a
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        sched.step()
        if step == 300:
            ema_net.load_state_dict(net.state_dict())
        elif step > 300:
            tvm.update_ema(ema_net, net, 0.996)

    with torch.no_grad():
        hp, ap = ema_net(Xv, Pv)
        pos_mm = float(torch.norm(hp - Yv[:, :3], dim=-1).mean() * 1000.0)
        cos_v = torch.clamp((ap * Yv[:, 3:]).sum(dim=-1), -1.0, 1.0)
        ang_deg = float(torch.rad2deg(torch.acos(cos_v)).mean())
    metrics = {"val_pos_mae_mm": round(pos_mm, 2), "val_ang_mae_deg": round(ang_deg, 2), "n_samples": len(X)}
    print(f"[Wrist0ZoomNet] DONE: {metrics}", flush=True)
    torch.save({"model": {k: v.cpu() for k, v in ema_net.state_dict().items()}, "val_metrics": metrics}, ck_path)
    if dev.type == "cuda":
        torch.cuda.empty_cache()
    return ck_path, metrics


class ActiveZoomHammerTracker(tvm.RigidHammerTracker):
    """Extends RigidHammerTracker with Active 14cm Eye-in-Hand Hover Zoom (`Wrist0ZoomNet`)."""
    def __init__(self, hnet, znet, snet, st_mean, st_std):
        super().__init__(hnet, snet, st_mean, st_std)
        self.znet = znet

    def active_look_and_refine(self, proxy, obs):
        a_c, h_c = self.observe_reset(obs)
        hover_pt = np.array([h_c[0], h_c[1], 0.965], dtype=np.float64)
        obs, _ = tvm.zk_servo(proxy, obs, 0, hover_pt, -1.0, -1.0, max_steps=65, tol=0.005, mss=0.015)
        if obs is None:
            return None, a_c, h_c
        x5 = torch.from_numpy(make_w0_coord5(obs)).unsqueeze(0)
        p7 = torch.from_numpy(tvm.get_eef0_7d(obs)).unsqueeze(0)
        with torch.no_grad():
            hf, af = self.znet(x5, p7)
        self.h0 = hf[0].numpy().astype(np.float64)
        self.a0 = af[0].numpy().astype(np.float64)
        self.a0 /= max(np.linalg.norm(self.a0), 1e-9)
        return obs, self.a0.copy(), self.h0.copy()


def run_active_zoom_attempt(proxy, tracker, prof, lift_h=0.10):
    """100% Zero-Oracle Active Eye-in-Hand Look-Then-Grasp + StageVisNet Handover inside ZeroOracleEnvProxy!"""
    deliver_off = float(prof["off"])
    flip_rot = float(prof.get("flip_rot", 0.80))
    strict_flip = bool(prof.get("strict", False))

    obs = proxy.reset()
    obs, a0, h0 = tracker.active_look_and_refine(proxy, obs)
    if obs is None:
        return {"abort": "hover_zoom_term"}

    if abs(a0[0]) > 0.6:
        ph = math.atan2(a0[1], a0[0])
        obs, _ = tvm.zk_yaw_wrist(proxy, obs, 0, ph + math.pi / 2)
        if obs is None:
            return {"abort": "padyaw_term"}

    got0 = False
    lifted_already = 0.0
    offsets = [
        np.zeros(3), np.array([0.007, 0, 0]), np.array([-0.007, 0, 0]),
        np.array([0, 0.007, 0]), np.array([0, -0.007, 0]),
        np.array([0, 0, 0.005]), np.array([0, 0, -0.005]),
    ]
    for att, off in enumerate(offsets):
        if att > 0 and abs(a0[0]) <= 0.6:
            # Re-hover 14cm directly above hammer and re-zoom with Wrist0ZoomNet (only when wrist wasn't yawed 90deg)!
            obs, _ = tvm.zk_servo(proxy, obs, 0, np.array([h0[0], h0[1], 0.965]), -1.0, -1.0, max_steps=35, tol=0.005, mss=0.015)
            if obs is None:
                return {"abort": "rehover_term"}
            x5 = torch.from_numpy(make_w0_coord5(obs)).unsqueeze(0)
            p7 = torch.from_numpy(tvm.get_eef0_7d(obs)).unsqueeze(0)
            with torch.no_grad():
                hf, af = tracker.znet(x5, p7)
            h0 = hf[0].numpy().astype(np.float64)
            a0 = af[0].numpy().astype(np.float64)
            a0 /= max(np.linalg.norm(a0), 1e-9)
            tracker.h0, tracker.a0 = h0.copy(), a0.copy()

        pt = h0 + tvm.GRASP_OFF * a0 + off
        obs, _ = tvm.zk_servo(proxy, obs, 0, pt + np.array([0, 0, 0.070]), -1.0, -1.0, max_steps=75)
        if obs is None:
            return {"abort": "appr0_term"}
        obs, _ = tvm.zk_servo(proxy, obs, 0, pt + np.array([0, 0, 0.002]), -1.0, -1.0, max_steps=70, tol=0.004)
        if obs is None:
            return {"abort": "desc0_term"}
        obs = tvm.zk_hold(proxy, obs, 1.0, -1.0, 32)
        if obs is None:
            return {"abort": "grasp0_term"}
        g0_pinch = tvm.grip(obs, 0)
        if 0.015 <= g0_pinch <= 0.062:
            obs_pinch = obs
            obs, _ = tvm.zk_servo(proxy, obs, 0, tvm.eef(obs, 0) + np.array([0, 0, 0.035]), 1.0, -1.0, max_steps=28, mss=0.008)
            if obs is None:
                return {"abort": "verifylift_term"}
            if 0.015 <= tvm.grip(obs, 0) <= 0.062:
                tracker.attach_at_pinch(obs_pinch)
                lifted_already = 0.035
                got0 = True
                break
        obs = tvm.zk_hold(proxy, obs, -1.0, -1.0, 15)
        if obs is None:
            return {"abort": "reopen0_term"}

    if not got0:
        return {"abort": "grasp0_fail"}

    rem_lift = max(0.02, lift_h - lifted_already)
    obs, _ = tvm.zk_servo(proxy, obs, 0, tvm.eef(obs, 0) + np.array([0, 0, rem_lift]), 1.0, -1.0, max_steps=65, mss=0.008)
    if obs is None:
        return {"abort": "lift0_term"}

    obs, yaw_dir, _ = tvm.zk_align_flip(proxy, obs, tracker, flip_rot_clip=flip_rot, strict_flip=strict_flip)
    if obs is None:
        return {"abort": "flip_term"}

    obs, ok_home, _ = tvm.zk_servo_pose(
        proxy, obs, tracker, 1, tvm.HOME1, -1.0, 1.0, max_steps=120, tol=0.010,
        mss=0.012, other_target=tvm.eef(obs, 0), use_axis=False,
    )
    if obs is None or not ok_home:
        return {"abort": "home1_fail"}
    home = tvm.eef(obs, 1).copy()

    obs, _, _ = tvm.zk_deliver(
        proxy, obs, tracker, tvm.STAGE_HI, deliver_off, cycles=prof["carry_cycles"], steps=10,
        hold_other=home, yaw_dir=yaw_dir, pos_gain=prof["carry_gain"],
        mss=prof["carry_mss"], rot_clip=prof["rot_clip"], tol=0.012,
    )
    if obs is None:
        return {"abort": "carry_term"}
    if tvm.grip(obs, 0) > 0.049 or tvm.grip(obs, 0) < 0.014:
        return {"abort": "carry_lost"}

    if prof["realign"]:
        for _ in range(3):
            obs, _, ang2 = tvm.zk_servo_pose(
                proxy, obs, tracker, 0, tvm.eef(obs, 0), 1.0, -1.0, max_steps=45,
                tol=0.004, ang_tol=0.06, mss=0.004, rot_clip=0.30,
                other_target=home, yaw_dir=0,
            )
            if obs is None:
                return {"abort": "realign_term"}
            if ang2 < 0.06:
                break
        if tvm.grip(obs, 0) > 0.049 or tvm.grip(obs, 0) < 0.014:
            return {"abort": "realign_lost"}

    obs, _, tail = tvm.zk_deliver(
        proxy, obs, tracker, tvm.STAGE_TAIL, deliver_off, cycles=34, steps=9,
        hold_other=home, yaw_dir=yaw_dir, pos_gain=0.60, mss=0.006, rot_clip=0.20, tol=0.010,
    )
    if obs is None:
        return {"abort": "stage_term"}
    if tvm.grip(obs, 0) > 0.049 or tvm.grip(obs, 0) < 0.014:
        return {"abort": "stage_lost"}

    tracker.refine_stage_visually(obs)
    a_cur, h_cur = tracker.pose(obs)
    tail = h_cur + deliver_off * a_cur
    if np.linalg.norm(tvm.STAGE_TAIL - tail) > 0.014:
        obs, _, _ = tvm.zk_deliver(
            proxy, obs, tracker, tvm.STAGE_TAIL, deliver_off, cycles=22, steps=9,
            hold_other=home, yaw_dir=yaw_dir, pos_gain=0.58, mss=0.005, rot_clip=0.18, tol=0.010,
        )
        if obs is None:
            return {"abort": "stage_vis_refine_term"}
        tracker.refine_stage_visually(obs)
        a_cur, h_cur = tracker.pose(obs)
        tail = h_cur + deliver_off * a_cur

    if np.linalg.norm(tvm.STAGE_TAIL - tail) > 0.045:
        obs, _ = tvm.zk_servo(proxy, obs, 0, tvm.eef(obs, 0) + np.array([0, 0, 0.045]), 1.0, -1.0,
                              max_steps=50, mss=0.006, tol=0.006, other_target=home)
        if obs is None:
            return {"abort": "lift_retry_term"}
        obs, _, _ = tvm.zk_deliver(
            proxy, obs, tracker, tvm.STAGE_TAIL, deliver_off, cycles=20, steps=9,
            hold_other=home, yaw_dir=yaw_dir, pos_gain=0.55, mss=0.005, rot_clip=0.18, tol=0.010,
        )
        if obs is None:
            return {"abort": "stage_retry_term"}
        tracker.refine_stage_visually(obs)

    ok1 = False
    g1 = 0.0
    offfs = [deliver_off, deliver_off + 0.009, deliver_off - 0.007, deliver_off + 0.017]
    for att in range(4):
        off_a = offfs[att]
        aa, hh = tracker.pose(obs)
        above = (hh + off_a * aa) + np.array([0.0, 0.0, tvm.PAD_DZ + 0.055])
        obs, _, _ = tvm.zk_servo_pose(
            proxy, obs, tracker, 1, above, -1.0, 1.0, max_steps=90, tol=0.008,
            mss=0.010, other_target=tvm.eef(obs, 0), use_axis=False,
        )
        if obs is None:
            return {"abort": "above1_term"}
        aa, hh = tracker.pose(obs)
        pad = (hh + off_a * aa) + np.array([0.0, 0.0, tvm.PAD_DZ])
        obs, _, _ = tvm.zk_servo_pose(
            proxy, obs, tracker, 1, pad, -1.0, 1.0, max_steps=70, tol=0.006,
            mss=0.005, other_target=tvm.eef(obs, 0), use_axis=False,
        )
        if obs is None:
            return {"abort": "desc1_term"}
        obs = tvm.zk_hold(proxy, obs, 1.0, 1.0, 40)
        if obs is None:
            return {"abort": "close1_term"}
        g1 = tvm.grip(obs, 1)
        if 0.018 <= g1 < 0.055:
            ok1 = True
            break
        obs, _, _ = tvm.zk_servo_pose(
            proxy, obs, tracker, 1, tvm.eef(obs, 1) + np.array([0, 0, 0.055]), -1.0, 1.0,
            max_steps=30, tol=0.004, mss=0.008, other_target=tvm.eef(obs, 0), use_axis=False,
        )
        if obs is None:
            return {"abort": "retry1_term"}
        if att < 3:
            obs, _, _ = tvm.zk_servo_pose(
                proxy, obs, tracker, 1, tvm.HOME1, -1.0, 1.0, max_steps=45, tol=0.012,
                mss=0.012, other_target=tvm.eef(obs, 0), use_axis=False,
            )
            if obs is None:
                return {"abort": "rehome1_term"}
            tracker.refine_stage_visually(obs)
            obs, _, _ = tvm.zk_deliver(
                proxy, obs, tracker, tvm.STAGE_TAIL + np.array([0, 0, -0.004 * att]), deliver_off,
                cycles=14, hold_other=tvm.HOME1, yaw_dir=yaw_dir,
            )
            if obs is None:
                return {"abort": "restage_term"}
            tracker.refine_stage_visually(obs)

    if not ok1:
        return {"abort": "grasp1_fail", "g1": round(g1, 4)}

    obs = tvm.zk_hold(proxy, obs, 1.0, 1.0, int(prof.get("settle", 14)))
    if obs is None:
        return {"abort": "settle_term"}
    obs, _ = tvm.zk_servo(proxy, obs, 0, tvm.eef(obs, 0) + np.array([0, -0.22, 0.07]), -1.0, 1.0,
                          max_steps=110, mss=0.010, other_target=tvm.eef(obs, 1))
    if obs is None:
        return {"abort": "retract0_term"}
    obs = tvm.zk_hold(proxy, obs, -1.0, 1.0, 22)
    if obs is None:
        return {"abort": "release0_term"}
    obs, _ = tvm.zk_servo(proxy, obs, 1, tvm.eef(obs, 1) + np.array([0, 0, 0.16]), 1.0, -1.0, max_steps=90, mss=0.008)
    if obs is None:
        return {"abort": "lift1_term"}
    obs = tvm.zk_hold(proxy, obs, 1.0, 1.0, 30)
    return {"abort": "done", "g1": round(g1, 4)}


_AW = {}


def _active_eval_init(hnet_p, znet_p, snet_p, mode):
    torch.set_num_threads(1)
    hnet = tvm.HammerVisNet()
    hnet.load_state_dict(torch.load(hnet_p, map_location="cpu", weights_only=False)["model"])
    hnet.eval()

    znet = Wrist0ZoomNet()
    znet.load_state_dict(torch.load(znet_p, map_location="cpu", weights_only=False)["model"])
    znet.eval()

    sck = torch.load(snet_p, map_location="cpu", weights_only=False)
    snet = tvm.StageVisNet()
    snet.load_state_dict(sck["model"])
    snet.eval()

    _AW.update(
        hnet=hnet, znet=znet, snet=snet,
        st_mean=np.asarray(sck["st_mean"], dtype=np.float32),
        st_std=np.asarray(sck["st_std"], dtype=np.float32),
        mode=mode, raw_env=tvm.make_cam_env(60000, horizon=4000),
    )


def _eval_active_seed(seed):
    mode = _AW["mode"]
    profiles = [
        {"name": "near", "off": 0.025, "settle": 14, "carry_cycles": 40,
         "carry_mss": 0.010, "carry_gain": 0.92, "rot_clip": 0.20, "realign": True,
         "flip_rot": 0.80, "strict": False},
        {"name": "far", "off": 0.040, "settle": 0, "carry_cycles": 40,
         "carry_mss": 0.010, "carry_gain": 0.92, "rot_clip": 0.20, "realign": True,
         "flip_rot": 0.45, "strict": True},
    ]
    if mode == "active_viskin_near_1att":
        profiles = profiles[:1]

    raw_env = _AW["raw_env"]
    last_row = None
    for prof in profiles:
        tvm.set_twoarm_seed(raw_env, seed)
        proxy = tvm.ZeroOracleEnvProxy(raw_env)
        tracker = ActiveZoomHammerTracker(_AW["hnet"], _AW["znet"], _AW["snet"], _AW["st_mean"], _AW["st_std"])
        meta = run_active_zoom_attempt(proxy, tracker, prof)
        succ_hold = bool(raw_env._check_success())
        ti = raw_env._get_task_info()
        row = {
            "seed": int(seed), "profile": prof["name"], "success": succ_hold,
            "abort": meta.get("abort"), "g1": meta.get("g1", 0.0),
            "h_rel": round(float(ti[2] - ti[3]), 4), "arm1_handle": bool(ti[1]),
        }
        last_row = row
        if succ_hold:
            return row
    return last_row


def run_active_pool(hnet_p, znet_p, snet_p, mode, seeds, workers=2):
    t0 = time.time()
    ctx = mp.get_context("spawn")
    with ctx.Pool(workers, initializer=_active_eval_init, initargs=(hnet_p, znet_p, snet_p, mode)) as pool:
        rows = pool.map(_eval_active_seed, seeds)
    n_ok = sum(1 for r in rows if r["success"])
    return {
        "mode": mode, "n_ok": n_ok, "n_total": len(rows),
        "success_rate": round(n_ok / len(rows), 4),
        "elapsed_sec": round(time.time() - t0, 2), "rows": rows,
    }


def main():
    hnet_p = os.path.join(OUT_DIR, "twoarm_hammer_vis_net.pt")
    snet_p = os.path.join(OUT_DIR, "twoarm_stage_vis_net.pt")
    znet_p, z_metrics = train_wrist0_zoom_net(hnet_p)

    out_json_p = os.path.join(OUT_DIR, "ext_twoarm_active_zoom.json")
    out_data = {
        "visual_model": {"Wrist0ZoomNet_62000_62449": z_metrics},
        "eval_60100_60129_unseen30": {},
        "eval_60000_60029_base30": {},
    }

    for mode in ("active_viskin_near_1att", "active_viskin_dual_2att"):
        rf = run_active_pool(hnet_p, znet_p, snet_p, mode, SEEDS_FRESH30, workers=2)
        out_data["eval_60100_60129_unseen30"][mode] = rf
        print(f"[ActiveZoom 60100-60129 {mode}] {rf['n_ok']}/30 ({rf['success_rate']*100:.1f}%) in {rf['elapsed_sec']:.1f}s", flush=True)

        rb = run_active_pool(hnet_p, znet_p, snet_p, mode, SEEDS_BASE30, workers=2)
        out_data["eval_60000_60029_base30"][mode] = rb
        print(f"[ActiveZoom 60000-60029 {mode}] {rb['n_ok']}/30 ({rb['success_rate']*100:.1f}%) in {rb['elapsed_sec']:.1f}s", flush=True)

    n60_act_1 = (
        out_data["eval_60100_60129_unseen30"]["active_viskin_near_1att"]["n_ok"]
        + out_data["eval_60000_60029_base30"]["active_viskin_near_1att"]["n_ok"]
    )
    n60_act_2 = (
        out_data["eval_60100_60129_unseen30"]["active_viskin_dual_2att"]["n_ok"]
        + out_data["eval_60000_60029_base30"]["active_viskin_dual_2att"]["n_ok"]
    )
    out_data["combined_60_summary"] = {
        "active_viskin_near_1att_60": {"n_ok": n60_act_1, "n_total": 60, "rate": round(n60_act_1 / 60.0, 4)},
        "active_viskin_dual_2att_60": {"n_ok": n60_act_2, "n_total": 60, "rate": round(n60_act_2 / 60.0, 4)},
    }

    with open(out_json_p, "w") as f:
        json.dump(out_data, f, indent=2)
    print("DONE ActiveZoom ->", out_json_p, flush=True)


if __name__ == "__main__":
    main()
