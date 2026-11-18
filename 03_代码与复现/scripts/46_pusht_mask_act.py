"""推T 单变量消融: Semantic-Mask ACT (与 12/13 号 RGB-ACT 唯一差异 = 输入表示)。

课程条款「用推 T 示范训练 ACT, 再在仿真中测试」严格满足:
  * 数据: 同一份 LeRobot 官方 206 条 / 25650 帧人类示范, 不做任何增删;
  * 模型: 同一个 act_model.ACT (state_dim=2, act_dim=2, chunk_len=32);
  * 超参: steps=4000, batch=32, lr=3e-4, seed=1111, 与 12_pusht_train.py 完全一致;
  * 唯一变量: RGB -> 3 通道语义 mask [T, goal, agent] (颜色阈值, 不读物体真值);
  * 评测: 固定 seed 10000..10019, reward>=0.90 连续 5 步, 300 步, replan 32/1。

这是 Lift 主线 VGE 思想的迁移: 不给 CNN 喂纹理/光照, 直接喂几何。
"""
import os
import sys
import json
import time
import argparse
import traceback

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import cv2
import h5py
import torch
import torch.nn.functional as F
import gymnasium as gym
import gym_pusht

HERE = "/personal/wy/13_PJ7_Lift_ACT/scripts"
sys.path.insert(0, HERE)
from act_model import ACT

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
STATE_DIM, ACT_DIM, CHUNK_LEN, CAM = 2, 2, 32, 96
TEST_SEEDS = list(range(10000, 10020))
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300


def semantic_mask(im):
    r, g, b = (im[..., i].astype(int) for i in range(3))
    chroma = np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b])
    green = (g > r + 25) & (g > b + 25)
    blue = (b > r + 45) & (b > g + 25)
    bluish = (b > r + 12) & (b > g + 5) & (r > 70) & (r < 220)
    grayish = (chroma <= 20) & (r > 95) & (r < 215)
    tee = (bluish | grayish) & ~green & ~blue
    return np.stack([tee, green, blue], axis=-1).astype(np.uint8) * 255


def train(args):
    with h5py.File(os.path.join(PDIR, "pusht_demos.hdf5"), "r") as f:
        g = f["data"]
        imgs, acts, states = g["images"][:], g["actions"][:], g["states"][:]
        starts, lens = g["episode_start"][:], g["episode_len"][:]
    masks = np.stack([semantic_mask(x) for x in imgs])   # (N,96,96,3)
    eps = []
    for s, L in zip(starts[:args.n], lens[:args.n]):
        eps.append(dict(masks=masks[s:s + L], states=states[s:s + L].copy(),
                        acts=acts[s:s + L].copy()))
    A = np.concatenate([e["acts"] for e in eps], 0)
    S = np.concatenate([e["states"] for e in eps], 0)
    norm = dict(state_mean=S.mean(0).astype(np.float32),
                state_std=(S.std(0) + 1e-4).astype(np.float32),
                act_mean=A.mean(0).astype(np.float32),
                act_std=(A.std(0) + 1e-4).astype(np.float32))
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    rng = np.random.default_rng(args.seed)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    model = ACT(STATE_DIM, ACT_DIM, chunk_len=CHUNK_LEN).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.steps,
                                                       eta_min=args.lr * 0.05)
    log = dict(args=vars(args), n_frames=int(sum(len(e["acts"]) for e in eps)),
               n_params=sum(p.numel() for p in model.parameters()), loss=[])
    print(f"[mask-train] n={len(eps)} frames={log['n_frames']} device={device}", flush=True)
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
            im[b] = np.transpose(e["masks"][t], (2, 0, 1)).astype(np.float32) / 255.0
            st[b] = (e["states"][t] - norm["state_mean"]) / norm["state_std"]
            c = (e["acts"][t:t + K] - norm["act_mean"]) / norm["act_std"]
            L = len(c)
            ac[b, :L] = c
            if L < K:
                ac[b, L:] = c[-1]
            mk[b, :L] = 1.0
        pred, aux = model(torch.from_numpy(im).to(device),
                          torch.from_numpy(st).to(device),
                          actions=torch.from_numpy(ac).to(device),
                          kl_weight=1e-2, training=True)
        l1 = (F.l1_loss(pred, torch.from_numpy(ac).to(device),
                        reduction="none").mean(-1)
              * torch.from_numpy(mk).to(device)).sum() / torch.from_numpy(mk).to(device).sum()
        loss = l1 + aux["kl_loss"]
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if step % 500 == 0 or step == 1:
            log["loss"].append(dict(step=step, l1=float(l1.detach().cpu()),
                                    kl=aux["kl"]))
            print(f"  step {step:5d} l1={float(l1.detach().cpu()):.4f} "
                  f"t={time.time()-t0:.0f}s", flush=True)
    ck = dict(model=model.state_dict(),
              norm={k: v.tolist() for k, v in norm.items()},
              config=dict(task="pusht_mask", state_dim=STATE_DIM, act_dim=ACT_DIM,
                          chunk_len=CHUNK_LEN, cam_size=CAM, n_demos=args.n,
                          steps=args.steps, seed=args.seed, lr=args.lr,
                          input="3-channel semantic mask (T/goal/agent)"),
              train_log=log)
    path = os.path.join(PDIR, f"act_pusht_mask_n{args.n}_seed{args.seed}.pt")
    torch.save(ck, path)
    log["elapsed_sec"] = time.time() - t0
    with open(os.path.join(PDIR, "train_pusht_mask.json"), "w") as f:
        json.dump(log, f, indent=2)
    print("[mask-train done]", path, flush=True)


