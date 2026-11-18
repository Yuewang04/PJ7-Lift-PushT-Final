"""v3 诊断探针: 验证「单目表观尺度线索」能否在线估计目标高度 (VGE-D)。

动机
----
v2 的 VGE-3D 把目标点锁在静态水平面 z=Z_PLANE (首帧射线-平面求交),
并只在首帧锁定 xy。这在「接近/抓取」阶段准, 但 cube 被抬起后目标高度
真实变化了 ~0.2 m, 而估计值不变 —— 报告里已把它列为已知局限。

v3 想法 (原创): 针孔相机下平面目标的像素面积 a ∝ 1/t^2 (t 为沿射线的深度参数),
因此 t_t = t0 * sqrt(a0 / a_t) 可以在线恢复目标的深度, 进而恢复其 3D 位置。
全程只用 RGB + 本体状态 + 静态相机标定, 不读取 cube_pos / gripper_to_cube_pos。

本探针同时做三件事:
  1) 在 oracle 轨迹上量化三种估计器相对真值 cube_pos 的误差 (真值只用于分析):
       static  = v2 首帧静态平面 (xy 锁定, z=Z_PLANE)
       dyn_z   = xy 锁定, z 由面积比恢复 (Lift 垂直抬升先验)
       dyn_ray = 当前帧质心射线 + 面积比恢复 (完全动态, 不依赖 xy 不变假设)
  2) 记录表观面积与真实抬升量的关系 / 分割检测率。
  3) 比较训练示范初态 (seed 5000..) 与固定测试初态 (seed 9000..) 的 cube xy 分布,
     判断失败是否可能来自初态分布偏移。
"""
import os
import sys
import json
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (make_env, set_seed, get_image, segment_cube, CAM_SIZE, CAM_F,
                    CAM_POS, CAM_R, Z_PLANE, backproject_cube, cube_lift,
                    is_success, MAX_STEPS, EVAL_DIR, DEMO_SEED0, TEST_SEEDS)
from importlib.machinery import SourceFileLoader

_collect = SourceFileLoader(
    "collect", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "01_collect_demos.py")).load_module()


def ray_dir(u, v):
    """像素 (u,v) -> 世界坐标射线方向 (未归一化, 第 3 分量对应相机 -z)。"""
    d_cam = np.array([(u - CAM_SIZE / 2.0) / CAM_F,
                      -(v - CAM_SIZE / 2.0) / CAM_F, -1.0])
    return CAM_R @ d_cam


def record_traj(env, seed, horizon=90):
    """跑一条 oracle 轨迹, 记录逐帧图像/真值/本体状态。真值仅用于离线分析。"""
    set_seed(env, seed)
    obs = env.reset()
    cube0 = np.asarray(obs["cube_pos"], dtype=np.float64).copy()
    pol = _collect.ScriptedLift(verbose=False)
    pol.reset(cube0)
    rec = []
    hold = 0
    for t in range(horizon):
        im = get_image(obs)
        s = segment_cube(im)
        rec.append(dict(
            t=t,
            seg=(np.array(s, dtype=np.float64) if s is not None else None),
            cube=np.asarray(obs["cube_pos"], dtype=np.float64).copy(),
            eef=np.asarray(obs["robot0_eef_pos"], dtype=np.float64).copy(),
            lift=float(cube_lift(obs, cube0[2])),
        ))
        a = pol.act(obs)
        obs, _, _, _ = env.step(a)
        ok, hold = is_success(obs, cube0[2], hold)
        if ok:
            break
    return rec


def estimate_series(rec):
    """对一条轨迹给出三种目标点估计序列, 以及与真值的逐帧误差。"""
    head = [r["seg"] for r in rec[:6] if r["seg"] is not None]
    if not head:
        return None
    a0 = float(np.median([s[2] for s in head]))
    u0 = float(np.median([s[0] for s in head]))
    v0 = float(np.median([s[1] for s in head]))
    p0 = backproject_cube(u0, v0)
    d0 = ray_dir(u0, v0)
    t0 = (Z_PLANE - CAM_POS[2]) / d0[2]

    areas = []
    last = p0.copy()
    rows = []
    for r in rec:
        s = r["seg"]
        if s is None:
            p_st, p_dz, p_ray = p0.copy(), last.copy(), last.copy()
            detected = False
        else:
            u, v, a = float(s[0]), float(s[1]), float(s[2])
            areas.append(a)
            # 3 帧滑动中位数抑制遮挡/反光造成的面积尖峰
            aa = float(np.median(areas[-3:]))
            ratio = float(np.sqrt(max(a0, 1.0) / max(aa, 1.0)))
            tt = t0 * ratio
            p_st = p0.copy()
            p_dz = np.array([p0[0], p0[1], CAM_POS[2] + tt * d0[2]])
            p_ray = CAM_POS + tt * ray_dir(u, v)
            last = p_dz.copy()
            detected = True
        gt = r["cube"]
        rows.append(dict(
            t=r["t"], lift=r["lift"], detected=detected,
            err_static=float(np.linalg.norm(p_st - gt)),
            err_dyn_z=float(np.linalg.norm(p_dz - gt)),
            err_dyn_ray=float(np.linalg.norm(p_ray - gt)),
            z_gt=float(gt[2]), z_dyn=float(p_dz[2]), z_static=float(p_st[2]),
            area=float(s[2]) if s is not None else None,
        ))
    return dict(a0=a0, p0=p0.tolist(), t0=float(t0), rows=rows)


