"""推T根因探针: (1) 训练示范图像 vs 测试环境渲染的域差异量化
(2) 仅从图像估计 T 位姿的可行性(与 info 真值比对, 真值仅用于诊断)

只读诊断; 不改动任何既有评测结果。
"""
import os
import sys
import json

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import cv2
import h5py
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SCALE = 512.0 / 96.0


def color_stats(im):
    """彩色像素比例 / 通道均值 / 绿色目标 / 蓝色 agent / 蓝灰 T 的像素数。"""
    r, g, b = im[..., 0].astype(int), im[..., 1].astype(int), im[..., 2].astype(int)
    chroma = np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b])
    return dict(
        chromatic_frac=round(float((chroma > 18).mean()), 4),
        mean_rgb=np.round(im.reshape(-1, 3).mean(0), 1).tolist(),
        std_rgb=np.round(im.reshape(-1, 3).std(0), 1).tolist(),
        green=int(((g > r + 25) & (g > b + 25)).sum()),
        blue_agent=int(((b > r + 45) & (b > g + 25)).sum()),
        bluish_T=int(((b > r + 15) & (b > g + 8) & (r > 70) & (r < 215)).sum()),
        gray_T=int(((chroma <= 18) & (r > 100) & (r < 215)).sum()),
        white=int(((r > 248) & (g > 248) & (b > 248)).sum()),
    )


def estimate_pose(im):
    """只从 RGB 图像估计 T 位姿: 蓝灰/灰色 T mask -> minAreaRect。"""
    r, g, b = im[..., 0].astype(int), im[..., 1].astype(int), im[..., 2].astype(int)
    chroma = np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b])
    bluish = (b > r + 12) & (b > g + 5) & (r > 70) & (r < 220)
    grayish = (chroma <= 20) & (r > 95) & (r < 215)
    # 绿色目标轮廓与蓝色 agent 排除
    green = (g > r + 25) & (g > b + 25)
    blue = (b > r + 45) & (b > g + 25)
    mask = ((bluish | grayish) & ~green & ~blue).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(mask, 8)
    if n <= 1:
        return None, mask
    i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    if stats[i, cv2.CC_STAT_AREA] < 40:
        return None, mask
    pts = np.column_stack(np.where(lab == i))[:, ::-1].astype(np.float32)
    rect = cv2.minAreaRect(pts)
    (cx, cy), (w, h), ang = rect
    # minAreaRect 角度 -> T 主轴方向(取长轴)
    theta = np.deg2rad(ang)
    long_axis = theta if w >= h else theta + np.pi / 2
    return dict(center=np.array([cx * SCALE, cy * SCALE], np.float64),
                theta=float(np.mod(long_axis + np.pi, np.pi) - np.pi / 2),
                area=int(stats[i, cv2.CC_STAT_AREA]), w=float(w), h=float(h)), mask


def angdiff(a, b):
    return float(np.abs(np.mod(a - b + np.pi / 2, np.pi) - np.pi / 2))


def main():
    out = {}
    with h5py.File(os.path.join(PDIR, "pusht_demos.hdf5"), "r") as f:
        demo = [f["data/images"][i] for i in (0, 60, 500, 5000, 20000)]
        ep0 = f["data/images"][0]
    ds = [color_stats(x) for x in demo]
    print("=== DEMO color stats ===")
    for s in ds:
        print(" ", json.dumps(s))
    out["demo_stats"] = ds

    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    print("=== ENV color stats + pose estimate error ===")
    errs_c, errs_t, missing = [], [], 0
    env_stats = []
    for s in range(10000, 10020):
        o, info = env.reset(seed=s)
        im = np.asarray(o["pixels"], dtype=np.uint8)
        cs = color_stats(im)
        env_stats.append(cs)
        gt = np.asarray(info["block_pose"], np.float64)
        est, mask = estimate_pose(im)
        if est is None:
            missing += 1
            print(f"  seed {s}: EST FAILED | gt={np.round(gt, 1).tolist()}")
            continue
        ec = float(np.linalg.norm(est["center"] - gt[:2]))
        et = angdiff(est["theta"], float(gt[2]))
        errs_c.append(ec)
        errs_t.append(et)
        if s < 10006:
            print(f"  seed {s}: est_c={np.round(est['center'], 1).tolist()} "
                  f"gt_c={np.round(gt[:2], 1).tolist()} err_c={ec:6.1f}px "
                  f"est_th={est['theta']:.2f} gt_th={gt[2]:.2f} "
                  f"err_th={et:.2f} area={est['area']} | {json.dumps(cs)}")
    env.close()
    print(f"[pose] n={len(errs_c)} missing={missing} "
          f"center_err median={np.median(errs_c):.1f}px mean={np.mean(errs_c):.1f}px "
          f"max={np.max(errs_c):.1f}px | theta_err median={np.median(errs_t):.3f}rad "
          f"mean={np.mean(errs_t):.3f}rad")
    out["pose_estimate"] = dict(n=len(errs_c), missing=missing,
                                center_err_median_px=float(np.median(errs_c)),
                                center_err_mean_px=float(np.mean(errs_c)),
                                center_err_max_px=float(np.max(errs_c)),
                                theta_err_median_rad=float(np.median(errs_t)),
                                theta_err_mean_rad=float(np.mean(errs_t)))
    # 域差异: 彩色像素比例 / 通道标准差 / 白底占比
    dm = np.mean([x["chromatic_frac"] for x in ds])
    em = np.mean([x["chromatic_frac"] for x in env_stats])
    dgr = np.mean([x["green"] for x in ds])
    egr = np.mean([x["green"] for x in env_stats])
    print(f"[domain] chromatic_frac demo={dm:.4f} env={em:.4f} "
          f"ratio={dm / max(em, 1e-6):.2f}x | green_px demo={dgr:.0f} env={egr:.0f}")
    out["domain_gap"] = dict(demo_chromatic_frac=float(dm), env_chromatic_frac=float(em),
                             demo_green_px=float(dgr), env_green_px=float(egr))
    # 放大图便于人工核对
    for tag, im in [("demo", ep0), ("demo_mid", demo[2])]:
        big = cv2.resize(im, (384, 384), interpolation=cv2.INTER_NEAREST)
        cv2.imwrite(os.path.join(PDIR, f"probe_big_{tag}.png"),
                    cv2.cvtColor(big, cv2.COLOR_RGB2BGR))
    with open(os.path.join(PDIR, "alignment_probe.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("[done] 06_pusht/alignment_probe.json")


if __name__ == "__main__":
    main()
