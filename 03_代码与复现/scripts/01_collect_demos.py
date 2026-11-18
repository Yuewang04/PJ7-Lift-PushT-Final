"""PJ7 必做②(前半): 用脚本化 oracle 策略采集 Lift 成功示范轨迹。

示范格式沿用 robosuite 的 HDF5 习惯: data/demo_XXX/{obs/agentview_image, obs/state, actions}
只保存「按预先固定判据判定为成功」的轨迹, 失败轨迹只记入统计。
"""
import os
import sys
import json
import time
import argparse
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import h5py

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (make_env, set_seed, get_state, get_state_aug, get_image, is_success,
                    cube_lift, grasp_dist, DEMO_DIR, DEMO_SEED0, MAX_STEPS,
                    ACT_DIM, LIFT_MARGIN, HOLD_STEPS)

# 脚本策略参数 (固定, 写进 README)
ABOVE_Z = 0.10        # 阶段0: 停在 cube 上方 10cm
GRASP_Z = 0.015       # 阶段1: 下降到 cube 中心上方 1.5cm
LIFT_TARGET_Z = 0.22  # 阶段3: 抬到 cube 初始高度 +22cm
GAIN = 2.0            # 误差 -> 归一化 OSC delta 的比例 (output_max=0.05m)
STAGE_TIMEOUT = (90, 90, 20, 110)


class ScriptedLift:
    def __init__(self, verbose=False):
        self.verbose = verbose
        self.reset(np.zeros(3))

    def reset(self, cube0):
        self.cube0 = np.asarray(cube0, dtype=np.float64).copy()
        self.stage = 0
        self.stage_t = 0
        self.t = 0
        self.stage_history = []

    def _goto(self, obs, target):
        eef = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
        a = np.zeros(ACT_DIM, dtype=np.float32)
        a[:3] = np.clip((target - eef) / 0.05 * GAIN, -1.0, 1.0)
        return a, eef

    def act(self, obs):
        cube = np.asarray(obs["cube_pos"], dtype=np.float64)
        stage_names = ["approach_above", "descend", "close_gripper", "lift"]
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
        if self.verbose and self.t % 25 == 0:
            print(f"    t={self.t:3d} stage={stage_names[min(self.stage,3)]:15s} "
                  f"eef={np.asarray(obs['robot0_eef_pos']).round(3)} "
                  f"cube={cube.round(3)} lift={cube[2]-self.cube0[2]:+.3f} "
                  f"gd={grasp_dist(obs):.3f}", flush=True)
        return a

    def _advance(self, s):
        self.stage_history.append({"stage": self.stage, "steps": self.stage_t})
        self.stage = s
        self.stage_t = 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60, help="需要的成功示范条数")
    ap.add_argument("--max-attempts", type=int, default=180)
    ap.add_argument("--seed0", type=int, default=DEMO_SEED0)
    ap.add_argument("--out", default=os.path.join(DEMO_DIR, "lift_demos.hdf5"))
    ap.add_argument("--probe", action="store_true")
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    env = make_env()
    policy = ScriptedLift(verbose=args.probe)
    records = {"args": vars(args), "policy": dict(ABOVE_Z=ABOVE_Z, GRASP_Z=GRASP_Z,
               LIFT_TARGET_Z=LIFT_TARGET_Z, GAIN=GAIN, STAGE_TIMEOUT=list(STAGE_TIMEOUT)),
               "success": [], "fail": []}
    n_ok = 0
    t0 = time.time()

    with h5py.File(args.out, "w") as f:
        f.create_group("data")
        for attempt in range(args.max_attempts):
            if n_ok >= args.n:
                break
            seed = args.seed0 + attempt
            set_seed(env, seed)
            obs = env.reset()
            cube0 = np.asarray(obs["cube_pos"], dtype=np.float64).copy()
            policy.reset(cube0)
            imgs, states, states_aug, acts = [], [], [], []
            hold = 0
            success = False
            official = False
            for t in range(MAX_STEPS):
                imgs.append(get_image(obs))
                states.append(get_state(obs))
                states_aug.append(get_state_aug(obs))
                a = policy.act(obs)
                acts.append(a)
                obs, rew, done, info = env.step(a)
                success, hold = is_success(obs, cube0[2], hold)
                if hasattr(env, "_check_success") and env._check_success():
                    official = True
                if success:
                    break
            final_lift = cube_lift(obs, cube0[2])
            rec = dict(seed=seed, length=len(acts), final_lift=final_lift,
                       official_success=bool(official), stages=policy.stage_history,
                       final_stage=policy.stage, grasp_dist=grasp_dist(obs))
            if success:
                g = f.create_group(f"data/demo_{n_ok:03d}")
                g.create_dataset("obs/agentview_image", data=np.stack(imgs),
                                 compression="gzip", compression_opts=4)
                g.create_dataset("obs/state", data=np.stack(states))
                g.create_dataset("obs/state_aug", data=np.stack(states_aug))
                g.create_dataset("actions", data=np.stack(acts))
                for k, v in rec.items():
                    if k != "stages":
                        g.attrs[k] = v
                rec["demo_id"] = f"demo_{n_ok:03d}"
                records["success"].append(rec)
                n_ok += 1
            else:
                records["fail"].append(rec)
            tag = "OK " if success else "FAIL"
            print(f"[{tag}] attempt={attempt:3d} seed={seed} len={len(acts):3d} "
                  f"lift={final_lift:+.3f} official={official} stage={policy.stage} "
                  f"gd={rec['grasp_dist']:.3f} total_ok={n_ok}", flush=True)

    env.close()
    records["n_success"] = n_ok
    records["n_fail"] = len(records["fail"])
    records["elapsed_sec"] = time.time() - t0
    records["success_rate"] = n_ok / max(1, n_ok + len(records["fail"]))
    with open(os.path.join(DEMO_DIR, "demos_meta.json"), "w") as fp:
        json.dump(records, fp, indent=2, ensure_ascii=False)
    print(json.dumps({k: records[k] for k in ["n_success", "n_fail", "success_rate", "elapsed_sec"]},
                     indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