def initial_state_stats(env, seeds):
    xs = []
    for s in seeds:
        set_seed(env, s)
        obs = env.reset()
        c = np.asarray(obs["cube_pos"], dtype=np.float64)
        xs.append(c[:2])
    X = np.asarray(xs)
    return dict(n=len(X),
                mean=X.mean(0).round(4).tolist(),
                std=X.std(0).round(4).tolist(),
                min=X.min(0).round(4).tolist(),
                max=X.max(0).round(4).tolist(),
                raw=X.round(4).tolist())


def main():
    os.makedirs(EVAL_DIR, exist_ok=True)
    env = make_env()

    train_seeds = list(range(DEMO_SEED0, DEMO_SEED0 + 60))
    test_seeds = list(TEST_SEEDS)
    print("[probe] initial state distribution ...", flush=True)
    dist = dict(train=initial_state_stats(env, train_seeds),
                test=initial_state_stats(env, test_seeds))

    probe_seeds = list(range(5000, 5008)) + list(range(9000, 9008))
    all_rows = []
    per_traj = []
    for s in probe_seeds:
        rec = record_traj(env, s)
        est = estimate_series(rec)
        if est is None:
            print(f"  seed={s} first-frame detection FAILED, skip", flush=True)
            continue
        rows = est["rows"]
        for r in rows:
            r["seed"] = s
        all_rows.extend(rows)
        per_traj.append(dict(seed=s, frames=len(rows), a0=est["a0"],
                             p0=est["p0"],
                             detect_rate=float(np.mean([r["detected"] for r in rows]))))
        print(f"  seed={s} frames={len(rows)} a0={est['a0']:.1f} "
              f"max_lift={max(r['lift'] for r in rows):+.3f} "
              f"detect={per_traj[-1]['detect_rate']:.2f}", flush=True)

    R = {k: np.asarray([r[k] for r in all_rows], dtype=np.float64)
         for k in ["lift", "err_static", "err_dyn_z", "err_dyn_ray", "z_gt", "z_dyn", "z_static"]}
    lift_mask = R["lift"] > 0.05
    det = np.asarray([r["detected"] for r in all_rows])

    def mae(key, mask=None):
        v = R[key] if mask is None else R[key][mask]
        return round(float(v.mean()), 5)

    areas = np.asarray([r["area"] for r in all_rows if r["area"] is not None])
    lifts = np.asarray([r["lift"] for r in all_rows if r["area"] is not None])
    corr_area_lift = round(float(np.corrcoef(areas, lifts)[0, 1]), 4) if len(areas) > 3 else None

    out = dict(
        n_trajectories=len(per_traj), n_frames=len(all_rows),
        detect_rate=round(float(det.mean()), 4),
        lift_phase_frames=int(lift_mask.sum()),
        mae_all=dict(static=mae("err_static"), dyn_z=mae("err_dyn_z"), dyn_ray=mae("err_dyn_ray")),
        mae_lift_phase=dict(static=mae("err_static", lift_mask),
                            dyn_z=mae("err_dyn_z", lift_mask),
                            dyn_ray=mae("err_dyn_ray", lift_mask)),
        mae_approach_phase=dict(static=mae("err_static", ~lift_mask),
                                dyn_z=mae("err_dyn_z", ~lift_mask),
                                dyn_ray=mae("err_dyn_ray", ~lift_mask)),
        z_bias_lift_phase=dict(
            static=round(float((R["z_static"] - R["z_gt"])[lift_mask].mean()), 5),
            dyn_z=round(float((R["z_dyn"] - R["z_gt"])[lift_mask].mean()), 5)),
        corr_area_vs_lift=corr_area_lift,
        initial_state_distribution={k: {kk: vv for kk, vv in v.items() if kk != "raw"}
                                    for k, v in dist.items()},
        per_traj=per_traj,
        note=("真值 cube_pos 只用于本离线误差分析, 不进入任何策略输入。"
              "dyn_z 只用首帧锁定的 xy + 逐帧面积比恢复 z; dyn_ray 完全动态。" ),
    )
    with open(os.path.join(EVAL_DIR, "vge_dyn_probe.json"), "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    with open(os.path.join(EVAL_DIR, "vge_dyn_probe_rows.json"), "w") as f:
        json.dump(all_rows, f, indent=2, ensure_ascii=False)
    print("=== VGE-D PROBE ===", json.dumps(
        {k: out[k] for k in ["n_trajectories", "n_frames", "detect_rate",
                             "lift_phase_frames", "mae_all", "mae_lift_phase",
                             "mae_approach_phase", "z_bias_lift_phase",
                             "corr_area_vs_lift"]}, indent=2), flush=True)
    print("=== INIT DIST ===", json.dumps(out["initial_state_distribution"], indent=2), flush=True)
    env.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
