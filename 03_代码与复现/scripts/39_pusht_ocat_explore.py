"""推T 探索性诊断: Object-Centric Action Transfer (OCAT) 可行性探针。

思路: 官方人类示范给出「T 处于某位姿时, 人把 agent 目标点设在 T 附近的哪个局部位置」。
把这个动作改写成以 T 为原点的局部坐标 u = R(-phi)(a - c), 则它对 T 的平移/旋转近似等变。
闭环时只用当前图像估计 (c, phi, agent), 检索最相近的示范帧, 把 u 变换回世界坐标执行。

本脚本是 EXPLORATORY (探索性), 不算正式评测; 正式评测会在预注册后另跑 40 号脚本。
两种 key 来源:
  VIS : 只从 RGB 图像估计 (不读真值) —— 这是可部署的策略
  GT  : 用 env info['block_pose'] 估计 (仅诊断上界, 不进策略)
"""
import os
import sys
import json
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import cv2
import h5py
import gymnasium as gym
import gym_pusht
from scipy.spatial import cKDTree

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SCALE = 512.0 / 96.0
GOAL = np.array([256.0, 256.0], np.float64)
GOAL_TH = np.pi / 4
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
TEST_SEEDS = list(range(10000, 10020))


def pose_from_image(im):
    """只从 RGB 图像估计 T 的质心与朝向(图像矩); 不读真值。"""
    r, g, b = im[..., 0].astype(int), im[..., 1].astype(int), im[..., 2].astype(int)
    chroma = np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b])
    bluish = (b > r + 12) & (b > g + 5) & (r > 70) & (r < 220)
    grayish = (chroma <= 20) & (r > 95) & (r < 215)
    green = (g > r + 25) & (g > b + 25)
    blue = (b > r + 45) & (b > g + 25)
    mask = ((bluish | grayish) & ~green & ~blue).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(mask, 8)
    if n <= 1:
        return None
    i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    if stats[i, cv2.CC_STAT_AREA] < 40:
        return None
    comp = (lab == i).astype(np.uint8)
    m = cv2.moments(comp, binaryImage=True)
    if m["m00"] < 1:
        return None
    cx, cy = m["m10"] / m["m00"] * SCALE, m["m01"] / m["m00"] * SCALE
    mu20, mu02, mu11 = m["mu20"] / m["m00"], m["mu02"] / m["m00"], m["mu11"] / m["m00"]
    phi = 0.5 * np.arctan2(2 * mu11, mu20 - mu02)
    return np.array([cx, cy], np.float64), float(phi), int(comp.sum())


def rot(phi):
    c, s = np.cos(phi), np.sin(phi)
    return np.array([[c, -s], [s, c]], np.float64)


def key_of(c, phi, agent):
    return np.array([(c[0] - GOAL[0]) / 256., (c[1] - GOAL[1]) / 256.,
                     np.cos(2 * phi), np.sin(2 * phi),
                     (agent[0] - c[0]) / 256., (agent[1] - c[1]) / 256.],
                    np.float64)


W = np.array([1.0, 1.0, 0.7, 0.7, 0.35, 0.35])


def build_library():
    with h5py.File(os.path.join(PDIR, "pusht_demos.hdf5"), "r") as f:
        imgs = f["data/images"][:]
        acts = f["data/actions"][:].astype(np.float64)
        agents = f["data/states"][:].astype(np.float64)
    keys, vals, epids = [], [], []
    n_fail = 0
    for t in range(len(imgs)):
        p = pose_from_image(imgs[t])
        if p is None:
            n_fail += 1
            continue
        c, phi, area = p
        keys.append(key_of(c, phi, agents[t]))
        vals.append(rot(-phi) @ (acts[t] - c))
        epids.append(t)
    keys = np.asarray(keys, np.float64)
    vals = np.asarray(vals, np.float64)
    print(f"[library] frames={len(imgs)} usable={len(keys)} failed={n_fail} "
          f"|u| median={np.median(np.linalg.norm(vals, axis=1)):.1f}px", flush=True)
    tree = cKDTree(keys * W)
    return tree, keys, vals, np.asarray(epids)


def query(tree, vals, c, phi, agent, k=8):
    q = key_of(c, phi, agent) * W
    d, idx = tree.query(q, k=k)
    idx = np.atleast_1d(idx)
    d = np.atleast_1d(d)
    w = 1.0 / (d + 0.05)
    u = (vals[idx] * w[:, None]).sum(0) / w.sum()
    return c + rot(phi) @ u


def run(env, tree, vals, seed, kind, k=8, replan=1):
    obs, info = env.reset(seed=seed)
    hold = max_hold = 0
    max_cov = 0.0
    official = False
    success = False
    cov = 0.0
    a = np.array(obs["agent_pos"], np.float64)
    for t in range(MAX_STEPS):
        if t % replan == 0:
            if kind == "GT":
                gt = np.asarray(info["block_pose"], np.float64)
                c, phi = gt[:2], float(gt[2]) - GOAL_TH
            else:
                p = pose_from_image(np.asarray(obs["pixels"], np.uint8))
                if p is None:
                    c, phi = np.array(GOAL), 0.0
                else:
                    c, phi, _ = p
            agent = np.asarray(obs["agent_pos"], np.float64)
            a = np.clip(query(tree, vals, c, phi, agent, k=k), 0.0, 512.0)
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    return dict(seed=seed, success=bool(success), steps=t + 1,
                max_coverage=round(max_cov, 4), final_coverage=round(cov, 4),
                max_hold=max_hold, official_success=bool(official))


def main():
    t0 = time.time()
    tree, keys, vals, epids = build_library()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    out = dict(kind="exploratory", test_seeds=TEST_SEEDS, results={})
    for kind in ("GT", "VIS"):
        for k in (1, 8):
            rows = []
            for s in TEST_SEEDS:
                rows.append(run(env, tree, vals, s, kind, k=k))
                print(f"  [{kind} k={k}] seed={s} "
                      f"{'OK' if rows[-1]['success'] else '--'} "
                      f"maxcov={rows[-1]['max_coverage']:.3f} "
                      f"hold={rows[-1]['max_hold']} "
                      f"off={rows[-1]['official_success']}", flush=True)
            ns = sum(x["success"] for x in rows)
            noff = sum(x["official_success"] for x in rows)
            mmc = float(np.mean([x["max_coverage"] for x in rows]))
            print(f"=== {kind} k={k}: {ns}/20 = {ns/20:.2f} "
                  f"official={noff}/20 mean_max_cov={mmc:.4f} ===", flush=True)
            out["results"][f"{kind}_k{k}"] = dict(
                n_success=ns, success_rate=ns / 20, n_official=noff,
                mean_max_coverage=round(mmc, 4), rows=rows)
    env.close()
    out["elapsed_sec"] = time.time() - t0
    with open(os.path.join(PDIR, "ocat_explore.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("[done]", round(out["elapsed_sec"]), "sec", flush=True)


if __name__ == "__main__":
    main()
