"""拓展轴：双臂接力搬运（脚本控制器 demo，非学习策略）。

用 robosuite 官方 TwoArmHandover 环境（两个 Panda + hammer），
通过数据驱动校准的雅可比 + 位置伺服实现接力：
  臂0 接近 hammer -> 夹紧 -> 抬到交接位 -> 臂1 接近交接位 -> 夹紧 -> 臂0 松开 -> 臂1 搬到位。
动作语义由 _calib_jac 实测（每臂 cond≈1.23），不依赖控制器内部坐标约定。

这是老师"双臂接力搬运"方向的可行性 demo：展示接力全过程、统计成功率与步数，
不声称是学习得到的策略（权重/示范无关）。
"""
import os
import sys
import json
import time
import argparse

os.environ.setdefault("MUJOCO_GL", "egl")

import numpy as np
import robosuite as suite

sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/scripts")

# 每步世界位移 = J @ action[0:3]，由 _calib_jac 实测
J = {
    0: np.array([[0.0, -0.0109, 0.0], [0.0110, -0.0003, -0.0013], [-0.0010, -0.0001, 0.0113]]),
    1: np.array([[0.0, 0.0109, 0.0001], [-0.0110, 0.0003, 0.0014], [-0.0009, -0.0001, 0.0112]]),
}
PINV = {k: np.linalg.pinv(v) for k, v in J.items()}
HANDOVER_Y = 0.0
PLACE_Y = 0.30
GRIP_CLOSE = 1.0
GRIP_OPEN = -1.0


def make_env(seed=None):
    return suite.make(
        env_name="TwoArmHandover", robots=["Panda", "Panda"],
        has_renderer=False, has_offscreen_renderer=False,
        use_camera_obs=False, control_freq=20, horizon=500,
    )


def set_seed(env, seed):
    env.rng = np.random.default_rng(int(seed))
    pi = getattr(env, "placement_initializer", None)
    if pi is not None:
        pi.rng = env.rng
        for s in getattr(pi, "samplers", {}).values():
            s.rng = env.rng
    np.random.seed(int(seed))


def eef(obs, arm):
    return np.asarray(obs["robot%d_eef_pos" % arm], dtype=np.float64)


def grip(obs, arm):
    return float(np.sum(np.abs(np.asarray(obs["robot%d_gripper_qpos" % arm]))))


def set_action(a, arm, delta_world, gripper):
    a[arm * 7:arm * 7 + 3] = np.clip(PINV[arm] @ np.asarray(delta_world), -1, 1)
    a[arm * 7 + 3:arm * 7 + 6] = 0.0
    a[arm * 7 + 6] = gripper


def servo(env, obs, arm, target, gripper, max_steps=120, tol=0.012):
    """把 arm 的 eef 伺服到 target(世界坐标), 返回 (obs, steps, reached)。"""
    steps = 0
    for _ in range(max_steps):
        cur = eef(obs, arm)
        err = np.asarray(target) - cur
        if np.linalg.norm(err) < tol:
            break
        a = np.zeros(14)
        set_action(a, arm, np.clip(err, -0.03, 0.03), gripper)
        obs = env.step(a)[0]
        steps += 1
    return obs, steps, bool(np.linalg.norm(np.asarray(target) - eef(obs, arm)) < tol * 2)


