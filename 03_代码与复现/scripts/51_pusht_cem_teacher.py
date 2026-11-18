"""推 T 教师 v3.7 (强版): CEM 分段动作序列优化 + 软着陆脱离保持。

与 48 的区别
------------
48 搜索的是「一条参数化推控律」(7 维), 函数类受限 —— 实测 coverage 常卡在
0.5~0.8 上不去。51 直接在**分段动作序列**上做 CEM (S 段 x 2 维), 表达力更强;
并用 48 的推控律 rollout 作为 CEM 的 warm-start 均值, 避免从随机动作起步。

代价函数只用物理量: rollout 期间的峰值 coverage + 终态 coverage + 位置 shaping。
角度不做手写 shaping (交给环境自己的 coverage)。

教师只读仿真内部状态, 明确标记不可部署; 学生见 52。
主口径与 13_pusht_eval.py / v3.6 完全一致, 测试初态只在正式评测时用一次。
"""
import os
import json
import time
import argparse
import importlib

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht

RHC = importlib.import_module("48_pusht_rhc_teacher")

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
GOAL = np.array([256.0, 256.0])
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
TRAIN_SEEDS = list(range(5000, 5010))
TEST_SEEDS = list(range(10000, 10020))


def warm_start(u, state, S, L, phi):
    """用参数化推控律在仿真副本里 rollout, 取每段首个动作作为 CEM 初值。"""
    RHC.set_state(u, state)
    seq = []
    for s in range(S):
        a, _ = RHC.policy_action(u, phi)
        seq.append(a.copy())
        for _ in range(L):
            RHC.fast_step(u, a, u.n_sub)
    RHC.set_state(u, state)
    return np.asarray(seq, np.float64)


def rollout(u, state, seq, L, cov_every=3):
    """执行分段常量动作序列; 返回 (峰值 coverage, 终态 coverage, 终态位置误差)。"""
    RHC.set_state(u, state)
    peak = 0.0
    for si, a in enumerate(seq):
        for h in range(L):
            RHC.fast_step(u, a, u.n_sub)
            if cov_every and (h % cov_every == cov_every - 1):
                peak = max(peak, float(u._get_coverage()))
    final_cov = float(u._get_coverage())
    peak = max(peak, final_cov)
    c = np.array([u.block.position.x, u.block.position.y])
    pos_err = float(np.linalg.norm(GOAL - c) / 256.0)
    RHC.set_state(u, state)
    return peak, final_cov, pos_err


def cem_plan(u, state, rng, S=5, L=6, iters=3, N=24, elite=4,
             sigma0=70.0, w_peak=3.0, w_final=2.0, w_shape=0.3,
             phi=None):
    phi = phi or dict(R=62.0, off=0.0, g=45.0, rot=0.5, D=80.0,
                      R_out=100.0, step_ang=0.6)
    mu = warm_start(u, state, S, L, phi)
    c0 = np.array([u.block.position.x, u.block.position.y])
    cur_err = float(np.linalg.norm(GOAL - c0) / 256.0)
    sigma = np.full_like(mu, sigma0)
    best_seq = mu.copy()
    best_score = -1e9
    for it in range(iters):
        cand = np.clip(mu + rng.normal(0, 1, size=(N, S, 2)) * sigma, 0.0, 512.0)
        cand[0] = np.clip(mu, 0.0, 512.0)      # 保留当前精英
        scores = []
        for seq in cand:
            peak, fcov, perr = rollout(u, state, seq, L)
            sc = w_peak * peak + w_final * fcov + w_shape * (cur_err - perr)
            scores.append(sc)
        order = np.argsort(scores)[::-1][:max(1, elite)]
        top = cand[order]
        mu = top.mean(0)
        sigma = np.maximum(top.std(0) * 0.9 + 0.15 * sigma0, 8.0)
        if scores[int(order[0])] > best_score:
            best_score = float(scores[int(order[0])])
            best_seq = cand[int(order[0])].copy()
    return np.clip(mu, 0.0, 512.0), float(best_score)


def run(env, seed, S=5, L=6, iters=3, N=24, elite=4, sigma0=70.0,
        w_peak=3.0, w_final=2.0, w_shape=0.3, replan=6,
        detach=True, detach_trigger=0.86, sticky=40, detach_gain=220.0,
        verbose=False, record=False):
    u = env.unwrapped
    u.n_sub = int(1 / (u.dt * u.control_hz))
    rng = np.random.default_rng(int(seed) + 9919)
    obs, info = env.reset(seed=seed)
    hold, max_hold = 0, 0
    max_cov, cov = 0.0, 0.0
    official = success = False
    detach_mode, detach_left = False, 0
    seq, cursor = None, 0
    traj, phases, rec = [], [], []
    a = np.asarray(obs["agent_pos"], np.float64)
    for t in range(MAX_STEPS):
        c = np.array([u.block.position.x, u.block.position.y])
        ag = np.array([u.agent.position.x, u.agent.position.y])
        if detach and not detach_mode and cov >= detach_trigger:
            detach_mode, detach_left = True, sticky
        if detach_mode and detach_left > 0:
            delta = ag - c
            nd = float(np.linalg.norm(delta))
            unit = delta / nd if nd > 1e-6 else np.array([1.0, 0.0])
            a = np.clip(ag + detach_gain * unit, 0.0, 512.0)
            detach_left -= 1
            phase = "detach"
        elif hold > 0 and cov >= COV_TH:
            a = np.asarray(obs["agent_pos"], np.float64)
            phase = "hold"
        else:
            detach_mode = False
            # 规划时每段动作持续 L 个 env step; 执行必须保持同样的时间尺度,
            # 否则「规划 30 步、只执行 5 步」会让 CEM 的代价完全失真。
            if seq is None or cursor >= S * L:
                st = RHC.get_state(u)
                seq, _ = cem_plan(u, st, rng, S=S, L=L, iters=iters, N=N,
                                  elite=elite, sigma0=sigma0, w_peak=w_peak,
                                  w_final=w_final, w_shape=w_shape)
                cursor = 0
            a = seq[min(cursor // L, S - 1)]
            cursor += 1
            phase = "cem"
        if record:
            rec.append(dict(t=t, phase=phase,
                            block=[round(c[0], 2), round(c[1], 2),
                                   round(float(u.block.angle), 4)],
                            action=[round(float(x), 2) for x in a]))
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        traj.append(round(cov, 4))
        phases.append(phase)
        if verbose and t % 40 == 0:
            print(f"    t={t:3d} {phase:6s} cov={cov:.3f} max={max_cov:.3f}",
                  flush=True)
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    out = dict(seed=seed, success=bool(success), steps=t + 1,
               max_coverage=round(max_cov, 4), final_coverage=round(cov, 4),
               max_hold=max_hold, official_success=bool(official),
               n_detach=int(sum(1 for x in phases if x == "detach")),
               n_cem=int(sum(1 for x in phases if x == "cem")),
               cov_curve=traj)
    if record:
        out["trace"] = rec
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=TRAIN_SEEDS)
    ap.add_argument("--S", type=int, default=5)
    ap.add_argument("--L", type=int, default=6)
    ap.add_argument("--iters", type=int, default=3)
    ap.add_argument("--N", type=int, default=24)
    ap.add_argument("--elite", type=int, default=4)
    ap.add_argument("--sigma0", type=float, default=70.0)
    ap.add_argument("--w-peak", type=float, default=3.0)
    ap.add_argument("--w-final", type=float, default=2.0)
    ap.add_argument("--w-shape", type=float, default=0.3)
    ap.add_argument("--replan", type=int, default=6)
    ap.add_argument("--detach-trigger", type=float, default=0.86)
    ap.add_argument("--sticky", type=int, default=40)
    ap.add_argument("--no-detach", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--kind", default="exploratory")
    ap.add_argument("--label", default="cem_teacher")
    ap.add_argument("--out", default=os.path.join(PDIR, "cem_teacher_tune.json"))
    args = ap.parse_args()
    t0 = time.time()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    rows = []
    for s in args.seeds:
        r = run(env, s, S=args.S, L=args.L, iters=args.iters, N=args.N,
                elite=args.elite, sigma0=args.sigma0, w_peak=args.w_peak,
                w_final=args.w_final, w_shape=args.w_shape,
                replan=args.replan, detach=not args.no_detach,
                detach_trigger=args.detach_trigger, sticky=args.sticky,
                verbose=args.verbose, record=args.record)
        rows.append(r)
        print(f"  [{args.label}] seed={s} {'OK ' if r['success'] else '-- '} "
              f"steps={r['steps']:3d} maxcov={r['max_coverage']:.3f} "
              f"hold={r['max_hold']} cem={r['n_cem']} "
              f"detach={r['n_detach']} off={r['official_success']}", flush=True)
    env.close()
    ns = sum(x["success"] for x in rows)
    noff = sum(x["official_success"] for x in rows)
    mmc = float(np.mean([x["max_coverage"] for x in rows]))
    print(f"=== CEM teacher: {ns}/{len(rows)} = {ns/len(rows):.2f} "
          f"official={noff}/{len(rows)} mean_max_cov={mmc:.4f} "
          f"elapsed={time.time()-t0:.0f}s ===", flush=True)
    with open(args.out, "w") as f:
        json.dump(dict(kind=args.kind, args=vars(args), n_success=ns,
                       success_rate=ns / len(rows), n_official=noff,
                       mean_max_coverage=round(mmc, 4),
                       elapsed_sec=time.time() - t0, rows=rows), f, indent=2)


if __name__ == "__main__":
    main()
