"""为 60 条 Lift 示范生成 v3 VGE-Cal 状态, 并量化它相对特权向量的无偏性。

不重采数据, 只从 obs/agentview_image + obs/state[7:10] 在线重放同一个估计器
(common.py::_CalVisualGoalTracker), 因此训练特征与闭环推理特征严格一致。
真值 obs/state_aug[:,16:19] 只用于离线分析, 不进入策略输入。
"""
import os
import sys
import json
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import h5py

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (DEMO_DIR, get_vis_feat_cal, reset_cal_tracker,
                    STATE_DIM_VIS, A_EFF_CAL, CAL_BIAS)


def main():
    path = os.path.join(DEMO_DIR, "lift_demos.hdf5")
    F, G, V2 = [], [], []
    n_ep = n_frame = n_det = 0
    per_ep = []
    with h5py.File(path, "r+") as f:
        for name in sorted(f["data"].keys()):
            g = f["data"][name]
            imgs = g["obs/agentview_image"][:]
            st16 = g["obs/state"][:]
            gt = g["obs/state_aug"][:, 16:19].astype(np.float32)
            v2 = g["obs/state_vis3d"][:, 16:19].astype(np.float32)
            reset_cal_tracker()          # 每条示范独立在线自定标
            feats, dets = [], []
            for im, st in zip(imgs, st16):
                feat, det = get_vis_feat_cal(im, st[7:10])
                feats.append(feat)
                dets.append(det)
            feats = np.stack(feats).astype(np.float32)
            cal = np.concatenate([st16, feats], 1).astype(np.float32)
            if "obs/state_cal" in g:
                del g["obs/state_cal"]
            g.create_dataset("obs/state_cal", data=cal)
            F.append(feats)
            G.append(gt)
            V2.append(v2)
            d = int(np.sum(dets))
            n_ep += 1
            n_frame += len(feats)
            n_det += d
            per_ep.append(dict(demo=name, frames=len(feats), detect_rate=d / len(feats)))

    F = np.concatenate(F, 0)
    G = np.concatenate(G, 0)
    V2 = np.concatenate(V2, 0)
    corr = lambda X: [round(float(np.corrcoef(X[:, i], G[:, i])[0, 1]), 3) for i in range(3)]
    norms = np.linalg.norm(F, axis=1)
    meta = dict(
        n_episodes=n_ep, n_frames=n_frame, detect_rate=n_det / n_frame,
        A_eff=A_EFF_CAL, bias=CAL_BIAS.tolist(),
        feat_cal_mean=F.mean(0).round(4).tolist(), feat_cal_std=F.std(0).round(4).tolist(),
        gt_mean=G.mean(0).round(4).tolist(),
        mae_cal_vs_privileged=np.abs(F - G).mean(0).round(4).tolist(),
        mae_v2_vs_privileged=np.abs(V2 - G).mean(0).round(4).tolist(),
        signed_bias_cal=(F - G).mean(0).round(4).tolist(),
        signed_bias_v2=(V2 - G).mean(0).round(4).tolist(),
        same_dim_corr_cal=corr(F), same_dim_corr_v2=corr(V2),
        feat_norm_quantiles=np.quantile(norms, [0.1, 0.25, 0.5, 0.75, 0.9]).round(4).tolist(),
        note=("A_eff / bias 仅由训练示范首帧标定, 测试初态不参与; "
              "feat_norm_quantiles 来自训练数据, 供 AAR 自适应重规划设阈值使用。"),
    )
    with open(os.path.join(DEMO_DIR, "cal_meta.json"), "w") as fp:
        json.dump(meta, fp, indent=2, ensure_ascii=False)
    print("=== VGE-Cal STATE META ===", json.dumps(
        {k: meta[k] for k in ["n_episodes", "n_frames", "detect_rate",
                              "mae_cal_vs_privileged", "mae_v2_vs_privileged",
                              "signed_bias_cal", "signed_bias_v2",
                              "same_dim_corr_cal", "same_dim_corr_v2",
                              "feat_norm_quantiles"]}, indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
