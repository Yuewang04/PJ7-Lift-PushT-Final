"""v454 (Lift) dual-camera training: agentview(3ch) + wrist(3ch) = 6ch input.

Everything frozen to v450 cal3 regimen except the image input which now
concatenates the backfilled wrist camera. Same 50 demos / 4000 steps / batch 32 /
lr 3e-4 / chunk 32 / state_cal3 / kl 1e-2. Only single DOF = dual-camera input.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import h5py  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/scripts")
from act_model import ACT  # noqa: E402
from common import ACT_DIM, ACT_DIR, CAM_SIZE, CHUNK_LEN, STATE_DIM_VIS  # noqa: E402


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_demos(path, n):
    eps = []
    with h5py.File(path, "r") as f:
        for name in sorted(f["data"].keys())[:n]:
            g = f["data"][name]
            eps.append(dict(
                av=g["obs/agentview_image"][:],
                wrist=g["obs/wrist_image"][:],
                states=g["obs/state_cal3"][:].astype(np.float32),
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


def sample_batch(eps, norm, B, K, rng, device):
    imgs = np.zeros((B, 6, CAM_SIZE, CAM_SIZE), dtype=np.float32)
    states = np.zeros((B, STATE_DIM_VIS), dtype=np.float32)
    actions = np.zeros((B, K, ACT_DIM), dtype=np.float32)
    mask = np.zeros((B, K), dtype=np.float32)
    for b in range(B):
        e = eps[int(rng.integers(0, len(eps)))]
        t = int(rng.integers(0, len(e["acts"])))
        imgs[b, :3] = to_chw(e["av"][t])
        imgs[b, 3:] = to_chw(e["wrist"][t])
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
    ap.add_argument("--demos", default="/personal/wy/13_PJ7_Lift_ACT/02_demos/lift_demos_cal3_wrist.hdf5")
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--kl-weight", type=float, default=1e-2)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--init", default=None, help="warm-start ckpt (model+norm)")
    ap.add_argument("--freeze-backbone", action="store_true")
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
    model = ACT(STATE_DIM_VIS, ACT_DIM, chunk_len=CHUNK_LEN, img_channels=6).to(device)
    if args.init:
        ck = torch.load(args.init, map_location="cpu", weights_only=False)
        model.load_state_dict(ck["model"])
        norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
        print("[finetune] warm-start from %s (inherit v456 norm)" % args.init, flush=True)
    else:
        norm = compute_norm(eps)
    if args.freeze_backbone:
        frozen = 0
        for name, p in model.named_parameters():
            if name.startswith("backbone"):
                p.requires_grad_(False)
                frozen += p.numel()
        print("[finetune] frozen backbone params=%d" % frozen, flush=True)
    n_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(
        opt, T_max=args.steps, eta_min=args.lr * 0.05)

    log = dict(args=vars(args), n_params=n_params,
               n_frames=int(sum(len(e["acts"]) for e in eps)),
               demo_seeds=[e["seed"] for e in eps],
               source_pool_sha256=pool_sha, loss=[])
    print("[train] dual-cam n=%d frames=%d params=%d steps=%d seed=%d sha=%s" % (
        args.n, log["n_frames"], n_params, args.steps, args.seed, pool_sha[:12]), flush=True)

    t0 = time.time()
    best = 1e9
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
        if step % 400 == 0 or step == 1:
            rec = dict(step=step, l1=float(l1.detach().cpu()), kl=float(aux["kl"]))
            log["loss"].append(rec)
            print("  step %5d l1=%.4f kl=%.4f t=%.0fs" % (
                step, rec["l1"], rec["kl"], time.time() - t0), flush=True)
            best = min(best, rec["l1"])

    ckpt = dict(model=model.state_dict(),
                norm={k: (v.tolist() if isinstance(v, np.ndarray) else v)
                      for k, v in norm.items()},
                config=dict(state_dim=STATE_DIM_VIS, act_dim=ACT_DIM,
                            chunk_len=CHUNK_LEN, cam_size=CAM_SIZE,
                            n_demos=args.n, steps=args.steps, seed=args.seed,
                            lr=args.lr, kl_weight=args.kl_weight, mode="cal3",
                            img_channels=6, dual_camera=True,
                            init_from=args.init, freeze_backbone=args.freeze_backbone,
                            source_pool_sha256=pool_sha),
                train_log=log)
    torch.save(ckpt, args.out)
    log.update(best_l1=best, elapsed_sec=time.time() - t0,
               ckpt=args.out, ckpt_sha256=sha256_file(args.out))
    with open(os.path.splitext(args.out)[0] + ".json", "w") as f:
        json.dump(log, f, indent=2, ensure_ascii=False)
    print("[done]", json.dumps({k: log[k] for k in
                                ["best_l1", "elapsed_sec", "ckpt_sha256"]}), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise
