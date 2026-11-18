"""推T 主线候选: Visual-NN + Stagnation Escape + Hold-Still (VSE)。

纯只读图像 + agent_pos, 不读物体真值, 不需要重训:
  * 每步用 96x96 帧在 25650 帧官方人类示范里检索最近邻专家动作 (k=1);
  * 检测「不动点」(T 视觉质心 + agent 位置连续多步几乎不变) -> 用视觉质心
    生成一次随机绕行目标点, 强制把 agent 带离死点;
  * 一旦 reward>=0.90 就冻结 agent, 显式完成课程要求的「并保持」。

这是 Lift 主线 VGE 思想的迁移: 用视觉几何量(质心)作闭环兜底信号。
探索/参数选择只在训练初态 5000..5009 上做; 正式评测由 44 号脚本在
固定测试初态 10000..10019 上只跑一次。
"""
import os
import sys
import json
import time
import argparse

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import cv2
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import importlib.util
spec = importlib.util.spec_from_file_location(
    "vnn", os.path.join(ROOT, "scripts", "40_pusht_vnn_explore.py"))
vnn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vnn)

TEST_SEEDS = list(range(10000, 10020))
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
SCALE = 512.0 / 96.0


def tee_centroid(im):
    r, g, b = (im[..., i].astype(int) for i in range(3))
    chroma = np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b])
    blue = (b > r + 45) & (b > g + 25)
    green = (g > r + 25) & (g > b + 25)
    tee = (((b > r + 12) & (b > g + 5) & (r > 70) & (r < 220))
           | ((chroma <= 20) & (r > 95) & (r < 215))) & ~green & ~blue
    m = cv2.moments(tee.astype(np.uint8), binaryImage=True)
    if m["m00"] < 20:
        return np.array([256.0, 256.0])
    return np.array([m["m10"] / m["m00"] * SCALE,
                     m["m01"] / m["m00"] * SCALE])


def run(env, B, seed, k=1, stale_limit=12, escape_steps=15,
        hold_still=True, escape=True, save_curve=False):
    tree, AP, acts, agents, starts, lens, mu, proj = B
    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)
    hold, max_hold, max_cov, cov = 0, 0, 0.0, 0.0
    official, success = False, False
    a = np.asarray(obs["agent_pos"], np.float64)
    prev, stale, esc_until, esc_a = None, 0, -1, None
    n_escape = 0
    curve = []
    for t in range(MAX_STEPS):
        im = np.asarray(obs["pixels"], np.uint8)
        agent = np.asarray(obs["agent_pos"], np.float64)
        c = tee_centroid(im)
        if hold_still and hold > 0 and cov >= COV_TH:
            a = agent.copy()
        elif t < esc_until:
            a = esc_a
        else:
            a, _ = vnn.proj_of(tree, AP, acts, im, agent, mu, proj, k=k)
            cur = np.concatenate([agent / 512.0, c / 512.0])
            if prev is not None:
                stale = stale + 1 if float(np.linalg.norm(cur - prev)) < 0.004 else 0
            prev = cur
            if escape and stale >= stale_limit:
                al = float(rng.uniform(0, 2 * np.pi))
                esc_a = np.clip(c + 170 * np.array([np.cos(al), np.sin(al)]),
                                0.0, 512.0)
                esc_until = t + escape_steps
                stale, n_escape = 0, n_escape + 1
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
    ap.add_argument("--seeds", nargs="*", type=int, default=TEST_SEEDS)
    ap.add_argument("--k", type=int, default=1)
    ap.add_argument("--stale-limit", type=int, default=12)
    ap.add_argument("--escape-steps", type=int, default=15)
    ap.add_argument("--no-escape", action="store_true")
    ap.add_argument("--no-hold-still", action="store_true")
    ap.add_argument("--label", default="VSE")
    ap.add_argument("--out", default=None)
    ap.add_argument("--save-curve", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    B = vnn.build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    rows = []
    for s in args.seeds:
        r = run(env, B, s, k=args.k, stale_limit=args.stale_limit,
                escape_steps=args.escape_steps, hold_still=not args.no_hold_still,
                escape=not args.no_escape, save_curve=args.save_curve)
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
            json.dump(dict(args=vars(args), n_success=ns,
                           success_rate=ns / len(rows), n_official=noff,
                           mean_max_coverage=round(mmc, 4),
                           elapsed_sec=time.time() - t0, rows=rows), f, indent=2)


if __name__ == "__main__":
    main()