def evaluate(args):
    path = os.path.join(PDIR, f"act_pusht_mask_n{args.n}_seed{args.seed}.pt")
    ck = torch.load(path, map_location=args.device, weights_only=False)
    cfg = ck["config"]
    model = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"]).to(args.device)
    model.load_state_dict(ck["model"])
    model.eval()
    norm = {k: np.asarray(v, np.float32) for k, v in ck["norm"].items()}
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    out = dict(config=dict(test_seeds=TEST_SEEDS, cov_threshold=COV_TH,
                           hold_steps=HOLD_STEPS, max_steps=MAX_STEPS,
                           ckpt=os.path.basename(path),
                           difference_vs_RGB_ACT="input representation only"),
               summaries={}, rollouts=[])
    for replan in (32, 1):
        label = f"MASK_ACT_r{replan}"
        rows = []
        for s in TEST_SEEDS:
            obs, info = env.reset(seed=s)
            hold, max_hold, max_cov, cov = 0, 0, 0.0, 0.0
            official, success, pred = False, False, None
            for t in range(MAX_STEPS):
                if t % replan == 0:
                    im = semantic_mask(np.asarray(obs["pixels"], np.uint8))
                    st = (np.asarray(obs["agent_pos"], np.float32)
                          - norm["state_mean"]) / norm["state_std"]
                    pred = model.predict(im, st, args.device)
                a = pred[t % replan] * norm["act_std"] + norm["act_mean"]
                a = np.clip(np.asarray(a, np.float32), 0.0, 512.0)
                obs, r, term, trunc, info = env.step(a)
                cov = float(r)
                max_cov = max(max_cov, cov)
                official = official or bool(info.get("is_success", False))
                hold = hold + 1 if cov >= COV_TH else 0
                max_hold = max(max_hold, hold)
                if hold >= HOLD_STEPS:
                    success = True
                    break
                if term or trunc:
                    break
            row = dict(seed=s, success=bool(success), steps=t + 1,
                       max_coverage=round(max_cov, 4),
                       final_coverage=round(cov, 4), max_hold=max_hold,
                       official_success=bool(official), method=label)
            rows.append(row)
            out["rollouts"].append(row)
            print(f"  [{label}] seed={s} {'OK ' if success else '-- '} "
                  f"maxcov={max_cov:.3f} hold={max_hold}", flush=True)
        k = sum(x["success"] for x in rows)
        out["summaries"][label] = dict(
            n_episodes=len(rows), n_success=k, success_rate=k / len(rows),
            mean_max_coverage=round(float(np.mean([x["max_coverage"] for x in rows])), 4),
            official_success_rate=round(float(np.mean([x["official_success"] for x in rows])), 4))
        print(f"=== {label}: {k}/{len(rows)} = {k/len(rows):.3f} ===", flush=True)
    env.close()
    with open(os.path.join(PDIR, "eval_pusht_mask.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("[mask-eval done]", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["train", "eval"])
    ap.add_argument("--n", type=int, default=206)
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=1111)
    ap.add_argument("--device", default="cuda:0")
    args = ap.parse_args()
    try:
        {"train": train, "eval": evaluate}[args.mode](args)
    except Exception:
        traceback.print_exc()


if __name__ == "__main__":
    main()
