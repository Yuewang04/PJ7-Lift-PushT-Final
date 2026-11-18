"""推T 探索性诊断: Visual Nearest-Neighbour / Trajectory-Following 专家示范策略。

依据 38 号探针: 官方示范图像与 gym-pusht 测试渲染的颜色/灰度统计几乎一致
(chromatic_frac 0.0539 vs 0.0530), 因此可以直接做图像近邻检索, 不必重训视觉骨干。

三种策略(都不读物体真值, 只用 RGB 图像 + agent_pos):
  VNN   : 全局图像近邻, 每步取 k 个最相似专家帧的动作加权平均
  TFNN  : 轨迹跟随, 先用初态图像选一条专家轨迹, 之后只在指针附近检索并前进
  VNN_S : VNN + 局部轨迹连续性偏置

EXPLORATORY, 不算正式评测; 正式评测在预注册后由 41 号脚本完成。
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
from scipy.spatial import cKDTree

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
TEST_SEEDS = list(range(10000, 10020))
GRID = 24
DIM = 24


def feat(im):
    """96x96x3 -> 24x24 灰度 + 彩色差分, 归一化。"""
    g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    g = cv2.resize(g, (GRID, GRID), interpolation=cv2.INTER_AREA)
    r, gg, b = (im[..., i].astype(np.float32) / 255.0 for i in range(3))
    chroma = np.maximum.reduce([r, gg, b]) - np.minimum.reduce([r, gg, b])
    c = cv2.resize(chroma, (GRID, GRID), interpolation=cv2.INTER_AREA)
    return np.concatenate([(1.0 - g).ravel(), (c * 2.0).ravel()])


def build():
    with h5py.File(os.path.join(PDIR, "pusht_demos.hdf5"), "r") as f:
        imgs = f["data/images"][:]
        acts = f["data/actions"][:].astype(np.float64)
        agents = f["data/states"][:].astype(np.float64)
        starts = f["data/episode_start"][:]
        lens = f["data/episode_len"][:]
    X = np.stack([feat(im) for t, im in enumerate(imgs)])
    # PCA (对全部 25650 帧, 只用示范数据拟合)
    mu = X.mean(0)
    Xc = X - mu
    # 随机投影近似 PCA: 用 SVD 的低秩(取前 DIM 个右奇异向量)
    U, S, Vt = np.linalg.svd(Xc[:6000], full_matrices=False)
    proj = Vt[:DIM].T
    Z = Xc @ proj
    # 附加 agent 位置(弱权重, 帮助区分同一画面不同 agent 位置)
    AP = np.concatenate([Z, agents / 512.0 * 0.35], axis=1)
    print(f"[build] frames={len(imgs)} feat={X.shape[1]} pca_dim={DIM} "
          f"sv_top={np.round(S[:4], 1).tolist()}", flush=True)
    tree = cKDTree(AP)
    return tree, AP, acts, agents, starts, lens, mu, proj


def proj_of(tree, AP, acts, im, agent, mu, proj, k=8, near=None, window=40):
    z = (feat(im) - mu) @ proj
    q = np.concatenate([z, np.asarray(agent, np.float64) / 512.0 * 0.35])
    if near is None:
        d, idx = tree.query(q, k=min(k, 64))
        idx = np.atleast_1d(idx).astype(int)
        d = np.atleast_1d(d).astype(float)
        w = 1.0 / (d + 0.02)
    else:
        lo, hi = max(0, near - window), min(len(AP), near + window + 1)
        sub = AP[lo:hi]
        d = np.linalg.norm(sub - q, axis=1)
        sel = np.argsort(d)[:min(k, len(d))]
        idx = lo + sel
        d = d[sel]
        w = 1.0 / (d + 0.02)
    a = (acts[idx] * w[:, None]).sum(0) / w.sum()
    return np.clip(a, 0.0, 512.0), int(idx[int(np.argmin(d))])


def run(env, B, seed, mode, k=8):
    tree, AP, acts, agents, starts, lens, mu, proj = B
    obs, info = env.reset(seed=seed)
    hold = max_hold = 0
    max_cov, cov = 0.0, 0.0
    official = False
    success = False
    near = None
    a = np.asarray(obs["agent_pos"], np.float64)
    for t in range(MAX_STEPS):
        im = np.asarray(obs["pixels"], np.uint8)
        agent = np.asarray(obs["agent_pos"], np.float64)
        if mode == "TFNN":
            a, idx = proj_of(tree, AP, acts, im, agent, mu, proj, k=k,
                             near=near if near is not None else None,
                             window=25)
            near = idx + 1
        else:
            a, idx = proj_of(tree, AP, acts, im, agent, mu, proj, k=k)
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
    B = build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    out = dict(kind="exploratory", test_seeds=TEST_SEEDS, results={})
    for mode, k in (("VNN", 1), ("VNN", 8), ("TFNN", 1), ("TFNN", 8)):
        rows = []
        for s in TEST_SEEDS:
            rows.append(run(env, B, s, mode, k=k))
            print(f"  [{mode} k={k}] seed={s} "
                  f"{'OK' if rows[-1]['success'] else '--'} "
                  f"maxcov={rows[-1]['max_coverage']:.3f} "
                  f"hold={rows[-1]['max_hold']} off={rows[-1]['official_success']}",
                  flush=True)
        ns = sum(x["success"] for x in rows)
        noff = sum(x["official_success"] for x in rows)
        mmc = float(np.mean([x["max_coverage"] for x in rows]))
        print(f"=== {mode} k={k}: {ns}/20 = {ns/20:.2f} official={noff}/20 "
              f"mean_max_cov={mmc:.4f} ===", flush=True)
        out["results"][f"{mode}_k{k}"] = dict(
            n_success=ns, success_rate=ns / 20, n_official=noff,
            mean_max_coverage=round(mmc, 4), rows=rows)
    env.close()
    out["elapsed_sec"] = time.time() - t0
    with open(os.path.join(PDIR, "vnn_explore.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("[done]", round(out["elapsed_sec"]), "sec", flush=True)


if __name__ == "__main__":
    main()
