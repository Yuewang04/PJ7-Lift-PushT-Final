"""推 T 控制律根因探针 (v3.7 探索阶段, 只在训练初态 5000..5009 上运行)。

诊断假设
--------
现有 41_pusht_mpc_teacher.py 的 plan() 把**一个固定的 agent 目标点**重复执行
H=24 步。推 T 需要 agent 持续贴合 T 并随之移动以维持接触, 固定目标点意味着
agent 到位后即停止, T 只被"戳"一下靠惯性滑走 —— 这可能是连真值位姿教师
也只有 2/20 的结构性原因, 而不是视觉表示的问题。

本脚本对比两种控制律:
  FOLLOW : 纯解析的"跟随式"推控, 无仿真搜索 (最快, 验证假设是否成立)
  RHC    : 仿真内**策略参数**搜索 + 滚动重规划 (policy-in-the-loop MPC)
           候选不是静态坐标, 而是一族会随 T 位姿实时调整的参数化推控律。

两者都只在仿真内部读 block 真值位姿, 属于教师, 明确不可部署。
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
TRAIN_SEEDS = list(range(5000, 5010))


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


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
    kp, kv, dt = u.k_p, u.k_v, u.dt
    act = Vec2d(float(action[0]), float(action[1]))
    for _ in range(n_sub):
        acc = kp * (act - u.agent.position) + kv * (Vec2d(0, 0) - u.agent.velocity)
        u.agent.velocity += acc * dt
        u.space.step(dt)


def pose_error(u):
    c = np.array([u.block.position.x, u.block.position.y])
    th = float(u.block.angle)
    dp = np.linalg.norm(GOAL - c) / 256.0
    da = abs(wrap(GOAL_TH - th)) / np.pi
    return dp + 1.2 * da


def policy_action(u, phi):
    """跟随式推控律: 每步根据 T 当前位姿重算 agent 目标点 (不是静态坐标)。"""
    c = np.array([u.block.position.x, u.block.position.y])
    th = float(u.block.angle)
    d = GOAL - c
    n = float(np.linalg.norm(d))
    d = d / n if n > 1e-6 else np.array([1.0, 0.0])
    perp = np.array([-d[1], d[0]])
    e = wrap(GOAL_TH - th)
    # 位置误差大时优先平移, 接近后角度修正权重上升
    w_pos = float(np.clip(n / 140.0, 0.15, 1.0))
    w_rot = phi["rot"] * np.sign(e) * float(np.clip(abs(e) / 1.2, 0.0, 1.0))
    v = w_pos * d + w_rot * perp
    nv = float(np.linalg.norm(v))
    v = v / nv if nv > 1e-6 else d
    p = np.array([-v[1], v[0]])
    # 接触点在 T 背侧 (相对推动方向); agent 目标越过接触点以维持持续推力
    contact = c - phi["R"] * v + phi["off"] * p
    a = contact + phi["g"] * v
    return np.clip(a, 0.0, 512.0)


def sample_phi(rng):
    return dict(R=float(rng.uniform(35, 100)),
                off=float(rng.uniform(-55, 55)),
                g=float(rng.uniform(10, 90)),
                rot=float(rng.uniform(-1.0, 1.0)))


def rhc_plan(u, state, rng, K=24, H=10, lam=2.0):
    """仿真内策略参数搜索: 每个候选是一条会随 T 位姿变化的推控律。"""
    cur_err = pose_error(u)
    best, best_phi = -1e9, None
    for _ in range(K):
        phi = sample_phi(rng)
        set_state(u, state)
        for _ in range(H):
            fast_step(u, policy_action(u, phi), u.n_sub)
        err = pose_error(u)
        cov = float(u._get_coverage())
        sc = (cur_err - err) + lam * cov
        if sc > best:
            best, best_phi = sc, phi
    set_state(u, state)
    return best_phi, best


def run(env, seed, mode, seed_phi=None, K=24, H=10, replan=6,
        hold_still=True, verbose=False):
    u = env.unwrapped
    u.n_sub = int(1 / (u.dt * u.control_hz))
    rng = np.random.default_rng(int(seed) + 7717)
    obs, info = env.reset(seed=seed)
    phi = seed_phi or dict(R=62.0, off=0.0, g=45.0, rot=0.5)
    hold, max_hold = 0, 0
    max_cov, cov = 0.0, 0.0
    official = success = False
    a = np.asarray(obs["agent_pos"], np.float64)
    traj = []
    for t in range(MAX_STEPS):
        if hold_still and hold > 0 and cov >= COV_TH:
            a = np.asarray(obs["agent_pos"], np.float64)
        elif mode == "RHC" and t % replan == 0:
            st = get_state(u)
            phi, _ = rhc_plan(u, st, rng, K=K, H=H)
            a = policy_action(u, phi)
        else:
            a = policy_action(u, phi)
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        traj.append(round(cov, 4))
        if verbose and t % 40 == 0:
            print(f"    t={t:3d} cov={cov:.3f} max={max_cov:.3f} "
                  f"block=({u.block.position.x:.0f},{u.block.position.y:.0f},"
                  f"{u.block.angle:.2f})", flush=True)
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    return dict(seed=seed, success=bool(success), steps=t + 1,
                max_coverage=round(max_cov, 4), final_coverage=round(cov, 4),
                max_hold=max_hold, official_success=bool(official),
                cov_curve=traj)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["FOLLOW", "RHC"], default="FOLLOW")
    ap.add_argument("--seeds", nargs="*", type=int, default=TRAIN_SEEDS[:5])
    ap.add_argument("--K", type=int, default=24)
    ap.add_argument("--H", type=int, default=10)
    ap.add_argument("--replan", type=int, default=6)
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--label", default="probe")
    ap.add_argument("--out", default=os.path.join(PDIR, "control_probe.json"))
    args = ap.parse_args()
    t0 = time.time()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    rows = []
    for s in args.seeds:
        r = run(env, s, args.mode, K=args.K, H=args.H, replan=args.replan,
                verbose=args.verbose)
        rows.append(r)
        print(f"  [{args.label}/{args.mode}] seed={s} "
              f"{'OK ' if r['success'] else '-- '} steps={r['steps']:3d} "
              f"maxcov={r['max_coverage']:.3f} hold={r['max_hold']} "
              f"off={r['official_success']}", flush=True)
    env.close()
    ns = sum(x["success"] for x in rows)
    mmc = float(np.mean([x["max_coverage"] for x in rows]))
    print(f"=== {args.mode}: {ns}/{len(rows)} mean_max_cov={mmc:.4f} "
          f"elapsed={time.time()-t0:.0f}s ===", flush=True)
    with open(args.out, "w") as f:
        json.dump(dict(kind="exploratory_control_probe", args=vars(args),
                       n_success=ns, success_rate=ns / len(rows),
                       mean_max_coverage=round(mmc, 4),
                       elapsed_sec=time.time() - t0, rows=rows), f, indent=2)


if __name__ == "__main__":
    main()
