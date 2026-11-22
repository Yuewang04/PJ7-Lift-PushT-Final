#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""位姿锁定形状迁移 + 推理侧"到位闭合"反馈兜底。

机制诊断（来自 05_关键证据/ext_shape_locked_*_30*.json 的逐局字段）：
  失败的 rect/cube 局几乎全是 final_gripper_width ≈ 0.060-0.066（夹爪全程张开）
  且 final_grasp_dist ≈ 0.010-0.018（已经贴到物体）。也就是 v456 方块权重在
  形状迁移时把"到位"判对了，却没有下发闭合动作，不是够不到/夹空。

规则（只用 robosuite 原生观测 gripper_to_cube_pos，不读 sim 内部真值、不重训）：
  当水平距离 ||g2c[:2]|| < GRIP_DIST 且垂直偏差 |g2c[2]| < GRIP_Z 时，
  把动作第 6 维（夹爪）强制置 +1（闭合），之后 latch 保持闭合到回合结束。
  阈值由物体几何给出（rect 半宽 0.015 m、cube 半宽 0.021 m），不是扫参挑出来的。

先在 72100-72129（已用带，机制验证）跑，冻结后在 72200-72229（全新带）正式验证；
三种形状都跑，检查 cube/cylinder 不退化。
"""
import argparse
import json
import os
import sys
import time
import traceback
from multiprocessing import Pool

os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_k] = "1"

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/scripts")
from act_model import ACT
from common import (CAM_SIZE, HOLD_STEPS, LIFT_MARGIN, MAX_STEPS, A_EFF_CAL, CAM_F,
                    CAM_POS, CAL_BIAS, camera_ray,
                    cube_lift, grasp_dist, get_image, get_state, is_success,
                    set_seed, segment_cube)
import v450_cal2 as c3
from v449_eval_parallel import classify_fail
from ext_lift_shape_env import make_shape
from ext_eval_lift_shape_locked import locked_xy_yaw, apply_lock, ShapeStaticTrackerV3

_WORKER = {}


def dual_img(obs):
    av = np.asarray(obs["agentview_image"], dtype=np.float32) / 255.0
    wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32) / 255.0
    return np.ascontiguousarray(np.concatenate([av, wr], axis=2).transpose(2, 0, 1))


def load_model(ckpt, device):
    ck = torch.load(ckpt, map_location=device, weights_only=False)
    cfg = ck["config"]
    m = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"],
            img_channels=int(cfg.get("img_channels", 6))).to(device)
    m.load_state_dict(ck["model"])
    m.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    return m, norm, cfg


def _init(shape, ckpt, device, replan, shape_scale, grip_dist, grip_z):
    torch.set_num_threads(1)
    dev = torch.device(device if torch.cuda.is_available() else "cpu")
    m, norm, cfg = load_model(ckpt, dev)
    env = make_shape(shape)
    env.reset()
    _WORKER.update(model=m, norm=norm, cfg=cfg, device=dev, env=env, replan=replan,
                   tracker=(ShapeStaticTrackerV3(shape_scale) if shape_scale else None),
                   grip_dist=grip_dist, grip_z=grip_z)


def rollout(seed):
    m, norm, cfg = _WORKER["model"], _WORKER["norm"], _WORKER["cfg"]
    device, env, replan = _WORKER["device"], _WORKER["env"], _WORKER["replan"]
    gdist_th, gz_th = _WORKER["grip_dist"], _WORKER["grip_z"]
    set_seed(env, seed)
    env.reset()
    x, y, yaw = locked_xy_yaw(seed)
    locked = apply_lock(env, x, y, yaw)
    obs = env._get_observations(force_update=True)
    trk = _WORKER.get("tracker")
    if trk is not None:
        trk.reset()
    else:
        c3.reset_cal3()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    pred = None
    hold = max_hold = 0
    max_lift = 0.0
    success = False
    steps = 0
    latched = False
    trig_step = None
    trig_g2c = None
    n_grip_forced = 0
    for t in range(MAX_STEPS):
        img = dual_img(obs)
        if trk is not None:
            st = np.concatenate([get_state(obs),
                                 trk.estimate(get_image(obs), obs["robot0_eef_pos"])])
        else:
            st = c3.cal3_state(obs)
        if t % replan == 0:
            st_n = (st - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                im = torch.from_numpy(img).float().unsqueeze(0).to(device)
                sv = torch.from_numpy(np.asarray(st_n, dtype=np.float32)).unsqueeze(0).to(device)
                pred, _ = m(im, sv, training=False)
            pred = pred[0].cpu().numpy()
        a = pred[t % replan] * norm["act_std"] + norm["act_mean"]
        a = np.asarray(a, dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        # TODO: 规则见模块 docstring。g2c 是 robosuite 原生观测（eef 到 cube 的向量）。
        if not latched:
            g2c = np.asarray(obs["gripper_to_cube_pos"], dtype=np.float64)
            hd = float(np.linalg.norm(g2c[:2]))
            if hd < gdist_th and abs(float(g2c[2])) < gz_th:
                latched = True
                trig_step = t + 1
                trig_g2c = [round(float(v), 4) for v in g2c]
        if latched:
            a[6] = 1.0  # +1 = 闭合（实测 Σ|qpos| 从 0.065 收到 0.001）
            n_grip_forced += 1
        obs, _, _, _ = env.step(a)
        steps = t + 1
        lift = cube_lift(obs, cube0_z)
        max_lift = max(max_lift, lift)
        success, hold = is_success(obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        if success:
            break
    gwidth = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"]))))
    gdist = grasp_dist(obs)
    return dict(seed=seed, success=bool(success), steps=steps,
                locked_pose=locked,
                max_lift=round(max_lift, 4), max_hold=max_hold,
                final_gripper_width=round(gwidth, 4),
                final_grasp_dist=round(gdist, 4),
                failure=classify_fail(max_lift, max_hold, gwidth, gdist, success),
                grip_fb_trigger_step=trig_step,
                grip_fb_trigger_g2c=trig_g2c,
                grip_fb_forced_steps=n_grip_forced)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--shape", required=True, choices=["cube", "cylinder", "rect"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--replan", type=int, default=1)
    ap.add_argument("--seed0", type=int, default=72100)
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--shape-scale", type=float, default=1.03)
    ap.add_argument("--grip-dist", type=float, default=0.022)
    ap.add_argument("--grip-z", type=float, default=0.020)
    args = ap.parse_args()
    seeds = list(range(args.seed0, args.seed0 + args.n))
    t0 = time.time()
    with Pool(args.workers, initializer=_init,
              initargs=(args.shape, args.ckpt, args.device, args.replan,
                        args.shape_scale, args.grip_dist, args.grip_z)) as pool:
        rows = pool.map(rollout, seeds)
    n_ok = sum(r["success"] for r in rows)
    ok = [r for r in rows if r["success"]]
    n_trig = sum(r["grip_fb_trigger_step"] is not None for r in rows)
    out = dict(
        config=dict(ckpt=args.ckpt, shape=args.shape, replan=args.replan,
                    dual_camera=True, img_channels=6, lift_margin=LIFT_MARGIN,
                    hold_steps=HOLD_STEPS, max_steps=MAX_STEPS, cam_size=CAM_SIZE,
                    pose_lock="x/y/yaw 由 locked_xy_yaw(seed) 决定，三形状逐位相同；z 保留各自自然落点",
                    shape_scale=args.shape_scale,
                    grip_fb=dict(enabled=True, grip_dist=args.grip_dist,
                                 grip_z=args.grip_z, latch=True,
                                 rule="||gripper_to_cube_pos[:2]||<grip_dist and |gz|<grip_z -> a[6]=+1"),
                    note="v456 square-trained weights + inference-only arrival-close feedback"),
        summaries=dict(n_episodes=len(rows), n_success=n_ok,
                       success_rate=round(n_ok / len(rows), 4),
                       n_grip_fb_triggered=n_trig,
                       success_steps_mean=round(float(np.mean([r["steps"] for r in ok])), 2) if ok else None,
                       mean_max_lift=round(float(np.mean([r["max_lift"] for r in rows])), 5)),
        rollouts=rows, elapsed_sec=round(time.time() - t0, 2))
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("EVAL_DONE shape=%s n_ok=%d/%d rate=%.3f trig=%d out=%s" % (
        args.shape, n_ok, len(rows), n_ok / len(rows), n_trig, args.out), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise
