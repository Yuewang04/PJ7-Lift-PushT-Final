"""推T: 基于公开仿真接口的模型预测规划教师 (探索性原型 -> 正式版)。

关键事实(读 gym_pusht 源码确认):
  * env.reset(options={"reset_to_state": [ax,ay,bx,by,theta]}) 可指定初态;
  * env.unwrapped._set_state / .agent / .block 可保存与恢复完整仿真状态;
  * step() 内部只是 PD + pymunk 物理, 可以绕过 shapely coverage 做快速 rollout。

教师只在**仿真内部**读取 block 位姿来评分(仅仿真可用, 真实机器人不可用);
后续学生策略只读 RGB 图像 + agent_pos。教师不进入正式策略对比的"可部署"口径。

评分: 位姿误差 shaping + 末端 coverage。每 K 步重规划一次, 候选是 T 周围环形目标点。
"""
import os
import json
import time
import argparse

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht
from pymunk import Vec2d

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
GOAL = np.array([256.0, 256.0])
GOAL_TH = np.pi / 4
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
TEST_SEEDS = list(range(10000, 10020))


def get_state(u):
    a, b = u.agent, u.block
    return np.array([a.position.x, a.position.y, b.position.x, b.position.y, b.angle,
                     a.velocity.x, a.velocity.y, b.velocity.x, b.velocity.y,
                     b.angular_velocity], np.float64)


def set_state(u, s):
    u.agent.position = Vec2d(float(s[0]), float(s[1]))
    u.block.position = Vec2d(float(s[2]), float(s[3]))
    u.block.angle = float(s[4])
    u.agent.velocity = Vec2d(float(s[5]), float(s[6]))
    u.block.velocity = Vec2d(float(s[7]), float(s[8]))
    u.block.angular_velocity = float(s[9])


def fast_step(u, action, n_sub):
    """复刻 env.step 的物理部分, 不计算 shapely reward。"""
    kp, kv, dt = u.k_p, u.k_v, u.dt
    act = Vec2d(float(action[0]), float(action[1]))
    for _ in range(n_sub):
        acc = kp * (act - u.agent.position) + kv * (Vec2d(0, 0) - u.agent.velocity)
        u.agent.velocity += acc * dt
        u.space.step(dt)


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def pose_error(c, th):
    """位姿误差(越小越好); 规划用相对改进量评分, 避免所有候选同分导致不动点。"""
    dp = np.linalg.norm(GOAL - c) / 256.0
    da = abs(wrap(GOAL_TH - th)) / np.pi
    return dp + 1.2 * da


def candidates(c, th, agent, rad=(42, 68, 95, 130), nang=16):
    out = []
    for R in rad:
        for j in range(nang):
            al = 2 * np.pi * j / nang
            out.append(c + R * np.array([np.cos(al), np.sin(al)]))
    # 朝目标直推 + 侧向偏心(产生力矩)
    d = GOAL - c
    n = np.linalg.norm(d)
    if n > 1e-6:
        d = d / n
        p = np.array([-d[1], d[0]])
        for R in (55, 85):
            for off in (-45, -20, 0, 20, 45):
                out.append(c - d * R + p * off)
    out.append(np.asarray(agent, np.float64))
    out.append(GOAL.copy())
    return np.clip(np.asarray(out, np.float64), 0.0, 512.0)


def plan(u, state, H=24, rad=(42, 68, 95, 130), nang=16, absolute=False):
    c, th = state[2:4], state[4]
    cur_err = pose_error(c, th)
    cands = candidates(c, th, state[:2], rad=rad, nang=nang)
    best, best_a = -1e9, cands[0]
    for a in cands:
        set_state(u, state)
        for _ in range(H):
            fast_step(u, a, u.n_sub)
        nc = np.array([u.block.position.x, u.block.position.y])
        nth = float(u.block.angle)
        cov = float(u._get_coverage())
        sc = (-pose_error(nc, nth) + 2.0 * cov) if absolute \
            else ((cur_err - pose_error(nc, nth)) + 2.0 * cov)
        if sc > best:
            best, best_a = sc, a
    set_state(u, state)
    return best_a, best


