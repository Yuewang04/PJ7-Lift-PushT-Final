"""诊断: 训练态 (CVAE posterior) 与推理态 (z=0) 的动作预测差异。"""
import os, sys, json
os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import h5py
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DEMO_DIR, ACT_DIR, STATE_DIM, ACT_DIM, CHUNK_LEN
from act_model import ACT

device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
ck = torch.load(os.path.join(ACT_DIR, "act_n20_seed1111.pt"), map_location=device, weights_only=False)
model = ACT(ck["config"]["state_dim"], ck["config"]["act_dim"],
            chunk_len=ck["config"]["chunk_len"]).to(device)
model.load_state_dict(ck["model"])
model.eval()
norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}

with h5py.File(os.path.join(DEMO_DIR, "lift_demos.hdf5"), "r") as f:
    g = f["data/demo_000"]
    imgs = g["obs/agentview_image"][:]
    states = g["obs/state"][:]
    acts = g["actions"][:]

print("=== norm ===")
print("act_mean", norm["act_mean"])
print("act_std ", norm["act_std"])
print("=== raw demo action stats (first/last 5) ===")
print("first", acts[:3].round(3).tolist())
print("t=25", acts[25:28].round(3).tolist())
print("last ", acts[-3:].round(3).tolist())

for t in [0, 10, 20, 30]:
    chw = np.ascontiguousarray(imgs[t].transpose(2, 0, 1))
    img = torch.from_numpy(chw).float().div_(255.).unsqueeze(0).to(device)
    st = torch.from_numpy(((states[t] - norm["state_mean"]) / norm["state_std"]).astype(np.float32)).unsqueeze(0).to(device)
    chunk = (acts[t:t + CHUNK_LEN] - norm["act_mean"]) / norm["act_std"]
    if len(chunk) < CHUNK_LEN:
        chunk = np.concatenate([chunk, np.repeat(chunk[-1:], CHUNK_LEN - len(chunk), 0)], 0)
    ac = torch.from_numpy(chunk.astype(np.float32)).unsqueeze(0).to(device)
    with torch.no_grad():
        mu, lv = model.encode_cvae(st, ac)
        p_train, _ = model(img, st, actions=ac, training=True)
        p_infer, _ = model(img, st, training=False)
    pt = p_train[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
    pi = p_infer[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
    raw = ac[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
    print(f"\n=== t={t} ===")
    print("mu abs mean", float(mu.abs().mean()), "logvar mean", float(lv.mean()),
          "z~std", float(torch.exp(0.5*lv).mean()))
    print("train-vs-infer L1 (raw)", float(np.abs(pt-pi).mean()))
    print("train L1 vs gt", float(np.abs(pt-raw).mean()),
          "infer L1 vs gt", float(np.abs(pi-raw).mean()))
    print("infer first 3 actions", pi[:3].round(3).tolist())
    print("gt    first 3 actions", raw[:3].round(3).tolist())
    print("infer gripper col mean/min/max", round(float(pi[:,6].mean()),3),
          round(float(pi[:,6].min()),3), round(float(pi[:,6].max()),3))
