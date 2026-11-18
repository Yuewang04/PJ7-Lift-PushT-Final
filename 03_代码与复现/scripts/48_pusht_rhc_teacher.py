"""推 T 正式教师 v3.7: 绕行 + 跟随式推控 + 仿真内策略参数搜索。

与 41_pusht_mpc_teacher.py 的本质区别
------------------------------------
41: 候选 = 一个**静态 agent 坐标**, 重复执行 H=24 步; agent 到位即停,
    T 只被"戳"一下。且没有绕行阶段, 从远处直线过去会把 T 撞歪。
48: 候选 = 一条**参数化推控律** phi, 每步依据 T 实时位姿重算 agent 目标:
      (a) 绕行阶段: agent 沿 T 外围圆弧逐角度逼近"背侧接触点", 不穿过 T;
      (b) 推控阶段: agent 目标 = 接触点 + 推动量, 随 T 移动持续维持接触;
    仿真副本里对每个 phi rollout H 步, 用位姿误差改进 + coverage 打分,
    滚动重规划 (policy-in-the-loop MPC)。

教师只在仿真内部读 block 真值位姿, 明确标记为**不可部署**;
可部署学生见 49_pusht_pose_student.py (只读 RGB + agent_pos)。

主口径与 13_pusht_eval.py / v3.6 完全一致: reward>=0.90 连续 5 步, 300 步,
测试初态 10000..10019。所有超参只在训练初态 5000..5009 上选择。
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
TEST_SEEDS = list(range(10000, 10020))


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


ANGLE_W = 1.2


def pose_error(u, angle_w=None):
    """规划用 shaping。

    重要(实测): gym-pusht 的 _get_coverage() 峰值角度并不等于名义 goal_pose
    的 pi/4 (get_goal_pose_body / pymunk_to_shapely 的 legacy 坐标变换所致)。
    因此默认 angle_w=0: 只用位置 shaping, 角度完全交给环境自身的 coverage,
    避免手写角度目标把 T 推离真实高 coverage 区域。
    """
    w = ANGLE_W if angle_w is None else angle_w
    c = np.array([u.block.position.x, u.block.position.y])
    th = float(u.block.angle)
    return (np.linalg.norm(GOAL - c) / 256.0
            + w * abs(wrap(GOAL_TH - th)) / np.pi)


def policy_action(u, phi):
    """跟随式推控律 + 圆弧绕行阶段。u 可以是真实 env, 也可以是仿真副本。"""
    c = np.array([u.block.position.x, u.block.position.y])
    th = float(u.block.angle)
    ag = np.array([u.agent.position.x, u.agent.position.y])
    d = GOAL - c
    n = float(np.linalg.norm(d))
    d = d / n if n > 1e-6 else np.array([1.0, 0.0])
    perp = np.array([-d[1], d[0]])
    e = wrap(GOAL_TH - th)
    w_pos = float(np.clip(n / 140.0, 0.15, 1.0))
    w_rot = phi["rot"] * np.sign(e) * float(np.clip(abs(e) / 1.2, 0.0, 1.0))
    v = w_pos * d + w_rot * perp
    nv = float(np.linalg.norm(v))
    v = v / nv if nv > 1e-6 else d
    p = np.array([-v[1], v[0]])
    contact = c - phi["R"] * v + phi["off"] * p
    # (a) 绕行: agent 离背侧接触点太远, 沿 T 外围圆弧逐角度逼近, 避免穿过 T
    if np.linalg.norm(ag - contact) > phi["D"]:
        a_ang = np.arctan2(ag[1] - c[1], ag[0] - c[0])
        t_ang = np.arctan2(contact[1] - c[1], contact[0] - c[0])
        step = float(np.clip(wrap(t_ang - a_ang),
                             -phi["step_ang"], phi["step_ang"]))
        a = c + phi["R_out"] * np.array([np.cos(a_ang + step),
                                         np.sin(a_ang + step)])
        return np.clip(a, 0.0, 512.0), "orbit"
    # (b) 推控: agent 目标越过接触点, 随 T 移动持续施力
    return np.clip(contact + phi["g"] * v, 0.0, 512.0), "push"


def sample_phi(rng, wide=False):
    if wide:
        return dict(R=float(rng.uniform(30, 110)),
                    off=float(rng.uniform(-60, 60)),
                    g=float(rng.uniform(5, 100)),
                    rot=float(rng.uniform(-1.2, 1.2)),
                    D=float(rng.uniform(30, 140)),
                    R_out=float(rng.uniform(65, 150)),
                    step_ang=float(rng.uniform(0.2, 1.2)))
    return dict(R=float(rng.uniform(40, 95)),
                off=float(rng.uniform(-50, 50)),
                g=float(rng.uniform(15, 85)),
                rot=float(rng.uniform(-1.0, 1.0)),
                D=float(rng.uniform(45, 120)),
                R_out=float(rng.uniform(70, 135)),
                step_ang=float(rng.uniform(0.3, 1.0)))


def rhc_plan(u, state, rng, K=24, H=16, lam=2.0, wide=False, elite=3,
             maxcov_w=3.0):
    """仿真内策略参数搜索: 每个候选是一条会随 T 位姿变化的推控律。

    评分同时考虑 rollout 期间的**最大** coverage: T 常在中途经过高 coverage
    又被推走, 只看终态会把这类有用的动作误判为差; 而闭环的 detach/保持阶段
    恰好可以在中途把 T 稳住。
    """
    cur_err = pose_error(u)
    scored = []
    for _ in range(K):
        phi = sample_phi(rng, wide=wide)
        set_state(u, state)
        peak = 0.0
        for h in range(H):
            a, _ = policy_action(u, phi)
            fast_step(u, a, u.n_sub)
            if h % 4 == 3 or h == H - 1:
                peak = max(peak, float(u._get_coverage()))
        err = pose_error(u)
        cov = float(u._get_coverage())
        scored.append(((cur_err - err) + lam * cov + maxcov_w * peak, phi))
    set_state(u, state)
    scored.sort(key=lambda x: -x[0])
    # 精英均值: 降低单条 rollout 的偶然性, 比直接取 argmax 稳定
    top = scored[:max(1, elite)]
    best_phi = {k: float(np.mean([p[1][k] for p in top])) for k in top[0][1]}
    return best_phi, scored[0][0]


def run(env, seed, K=24, H=16, replan=6, lam=2.0, wide=False, elite=3,
        hold_still=True, verbose=False, record=False,
        detach=True, detach_trigger=0.86, sticky=40, detach_gain=220.0,
        maxcov_w=3.0):
    """detach: 软着陆/脱离保持阶段。

    gym-pusht 在 coverage>0.95 时立刻 terminated, 而课程主口径要求
    reward>=0.90 (即 coverage>=0.855) 连续 5 步 —— 推得过准反而只算 1 步。
    因此 coverage 一进入窄带就让 agent 沿远离 T 的方向脱离接触, 靠阻尼稳住 T,
    而不是继续推动。主口径本身不做任何放宽。
    """
    u = env.unwrapped
    u.n_sub = int(1 / (u.dt * u.control_hz))
    rng = np.random.default_rng(int(seed) + 7717)
    obs, info = env.reset(seed=seed)
    phi = dict(R=62.0, off=0.0, g=45.0, rot=0.5, D=80.0,
               R_out=100.0, step_ang=0.6)
    hold, max_hold = 0, 0
    max_cov, cov = 0.0, 0.0
    official = success = False
    detach_mode, detach_left = False, 0
    a = np.asarray(obs["agent_pos"], np.float64)
    traj, phases, rec = [], [], []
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
        elif hold_still and hold > 0 and cov >= COV_TH:
            a = np.asarray(obs["agent_pos"], np.float64)
            phase = "hold"
        else:
            detach_mode = False
            if t % replan == 0:
                st = get_state(u)
                phi, _ = rhc_plan(u, st, rng, K=K, H=H, lam=lam,
                                  wide=wide, elite=elite, maxcov_w=maxcov_w)
            a, phase = policy_action(u, phi)
        if record:
            rec.append(dict(t=t,
                            block=[round(u.block.position.x, 2),
                                   round(u.block.position.y, 2),
                                   round(float(u.block.angle), 4)],
                            agent=[round(u.agent.position.x, 2),
                                   round(u.agent.position.y, 2)],
                            action=[round(float(x), 2) for x in a],
                            phi={k: round(v, 3) for k, v in phi.items()},
                            phase=phase))
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        traj.append(round(cov, 4))
        phases.append(phase)
        if verbose and t % 40 == 0:
            print(f"    t={t:3d} {phase:5s} cov={cov:.3f} max={max_cov:.3f} "
                  f"block=({u.block.position.x:.0f},{u.block.position.y:.0f},"
                  f"{u.block.angle:.2f})", flush=True)
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    out = dict(seed=seed, success=bool(success), steps=t + 1,
               max_coverage=round(max_cov, 4), final_coverage=round(cov, 4),
               max_hold=max_hold, official_success=bool(official),
               n_orbit=int(sum(1 for x in phases if x == "orbit")),
               n_push=int(sum(1 for x in phases if x == "push")),
               n_detach=int(sum(1 for x in phases if x == "detach")),
               cov_curve=traj)
    if record:
        out["trace"] = rec
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=TRAIN_SEEDS)
    ap.add_argument("--K", type=int, default=24)
    ap.add_argument("--H", type=int, default=16)
    ap.add_argument("--replan", type=int, default=6)
    ap.add_argument("--lam", type=float, default=2.0)
    ap.add_argument("--angle-weight", type=float, default=1.2)
    ap.add_argument("--maxcov-weight", type=float, default=3.0)
    ap.add_argument("--elite", type=int, default=3)
    ap.add_argument("--wide", action="store_true")
    ap.add_argument("--no-hold-still", action="store_true")
    ap.add_argument("--no-detach", action="store_true")
    ap.add_argument("--detach-trigger", type=float, default=0.86)
    ap.add_argument("--sticky", type=int, default=40)
    ap.add_argument("--detach-gain", type=float, default=220.0)
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--kind", default="exploratory")
    ap.add_argument("--label", default="rhc_teacher")
    ap.add_argument("--out", default=os.path.join(PDIR, "rhc_teacher_tune.json"))
    args = ap.parse_args()
    global ANGLE_W
    ANGLE_W = args.angle_weight
    t0 = time.time()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    rows = []
    for s in args.seeds:
        r = run(env, s, K=args.K, H=args.H, replan=args.replan, lam=args.lam,
                wide=args.wide, elite=args.elite,
                hold_still=not args.no_hold_still,
                detach=not args.no_detach,
                detach_trigger=args.detach_trigger,
                sticky=args.sticky, detach_gain=args.detach_gain,
                maxcov_w=args.maxcov_weight,
                verbose=args.verbose, record=args.record)
        rows.append(r)
        print(f"  [{args.label}] seed={s} {'OK ' if r['success'] else '-- '} "
              f"steps={r['steps']:3d} maxcov={r['max_coverage']:.3f} "
              f"hold={r['max_hold']} orbit={r['n_orbit']} push={r['n_push']} "
              f"off={r['official_success']}", flush=True)
    env.close()
    ns = sum(x["success"] for x in rows)
    noff = sum(x["official_success"] for x in rows)
    mmc = float(np.mean([x["max_coverage"] for x in rows]))
    print(f"=== RHC teacher: {ns}/{len(rows)} = {ns/len(rows):.2f} "
          f"official={noff}/{len(rows)} mean_max_cov={mmc:.4f} "
          f"elapsed={time.time()-t0:.0f}s ===", flush=True)
    with open(args.out, "w") as f:
        json.dump(dict(kind=args.kind, args=vars(args), n_success=ns,
                       success_rate=ns / len(rows), n_official=noff,
                       mean_max_coverage=round(mmc, 4),
                       elapsed_sec=time.time() - t0, rows=rows), f, indent=2)


if __name__ == "__main__":
    main()
