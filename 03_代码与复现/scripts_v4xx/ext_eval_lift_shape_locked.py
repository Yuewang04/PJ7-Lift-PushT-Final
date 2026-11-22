#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""形状 zero-shot 的**位姿锁定**版本：三种形状用完全相同的初始 (x, y, yaw)。

原实验只是"同一 seed"，但 CylinderObject 的构造会消耗随机数，导致同一 seed 下
圆柱与盒体的初态位置/朝向都不同（见 05_关键证据/shape_pose_pairing_probe.txt），
因此不是严格单变量对照。这里在 set_seed + reset 之后，把 cube body 的 qpos
直接改写成由 seed 决定的固定三元组 (x, y, yaw)，并把改写后的值记进每一行证据。

z 不锁定：不同几何体的半高不同，强行同 z 会让物体陷入桌面或悬空；
保留各自自然落点的 z，只锁 x/y/yaw 这三个与"形状"无关的量。

用法（服务器上）：
    V=/personal/wy/13_PJ7_Lift_ACT/.venv/bin/python
    $V ext_eval_lift_shape_locked.py --shape cube   --out ... --n 30
    $V ext_eval_lift_shape_locked.py --shape cylinder --out ... --n 30
    $V ext_eval_lift_shape_locked.py --shape rect   --out ... --n 30
三个进程可以并行；同一 seed 的锁定值逐位相同。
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

_WORKER = {}


def locked_xy_yaw(seed):
    """从 seed 生成与形状无关的 (x, y, yaw)。三种形状调用同一函数，结果逐位相同。"""
    rng = np.random.default_rng(int(seed) + 991_000)
    x = float(rng.uniform(-0.025, 0.025))
    y = float(rng.uniform(-0.025, 0.025))
    yaw = float(rng.uniform(-np.pi, np.pi))
    return x, y, yaw


def apply_lock(env, x, y, yaw):
    body = env.cube_body_id
    qadr = env.sim.model.jnt_qposadr[env.sim.model.body_jntadr[body]]
    z = float(env.sim.data.qpos[qadr + 2])  # 保留该几何体自然落点的 z
    env.sim.data.qpos[qadr:qadr + 7] = np.array(
        [x, y, z, np.cos(yaw / 2), 0.0, 0.0, np.sin(yaw / 2)], dtype=np.float64)
    env.sim.forward()
    return (round(x, 6), round(y, 6), round(z, 6), round(yaw, 6))



class ShapeStaticTrackerV3:
    """probes/eval_rect_fine.py 里的同一套形状标定跟踪器，原样搬过来。"""

    def __init__(self, shape_scale=1.03):
        self.shape_scale = shape_scale
        self.p0 = None

    def reset(self):
        self.p0 = None

    def estimate(self, im, eef_pos):
        if self.p0 is None:
            seg = segment_cube(im)
            if seg is not None:
                u, v, a = float(seg[0]), float(seg[1]), float(seg[2])
                d0 = camera_ray(u, v)
                t = float(CAM_F * np.sqrt((A_EFF_CAL * self.shape_scale) / max(a, 1.0)))
                raw_p = CAM_POS + t * d0 + CAL_BIAS
                self.p0 = raw_p + c3._feats(u, v, a) @ c3._W
        p = self.p0 if self.p0 is not None else np.array([0.0, 0.0, 0.0])
        return (p - np.asarray(eef_pos, dtype=np.float64)).astype(np.float32)


def dual_img(obs):
    av = np.asarray(obs["agentview_image"], dtype=np.float32) / 255.0
    wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32) / 255.0
    x = np.concatenate([av, wr], axis=2)
    return np.ascontiguousarray(x.transpose(2, 0, 1))


def load_model(ckpt, device):
    ck = torch.load(ckpt, map_location=device, weights_only=False)
    cfg = ck["config"]
    m = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"],
            img_channels=int(cfg.get("img_channels", 6))).to(device)
    m.load_state_dict(ck["model"])
    m.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    return m, norm, cfg


def _init(shape, ckpt, device, replan, shape_scale):
    torch.set_num_threads(1)
    dev = torch.device(device if torch.cuda.is_available() else "cpu")
    m, norm, cfg = load_model(ckpt, dev)
    env = make_shape(shape)
    env.reset()
    _WORKER.update(model=m, norm=norm, cfg=cfg, device=dev, env=env, replan=replan,
                   tracker=(ShapeStaticTrackerV3(shape_scale) if shape_scale else None))


def rollout(seed):
    m, norm, cfg = _WORKER["model"], _WORKER["norm"], _WORKER["cfg"]
    device, env, replan = _WORKER["device"], _WORKER["env"], _WORKER["replan"]
    set_seed(env, seed)
    env.reset()
    x, y, yaw = locked_xy_yaw(seed)
    locked = apply_lock(env, x, y, yaw)
    # robosuite 的 observation 有缓存；直接改 qpos 后必须 force_update，
    # 否则策略拿到的还是复位时的旧 cube_pos / 旧相机画面。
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
                failure=classify_fail(max_lift, max_hold, gwidth, gdist, success))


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
    ap.add_argument("--shape-scale", type=float, default=0.0,
                    help=">0 时用 eval_rect_fine 的形状标定跟踪器（1.03 为原扫描最优值）")
    args = ap.parse_args()
    seeds = list(range(args.seed0, args.seed0 + args.n))
    t0 = time.time()
    with Pool(args.workers, initializer=_init,
              initargs=(args.shape, args.ckpt, args.device, args.replan, args.shape_scale)) as pool:
        rows = pool.map(rollout, seeds)
    n_ok = sum(r["success"] for r in rows)
    ok = [r for r in rows if r["success"]]
    out = dict(
        config=dict(ckpt=args.ckpt, shape=args.shape, replan=args.replan,
                    dual_camera=True, img_channels=6, lift_margin=LIFT_MARGIN,
                    hold_steps=HOLD_STEPS, max_steps=MAX_STEPS, cam_size=CAM_SIZE,
                    pose_lock="x/y/yaw 由 locked_xy_yaw(seed) 决定，三形状逐位相同；z 保留各自自然落点",
                    shape_scale=args.shape_scale,
                    note="v456 square-trained weights, zero-shot pose-locked shape transfer"),
        summaries=dict(n_episodes=len(rows), n_success=n_ok,
                       success_rate=round(n_ok / len(rows), 4),
                       success_steps_mean=round(float(np.mean([r["steps"] for r in ok])), 2) if ok else None,
                       mean_max_lift=round(float(np.mean([r["max_lift"] for r in rows])), 5)),
        rollouts=rows, elapsed_sec=round(time.time() - t0, 2))
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("EVAL_DONE shape=%s n_ok=%d/%d rate=%.3f out=%s" % (
        args.shape, n_ok, len(rows), n_ok / len(rows), args.out), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise
