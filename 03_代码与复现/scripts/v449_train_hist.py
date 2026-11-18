"""v449 (Lift) 训练: 与 scripts/02_train_act.py 完全一致的配方, 只改图像输入的时间结构。

--hist 1  单帧 (与基线一致, 3 通道)
--hist 2  两帧通道拼接 [t-1, t] (6 通道)
--hist 0  对照: 6 通道但两帧都是当前帧 (排除「仅仅是通道数变多」的解释)

其余 (示范 50 条 / 4000 步 / batch 32 / lr 3e-4 / chunk 32 / 同一 state 模式) 全部不变。
"""
import argparse
import json
import os
import sys
import time
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import h5py
import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from act_model import ACT  # noqa: E402
from common import (ACT_DIM, ACT_DIR, CAM_SIZE, CHUNK_LEN, DEMO_DIR,  # noqa: E402
                    STATE_DIM, STATE_DIM_VIS)

STATE_KEYS = {"base": "obs/state", "aug": "obs/state_aug", "vis": "obs/state_vis",
              "vis3d": "obs/state_vis3d", "cal": "obs/state_cal",
              "cals": "obs/state_cals", "call": "obs/state_call"}


def load_demos(path, n, state_key):
    eps = []
    with h5py.File(path, "r") as f:
        for name in sorted(f["data"].keys())[:n]:
            g = f["data"][name]
            eps.append(dict(imgs=g["obs/agentview_image"][:],
                            states=g[state_key][:].astype(np.float32),
                            acts=g["actions"][:].astype(np.float32),
                            seed=int(g.attrs["seed"])))
    return eps


def compute_norm(eps):
    s = np.concatenate([e["states"] for e in eps], 0)
    a = np.concatenate([e["acts"] for e in eps], 0)
    return dict(state_mean=s.mean(0).astype(np.float32),
                state_std=(s.std(0) + 1e-4).astype(np.float32),
                act_mean=a.mean(0).astype(np.float32),
                act_std=(a.std(0) + 1e-4).astype(np.float32))


def to_chw(img):
    return np.transpose(img, (2, 0, 1)).astype(np.float32) / 255.0


def sample_batch(eps, norm, B, K, rng, device, state_dim, hist):
    nch = 3 if hist == 1 else 6
    imgs = np.zeros((B, nch, CAM_SIZE, CAM_SIZE), dtype=np.float32)
    states = np.zeros((B, state_dim), dtype=np.float32)
    actions = np.zeros((B, K, ACT_DIM), dtype=np.float32)
    mask = np.zeros((B, K), dtype=np.float32)
    for b in range(B):
        e = eps[int(rng.integers(0, len(eps)))]
        t = int(rng.integers(0, len(e["acts"])))
        cur = to_chw(e["imgs"][t])
        if hist == 1:
            imgs[b] = cur
        elif hist == 2:
            prev = to_chw(e["imgs"][max(0, t - 1)])
            imgs[b] = np.concatenate([prev, cur], 0)
        else:  # hist == 0: 双通道占位对照
            imgs[b] = np.concatenate([cur, cur], 0)
        states[b] = (e["states"][t] - norm["state_mean"]) / norm["state_std"]
        chunk = (e["acts"][t:t + K] - norm["act_mean"]) / norm["act_std"]
        L = len(chunk)
        actions[b, :L] = chunk
        if L < K:
            actions[b, L:] = chunk[-1]
        mask[b, :L] = 1.0
    return (torch.from_numpy(imgs).to(device), torch.from_numpy(states).to(device),
            torch.from_numpy(actions).to(device), torch.from_numpy(mask).to(device))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demos", default=os.path.join(DEMO_DIR, "lift_demos.hdf5"))
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=1111)
    ap.add_argument("--kl-weight", type=float, default=1e-2)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--mode", default="call", choices=sorted(STATE_KEYS))
    ap.add_argument("--hist", type=int, default=1, choices=[0, 1, 2])
    ap.add_argument("--tag", default="v449")
    args = ap.parse_args()

    os.makedirs(ACT_DIR, exist_ok=True)
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    rng = np.random.default_rng(args.seed)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")

    state_dim = STATE_DIM if args.mode == "base" else STATE_DIM_VIS
    eps = load_demos(args.demos, args.n, STATE_KEYS[args.mode])
    norm = compute_norm(eps)
    nch = 3 if args.hist == 1 else 6
    model = ACT(state_dim, ACT_DIM, chunk_len=CHUNK_LEN, img_channels=nch).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.steps,
                                                       eta_min=args.lr * 0.05)

    log = {"args": vars(args), "n_params": n_params,
           "n_frames": int(sum(len(e["acts"]) for e in eps)),
           "demo_seeds": [e["seed"] for e in eps], "loss": []}
    print(f"[train] mode={args.mode} hist={args.hist} n={len(eps)} "
          f"frames={log['n_frames']} params={n_params} steps={args.steps}", flush=True)
    t0 = time.time()
    best = 1e9
    model.train()
    for step in range(1, args.steps + 1):
        img, st, act, mask = sample_batch(eps, norm, args.batch, CHUNK_LEN, rng,
                                          device, state_dim, args.hist)
        pred, aux = model(img, st, actions=act, kl_weight=args.kl_weight, training=True)
        per_step = F.l1_loss(pred, act, reduction="none").mean(dim=-1)
        l1 = (per_step * mask).sum() / mask.sum()
        loss = l1 + aux["kl_loss"]
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if step % 200 == 0 or step == 1:
            rec = dict(step=step, l1=float(l1.detach().cpu()), kl=aux["kl"],
                       loss=float(loss.detach().cpu()),
                       lr=float(sched.get_last_lr()[0]))
            log["loss"].append(rec)
            print(f"  step {step:5d} l1={rec['l1']:.4f} kl={rec['kl']:.4f} "
                  f"t={time.time()-t0:.0f}s", flush=True)
            best = min(best, rec["l1"])

    ckpt = dict(model=model.state_dict(),
                norm={k: v.tolist() if isinstance(v, np.ndarray) else v
                      for k, v in norm.items()},
                config=dict(state_dim=state_dim, act_dim=ACT_DIM, chunk_len=CHUNK_LEN,
                            cam_size=CAM_SIZE, n_demos=args.n, steps=args.steps,
                            seed=args.seed, lr=args.lr, kl_weight=args.kl_weight,
                            mode=args.mode, hist=args.hist, img_channels=nch),
                train_log=log)
    path = os.path.join(ACT_DIR, f"act_{args.tag}_{args.mode}_n{args.n}"
                                 f"_seed{args.seed}_h{args.hist}_s{args.steps}.pt")
    torch.save(ckpt, path)
    log.update(best_l1=best, elapsed_sec=time.time() - t0, ckpt=path)
    with open(path.replace(".pt", ".json"), "w") as f:
        json.dump(log, f, indent=2, ensure_ascii=False)
    print("[done]", json.dumps({k: log[k] for k in ["best_l1", "elapsed_sec", "ckpt"]}),
          flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