def rollout(seed):
    env = make_env()
    set_seed(env, seed)
    obs = env.reset()
    hammer0 = np.asarray(obs["hammer_pos"]).copy()
    log = []
    total_steps = 0

    # 阶段1：臂0 接近 hammer（从上方接近，z 略高）
    tgt0 = hammer0 + np.array([0.0, -0.02, 0.03])
    obs, s, ok0 = servo(env, obs, 0, tgt0, GRIP_OPEN, max_steps=150)
    total_steps += s; log.append(("approach0", ok0, s))
    # 阶段2：臂0 下降到 hammer 高度并夹紧
    obs, s, okd = servo(env, obs, 0, hammer0 + np.array([0, 0, 0.005]), GRIP_OPEN, max_steps=60)
    total_steps += s; log.append(("descend0", okd, s))
    a = np.zeros(14); set_action(a, 0, [0, 0, 0], GRIP_CLOSE)
    for _ in range(12):
        obs = env.step(a)[0]
    total_steps += 12
    grabbed0 = grip(obs, 0) < 0.07
    log.append(("grasp0", grabbed0, 12))

    # 阶段3：臂0 抬起并搬到交接位
    tgt_hand = np.array([hammer0[0], HANDOVER_Y, hammer0[2] + 0.06])
    obs, s, okh = servo(env, obs, 0, tgt_hand, GRIP_CLOSE, max_steps=200)
    total_steps += s; log.append(("to_handover", okh, s))

    # 阶段4：臂1 接近——用实时 handle_xpos 精确追踪（hammer 已被臂0 搬动）
    handle_now = np.asarray(obs["handle_xpos"])
    obs, s, ok1 = servo(env, obs, 1, handle_now + np.array([0, 0.03, 0.02]), GRIP_OPEN, max_steps=150)
    total_steps += s; log.append(("approach1", ok1, s))
    handle_now = np.asarray(obs["handle_xpos"])
    obs, s, okd1 = servo(env, obs, 1, handle_now, GRIP_OPEN, max_steps=60)
    total_steps += s; log.append(("descend1", okd1, s))
    a = np.zeros(14); set_action(a, 1, [0, 0, 0], GRIP_CLOSE)
    for _ in range(12):
        obs = env.step(a)[0]
    total_steps += 12
    grabbed1 = grip(obs, 1) < 0.07
    log.append(("grasp1", grabbed1, 12))

    # 阶段5：臂0 松开
    a = np.zeros(14); set_action(a, 0, [0, 0, 0], GRIP_OPEN)
    for _ in range(12):
        obs = env.step(a)[0]
    total_steps += 12
    released0 = grip(obs, 0) > 0.05
    log.append(("release0", released0, 12))

    # 阶段6：臂1 把 hammer 抬起（原生交接判据要求 hammer 高于桌面阈值）
    tgt_place = np.array([hammer0[0], HANDOVER_Y, hammer0[2] + 0.10])
    obs, s, okp = servo(env, obs, 1, tgt_place, GRIP_CLOSE, max_steps=200)
    total_steps += s; log.append(("lift1", okp, s))
    hammer_final = np.asarray(obs["hammer_pos"]).copy()

    # 用环境原生成功判据：臂1 抓 handle + 臂0 松开 + hammer 高于桌面阈值
    native = bool(env._check_success())
    ti = env._get_task_info()
    print("DIAG seed=%d a0=%s a1_handle=%s hammer_h=%.3f thr=%.2f g0=%.3f g1=%.3f g1_to_handle=%s" % (
        seed, ti[0], ti[1], ti[2]-ti[3], env.height_threshold, grip(obs,0), grip(obs,1),
        np.round(np.asarray(obs["gripper1_to_handle"]),3).tolist()), flush=True)
    log.append(("native_success", native, 0))

    success = bool(grabbed0 and grabbed1 and released0 and native)
    env.close()
    return dict(seed=seed, success=success, total_steps=total_steps,
                hammer0=np.round(hammer0, 4).tolist(),
                hammer_final=np.round(hammer_final, 4).tolist(),
                log=[dict(stage=k, ok=bool(v), steps=s) for k, v, s in log])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed0", type=int, default=60000)
    ap.add_argument("--n", type=int, default=10)
    args = ap.parse_args()
    t0 = time.time()
    rows = [rollout(s) for s in range(args.seed0, args.seed0 + args.n)]
    n_ok = sum(r["success"] for r in rows)
    out = dict(protocol="scripted two-arm handover demo (not learned policy)",
               env="TwoArmHandover", controller="calibrated OSC servo via measured Jacobian",
               n_ok=n_ok, n_total=len(rows), rate=round(n_ok / len(rows), 4),
               success_steps_mean=round(float(np.mean([r["total_steps"] for r in rows if r["success"]])), 1)
               if n_ok else None,
               elapsed_sec=round(time.time() - t0, 1), rows=rows)
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("HANDOVER_DONE %d/%d rate=%.3f out=%s" % (n_ok, len(rows), n_ok / len(rows), args.out), flush=True)


if __name__ == "__main__":
    main()
