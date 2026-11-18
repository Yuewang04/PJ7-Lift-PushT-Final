"""v3 标定探针: VGE-Cal (尺度感知的绝对单目定位)。

问题
----
v2 的 VGE-3D 用 Z_PLANE=0.915 做射线-平面求交, 这个值是按「首帧 xy 误差最小」
扫出来的, 从未校准 z。vis3d_meta.json 显示其特征相对特权向量有
x +3.95cm / z +6.02cm 的系统偏置, z 维 MAE 8.27cm。策略在带偏的坐标里闭环,
这是 15/20 失败、末端跑偏到 0.9m 外的更合理归因。

方法 (原创 VGE-Cal)
------------------
针孔相机下, 平面目标的像素面积 a 与相机深度 t 满足 a = f^2 * A_eff / t^2,
其中 A_eff 是目标在视线方向的等效投影面积 —— 由目标物理尺寸与相机视角决定,
是**静态传感器/场景常量**, 不含任何物体状态。于是:
    t_abs = f * sqrt(A_eff / a)           (首帧绝对深度定标)
    p0    = CAM_POS + t_abs * d(u0,v0)    (首帧 3D 目标点, xy 与 z 同时定标)
之后逐帧用面积比跟踪抬升 (Lift 垂直抬升, xy 锁定):
    z_t   = CAM_POS[2] + t_abs * sqrt(a0/a_t) * d0[2]
    p_t   = [p0.x, p0.y, z_t]
策略输入 feat = p_t - eef_pos, 全程不读取 cube_pos / gripper_to_cube_pos。

合规性
------
A_eff 只用**训练示范 seed 5000..5019** 的首帧标定, 固定测试 seed 9000..9019
完全不参与标定; 测试集只用于报告误差。同时给出由环境几何解析推导的 A_eff
作为对照, 证明标定值不是靠测试真值凑出来的。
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
                    EVAL_DIR, TEST_SEEDS, DEMO_SEED0)
from importlib.machinery import SourceFileLoader

_dyn = SourceFileLoader("vge_dyn_probe", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "17_vge_dyn_probe.py")).load_module()
ray_dir = _dyn.ray_dir
record_traj = _dyn.record_traj

TRAIN_CAL_SEEDS = list(range(DEMO_SEED0, DEMO_SEED0 + 20))
TEST_EVAL_SEEDS = list(TEST_SEEDS)
A_GRID = np.linspace(0.0015, 0.0055, 81)


def cube_size_from_model(env):
    """从环境静态几何读取 cube 物理尺寸 (场景常量, 非物体状态)。"""
    m = env.sim.model
    for nm in ("cube_g0", "cube", "cube_g0_vis"):
        try:
            gid = m.geom_name2id(nm)
            hs = np.asarray(m.geom_size[gid], dtype=np.float64)
            return float(2.0 * hs[0]), hs.tolist()
        except Exception:
            continue
    print("  [warn] cube geom not found, use fallback 0.05", flush=True)
    return 0.05, [0.025, 0.025, 0.025]


def analytic_A(size, d0):
    """由 cube 六面中朝向相机的三个面的投影面积和, 解析得到等效面积。"""
    w = np.asarray(d0, dtype=np.float64)
    w = w / np.linalg.norm(w)          # 相机 -> 目标
    v = -w                             # 目标 -> 相机
    # 轴对齐立方体: 每个轴向只取朝向相机的那个面
    proj = abs(v[0]) + abs(v[1]) + abs(v[2])
    return size * size * proj


def first_frame(env, seed):
    set_seed(env, seed)
    obs = env.reset()
    c = np.asarray(obs["cube_pos"], dtype=np.float64).copy()
    s = segment_cube(get_image(obs))
    if s is None:
        return None
    u, v, a = float(s[0]), float(s[1]), float(s[2])
    d = ray_dir(u, v)
    t_static = (Z_PLANE - CAM_POS[2]) / d[2]
    p_static = CAM_POS + t_static * d
    return dict(seed=seed, cube=c, u=u, v=v, a=a, d=d,
                t_static=float(t_static), p_static=p_static)


def z_for_A(ff, A):
    t_abs = CAM_F * np.sqrt(A / ff["a"])
    return CAM_POS[2] + t_abs * ff["d"][2], t_abs


def main():
    os.makedirs(EVAL_DIR, exist_ok=True)
    env = make_env()
    size, half = cube_size_from_model(env)

    train = [first_frame(env, s) for s in TRAIN_CAL_SEEDS]
    test = [first_frame(env, s) for s in TEST_EVAL_SEEDS]
    train = [x for x in train if x is not None]
    test = [x for x in test if x is not None]

    # --- 仅用训练初态标定 A_eff ---
    grid_err = []
    for A in A_GRID:
        e = np.mean([abs(z_for_A(f, A)[0] - f["cube"][2]) for f in train])
        grid_err.append(e)
    best_A = float(A_GRID[int(np.argmin(grid_err))])

    # --- 解析对照值 (同样只在训练初态上取视角中位数) ---
    d_ref = np.median(np.stack([f["d"] for f in train]), axis=0)
    A_analytic = float(analytic_A(size, d_ref))

    # --- 只用训练初态拟合 3 维常量外参/分割质心偏置 (相机标定标准做法) ---
    b = np.mean(np.stack([
        f["cube"] - (CAM_POS + z_for_A(f, best_A)[1] * f["d"]) for f in train
    ]), axis=0)
    print(f"  [calib] bias fitted on TRAIN only: {b.round(5).tolist()}", flush=True)

    def report(ffs, A, tag, bias=None):
        zs, ps, ps_b = [], [], []
        for f in ffs:
            z, t_abs = z_for_A(f, A)
            p = CAM_POS + t_abs * f["d"]
            zs.append(abs(z - f["cube"][2]))
            ps.append(float(np.linalg.norm(p - f["cube"])))
            ps_b.append(float(np.linalg.norm(p + (bias if bias is not None else 0.0)
                                             - f["cube"])))
        st_z = [abs(f["p_static"][2] - f["cube"][2]) for f in ffs]
        st_p = [float(np.linalg.norm(f["p_static"] - f["cube"])) for f in ffs]
        return dict(tag=tag, n=len(ffs), A=A,
                    mae_z=round(float(np.mean(zs)), 5),
                    mae_xyz=round(float(np.mean(ps)), 5),
                    mae_xyz_with_bias=round(float(np.mean(ps_b)), 5),
                    mae_z_static=round(float(np.mean(st_z)), 5),
                    mae_xyz_static=round(float(np.mean(st_p)), 5),
                    bias_z=round(float(np.mean([z_for_A(f, A)[0] - f["cube"][2]
                                                for f in ffs])), 5),
                    bias_applied=(None if bias is None else np.asarray(bias).round(5).tolist()))

    cal_train = report(train, best_A, "train_calib", b)
    cal_test = report(test, best_A, "test_holdout", b)
    cal_test_nobias = report(test, best_A, "test_holdout_no_bias")
    ana_test = report(test, A_analytic, "test_analytic_A")

    # --- 逐帧抬升跟踪验证 (train/test 各 4 条 oracle 轨迹) ---
    traj_stats = []
    for s in list(range(5000, 5004)) + list(range(9000, 9004)):
        rec = record_traj(env, s)
        head = [r["seg"] for r in rec[:6] if r["seg"] is not None]
        if not head:
            continue
        a0 = float(np.median([x[2] for x in head]))
        u0 = float(np.median([x[0] for x in head]))
        v0 = float(np.median([x[1] for x in head]))
        d0 = ray_dir(u0, v0)
        t_abs = CAM_F * np.sqrt(best_A / a0)
        t_static = (Z_PLANE - CAM_POS[2]) / d0[2]
        p0 = CAM_POS + t_abs * d0
        areas, err_cal, err_cal2, err_static, err_v2dyn = [], [], [], [], []
        for r in rec:
            seg = r["seg"]
            if seg is None:
                continue
            areas.append(float(seg[2]))
            aa = float(np.median(areas[-3:]))
            ratio = float(np.sqrt(max(a0, 1.0) / max(aa, 1.0)))
            p_cal = np.array([p0[0], p0[1], CAM_POS[2] + t_abs * ratio * d0[2]])
            p_st = backproject_cube(u0, v0)
            p_dyn = np.array([p_st[0], p_st[1],
                              CAM_POS[2] + t_static * ratio * d0[2]])
            gt = r["cube"]
            err_cal.append(float(np.linalg.norm(p_cal - gt)))
            err_cal2.append(float(np.linalg.norm(p_cal + b - gt)))
            err_static.append(float(np.linalg.norm(p_st - gt)))
            err_v2dyn.append(float(np.linalg.norm(p_dyn - gt)))
        traj_stats.append(dict(seed=s, frames=len(err_cal), a0=a0,
                               mae_cal=round(float(np.mean(err_cal)), 5),
                               mae_cal2=round(float(np.mean(err_cal2)), 5),
                               mae_static=round(float(np.mean(err_static)), 5),
                               mae_v2dyn=round(float(np.mean(err_v2dyn)), 5)))
        print(f"  traj seed={s} cal2={traj_stats[-1]['mae_cal2']:.4f} "
              f"cal={traj_stats[-1]['mae_cal']:.4f} "
              f"static={traj_stats[-1]['mae_static']:.4f} "
              f"v2dyn={traj_stats[-1]['mae_v2dyn']:.4f}", flush=True)

    m = lambda k: round(float(np.mean([t[k] for t in traj_stats])), 5)
    out = dict(
        cube_size=size, cube_half_size=half,
        A_eff_calibrated_on_train=best_A,
        A_eff_analytic=A_analytic,
        bias_vector_fitted_on_train=b.round(6).tolist(),
        cam_f=float(CAM_F), z_plane_v2=Z_PLANE,
        train_grid_best_err_z=round(float(min(grid_err)), 5),
        reports=[cal_train, cal_test, cal_test_nobias, ana_test],
        trajectory_tracking=dict(
            n_trajectories=len(traj_stats),
            mean_mae_cal2=m("mae_cal2"),
            mean_mae_cal=m("mae_cal"), mean_mae_static=m("mae_static"),
            mean_mae_v2dyn=m("mae_v2dyn"), per_traj=traj_stats),
        note=("A_eff 只用训练 seed 5000..5019 的首帧标定; 测试 seed 9000..9019 仅用于报告。"
              "cube 物理尺寸与相机内外参为静态场景/传感器常量, 不含物体状态。"),
    )
    with open(os.path.join(EVAL_DIR, "vge_cal_probe.json"), "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    tt = out["trajectory_tracking"]
    print("=== VGE-Cal PROBE (summary) ===", json.dumps(dict(
        cube_size=out["cube_size"], A_eff_cal=out["A_eff_calibrated_on_train"],
        A_eff_analytic=out["A_eff_analytic"], bias=out["bias_vector_fitted_on_train"],
        reports=[{k: r[k] for k in ["tag", "mae_z", "mae_xyz", "mae_xyz_with_bias",
                                    "mae_z_static", "mae_xyz_static", "bias_z"]}
                 for r in out["reports"]],
        tracking={k: tt[k] for k in ["n_trajectories", "mean_mae_cal2", "mean_mae_cal",
                                     "mean_mae_static", "mean_mae_v2dyn"]}),
        indent=2), flush=True)
    env.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
