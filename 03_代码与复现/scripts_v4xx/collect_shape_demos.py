"""一体化采集 cylinder 教师示范, 一步生成训练所需完整字段。
复用 scripts/common.py 的 ScriptedLift 逻辑 + ext_lift_shape_env.make_shape("cylinder")。
每条成功轨迹在线计算:
  - obs/agentview_image, obs/wrist_image (双相机, make_shape 已开)
  - obs/state (16 本体)
  - obs/state_cal3 (16 本体 + 3 维 corrected_p0-eef, 首帧锁定) —— 与 v450_make_demos 同语义
  - actions
训练/推理共用 corrected_p0 估计器, 因此对圆柱的 17mm 系统偏差会被策略学到并补偿。
"""
import os
os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import sys
import time
import argparse
import numpy as np
import h5py

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "final_submission/03_代码与复现/scripts_v4xx"))
from common import (set_seed, get_state, get_image, is_success, cube_lift, grasp_dist,
                    MAX_STEPS, ACT_DIM, LIFT_MARGIN, HOLD_STEPS, segment_cube)
from ext_lift_shape_env import make_shape, restore_box
from v450_cal2 import corrected_p0

# ScriptedLift 常数 (与 01_collect_demos.py 完全一致)
ABOVE_Z, GRASP_Z, LIFT_TARGET_Z, GAIN = 0.10, 0.015, 0.22, 2.0
STAGE_TIMEOUT = (90, 90, 20, 110)


class ScriptedLift:
    def __init__(self):
        self.reset(np.zeros(3))
    def reset(self, cube0):
        self.cube0 = np.asarray(cube0, dtype=np.float64).copy()
        self.stage, self.stage_t, self.t = 0, 0, 0
    def _goto(self, obs, target):
        eef = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
        a = np.zeros(ACT_DIM, dtype=np.float32)
        a[:3] = np.clip((target - eef) / 0.05 * GAIN, -1.0, 1.0)
        return a, eef
    def act(self, obs):
        cube = np.asarray(obs["cube_pos"], dtype=np.float64)
        grip = -1.0
        target = None
        if self.stage == 0:
            target = cube + np.array([0, 0, ABOVE_Z])
            a, eef = self._goto(obs, target)
            horiz = np.linalg.norm((target - eef)[:2])
            if (horiz < 0.012 and abs(target[2] - eef[2]) < 0.018) or self.stage_t >= STAGE_TIMEOUT[0]:
                self._advance(1)
        elif self.stage == 1:
            target = cube + np.array([0, 0, GRASP_Z])
            a, eef = self._goto(obs, target)
            if abs(target[2] - eef[2]) < 0.012 or self.stage_t >= STAGE_TIMEOUT[1]:
                self._advance(2)
        elif self.stage == 2:
            a, eef = self._goto(obs, np.asarray(obs["robot0_eef_pos"]))
            grip = 1.0
            if self.stage_t >= STAGE_TIMEOUT[2]:
                self._advance(3)
        elif self.stage == 3:
            target = self.cube0 + np.array([0, 0, LIFT_TARGET_Z])
            a, eef = self._goto(obs, target)
            grip = 1.0
        else:
            a = np.zeros(ACT_DIM, dtype=np.float32)
            grip = 1.0
        a[6] = grip
        self.t += 1
        self.stage_t += 1
        return a
    def _advance(self, s):
        self.stage, self.stage_t = s, 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shape", default="cylinder", choices=["cylinder","rect","cube"])
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--max-attempts", type=int, default=180)
    ap.add_argument("--seed0", type=int, default=8000)
    ap.add_argument("--out", default=os.path.join(ROOT, "02_demos/lift_demos_SHAPE.hdf5"))
    args = ap.parse_args()
    args.out = args.out.replace("SHAPE", args.shape)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    env = make_shape(args.shape)
    policy = ScriptedLift()
    n_ok = 0
    t0 = time.time()
    with h5py.File(args.out, "w") as f:
        gd = f.create_group("data")
        f.attrs["note"] = "cylinder scripted demos; cal3 feature via corrected_p0 (cube-calibrated estimator, shared with inference)"
        for attempt in range(args.max_attempts):
            if n_ok >= args.n:
                break
            seed = args.seed0 + attempt
            set_seed(env, seed)
            obs = env.reset()
            cube0 = np.asarray(obs["cube_pos"], dtype=np.float64).copy()
            policy.reset(cube0)
            imgs, wrists, states, cal3s, acts = [], [], [], [], []
            p0 = None
            hold = 0
            success = False
            official = False
            for t in range(MAX_STEPS):
                im = np.asarray(get_image(obs), dtype=np.uint8)
                imgs.append(im)
                wrists.append(np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.uint8))
                st = get_state(obs)
                states.append(st)
                if p0 is None:
                    p, _ = corrected_p0(im)
                    if p is not None:
                        p0 = p
                feat = (p0 - np.asarray(obs["robot0_eef_pos"], dtype=np.float64)) if p0 is not None else np.zeros(3)
                cal3s.append(np.concatenate([st, feat]).astype(np.float32))
                a = policy.act(obs)
                acts.append(a)
                obs, rew, done, info = env.step(a)
                success, hold = is_success(obs, cube0[2], hold)
                if hasattr(env, "_check_success") and env._check_success():
                    official = True
                if success:
                    break
            final_lift = cube_lift(obs, cube0[2])
            if success and official:
                g = gd.create_group("demo_%03d" % n_ok)
                g.create_dataset("obs/agentview_image", data=np.stack(imgs), compression="gzip", compression_opts=4)
                g.create_dataset("obs/wrist_image", data=np.stack(wrists), compression="gzip", compression_opts=4)
                g.create_dataset("obs/state", data=np.stack(states))
                g.create_dataset("obs/state_cal3", data=np.stack(cal3s))
                g.create_dataset("actions", data=np.stack(acts))
                for k, v in dict(seed=seed, length=len(acts), final_lift=final_lift,
                                 official_success=bool(official), grasp_dist=grasp_dist(obs)).items():
                    g.attrs[k] = v
                n_ok += 1
                print("OK   attempt=%3d seed=%d len=%3d lift=%+.3f gd=%.3f total=%d" % (
                    attempt, seed, len(acts), final_lift, grasp_dist(obs), n_ok), flush=True)
            else:
                print("FAIL attempt=%3d seed=%d len=%3d lift=%+.3f official=%s stage=%d" % (
                    attempt, seed, len(acts), final_lift, official, policy.stage), flush=True)
    env.close()
    restore_box()
    print("COLLECT_DONE n=%d/%d elapsed=%.1fs out=%s" % (n_ok, args.max_attempts, time.time() - t0, args.out), flush=True)


if __name__ == "__main__":
    main()
