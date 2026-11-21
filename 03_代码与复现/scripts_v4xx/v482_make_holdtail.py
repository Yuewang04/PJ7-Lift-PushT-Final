"""v481：给权威 PushT 示范追加"到位保持段"（数据层根因修复）。

诊断：v448 权威池 pusht_demos_term120.hdf5 的每条示范在成功瞬间截断，
最后一刻动作范数仍 1.4~1.6（教师还在满推），学生从未见过"到位后如何稳住"——
这正是 10005 推到 cov 0.90 又被推出、hold 归零的根因。

做法：对每条示范用其 seed 逐帧重放原 actions（验证 agentview 逐位一致），
到达原示范末帧后，追加 HOLD_EXTRA 步"反馈保持"动作：
  目标 = cube 当前位置沿 (cube->目标区) 反方向退 HOLD_BACK，高度贴桌面；
  动作 = clip((target - eef)/0.05 * HOLD_GAIN)，夹爪张开。
这样示范尾巴教"到位后用小推力抵住、抵消回弹"，而非继续满推或完全松手。

前缀逐位不变（回放校验），只在尾部追加。输出新池，供 v481 训练对照。
"""
import os
import sys
import json
import time
import argparse

os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_k] = "1"

import numpy as np
import h5py

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/single_env_rebuild")
from common_single import make_pusht_env, set_seed, get_state, ACT_DIM, CAMERA_NAME

TARGET = np.array([0.12, 0.0, 0.81])
# 负值 = 目标在 cube 前方（持续轻推抵住）；正值 = 退到后方。由命令行覆盖。
HOLD_GAIN = 1.2
HOLD_BACK = -0.020
HOLD_Z = 0.004
MAX_HOLD_EXTRA = 25
HOLD_NEED = 12          # 保持段里要求 cov>=0.85 连续步数
COV_OK = 0.85


def hold_action(obs):
    """反馈保持：把 eef 稳在 cube 后方轻推，抵消回弹但不推出目标区。"""
    cube = np.asarray(obs["cube_pos"], dtype=np.float64)
    eef = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
    d = TARGET[:2] - cube[:2]
    n = np.linalg.norm(d)
    d = d / n if n > 1e-6 else np.array([1.0, 0.0])
    target = cube + np.array([-d[0] * HOLD_BACK, -d[1] * HOLD_BACK, -HOLD_Z])
    a = np.zeros(ACT_DIM, dtype=np.float32)
    a[:3] = np.clip((target - eef) / 0.05 * HOLD_GAIN, -1.0, 1.0)
    a[6] = -1.0
    return a


def convert(src, dst, n_cap=None):
    env = make_pusht_env()
    meta = {"source": src, "n": 0, "replay_max_diff": 0, "hold_tail_steps": [],
            "final_cov": [], "skipped": [], "params": dict(
                HOLD_GAIN=HOLD_GAIN, HOLD_BACK=HOLD_BACK, HOLD_Z=HOLD_Z,
                HOLD_NEED=HOLD_NEED, MAX_HOLD_EXTRA=MAX_HOLD_EXTRA, COV_OK=COV_OK)}
    t0 = time.time()
    with h5py.File(src, "r") as fs, h5py.File(dst, "w") as fd:
        dg = fd.create_group("data")
        names = sorted(fs["data"].keys(), key=lambda k: int(k.split("_")[-1]))
        if n_cap:
            names = names[:n_cap]
        for name in names:
            g = fs["data"][name]
            acts = g["actions"][:]
            imgs = g["obs/agentview_image"][:]
            states = g["obs/state"][:]
            seed = int(g.attrs["seed"])
            T = len(acts)
            # 重放前缀，验证 agentview 逐位一致
            set_seed(env, seed)
            obs = env.reset()
            max_diff = 0
            replay_imgs = []
            for t in range(T):
                replay_imgs.append(np.asarray(obs[CAMERA_NAME + "_image"], dtype=np.uint8))
                a = acts[t]
                obs, _, _, _ = env.step(np.asarray(a, dtype=np.float32))
            for t in range(T):
                max_diff = max(max_diff, int(np.abs(
                    replay_imgs[t].astype(np.int16) - imgs[t].astype(np.int16)).max()))
            meta["replay_max_diff"] = max(max_diff, meta["replay_max_diff"])
            if max_diff != 0:
                meta["skipped"].append(dict(demo=name, seed=seed, reason="replay_mismatch", max_diff=max_diff))
                continue
            # 追加保持段：从末帧观测继续（obs 已是 step 完 T 步之后的状态）
            own_imgs, own_states, own_acts = [], [], []
            hold_ok = 0
            for k in range(MAX_HOLD_EXTRA):
                cov, dist, ang = env.coverage()
                if cov >= COV_OK and dist <= 0.025 and ang <= 0.25:
                    hold_ok += 1
                else:
                    hold_ok = 0
                own_imgs.append(np.asarray(obs[CAMERA_NAME + "_image"], dtype=np.uint8))
                own_states.append(get_state(obs).astype(np.float32))
                a = hold_action(obs)
                own_acts.append(a.astype(np.float32))
                obs, _, _, _ = env.step(a)
                if hold_ok >= HOLD_NEED:
                    break
            cov_final = env.coverage()[0]
            # 保持段不达标则跳过（避免教坏行为）
            if hold_ok < HOLD_NEED:
                meta["skipped"].append(dict(demo=name, seed=seed, reason="hold_fail",
                                            hold_ok=hold_ok, cov_final=round(float(cov_final), 4)))
                continue
            all_imgs = np.concatenate([imgs, np.asarray(own_imgs, np.uint8)], axis=0)
            all_states = np.concatenate([states, np.asarray(own_states, np.float32)], axis=0)
            all_acts = np.concatenate([acts, np.asarray(own_acts, np.float32)], axis=0)
            og = dg.create_group("demo_%03d" % meta["n"])
            og.create_dataset("obs/agentview_image", data=all_imgs)
            og.create_dataset("obs/state", data=all_states)
            og.create_dataset("actions", data=all_acts)
            og.attrs["seed"] = seed
            og.attrs["orig_len"] = T
            og.attrs["hold_tail"] = len(own_acts)
            meta["hold_tail_steps"].append(len(own_acts))
            meta["final_cov"].append(round(float(cov_final), 4))
            meta["n"] += 1
            if meta["n"] % 20 == 0:
                print("CONVERTED %d tail=%d cov=%.3f skipped=%d" % (
                    meta["n"], len(own_acts), cov_final, len(meta["skipped"])), flush=True)
    meta["elapsed"] = round(time.time() - t0, 1)
    with open(dst.replace(".hdf5", "_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print("DONE n=%d skipped=%d replay_max_diff=%d elapsed=%.1f" % (
        meta["n"], len(meta["skipped"]), meta["replay_max_diff"], meta["elapsed"]), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="results/v439/pusht_demos_term120.hdf5")
    ap.add_argument("--dst", default="results/v481/pusht_demos_holdtail120.hdf5")
    ap.add_argument("--n-cap", type=int, default=0)
    ap.add_argument("--hold-gain", type=float, default=None)
    ap.add_argument("--hold-back", type=float, default=None)
    a = ap.parse_args()
    if a.hold_gain is not None:
        globals()["HOLD_GAIN"] = a.hold_gain
    if a.hold_back is not None:
        globals()["HOLD_BACK"] = a.hold_back
    convert(a.src, a.dst, a.n_cap or None)
