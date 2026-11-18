"""推 T 可部署策略 v3.7: 几何键检索 (Geometric-Key VSE)。

对 v3.6 VSE 的**单变量升级**: 只换检索用的状态表示, 绕行/保持逻辑原样保留。
  v3.6 VSE : 24x24 灰度+chroma -> SVD 24 维 PCA 特征 + agent_pos (粗糙、有偏)
  v3.7 G-VSE: [T 质心 x/y, cos(2*phi), sin(2*phi), agent x/y]  (精确、无坐标系歧义)

依据 52_pusht_visual_pose_cal.py: v3.6 报告的角度误差 1.463 rad 其实是
「形状主轴角 vs block.angle」的固定 pi/2 偏置, 校正后中位仅 0.0119 rad;
二阶矩主轴只有模 pi 的方向, 用 cos(2phi)/sin(2phi) 编码可彻底避开歧义。
全程留在图像坐标系, 不做任何 body 坐标系标定, 因此**完全可部署**:
只读 96x96 RGB + agent_pos, 不读仿真状态、不读真值位姿、不重训。

可选 --shift: 把检索到的示范动作按「当前 T 质心 - 该示范帧 T 质心」平移,
使动作跟随 T 的实际位置 (Object-Centric 平移补偿, 不做旋转变换)。

所有配置只在训练初态 5000..5009 上选择; 正式评测在预注册后于
10000..10019 上只跑一次。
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
TEST_SEEDS = list(range(10000, 10020))
SCALE = 512.0 / 96.0
W = np.array([1.0, 1.0, 0.35, 0.35, 1.0, 1.0])   # 角度权重低, 位置/agent 权重高


def tee_mask(im):
    r, g, b = (im[..., i].astype(int) for i in range(3))
    chroma = np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b])
    blue = (b > r + 45) & (b > g + 25)
    green = (g > r + 25) & (g > b + 25)
    tee = (((b > r + 12) & (b > g + 5) & (r > 70) & (r < 220))
           | ((chroma <= 20) & (r > 95) & (r < 215))) & ~green & ~blue
    return cv2.morphologyEx(tee.astype(np.uint8), cv2.MORPH_OPEN,
                            np.ones((2, 2), np.uint8))


def geom(im, agent):
    """返回 (6 维几何键, T 质心)。角度用 cos2phi/sin2phi, 天然模 pi 周期。"""
    m = tee_mask(im)
    mm = cv2.moments(m, binaryImage=True)
    if mm["m00"] < 20:
        c = np.array([256.0, 256.0])
        phi = 0.0
    else:
        c = np.array([mm["m10"] / mm["m00"] * SCALE,
                      mm["m01"] / mm["m00"] * SCALE])
        phi = 0.5 * np.arctan2(2 * mm["mu11"], mm["mu20"] - mm["mu02"])
    a = np.asarray(agent, np.float64)
    key = np.array([c[0] / 512.0, c[1] / 512.0,
                    np.cos(2 * phi), np.sin(2 * phi),
                    a[0] / 512.0, a[1] / 512.0]) * W
    return key, c


def build():
    with h5py.File(os.path.join(PDIR, "pusht_demos.hdf5"), "r") as f:
        d = f["data"]
        imgs = d["images"][:]
        acts = d["actions"][:].astype(np.float64)
        agents = d["states"][:].astype(np.float64)
    keys = np.empty((len(imgs), 6), np.float64)
    cents = np.empty((len(imgs), 2), np.float64)
    for i, im in enumerate(imgs):
        keys[i], cents[i] = geom(np.asarray(im, np.uint8), agents[i])
    print(f"[build] {len(imgs)} demo frames -> 6-D geometric keys", flush=True)
    return cKDTree(keys), keys, acts, agents, cents


def run(env, B, seed, k=1, shift=0.0, escape=True, stale_limit=6,
        escape_steps=20, hold_still=True, save_curve=False):
    tree, keys, acts, agents, cents = B
    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)
    hold, max_hold, max_cov, cov = 0, 0, 0.0, 0.0
    official, success = False, False
    a = np.asarray(obs["agent_pos"], np.float64)
    prev, stale, esc_until, esc_a, n_escape = None, 0, -1, None, 0
    curve = []
    for t in range(MAX_STEPS):
        im = np.asarray(obs["pixels"], np.uint8)
        agent = np.asarray(obs["agent_pos"], np.float64)
        key, c = geom(im, agent)
        if hold_still and hold > 0 and cov >= COV_TH:
            a = agent.copy()
        elif t < esc_until:
            a = esc_a
        else:
            d, idx = tree.query(key, k=min(k, 64))
            idx = np.atleast_1d(idx).astype(int)
            d = np.atleast_1d(d).astype(float)
            w = 1.0 / (d + 0.02)
            a = (acts[idx] * w[:, None]).sum(0) / w.sum()
            if shift:
                a = a + shift * (c - (cents[idx] * w[:, None]).sum(0) / w.sum())
            a = np.clip(a, 0.0, 512.0)
            cur = np.concatenate([agent / 512.0, c / 512.0])
            if prev is not None:
                stale = stale + 1 if float(np.linalg.norm(cur - prev)) < 0.004 else 0
            prev = cur
            if escape and stale >= stale_limit:
                al = float(rng.uniform(0, 2 * np.pi))
                esc_a = np.clip(c + 170 * np.array([np.cos(al), np.sin(al)]),
                                0.0, 512.0)
                esc_until, stale, n_escape = t + escape_steps, 0, n_escape + 1
                a = esc_a
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        curve.append(round(cov, 4))
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    out = dict(seed=seed, success=bool(success), steps=t + 1,
               max_coverage=round(max_cov, 4), final_coverage=round(cov, 4),
               max_hold=max_hold, official_success=bool(official),
               n_escapes=n_escape)
    if save_curve:
        out["cov_curve"] = curve
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=TRAIN_SEEDS)
    ap.add_argument("--k", type=int, default=1)
    ap.add_argument("--shift", type=float, default=0.0)
    ap.add_argument("--stale-limit", type=int, default=6)
    ap.add_argument("--escape-steps", type=int, default=20)
    ap.add_argument("--no-escape", action="store_true")
    ap.add_argument("--no-hold-still", action="store_true")
    ap.add_argument("--label", default="GEOM_VSE")
    ap.add_argument("--kind", default="exploratory")
    ap.add_argument("--out", default=None)
    ap.add_argument("--save-curve", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    B = build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    rows = []
    for s in args.seeds:
        r = run(env, B, s, k=args.k, shift=args.shift,
                escape=not args.no_escape, stale_limit=args.stale_limit,
                escape_steps=args.escape_steps,
                hold_still=not args.no_hold_still,
                save_curve=args.save_curve)
        r["method"] = args.label
        rows.append(r)
        print(f"  [{args.label}] seed={s} {'OK ' if r['success'] else '-- '} "
              f"maxcov={r['max_coverage']:.3f} hold={r['max_hold']} "
              f"esc={r['n_escapes']} off={r['official_success']}", flush=True)
    env.close()
    ns = sum(x["success"] for x in rows)
    noff = sum(x["official_success"] for x in rows)
    mmc = float(np.mean([x["max_coverage"] for x in rows]))
    print(f"=== {args.label}: {ns}/{len(rows)} = {ns/len(rows):.2f} "
          f"official={noff}/{len(rows)} mean_max_cov={mmc:.4f} "
          f"elapsed={time.time()-t0:.0f}s ===", flush=True)
    if args.out:
        with open(args.out, "w") as f:
            json.dump(dict(kind=args.kind, args=vars(args), n_success=ns,
                           success_rate=ns / len(rows), n_official=noff,
                           mean_max_coverage=round(mmc, 4),
                           elapsed_sec=time.time() - t0, rows=rows), f, indent=2)


if __name__ == "__main__":
    main()
