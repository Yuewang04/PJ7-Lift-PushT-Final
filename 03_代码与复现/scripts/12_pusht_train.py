"""进阶选做: 用 LeRobot 官方人类遥操作示范训练推 T 的视觉 ACT。

与 Lift 用同一套 ACT 模型 (act_model.py), 只是 state_dim=2 / act_dim=2 / 图像 96x96。
对照: --n 20 / 50 条示范, 其余超参、种子、动作块长度完全一致。
"""
import os
import sys
import json
import time
import argparse
import traceback

import numpy as np
import h5py
import torch
import torch.nn.functional as F

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from act_model import ACT

ROOT = os.path.dirname(HERE)
PDIR = os.path.join(ROOT, "06_pusht")
STATE_DIM, ACT_DIM, CHUNK_LEN, CAM = 2, 2, 32, 96


def load(path, n):
    with h5py.File(path, "r") as f:
        g = f["data"]
        starts = g["episode_start"][:]
        lens = g["episode_len"][:]
        imgs = g["images"][:]
        states = g["states"][:]
        acts = g["actions"][:]
    eps = []
    for s, L in list(zip(starts, lens))[:n]:
        eps.append(dict(imgs=imgs[s:s + L], states=states[s:s + L].copy(),
                        acts=acts[s:s + L].copy()))
    return eps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=1111)
    ap.add_argument("--kl-weight", type=float, default=1e-2)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--task", default="pusht")
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    rng = np.random.default_rng(args.seed)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    eps = load(os.path.join(PDIR, "pusht_demos.hdf5"), args.n)
    S = np.concatenate([e["states"] for e in eps], 0)
    A = np.concatenate([e["acts"] for e in eps], 0)
    norm = dict(state_mean=S.mean(0).astype(np.float32),
                state_std=(S.std(0) + 1e-4).astype(np.float32),
                act_mean=A.mean(0).astype(np.float32),
                act_std=(A.std(0) + 1e-4).astype(np.float32))
    model = ACT(STATE_DIM, ACT_DIM, chunk_len=CHUNK_LEN).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.steps,
                                                       eta_min=args.lr * 0.05)
    log = dict(args=vars(args), n_params=sum(p.numel() for p in model.parameters()),
               n_frames=int(sum(len(e["acts"]) for e in eps)), loss=[])
    print(f"[pusht-train] n={len(eps)} frames={log['n_frames']} device={device}", flush=True)
    t0 = time.time()
    model.train()
    for step in range(1, args.steps + 1):
        B, K = args.batch, CHUNK_LEN
        im = np.zeros((B, 3, CAM, CAM), np.float32)
        st = np.zeros((B, STATE_DIM), np.float32)
        ac = np.zeros((B, K, ACT_DIM), np.float32)
        mk = np.zeros((B, K), np.float32)
        for b in range(B):
            e = eps[int(rng.integers(0, len(eps)))]
            t = int(rng.integers(0, len(e["acts"])))
            im[b] = np.transpose(e["imgs"][t], (2, 0, 1)).astype(np.float32) / 255.0
            st[b] = (e["states"][t] - norm["state_mean"]) / norm["state_std"]
            c = (e["acts"][t:t + K] - norm["act_mean"]) / norm["act_std"]
            L = len(c)
            ac[b, :L] = c
            if L < K:
                ac[b, L:] = c[-1]
            mk[b, :L] = 1.0
        img = torch.from_numpy(im).to(device)
        state = torch.from_numpy(st).to(device)
        act = torch.from_numpy(ac).to(device)
        mask = torch.from_numpy(mk).to(device)
        pred, aux = model(img, state, actions=act, kl_weight=args.kl_weight, training=True)
        l1 = (F.l1_loss(pred, act, reduction="none").mean(-1) * mask).sum() / mask.sum()
        loss = l1 + aux["kl_loss"]
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if step % 500 == 0 or step == 1:
            rec = dict(step=step, l1=float(l1.detach().cpu()), kl=aux["kl"],
                       loss=float(loss.detach().cpu()))
            log["loss"].append(rec)
            print(f"  step {step:5d} l1={rec['l1']:.4f} kl={rec['kl']:.4f} "
                  f"t={time.time()-t0:.0f}s", flush=True)

    ck = dict(model=model.state_dict(),
              norm={k: v.tolist() for k, v in norm.items()},
              config=dict(task="pusht", state_dim=STATE_DIM, act_dim=ACT_DIM,
                          chunk_len=CHUNK_LEN, cam_size=CAM, n_demos=args.n,
                          steps=args.steps, seed=args.seed, lr=args.lr),
              train_log=log)
    path = os.path.join(PDIR, f"act_pusht_n{args.n}_seed{args.seed}.pt")
    torch.save(ck, path)
    log["elapsed_sec"] = time.time() - t0
    log["ckpt"] = path
    with open(os.path.join(PDIR, f"train_pusht_n{args.n}.json"), "w") as f:
        json.dump(log, f, indent=2)
    print("[done]", path, round(log["elapsed_sec"]), "sec", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