def run(env, seed, H=24, K=6, rad=(42, 68, 95, 130), nang=16, verbose=False,
        absolute=False, hold_still=True, restart=True):
    u = env.unwrapped
    u.n_sub = int(1 / (u.dt * u.control_hz))
    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)
    hold = max_hold = 0
    max_cov, cov = 0.0, 0.0
    official = False
    success = False
    a = np.asarray(obs["agent_pos"], np.float64)
    traj = []
    last_pose, stale, n_restart = None, 0, 0
    for t in range(MAX_STEPS):
        # 「推到目标轮廓并保持」: 一旦达标就冻结 agent, 让 T 稳定,
        # 不再继续推动(否则贪心规划会把已对齐的 T 推走)。
        if hold_still and hold > 0 and cov >= COV_TH:
            a = np.asarray(obs["agent_pos"], np.float64)
            obs, r, term, trunc, info = env.step(a.astype(np.float32))
            cov = float(r)
            max_cov = max(max_cov, cov)
            official = official or bool(info.get("is_success", False))
            hold = hold + 1 if cov >= COV_TH else 0
            max_hold = max(max_hold, hold)
            traj.append(round(cov, 4))
            if hold >= HOLD_STEPS:
                success = True
                break
            if term or trunc:
                break
            continue
        if t % K == 0:
            st = get_state(u)
            cur_pose = np.array([st[2], st[3], st[4]])
            if last_pose is not None:
                dpos = np.linalg.norm(cur_pose[:2] - last_pose[:2])
                dang = abs(wrap(cur_pose[2] - last_pose[2]))
                stale = stale + 1 if (dpos < 3.0 and dang < 0.03) else 0
            last_pose = cur_pose
            if restart and stale >= 2:
                # 停滞: 强制随机绕行目标点, 脱离规划不动点(确定性 rng)
                al = float(rng.uniform(0, 2 * np.pi))
                a = np.clip(cur_pose[:2] + 150 * np.array([np.cos(al), np.sin(al)]),
                            0.0, 512.0)
                stale, n_restart = 0, n_restart + 1
                sc = float("nan")
            else:
                a, sc = plan(u, st, H=H, rad=rad, nang=nang, absolute=absolute)
            if verbose and t % 40 == 0:
                print(f"    t={t:3d} score={sc:.3f} c={np.round(cur_pose[:2],0).tolist()} "
                      f"th={cur_pose[2]:.2f} cov={cov:.3f} restarts={n_restart}",
                      flush=True)
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        traj.append(round(cov, 4))
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    return dict(seed=seed, success=bool(success), steps=t + 1,
                max_coverage=round(max_cov, 4), final_coverage=round(cov, 4),
                max_hold=max_hold, official_success=bool(official),
                n_restarts=n_restart, cov_curve=traj)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=TEST_SEEDS)
    ap.add_argument("--H", type=int, default=24)
    ap.add_argument("--K", type=int, default=6)
    ap.add_argument("--nang", type=int, default=16)
    ap.add_argument("--rad", nargs="*", type=float, default=None)
    ap.add_argument("--absolute", action="store_true",
                    help="use absolute pose score instead of relative improvement")
    ap.add_argument("--no-hold-still", action="store_true",
                    help="disable the explicit hold-still phase")
    ap.add_argument("--no-restart", action="store_true",
                    help="disable stagnation random restart")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--label", default="mpc")
    ap.add_argument("--out", default=os.path.join(PDIR, "mpc_teacher_explore.json"))
    args = ap.parse_args()
    t0 = time.time()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    rad = tuple(args.rad) if args.rad else None
    kw = dict(absolute=args.absolute, hold_still=not args.no_hold_still,
              restart=not args.no_restart)
    if rad:
        kw["rad"] = rad
    rows = []
    for s in args.seeds:
        r = run(env, s, H=args.H, K=args.K, nang=args.nang,
                verbose=args.verbose, **kw)
        rows.append(r)
        print(f"  [{args.label}] seed={s} {'OK ' if r['success'] else '-- '} "
              f"steps={r['steps']:3d} maxcov={r['max_coverage']:.3f} "
              f"final={r['final_coverage']:.3f} hold={r['max_hold']} "
              f"off={r['official_success']}", flush=True)
    env.close()
    ns = sum(x["success"] for x in rows)
    noff = sum(x["official_success"] for x in rows)
    mmc = float(np.mean([x["max_coverage"] for x in rows]))
    print(f"=== MPC teacher: {ns}/{len(rows)} = {ns/len(rows):.2f} "
          f"official={noff}/{len(rows)} mean_max_cov={mmc:.4f} "
          f"elapsed={time.time()-t0:.0f}s ===", flush=True)
    with open(args.out, "w") as f:
        json.dump(dict(kind="exploratory", args=vars(args), n_success=ns,
                       success_rate=ns / len(rows), n_official=noff,
                       mean_max_coverage=round(mmc, 4),
                       elapsed_sec=time.time() - t0, rows=rows), f, indent=2)


if __name__ == "__main__":
    main()
