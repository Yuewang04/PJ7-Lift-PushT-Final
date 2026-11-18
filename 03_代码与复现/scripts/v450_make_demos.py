"""用修正后的标定 (cal3) 重算示范的 19 维状态, 不改动原始 hdf5 与动作标签。

原 hdf5 已存 obs/state_call (16 本体 + 3 视觉特征)。因为
  get_state = [关节7, eef_pos 3, eef_quat 4, gripper_qpos 2]
可以直接从 state[:, 7:10] 取回每帧末端位置, 再用同一帧的 RGB 图像重算目标点,
从而在**不重新采集示范**的前提下得到新的相对向量特征。
"""
import os
import sys

os.environ.setdefault("MUJOCO_GL", "egl")
import h5py  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DEMO_DIR  # noqa: E402
from v450_cal2 import corrected_p0  # noqa: E402

SRC = os.path.join(DEMO_DIR, "lift_demos.hdf5")
DST = os.path.join(DEMO_DIR, "lift_demos_cal3.hdf5")


def main():
    n_ok = n_miss = 0
    with h5py.File(SRC, "r") as fi, h5py.File(DST, "w") as fo:
        fo.attrs["source"] = SRC
        fo.attrs["note"] = ("obs/state_cal3 = 16 维本体 + 3 维(修正标定目标点 - 末端位置); "
                            "标定修正只由训练侧 seed 5000-5199 拟合")
        gd = fo.create_group("data")
        for name in sorted(fi["data"].keys()):
            g = fi["data"][name]
            go = gd.create_group(name)
            for k in g.attrs:
                go.attrs[k] = g.attrs[k]
            imgs = g["obs/agentview_image"][:]
            acts = g["actions"][:]
            st16 = g["obs/state_call"][:, :16].astype(np.float32)
            go.create_dataset("actions", data=acts)
            obs = go.create_group("obs")
            obs.create_dataset("agentview_image", data=imgs)
            obs.create_dataset("state", data=g["obs/state"][:])
            obs.create_dataset("state_call", data=g["obs/state_call"][:])
            feat = np.zeros((len(imgs), 3), dtype=np.float32)
            p0 = None
            for t in range(len(imgs)):
                if p0 is None:
                    p, _ = corrected_p0(imgs[t])
                    if p is not None:
                        p0 = p
                        n_ok += 1
                    else:
                        n_miss += 1
                eef = st16[t, 7:10].astype(np.float64)
                feat[t] = (p0 - eef) if p0 is not None else 0.0
            obs.create_dataset("state_cal3", data=np.concatenate([st16, feat], 1))
    print(f"[done] {DST} demos ok={n_ok} first-frame-miss={n_miss}")


if __name__ == "__main__":
    main()
