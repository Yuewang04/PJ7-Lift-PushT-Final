"""推T探针: 图像能否稳定估计 T 位姿(不读真值), 以及环境状态接口。

只读诊断脚本, 不修改任何评测数据。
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
HERE = os.path.join(ROOT, "scripts")
sys.path.insert(0, HERE)


def colors(im, tag):
    col, cnt = np.unique(im.reshape(-1, 3), axis=0, return_counts=True)
    top = np.argsort(cnt)[-10:][::-1]
    print(f"[{tag}] shape={im.shape} unique={len(col)}", flush=True)
    for i in top:
        print(f"   {col[i].tolist()} -> {int(cnt[i])}", flush=True)
    gray = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY)
    hist = np.bincount(gray.ravel(), minlength=256)
    print(f"[{tag}] gray bins(>50px): "
          f"{[(int(i), int(hist[i])) for i in np.where(hist > 50)[0]]}", flush=True)


def main():
    with h5py.File(os.path.join(PDIR, "pusht_demos.hdf5"), "r") as f:
        im0 = f["data/images"][0]
        im_mid = f["data/images"][100]
    colors(im0, "demo0")
    cv2.imwrite(os.path.join(PDIR, "probe_demo.png"),
                cv2.cvtColor(im0, cv2.COLOR_RGB2BGR))
    cv2.imwrite(os.path.join(PDIR, "probe_demo_mid.png"),
                cv2.cvtColor(im_mid, cv2.COLOR_RGB2BGR))

    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    u = env.unwrapped
    print("[env] relevant attrs:",
          [x for x in dir(u) if not x.startswith("_") and any(
              k in x.lower() for k in ["state", "block", "goal", "agent", "space",
                                      "render", "pose", "contact"])], flush=True)
    o, info = env.reset(seed=10000)
    r = np.asarray(o["pixels"])
    colors(r, "reset10000")
    cv2.imwrite(os.path.join(PDIR, "probe_reset.png"),
                cv2.cvtColor(r, cv2.COLOR_RGB2BGR))
    print("[info]", {k: (np.round(v, 3).tolist() if isinstance(v, np.ndarray) else v)
                     for k, v in info.items()}, flush=True)
    print("[obs] agent_pos", np.asarray(o["agent_pos"]), flush=True)

    # 尝试几种阈值下的深色连通域, 看面积/质心/主轴是否稳定
    gray = cv2.cvtColor(r, cv2.COLOR_RGB2GRAY)
    for th in (100, 130, 160, 190, 210, 230, 245):
        mask = (gray < th).astype(np.uint8) * 255
        n, lab, stats, cent = cv2.connectedComponentsWithStats(mask, 8)
        comps = sorted([(int(stats[i, cv2.CC_STAT_AREA]),
                         np.round(cent[i], 1).tolist())
                        for i in range(1, n)], reverse=True)[:4]
        print(f"[th={th}] comps(area,centroid)={comps}", flush=True)

    # 多 seed 下检查真值位姿分布与图像差异
    poses = []
    for s in range(10000, 10010):
        oo, ii = env.reset(seed=s)
        poses.append(np.asarray(ii["block_pose"], np.float64))
        print(f"[seed {s}] block_pose={np.round(poses[-1], 2).tolist()} "
              f"goal={np.round(np.asarray(ii['goal_pose']), 2).tolist()} "
              f"agent={np.round(np.asarray(oo['agent_pos']), 1).tolist()}", flush=True)
    print("[block_pose range]", np.round(np.min(poses, 0), 2).tolist(),
          np.round(np.max(poses, 0), 2).tolist(), flush=True)
    env.close()


if __name__ == "__main__":
    main()
