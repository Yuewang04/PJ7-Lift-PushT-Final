"""58: SR-H — Sequence Replay with Horizon H（v3.8 原创方法，TRAIN-only 开发）。

动机（直接由 v3.7 的证伪链导出）
--------------------------------
v3.7 用六类控制器证明：连能读仿真真值位姿的教师也撞在平均最大覆盖 ~0.68 的墙上，
因此瓶颈既不是感知，也不是规划器的函数类，而是**从随机初态出发的长时程富接触推控**。
v3.6 的 VNN_K1 每步只检索 1 个最近邻动作，把人类示范的时序结构彻底打碎。

SR-H 的核心假设（可证伪）
------------------------
与其从零合成长时程推控，不如**检索并开环回放示范中的连续动作片段**：
每 H 步做一次全局视觉最近邻检索，取该帧起连续 H 个官方示范动作直接执行，
再重新检索。H=1 即退化为 VNN_K1，是天然的单变量对照。
只读 RGB(96×96) + agent_pos，不读任何仿真真值，完全可部署。

严格边界
--------
本脚本只在训练初态 5000..5009 上扫描 H；不触碰测试初态 10000..10019，
也不产生任何正式测试集成功率数字。正式确认评测见 59 号脚本（独立预注册确认集）。

用法：
  .venv_pusht/bin/python scripts/58_pusht_srh.py --horizons 1 4 8 16 32
"""
import os
import json
import time
import argparse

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
TRAIN_SEEDS = list(range(5000, 5010))
GRID, DIM = 24, 24


def feat(im):
    """96×96×3 → 24×24 灰度 + 彩色差分（与 40 号 VNN 探针完全相同的特征）。"""
    g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    g = cv2.resize(g, (GRID, GRID), interpolation=cv2.INTER_AREA)
    r, gg, b = (im[..., i].astype(np.float32) / 255.0 for i in range(3))
    chroma = np.maximum.reduce([r, gg, b]) - np.minimum.reduce([r, gg, b])
    c = cv2.resize(chroma, (GRID, GRID), interpolation=cv2.INTER_AREA)
    return np.concatenate([(1.0 - g).ravel(), (c * 2.0).ravel()])


def build():
    """示范库 + PCA 近邻索引 + 每个帧所属 episode 的结束位置。"""
    with h5py.File(os.path.join(PDIR, "pusht_demos.hdf5"), "r") as f:
        imgs = f["data/images"][:]
        acts = f["data/actions"][:].astype(np.float64)
        agents = f["data/states"][:].astype(np.float64)
        starts = f["data/episode_start"][:]
        lens = f["data/episode_len"][:]
    X = np.stack([feat(im) for im in imgs])
    mu = X.mean(0)
    Xc = X - mu
    U, S, Vt = np.linalg.svd(Xc[:6000], full_matrices=False)
    proj = Vt[:DIM].T
    Z = Xc @ proj
    AP = np.concatenate([Z, agents / 512.0 * 0.35], axis=1)
    ep_end = np.full(len(acts), len(acts), dtype=np.int64)
    for s, L in zip(starts, lens):
        s, L = int(s), int(L)
        ep_end[s:s + L] = s + L
    print(f"[build] frames={len(imgs)} episodes={len(starts)} "
          f"pca_dim={DIM} ep_end_range=[{ep_end.min()},{ep_end.max()}]",
          flush=True)
    return dict(tree=cKDTree(AP), AP=AP, acts=acts,
                ep_end=ep_end, mu=mu, proj=proj, n_frames=len(imgs))


def retrieve(B, im, agent, k=1, near=None, window=120):
    """返回 (最优帧索引, 近邻索引数组, 距离数组)。"""
    z = (feat(im) - B["mu"]) @ B["proj"]
    q = np.concatenate([z, np.asarray(agent, np.float64) / 512.0 * 0.35])
    if near is None:
        d, idx = B["tree"].query(q, k=min(k, 64))
        idx = np.atleast_1d(idx).astype(int)
        d = np.atleast_1d(d).astype(float)
    else:
        lo, hi = max(0, near - window), min(len(B["AP"]), near + window + 1)
        sub = B["AP"][lo:hi]
        d_all = np.linalg.norm(sub - q, axis=1)
        sel = np.argsort(d_all)[:min(k, len(d_all))]
        idx, d = lo + sel, d_all[sel]
    return int(idx[int(np.argmin(d))]), idx, d


