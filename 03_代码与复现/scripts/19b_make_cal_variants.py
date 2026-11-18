"""生成 v3-b (cals 静态绝对定标) 与 v3-c (call 抓取锁存) 状态。

与 19_make_cal_states.py 的 v3-a (逐帧面积跟踪) 并列, 形成完整的表示选择链:
    v2   vis3d : 启发式静态平面 (有偏)
    v3-a cal   : 绝对定标 + 逐帧面积跟踪 (抬升阶段漂移)
    v3-b cals  : 绝对定标 + 固定目标点 (无偏且稳定, 与 v2 严格单变量)
    v3-c call  : cals + 抓取锁存 (抬升阶段相对向量恒定, 贴合任务物理)

全部与闭环推理共用 common.py 里的同一个在线估计器类, 保证训练/推理严格一致。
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
from common import (DEMO_DIR, _CALS_TRACKER, _CALL_TRACKER, A_EFF_CAL, CAL_BIAS,
                    reset_cals_tracker, reset_call_tracker)


def main():
    path = os.path.join(DEMO_DIR, "lift_demos.hdf5")
    S, L, G, V2, D = [], [], [], [], []
    latch_info = []
    with h5py.File(path, "r+") as f:
        for name in sorted(f["data"].keys()):
            g = f["data"][name]
            imgs = g["obs/agentview_image"][:]
            st16 = g["obs/state"][:]
            gt = g["obs/state_aug"][:, 16:19].astype(np.float32)
            v2 = g["obs/state_vis3d"][:, 16:19].astype(np.float32)
            dyn = g["obs/state_cal"][:, 16:19].astype(np.float32)
            reset_cals_tracker()
            reset_call_tracker()
            fs, fl = [], []
            for im, st in zip(imgs, st16):
                eef = st[7:10]
                gw = float(np.abs(st[14:16]).sum())     # 本体夹爪宽度
                a, _ = _CALS_TRACKER.estimate(im, eef)
                b, _ = _CALL_TRACKER.estimate(im, eef, gw)
                fs.append(a)
                fl.append(b)
            fs = np.stack(fs).astype(np.float32)
            fl = np.stack(fl).astype(np.float32)
            for key, arr in (("obs/state_cals", np.concatenate([st16, fs], 1)),
                             ("obs/state_call", np.concatenate([st16, fl], 1))):
                if key in g:
                    del g[key]
                g.create_dataset(key, data=arr.astype(np.float32))
            latch_info.append(dict(demo=name, frames=len(fs),
                                   latched=bool(_CALL_TRACKER.latched is not None),
                                   latch_step=_CALL_TRACKER.latch_step))
            S.append(fs)
            L.append(fl)
            G.append(gt)
            V2.append(v2)
            D.append(dyn)

    S, L, G, V2, D = [np.concatenate(x, 0) for x in (S, L, G, V2, D)]
    corr = lambda X: [round(float(np.corrcoef(X[:, i], G[:, i])[0, 1]), 3) for i in range(3)]
    mae = lambda X: np.abs(X - G).mean(0).round(4).tolist()
    bias = lambda X: (X - G).mean(0).round(4).tolist()
    latched = [x for x in latch_info if x["latched"]]
    meta = dict(
        n_episodes=len(latch_info), n_frames=int(len(G)),
        A_eff=A_EFF_CAL, bias_const=CAL_BIAS.tolist(),
        latch_rate=round(len(latched) / len(latch_info), 4),
        latch_step_mean=(round(float(np.mean([x["latch_step"] for x in latched])), 2)
                         if latched else None),
        latch_step_range=([min(x["latch_step"] for x in latched),
                           max(x["latch_step"] for x in latched)] if latched else None),
        mae_vs_privileged=dict(v2_vis3d=mae(V2), v3a_cal_dynamic=mae(D),
                               v3b_cals_static=mae(S), v3c_call_latched=mae(L)),
        signed_bias_vs_privileged=dict(v2_vis3d=bias(V2), v3a_cal_dynamic=bias(D),
                                       v3b_cals_static=bias(S), v3c_call_latched=bias(L)),
        same_dim_corr=dict(v2_vis3d=corr(V2), v3a_cal_dynamic=corr(D),
                           v3b_cals_static=corr(S), v3c_call_latched=corr(L)),
        feat_norm_quantiles_cals=np.quantile(np.linalg.norm(S, axis=1),
                                             [0.1, 0.25, 0.5, 0.75, 0.9]).round(4).tolist(),
        feat_norm_quantiles_call=np.quantile(np.linalg.norm(L, axis=1),
                                             [0.1, 0.25, 0.5, 0.75, 0.9]).round(4).tolist(),
        note=("call 的锁存判据只用本体夹爪宽度 + 纯视觉目标误差; "
              "真值仅用于离线误差分析。feat_norm_quantiles 供 AAR 阈值设定(训练数据)。"),
    )
    with open(os.path.join(DEMO_DIR, "cal_variants_meta.json"), "w") as fp:
        json.dump(meta, fp, indent=2, ensure_ascii=False)
    print("=== VGE-Cal VARIANTS META ===", json.dumps(
        {k: meta[k] for k in ["n_episodes", "n_frames", "latch_rate", "latch_step_mean",
                              "latch_step_range", "mae_vs_privileged",
                              "signed_bias_vs_privileged", "same_dim_corr",
                              "feat_norm_quantiles_call"]}, indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
