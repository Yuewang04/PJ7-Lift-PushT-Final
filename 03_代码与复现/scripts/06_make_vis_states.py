"""离线为已有 60 条示范生成 VGE 纯视觉状态 obs/state_vis。

复用同一批轨迹与同一批图像 (不重采), 保证 base / aug / vis 三档严格同源。
同时量化 VGE 特征与特权相对向量的相关性 —— 用于论证「视觉特征确实编码了目标信息」,
真值只在这里做分析, 不进入策略输入。
"""
import os
import sys
import json
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import h5py

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (DEMO_DIR, get_vis_feat, STATE_DIM_VIS, CAM_F, AREA_REF)


def main():
    path = os.path.join(DEMO_DIR, "lift_demos.hdf5")
    n_ep = 0
    n_frame = 0
    n_detect = 0
    feats_all, gt_all = [], []
    per_ep = []
    with h5py.File(path, "r+") as f:
        names = sorted(f["data"].keys())
        for name in names:
            g = f["data"][name]
            imgs = g["obs/agentview_image"][:]
            st16 = g["obs/state"][:]
            staug = g["obs/state_aug"][:]
            feats, dets = [], []
            for im, st in zip(imgs, st16):
                feat, det = get_vis_feat(im, st[7:10])   # state[7:10] = robot0_eef_pos
                feats.append(feat)
                dets.append(det)
            feats = np.stack(feats).astype(np.float32)
            vis_state = np.concatenate([st16, feats], axis=1).astype(np.float32)
            assert vis_state.shape[1] == STATE_DIM_VIS
            if "obs/state_vis" in g:
                del g["obs/state_vis"]
            g.create_dataset("obs/state_vis", data=vis_state)
            gt = staug[:, 16:19].astype(np.float32)
            feats_all.append(feats)
            gt_all.append(gt)
            d = int(np.sum(dets))
            n_ep += 1
            n_frame += len(feats)
            n_detect += d
            per_ep.append(dict(demo=name, frames=len(feats), detected=d,
                               detect_rate=d / len(feats)))
            if n_ep <= 3:
                print(f"  {name}: T={len(feats)} detect={d}/{len(feats)} "
                      f"feat0={feats[0].round(3).tolist()} gt0={gt[0].round(3).tolist()}",
                      flush=True)

    F = np.concatenate(feats_all, 0)
    G = np.concatenate(gt_all, 0)
    # 逐维 Pearson 相关; 另算 |vis| 与 |gt| 的相关, 体现「距离目标多远」的编码
    corr = [[round(float(np.corrcoef(F[:, i], G[:, j])[0, 1]), 3) for j in range(3)]
            for i in range(3)]
    gn = np.linalg.norm(G, axis=1)
    fn = np.linalg.norm(F[:, :2], axis=1)
    meta = dict(
        n_episodes=n_ep, n_frames=n_frame, n_detected=n_detect,
        detect_rate=n_detect / n_frame,
        feat_dim=STATE_DIM_VIS, cam_f_px=float(CAM_F), area_ref=AREA_REF,
        feat_mean=F.mean(0).round(4).tolist(), feat_std=F.std(0).round(4).tolist(),
        feat_min=F.min(0).round(4).tolist(), feat_max=F.max(0).round(4).tolist(),
        corr_vis_vs_privileged=corr,
        corr_norm_vs_gt_norm=round(float(np.corrcoef(fn, gn)[0, 1]), 3),
        corr_dv_vs_gt_dz=round(float(np.corrcoef(F[:, 1], G[:, 2])[0, 1]), 3),
        note=("真值仅用于本分析; obs/state_vis 完全由图像 + 本体状态 + 静态相机标定计算, "
              "不读取 cube_pos / gripper_to_cube_pos。"),
        per_episode=per_ep,
    )
    with open(os.path.join(DEMO_DIR, "vis_state_meta.json"), "w") as fp:
        json.dump(meta, fp, indent=2, ensure_ascii=False)
    print("=== summary ===", json.dumps({k: meta[k] for k in
          ["n_episodes", "n_frames", "detect_rate", "feat_mean", "feat_std",
           "corr_vis_vs_privileged", "corr_norm_vs_gt_norm", "corr_dv_vs_gt_dz"]},
          indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