def chunk_at(B, idx, H, k, idxs, ds):
    """从检索帧起取连续 H 个示范动作；k>1 时对 k 个近邻片段做加权平均。"""
    if k <= 1:
        end = min(idx + H, B["ep_end"][idx])
        seq = B["acts"][idx:end]
        return seq if len(seq) else B["acts"][idx:idx + 1]
    w = 1.0 / (ds + 0.02)
    w = w / w.sum()
    buf, L = [], H
    for j in idxs:
        end = min(int(j) + H, B["ep_end"][int(j)])
        s = B["acts"][int(j):end]
        L = min(L, len(s))
        buf.append(s[:L])
    if L == 0:
        return B["acts"][idx:idx + 1]
    out = np.zeros((L, B["acts"].shape[1]))
    for wj, s in zip(w, buf):
        out += wj * s[:L]
    return out


def run(env, B, seed, H, k=1, mode="global"):
    obs, info = env.reset(seed=seed)
    hold = max_hold = 0
    max_cov, cov = 0.0, 0.0
    official = success = False
    seq, cursor, near, n_retr = None, 0, None, 0
    for t in range(MAX_STEPS):
        if seq is None or cursor >= len(seq):
            im = np.asarray(obs["pixels"], np.uint8)
            agent = np.asarray(obs["agent_pos"], np.float64)
            idx, idxs, ds = retrieve(
                B, im, agent, k=k,
                near=(near if mode == "follow" else None))
            seq = chunk_at(B, idx, H, k, idxs, ds)
            cursor, n_retr = 0, n_retr + 1
            near = idx + len(seq) if mode == "follow" else None
        a = np.clip(seq[cursor], 0.0, 512.0)
        cursor += 1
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
    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                max_coverage=round(max_cov, 4), final_coverage=round(cov, 4),
                max_hold=int(max_hold), official_success=bool(official),
                n_retrievals=int(n_retr))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--horizons", nargs="*", type=int,
                    default=[1, 4, 8, 16, 32])
    ap.add_argument("--seeds", nargs="*", type=int, default=TRAIN_SEEDS)
    ap.add_argument("--k", type=int, default=1)
    ap.add_argument("--mode", default="global",
                    choices=["global", "follow"])
    ap.add_argument("--out", default="srh_train_tune.json")
    args = ap.parse_args()

    t0 = time.time()
    B = build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    out = dict(
        method="SR-H (Sequence Replay with Horizon H)",
        kind="TRAIN-only development; NOT an official test-set evaluation",
        train_seeds=args.seeds, metric="reward>=0.90 for 5 consecutive steps",
        max_steps=MAX_STEPS, deployable=True,
        reads="RGB 96x96 + agent_pos only (no simulator ground truth)",
        baseline_note="H=1, k=1 degenerates to v3.6 VNN_K1 (single-step retrieval)",
        conditions={})
    for H in args.horizons:
        rows = [run(env, B, s, H, k=args.k, mode=args.mode) for s in args.seeds]
        ns = sum(r["success"] for r in rows)
        mmc = float(np.mean([r["max_coverage"] for r in rows]))
        key = f"SR_H{H}_K{args.k}_{args.mode}"
        out["conditions"][key] = dict(
            H=H, k=args.k, mode=args.mode, n=len(rows), n_success=ns,
            success_rate=round(ns / len(rows), 4),
            mean_max_coverage=round(mmc, 4),
            mean_retrievals=round(float(np.mean(
                [r["n_retrievals"] for r in rows])), 2),
            rows=rows)
        print(f"[SR-H] {key}: {ns}/{len(rows)} mmc={mmc:.4f} "
              f"retr={out['conditions'][key]['mean_retrievals']}", flush=True)
    env.close()
    best = max(out["conditions"].items(),
               key=lambda kv: (kv[1]["success_rate"],
                               kv[1]["mean_max_coverage"]))
    out["best_train_condition"] = best[0]
    out["elapsed_sec"] = round(time.time() - t0, 2)
    path = os.path.join(PDIR, args.out)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("[SR-H] best on TRAIN:", best[0], "->", path, flush=True)


if __name__ == "__main__":
    main()
