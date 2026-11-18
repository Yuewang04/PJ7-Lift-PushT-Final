"""生成 VGE-3D 单目定位状态, 并量化它与特权相对向量的接近程度。

不覆盖 obs/state_vis (V1 像素版, 保留作表示选择对照), 新写 obs/state_vis3d。
真值只用于本分析, 不进入策略输入。
"""
import os
import sys
import json
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import h5py

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (DEMO_DIR, get_vis_feat_3d, get_vis_feat, reset_vis_tracker,
                    STATE_DIM_VIS, Z_PLANE)


def main():
    path = os.path.join(DEMO_DIR, "lift_demos.hdf5")
    F3, F1, G = [], [], []
    n_ep = n_frame = n_det = 0
    per_ep = []
    with h5py.File(path, "r+") as f:
        for name in sorted(f["data"].keys()):
            g = f["data"][name]
            imgs = g["obs/agentview_image"][:]
            st16 = g["obs/state"][:]
            gt = g["obs/state_aug"][:, 16:19].astype(np.float32)
            reset_vis_tracker()          # 每条示范独立锁定首帧目标位置
            a3, a1, dets = [], [], []
            for im, st in zip(imgs, st16):
                eef = st[7:10]
                f3, det = get_vis_feat_3d(im, eef)
                f1, _ = get_vis_feat(im, eef)
                a3.append(f3)
                a1.append(f1)
                dets.append(det)
            a3 = np.stack(a3).astype(np.float32)
            a1 = np.stack(a1).astype(np.float32)
            vis3d = np.concatenate([st16, a3], 1).astype(np.float32)
            if "obs/state_vis3d" in g:
                del g["obs/state_vis3d"]
            g.create_dataset("obs/state_vis3d", data=vis3d)
            F3.append(a3)
            F1.append(a1)
            G.append(gt)
            d = int(np.sum(dets))
            n_ep += 1
            n_frame += len(a3)
            n_det += d
            per_ep.append(dict(demo=name, frames=len(a3), detect_rate=d / len(a3)))

    F3 = np.concatenate(F3, 0)
    F1 = np.concatenate(F1, 0)
    G = np.concatenate(G, 0)
    corr3 = [[round(float(np.corrcoef(F3[:, i], G[:, j])[0, 1]), 3) for j in range(3)]
             for i in range(3)]
    corr1 = [[round(float(np.corrcoef(F1[:, i], G[:, j])[0, 1]), 3) for j in range(3)]
             for i in range(3)]
    # 逐维 Pearson(同维) 与 MAE
    err_all = np.abs(F3 - G).mean(0)
    meta = dict(
        n_episodes=n_ep, n_frames=n_frame, detect_rate=n_det / n_frame,
        z_plane=Z_PLANE,
        feat3d_mean=F3.mean(0).round(4).tolist(), feat3d_std=F3.std(0).round(4).tolist(),
        gt_mean=G.mean(0).round(4).tolist(), gt_std=G.std(0).round(4).tolist(),
        same_dim_corr_3d=[round(float(np.corrcoef(F3[:, i], G[:, i])[0, 1]), 3) for i in range(3)],
        same_dim_corr_pix=[round(float(np.corrcoef(F1[:, i], G[:, i])[0, 1]), 3) for i in range(3)],
        corr3d_vs_privileged=corr3, corr_pix_vs_privileged=corr1,
        mae_3d_vs_gt=err_all.round(4).tolist(),
        mae_pix_vs_gt=np.abs(F1 - G).mean(0).round(4).tolist(),
        note=("3D 特征由单目射线-静态平面求交得到, 只用图像+本体状态+环境常量标定; "
              "与特权向量的差异主要是抬升阶段透视造成的系统性偏差(已知局限)。"),
    )
    with open(os.path.join(DEMO_DIR, "vis3d_meta.json"), "w") as fp:
        json.dump(meta, fp, indent=2, ensure_ascii=False)
    print("=== VGE-3D meta ===", json.dumps({k: meta[k] for k in
          ["n_frames", "detect_rate", "feat3d_mean", "feat3d_std", "gt_mean", "gt_std",
           "same_dim_corr_3d", "same_dim_corr_pix", "mae_3d_vs_gt", "mae_pix_vs_gt"]},
          indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
