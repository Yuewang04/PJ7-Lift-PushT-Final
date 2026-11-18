"""推T 根因验证: 官方人类示范动作在当前 gym-pusht 环境里重放能否复现 reward。

若不能复现, 说明 LeRobot 数据集与本环境的动作/初态/动力学口径存在错位,
这才是 0/20 的第一因; 若能复现, 则 0/20 只能归因于 BC 学不会接触动力学。

做法: 示范第 0 帧图像只给出 T 的大致位姿(图像矩, 有系统偏差), 因此在
其邻域做**网格搜索**: 用 env.unwrapped._set_state 设置候选初态, 重放前
N 步官方动作, 用 reward 曲线 L2 挑出最匹配的初态, 再完整重放整条 episode。

只读诊断: 不改任何评测数据, 不参与正式成功率口径。
"""
import os
import json
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import cv2
import h5py
import gymnasium as gym
import gym_pusht
from pymunk import Vec2d

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SCALE = 512.0 / 96.0


def pose_guess(im):
    r, g, b = (im[..., i].astype(int) for i in range(3))
    chroma = np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b])
    bluish = (b > r + 12) & (b > g + 5) & (r > 70) & (r < 220)
    grayish = (chroma <= 20) & (r > 95) & (r < 215)
    green = (g > r + 25) & (g > b + 25)
    blue = (b > r + 45) & (b > g + 25)
    m = ((bluish | grayish) & ~green & ~blue).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lab, st, cent = cv2.connectedComponentsWithStats(m, 8)
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    mm = cv2.moments((lab == i).astype(np.uint8), binaryImage=True)
    cx, cy = mm["m10"] / mm["m00"] * SCALE, mm["m01"] / mm["m00"] * SCALE
    phi = 0.5 * np.arctan2(2 * mm["mu11"], mm["mu20"] - mm["mu02"])
    return np.array([cx, cy]), float(phi)


def main():
    with h5py.File(os.path.join(PDIR, "pusht_demos.hdf5"), "r") as f:
        d = f["data"]
        imgs, acts, states, rew = (d["images"][:], d["actions"][:].astype(np.float64),
                                   d["states"][:].astype(np.float64),
                                   d["rewards"][:].astype(np.float64))
        starts, lens = d["episode_start"][:], d["episode_len"][:]
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    u = env.unwrapped
    env.reset(seed=10000)
    out = dict(protocol="replay official human demo actions with grid-searched "
                        "initial pose in the CURRENT gym-pusht env",
               episodes=[])
    t0 = time.time()
    for ei in (0, 1, 2, 5, 10, 30):
        s0, L = int(starts[ei]), int(lens[ei])
        c0, phi0 = pose_guess(imgs[s0])
        a0 = states[s0]
        target = rew[s0:s0 + min(40, L)]
        best = (1e9, None, None)
        for dth in (0, np.pi / 2, np.pi, 3 * np.pi / 2, np.pi / 4, -np.pi / 4):
            th = phi0 + dth
            for dr in (0, 30, 60, -30, -60):
                for ang in np.linspace(0, 2 * np.pi, 8, endpoint=False):
                    c = c0 + dr * np.array([np.cos(ang), np.sin(ang)])
                    u.agent.position = Vec2d(float(a0[0]), float(a0[1]))
                    u.agent.velocity = Vec2d(0, 0)
                    u.block.position = Vec2d(float(c[0]), float(c[1]))
                    u.block.angle = float(th)
                    u.block.velocity = Vec2d(0, 0)
                    u.block.angular_velocity = 0.0
                    pred = []
                    for t in range(len(target)):
                        a = acts[s0 + t]
                        for _ in range(u.n_sub if hasattr(u, "n_sub")
                                       else int(1 / (u.dt * u.control_hz))):
                            acc = u.k_p * (Vec2d(float(a[0]), float(a[1])) - u.agent.position) \
                                + u.k_v * (Vec2d(0, 0) - u.agent.velocity)
                            u.agent.velocity += acc * u.dt
                            u.space.step(u.dt)
                        pred.append(float(u._get_coverage()) / u.success_threshold)
                    err = float(np.mean((np.asarray(pred) - target) ** 2))
                    if err < best[0]:
                        best = (err, c.copy(), th)
        err, c, th = best
        # 用最佳初态完整重放
        u.agent.position = Vec2d(float(a0[0]), float(a0[1]))
        u.agent.velocity = Vec2d(0, 0)
        u.block.position = Vec2d(float(c[0]), float(c[1]))
        u.block.angle = float(th)
        u.block.velocity = Vec2d(0, 0)
        u.block.angular_velocity = 0.0
        full = []
        for t in range(L):
            a = acts[s0 + t]
            for _ in range(int(1 / (u.dt * u.control_hz))):
                acc = u.k_p * (Vec2d(float(a[0]), float(a[1])) - u.agent.position) \
                    + u.k_v * (Vec2d(0, 0) - u.agent.velocity)
                u.agent.velocity += acc * u.dt
                u.space.step(u.dt)
            full.append(float(u._get_coverage()) / u.success_threshold)
        full = np.asarray(full)
        ref = rew[s0:s0 + L]
        corr = float(np.corrcoef(full, ref)[0, 1]) if len(full) > 2 else 0.0
        rec = dict(episode=ei, len=int(L), grid_l2=round(err, 5),
                   fitted_init_pose=np.round([c[0], c[1], th], 2).tolist(),
                   vis_guess=np.round([c0[0], c0[1], phi0], 2).tolist(),
                   demo_reward_max=round(float(ref.max()), 4),
                   replay_reward_max=round(float(full.max()), 4),
                   demo_reward_final=round(float(ref[-1]), 4),
                   replay_reward_final=round(float(full[-1]), 4),
                   curve_corr=round(corr, 4),
                   mean_abs_diff=round(float(np.mean(np.abs(full - ref))), 4))
        out["episodes"].append(rec)
        print(f"[ep {ei}] L={L} grid_l2={err:.5f} "
              f"demo_max={rec['demo_reward_max']:.3f} replay_max={rec['replay_reward_max']:.3f} "
              f"demo_final={rec['demo_reward_final']:.3f} "
              f"replay_final={rec['replay_reward_final']:.3f} corr={corr:.3f}", flush=True)
    env.close()
    out["elapsed_sec"] = time.time() - t0
    with open(os.path.join(PDIR, "replay_probe.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("[done]", round(out["elapsed_sec"]), "sec", flush=True)


if __name__ == "__main__":
    main()
