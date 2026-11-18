"""用 cal4 标定重算示范的 19 维状态 (不改原始 hdf5 与动作标签)。"""
import os
import sys

os.environ.setdefault("MUJOCO_GL", "egl")
import h5py  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DEMO_DIR  # noqa: E402
from v451_cal4 import corrected_p0  # noqa: E402

SRC = os.path.join(DEMO_DIR, "lift_demos.hdf5")
DST = os.path.join(DEMO_DIR, "lift_demos_cal4.hdf5")


def main():
    n_ok = n_miss = 0
    with h5py.File(SRC, "r") as fi, h5py.File(DST, "w") as fo:
        fo.attrs["source"] = SRC
        fo.attrs["note"] = ("obs/state_cal4 = 16 维本体 + 3 维(cal4 目标点 - 末端位置); "
                            "cal4 只由训练侧 seed 5000-5599 的 600 帧拟合")
        gd = fo.create_group("data")
        for name in sorted(fi["data"].keys()):
            g = fi["data"][name]
            go = gd.create_group(name)
            for k in g.attrs:
                go.attrs[k] = g.attrs[k]
            imgs = g["obs/agentview_image"][:]
            st16 = g["obs/state_call"][:, :16].astype(np.float32)
            go.create_dataset("actions", data=g["actions"][:])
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
            obs.create_dataset("state_cal4", data=np.concatenate([st16, feat], 1))
    print(f"[done] {DST} demos ok={n_ok} first-frame-miss={n_miss}")


if __name__ == "__main__":
    main()
