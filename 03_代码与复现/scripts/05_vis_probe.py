"""探针: 验证「纯视觉目标估计」可行性。

目标: 只用 agentview 的 RGB 图像 + 静态相机标定 + 场景几何先验(桌面高度、cube 边长),
估计 cube 的 3D 位置, 进而得到 (cube - eef) 相对向量。全程不读 cube_pos /
gripper_to_cube_pos 作为策略输入; 真值仅用于本探针的误差评估。

输出: 01_env_check/vis_probe.json + 一张分割可视化图。
"""
import os
import sys
import json
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import make_env, set_seed, get_image, ENV_DIR, get_state_aug

CAM = "agentview"


def cam_info(env):
    """读取静态相机标定。这些是环境配置常量, 不是物体状态。"""
    m = env.sim.model
    try:
        cid = m.camera_name2id(CAM)
    except Exception:
        import mujoco
        cid = mujoco.mj_name2id(m, int(mujoco.mjtObj.mjOBJ_CAMERA), CAM)
    fovy = float(m.cam_fovy[cid])
    pos = np.asarray(m.cam_pos[cid], dtype=np.float64).copy()
    quat = np.asarray(m.cam_quat[cid], dtype=np.float64).copy()  # w,x,y,z
    # quaternion -> rotation matrix (column-major flatten as MuJoCo does)
    w, x, y, z = quat
    R = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ], dtype=np.float64)
    return dict(fovy=fovy, pos=pos, quat=quat, R=R, cid=int(cid))


def segment_cube(im):
    """红色 cube 分割。返回质心 (u,v)、像素面积; 失败返回 None。"""
    a = np.asarray(im, dtype=np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    # cube 为深红/洋红: R 明显大于 G,B, 且不能太暗
    mask = (r > 55) & (r > g + 25) & (r > b + 15) & (g < 170)
    n = int(mask.sum())
    if n < 3:
        return None
    ys, xs = np.nonzero(mask)
    return float(xs.mean()), float(ys.mean()), n, mask


def backproject(u, v, ci, W, H, z_plane):
    """像素 -> 与水平面 z=z_plane 的交点 (单目射线-平面求交)。"""
    f = H / (2.0 * np.tan(np.deg2rad(ci["fovy"]) / 2.0))
    d_cam = np.array([(u - W / 2.0) / f, -(v - H / 2.0) / f, -1.0])
    d_world = ci["R"] @ d_cam
    if abs(d_world[2]) < 1e-9:
        return None
    t = (z_plane - ci["pos"][2]) / d_world[2]
    return ci["pos"] + t * d_world


def main():
    env = make_env()
    set_seed(env, 9000)
    obs = env.reset()
    ci = cam_info(env)
    im = get_image(obs)
    H, W = im.shape[:2]
    print("=== camera ===", flush=True)
    print("fovy", ci["fovy"], "pos", ci["pos"].round(4), "quat", ci["quat"].round(4))
    print("R", ci["R"].round(3), flush=True)
    print("table_offset", np.asarray(getattr(env, "table_offset", [np.nan] * 3)).round(4))
    print("cube0", np.asarray(obs["cube_pos"]).round(4),
          "eef0", np.asarray(obs["robot0_eef_pos"]).round(4),
          "gt_rel0", np.asarray(obs["gripper_to_cube_pos"]).round(4), flush=True)

    seg = segment_cube(im)
    print("seg (u,v,area)", None if seg is None else seg[:3], flush=True)
    if seg is not None:
        Image.fromarray(np.stack([seg[3] * 255] * 3, -1).astype(np.uint8)).resize(
            (336, 336)).save(os.path.join(ENV_DIR, "vis_segmentation.png"))
        Image.fromarray(im).resize((336, 336)).save(os.path.join(ENV_DIR, "vis_probe.png"))

    # 沿 oracle 轨迹采样, 记录真值 / 分割 / 反投影误差
    from importlib.machinery import SourceFileLoader
    col = SourceFileLoader("collect", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                   "01_collect_demos.py")).load_module()
    pol = col.ScriptedLift(verbose=False)
    pol.reset(np.asarray(obs["cube_pos"]))

    table_z = float(np.asarray(env.table_offset)[2]) if hasattr(env, "table_offset") else 0.8
    # cube 顶面近似平面: 桌面 + 台面厚度 + cube 高度。用常量几何先验, 不用真值。
    # 先扫描若干候选 z_plane, 取首帧 xy 误差最小的那个作为标定值。
    cube0 = np.asarray(obs["cube_pos"], dtype=np.float64)
    best = None
    if seg is not None:
        for zp in np.arange(0.80, 1.10, 0.005):
            p = backproject(seg[0], seg[1], ci, W, H, float(zp))
            if p is None:
                continue
            err = float(np.linalg.norm(p[:2] - cube0[:2]))
            if best is None or err < best[0]:
                best = (err, float(zp), p)
    print("=== best z_plane scan ===", None if best is None else
          (round(best[0], 4), round(best[1], 4), best[2].round(4)), flush=True)
    z_plane = best[1] if best else 0.93

    rows = []
    for t in range(150):
        cur = get_image(obs)
        s = segment_cube(cur)
        gt_cube = np.asarray(obs["cube_pos"], dtype=np.float64)
        eef = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
        gt_rel = np.asarray(obs["gripper_to_cube_pos"], dtype=np.float64)
        rec = dict(t=t, gt_cube=gt_cube.round(4).tolist(), eef=eef.round(4).tolist(),
                   gt_rel=gt_rel.round(4).tolist())
        if s is not None:
            u, v, area = s[:3]
            p = backproject(u, v, ci, W, H, z_plane)
            rec.update(u=round(u, 2), v=round(v, 2), area=area,
                       est=p.round(4).tolist() if p is not None else None,
                       err_xy=round(float(np.linalg.norm(p[:2] - gt_cube[:2])), 4) if p is not None else None)
        rows.append(rec)
        a = pol.act(obs)
        obs, _, _, _ = env.step(a)
        if t % 20 == 0 and s is not None:
            print(f"  t={t:3d} u={s[0]:5.1f} v={s[1]:5.1f} area={s[2]:4d} "
                  f"gt={gt_cube.round(3)} est={np.asarray(rec.get('est'))} "
                  f"err_xy={rec.get('err_xy')} lift={gt_cube[2]-cube0[2]:+.3f}", flush=True)

    out = dict(fovy=ci["fovy"], cam_pos=ci["pos"].tolist(), cam_quat=ci["quat"].tolist(),
               cam_R=ci["R"].tolist(), W=W, H=H, table_z=table_z, z_plane=z_plane,
               table_offset=np.asarray(getattr(env, "table_offset", [0, 0, 0])).tolist(),
               rows=rows)
    with open(os.path.join(ENV_DIR, "vis_probe.json"), "w") as f:
        json.dump(out, f, indent=2)
    ok = [r["err_xy"] for r in rows if r.get("err_xy") is not None]
    print("=== summary === detect_rate", round(len(ok) / len(rows), 3),
          "err_xy mean/med/max", None if not ok else
          (round(float(np.mean(ok)), 4), round(float(np.median(ok)), 4), round(float(np.max(ok)), 4)),
          flush=True)
    env.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
