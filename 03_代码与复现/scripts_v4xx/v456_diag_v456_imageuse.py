"""Check whether a trained dual-camera Lift model actually uses the image.
Compare first-frame prediction with v450 baseline and with wrist-channel swapped.
"""
import os
os.environ["MUJOCO_GL"] = "egl"
import numpy as np
import h5py
import torch
import sys
ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, ROOT + "/scripts")
from act_model import ACT


def pred_firstframe(ckpt_path, demo_path, do_swap=False):
    ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    nch = int(ck["config"].get("img_channels", 6))
    m = ACT(ck["config"]["state_dim"], ck["config"]["act_dim"],
            chunk_len=ck["config"]["chunk_len"], img_channels=nch)
    m.load_state_dict(ck["model"])
    m.eval()
    norm = ck["norm"]
    f = h5py.File(demo_path, "r")
    g = f["data/demo_000"]
    av = g["obs/agentview_image"][0].astype(np.float32) / 255
    st_key = "state_cal3" if "state_cal3" in g["obs"] else "state"
    st = g["obs/" + st_key][0].astype(np.float32)
    st = (st - np.array(norm["state_mean"])) / np.array(norm["state_std"])
    avc = av.transpose(2, 0, 1)
    if nch == 6:
        wr = g["obs/wrist_image"][0].astype(np.float32) / 255
        wrc = wr.transpose(2, 0, 1)
        if do_swap:
            img = np.concatenate([avc, avc], 0)[None]  # [av,av]
        else:
            img = np.concatenate([avc, wrc], 0)[None]
    else:
        img = avc[None]
    with torch.no_grad():
        p, _ = m(torch.from_numpy(img).float(), torch.from_numpy(st).float()[None], training=False)
    a = p[0].numpy() * np.array(norm["act_std"]) + np.array(norm["act_mean"])
    f.close()
    return np.round(a[0, :3], 3), round(float(a[0, 6]), 3)


if __name__ == "__main__":
    # v454 4k dual (negative ref: ignored image, grip ~ -0.06)
    n = pred_firstframe(ROOT + "/results/v454/lift_cam_s1111.pt",
                        ROOT + "/02_demos/lift_demos_cal3_wrist.hdf5")
    print("v454 4k dual (NEG ref):", n)
    # v456 16k dual arms
    for s in (1111, 2222, 3333):
        p = ROOT + "/results/v456/lift_cam16k_s%d.pt" % s
        if not os.path.exists(p):
            print("v456 s%d: not ready" % s)
            continue
        real = pred_firstframe(p, ROOT + "/02_demos/lift_demos_cal3_wrist.hdf5")
        swap = pred_firstframe(p, ROOT + "/02_demos/lift_demos_cal3_wrist.hdf5", do_swap=True)
        print("v456 s%d dual16k: real=%s  [av,av]=%s  img_used=%s" % (
            s, real, swap, abs(real[1] - swap[1]) > 0.05 or np.max(np.abs(np.array(real[0]) - np.array(swap[0]))) > 0.05))
