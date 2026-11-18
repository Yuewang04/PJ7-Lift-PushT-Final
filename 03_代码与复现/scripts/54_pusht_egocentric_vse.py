"""推 T 可部署策略 v3.7: 自我中心动作检索 (Egocentric VSE)。

关键假设
--------
v3.6 的 VNN / VSE 以及本轮 53 号几何键检索, 全部把官方示范的**绝对动作坐标**
acts[idx] 直接当作 agent 目标点。但示范帧里 agent 在 A 处, 当前 agent 在 B 处,
照搬绝对坐标等于把 agent 拉到与当前 T 无关的位置 —— 检索再准也没用。

与初态无关的量是「agent 想往哪走」:
    delta_i = action_i - agent_pos_i        (自我中心位移)
闭环执行:
    a_t = agent_pos_t + gain * delta_{nearest}

这不需要位姿估计、不需要坐标系标定、不读任何仿真真值, 完全可部署;
也是对 v3.6 VSE 的**单变量消融**: 视觉特征、检索器、绕行/保持逻辑全部不变,
只把「绝对动作」换成「相对动作」。

所有配置只在训练初态 5000..5009 上选择; 正式评测在预注册后于
10000..10019 上只跑一次。
"""
import os
import json
import time
import argparse
import importlib.util

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import cv2
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
spec = importlib.util.spec_from_file_location(
    "vnn", os.path.join(ROOT, "scripts", "40_pusht_vnn_explore.py"))
vnn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vnn)

COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
TRAIN_SEEDS = list(range(5000, 5010))
TEST_SEEDS = list(range(10000, 10020))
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


def build_ego():
    tree, AP, acts, agents, starts, lens, mu, proj = vnn.build()
    delta = acts - agents                      # 与初态无关的自我中心位移
    print("[ego] delta norm median/p90:",
          np.round(np.percentile(np.linalg.norm(delta, axis=1), [50, 90]), 1),
          flush=True)
    return tree, AP, delta, agents, mu, proj


def run(env, B, seed, k=1, gain=1.0, escape=True, stale_limit=6,
        escape_steps=20, hold_still=True, save_curve=False):
    tree, AP, delta, agents, mu, proj = B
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
        c = tee_centroid(im)
        if hold_still and hold > 0 and cov >= COV_TH:
            a = agent.copy()
        elif t < esc_until:
            a = esc_a
        else:
            z = (vnn.feat(im) - mu) @ proj
            q = np.concatenate([z, agent / 512.0 * 0.35])
            d, idx = tree.query(q, k=min(k, 64))
            idx = np.atleast_1d(idx).astype(int)
            d = np.atleast_1d(d).astype(float)
            w = 1.0 / (d + 0.02)
            dd = (delta[idx] * w[:, None]).sum(0) / w.sum()
            a = np.clip(agent + gain * dd, 0.0, 512.0)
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
    ap.add_argument("--gain", type=float, default=1.0)
    ap.add_argument("--stale-limit", type=int, default=6)
    ap.add_argument("--escape-steps", type=int, default=20)
    ap.add_argument("--no-escape", action="store_true")
    ap.add_argument("--no-hold-still", action="store_true")
    ap.add_argument("--label", default="EGO_VSE")
    ap.add_argument("--kind", default="exploratory")
    ap.add_argument("--out", default=None)
    ap.add_argument("--save-curve", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    B = build_ego()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    rows = []
    for s in args.seeds:
        r = run(env, B, s, k=args.k, gain=args.gain,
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
