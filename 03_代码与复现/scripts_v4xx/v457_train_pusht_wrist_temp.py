"""v457 (PushT) dual-camera + temporal H=2, 12ch input.

Composition of two complementary POSITIVE mechanisms:
  - v455 wrist camera fixed occluded seed 10005 (close-range target view)
  - v448 temporal H=2 fixed stubborn seed 10017 (pre-occlusion frame evidence)
Input per timestep t = [av_{t-1}, wrist_{t-1}, av_t, wrist_t] = 12ch (oldest->newest).
Frozen to v448 single-frame regimen otherwise: 120 demos / 48000 steps / batch32 /
lr3e-4 / chunk32 / kl1e-2. Wrist frames from deterministic backfill pool (av bit-identical).
"""
import argparse
import hashlib
import json
import os
import sys
import time

import h5py
import numpy as np
import torch
import torch.nn.functional as F

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from common import STATE_DIM, ACT_DIM, CHUNK_LEN, CAM_SIZE  # noqa: E402
from act_model import ACT  # noqa: E402


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_demos(path, n):
    eps = []
    with h5py.File(path, "r") as f:
        names = sorted(f["data"].keys(), key=lambda x: int(x.split("_")[-1]))
        for name in names[:n]:
            g = f["data"][name]
            eps.append(dict(
                av=g["obs/agentview_image"][:],
                wrist=g["obs/wrist_image"][:],
                states=g["obs/state"][:].astype(np.float32),
                acts=g["actions"][:].astype(np.float32),
                seed=int(g.attrs["seed"]),
            ))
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


def dual_chw(e, idx):
    """6ch: [av(3), wrist(3)]."""
    return np.concatenate([to_chw(e["av"][idx]), to_chw(e["wrist"][idx])], 0)


def sample_batch(eps, norm, B, K, rng, device):
    imgs = np.zeros((B, 12, CAM_SIZE, CAM_SIZE), dtype=np.float32)
    states = np.zeros((B, STATE_DIM), dtype=np.float32)
    actions = np.zeros((B, K, ACT_DIM), dtype=np.float32)
    mask = np.zeros((B, K), dtype=np.float32)
    for b in range(B):
        e = eps[int(rng.integers(0, len(eps)))]
        t = int(rng.integers(0, len(e["acts"])))
        # oldest -> newest: [dual_{t-1}, dual_t]; pad pre-roll with frame 0
        imgs[b, 0:6] = dual_chw(e, max(0, t - 1))
        imgs[b, 6:12] = dual_chw(e, t)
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
    ap.add_argument("--demos", default="/personal/wy/13_PJ7_Lift_ACT/results/v439/pusht_demos_term120_wrist_nc.hdf5")
    ap.add_argument("--n", type=int, default=120)
    ap.add_argument("--steps", type=int, required=True)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--kl-weight", type=float, default=1e-2)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    assert not os.path.exists(args.out), "refuse overwrite " + args.out
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    rng = np.random.default_rng(args.seed)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")

    pool_sha = sha256_file(args.demos)
    eps = load_demos(args.demos, args.n)
    assert len(eps) == args.n
    norm = compute_norm(eps)
    model = ACT(STATE_DIM, ACT_DIM, chunk_len=CHUNK_LEN, img_channels=12).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(
        opt, T_max=args.steps, eta_min=args.lr * 0.05)

    log = dict(args=vars(args), n_params=n_params,
               n_frames=int(sum(len(e["acts"]) for e in eps)),
               demo_seeds=[e["seed"] for e in eps],
               source_pool_sha256=pool_sha, loss=[])
    print("[train] dual-cam+H2 12ch n=%d frames=%d params=%d steps=%d seed=%d sha=%s" % (
        args.n, log["n_frames"], n_params, args.steps, args.seed, pool_sha[:12]), flush=True)

    t0 = time.time()
    model.train()
    for step in range(1, args.steps + 1):
        img, st, act, mask = sample_batch(eps, norm, args.batch, CHUNK_LEN, rng, device)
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
            rec = dict(step=step, l1=float(l1.detach().cpu()),
                       kl=float(aux["kl"]), loss=float(loss.detach().cpu()),
                       lr=float(sched.get_last_lr()[0]))
            log["loss"].append(rec)
            print("  step %5d loss=%.4f l1=%.4f kl=%.4f lr=%.2e t=%.0fs" % (
                step, rec["loss"], rec["l1"], rec["kl"], rec["lr"],
                time.time() - t0), flush=True)

    ckpt = dict(model=model.state_dict(),
                norm={k: (v.tolist() if isinstance(v, np.ndarray) else v)
                      for k, v in norm.items()},
                config=dict(state_dim=STATE_DIM, act_dim=ACT_DIM, chunk_len=CHUNK_LEN,
                            cam_size=CAM_SIZE, n_demos=args.n, steps=args.steps,
                            seed=args.seed, lr=args.lr, kl_weight=args.kl_weight,
                            mode="dual_camera_temporal", history=2, img_channels=12,
                            dual_camera=True, source_pool_sha256=pool_sha),
                train_log=log)
    torch.save(ckpt, args.out)
    log["elapsed_sec"] = time.time() - t0
    log["ckpt"] = args.out
    log["ckpt_sha256"] = sha256_file(args.out)
    with open(os.path.splitext(args.out)[0] + ".json", "w") as f:
        json.dump(log, f, indent=2, ensure_ascii=False)
    print("[done]", json.dumps({k: log[k] for k in
                                ["elapsed_sec", "ckpt", "ckpt_sha256"]}), flush=True)


if __name__ == "__main__":
    main()
