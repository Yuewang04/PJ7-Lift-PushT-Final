"""推T 正面主线: Semantic-Mask Distilled ACT (SMD-ACT)。

链条(每一步都可核验):
  1) 官方 206 条人类示范 + 现有 RGB-ACT 0/20 (保留, 作为负面基线);
  2) 视觉最近邻检索 VNN 2/20 (零训练, 证明示范本身可用);
  3) 模型预测规划教师 MPC (仿真内用公开 _set_state / block 位姿评分);
  4) 用教师在**训练初态** 5000..5059 上采集轨迹, 把 RGB 帧转成 3 通道语义 mask
     (T / goal / agent), 消除纹理与光照; 训练精简 ACT (学生只读图像 + agent_pos);
  5) 在**固定测试初态** 10000..10019 上按原口径评测。

原创点: 把 Lift 主线「视觉几何结构化」迁移到接触任务 —— 不喂 RGB, 喂语义 mask,
再用仅仿真可用的规划教师做蒸馏。教师读仿真状态, 学生不读物体真值。

用法: --mode collect | train | eval
"""
import os
import sys
import json
import time
import argparse

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import cv2
import h5py
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import importlib.util
spec = importlib.util.spec_from_file_location(
    "mpc_teacher", os.path.join(ROOT, "scripts", "41_pusht_mpc_teacher.py"))
mpc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mpc)

TEST_SEEDS = list(range(10000, 10020))
TRAIN_SEEDS = list(range(5000, 5060))
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
CAM = 96


def semantic_mask(im):
    """RGB -> 3x96x96 uint8: [T, goal, agent]。只用颜色, 不读任何真值。"""
    r, g, b = (im[..., i].astype(int) for i in range(3))
    chroma = np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b])
    green = (g > r + 25) & (g > b + 25)
    blue = (b > r + 45) & (b > g + 25)
    bluish = (b > r + 12) & (b > g + 5) & (r > 70) & (r < 220)
    grayish = (chroma <= 20) & (r > 95) & (r < 215)
    tee = (bluish | grayish) & ~green & ~blue
    out = np.stack([tee, green, blue], axis=-1).astype(np.uint8) * 255
    return out


# ---------------------------------------------------------------- collect
def collect(args):
    from pymunk import Vec2d
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    u = env.unwrapped
    u.n_sub = int(1 / (u.dt * u.control_hz))
    path = os.path.join(PDIR, "smd_teacher_data.hdf5")
    frames, agents, acts, rewards, epids = [], [], [], [], []
    eps = []
    t0 = time.time()
    for ei, seed in enumerate(TRAIN_SEEDS):
        rng = np.random.default_rng(int(seed))
        obs, info = env.reset(seed=seed)
        a = np.asarray(obs["agent_pos"], np.float64)
        hold, max_hold, max_cov, cov, success = 0, 0, 0.0, 0.0, False
        last_pose, stale, n_restart = None, 0, 0
        buf = []
        for t in range(MAX_STEPS):
            if t % args.K == 0:
                st = mpc.get_state(u)
                cur_pose = np.array([st[2], st[3], st[4]])
                if last_pose is not None:
                    dpos = np.linalg.norm(cur_pose[:2] - last_pose[:2])
                    dang = abs(mpc.wrap(cur_pose[2] - last_pose[2]))
                    stale = stale + 1 if (dpos < 3.0 and dang < 0.03) else 0
                last_pose = cur_pose
                if stale >= 2:
                    al = float(rng.uniform(0, 2 * np.pi))
                    a = np.clip(cur_pose[:2] + 150 * np.array([np.cos(al), np.sin(al)]),
                                0.0, 512.0)
                    stale, n_restart = 0, n_restart + 1
                else:
                    a, _ = mpc.plan(u, st, H=args.H)
            im = np.asarray(obs["pixels"], np.uint8)
            buf.append((semantic_mask(im),
                        np.asarray(obs["agent_pos"], np.float32),
                        np.asarray(a, np.float32)))
            obs, r, term, trunc, info = env.step(a.astype(np.float32))
            cov = float(r)
            max_cov = max(max_cov, cov)
            hold = hold + 1 if cov >= COV_TH else 0
            max_hold = max(max_hold, hold)
            if hold >= HOLD_STEPS:
                success = True
                buf.append((semantic_mask(np.asarray(obs["pixels"], np.uint8)),
                            np.asarray(obs["agent_pos"], np.float32),
                            np.asarray(a, np.float32)))
                break
            if term or trunc:
                break
        for m, ag, ac in buf:
            frames.append(m)
            agents.append(ag)
            acts.append(ac)
            rewards.append(0.0)     # 占位, 逐帧 reward 不参与训练
            epids.append(ei)
        eps.append(dict(seed=int(seed), n_frames=len(buf), success=bool(success),
                        max_coverage=round(max_cov, 4), max_hold=int(max_hold),
                        n_restarts=int(n_restart)))
        print(f"  [collect {ei+1}/{len(TRAIN_SEEDS)}] seed={seed} "
              f"frames={len(buf)} {'OK ' if success else '-- '} "
              f"maxcov={max_cov:.3f} t={time.time()-t0:.0f}s", flush=True)
    env.close()
    F = np.stack(frames).transpose(0, 3, 1, 2)     # (N,3,96,96)
    A = np.stack(agents).astype(np.float32)
    AC = np.stack(acts).astype(np.float32)
    E = np.asarray(epids, np.int32)
    with h5py.File(path, "w") as f:
        g = f.create_group("data")
        g.create_dataset("masks", data=F, compression="lzf")
        g.create_dataset("agents", data=A, compression="lzf")
        g.create_dataset("actions", data=AC, compression="lzf")
        g.create_dataset("episode_index", data=E, compression="lzf")
    meta = dict(protocol="MPC teacher rollouts on TRAIN seeds 5000..5059",
                teacher="41_pusht_mpc_teacher.plan (simulation-state scoring)",
                student_input="3-channel semantic mask (T/goal/agent) + agent_pos",
                n_frames=int(len(F)), n_episodes=len(eps),
                n_teacher_success=sum(x["success"] for x in eps),
                episodes=eps, elapsed_sec=time.time() - t0)
    with open(os.path.join(PDIR, "smd_data_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(f"[collect] frames={len(F)} teacher_success={meta['n_teacher_success']}"
          f"/{len(eps)} -> {path}", flush=True)


# ---------------------------------------------------------------- train
def train(args):
    import torch
    import torch.nn.functional as F
    from act_model import ACT
    with h5py.File(os.path.join(PDIR, "smd_teacher_data.hdf5"), "r") as f:
        g = f["data"]
        M = g["masks"][:].astype(np.float32) / 255.0      # (N,3,96,96)
        AG = g["agents"][:].astype(np.float32)
        AC = g["actions"][:].astype(np.float32)
    torch.manual_seed(args.seed)
    rng = np.random.default_rng(args.seed)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    norm = dict(state_mean=AG.mean(0), state_std=AG.std(0) + 1e-4,
                act_mean=AC.mean(0), act_std=AC.std(0) + 1e-4)
    model = ACT(2, 2, chunk_len=args.chunk).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.steps,
                                                       eta_min=args.lr * 0.05)
    log = dict(args=vars(args), n_frames=int(len(M)),
               n_params=sum(p.numel() for p in model.parameters()), loss=[])
    print(f"[train] frames={len(M)} chunk={args.chunk} device={device}", flush=True)
    t0 = time.time()
    model.train()
    N, K = len(M), args.chunk
    for step in range(1, args.steps + 1):
        idx = rng.integers(0, N, size=args.batch)
        im = torch.from_numpy(M[idx]).to(device)
        st = torch.from_numpy((AG[idx] - norm["state_mean"]) / norm["state_std"]).to(device)
        ac = np.stack([AC[min(i + k, N - 1)] for i in idx for k in range(K)])
        ac = ac.reshape(args.batch, K, 2)
        ac = torch.from_numpy((ac - norm["act_mean"]) / norm["act_std"]).to(device)
        pred, aux = model(im, st, actions=ac, kl_weight=1e-2, training=True)
        loss = F.l1_loss(pred, ac) + aux["kl_loss"]
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if step % 500 == 0 or step == 1:
            log["loss"].append(dict(step=step, loss=float(loss.detach().cpu())))
            print(f"  step {step:5d} loss={float(loss.detach().cpu()):.4f} "
                  f"t={time.time()-t0:.0f}s", flush=True)
    ck = dict(model=model.state_dict(),
              norm={k: v.tolist() for k, v in norm.items()},
              config=dict(task="pusht_smd", state_dim=2, act_dim=2,
                          chunk_len=args.chunk, cam_size=CAM, img_channels=3,
                          steps=args.steps, seed=args.seed, lr=args.lr,
                          n_frames=int(len(M))), train_log=log)
    path = os.path.join(PDIR, f"act_smd_seed{args.seed}.pt")
    torch.save(ck, path)
    log["elapsed_sec"] = time.time() - t0
    log["ckpt"] = path
    with open(os.path.join(PDIR, "train_smd.json"), "w") as f:
        json.dump(log, f, indent=2)
    print("[train done]", path, flush=True)


# ---------------------------------------------------------------- eval
def eval_smd(args):
    import torch
    from act_model import ACT
    ck = torch.load(os.path.join(PDIR, f"act_smd_seed{args.seed}.pt"),
                    map_location=args.device, weights_only=False)
    cfg = ck["config"]
    model = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"]).to(args.device)
    model.load_state_dict(ck["model"])
    model.eval()
    norm = {k: np.asarray(v, np.float32) for k, v in ck["norm"].items()}
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    out = dict(config=dict(test_seeds=TEST_SEEDS, cov_threshold=COV_TH,
                           hold_steps=HOLD_STEPS, max_steps=MAX_STEPS,
                           ckpt=f"act_smd_seed{args.seed}.pt",
                           student_input="semantic mask + agent_pos (no object truth)"),
               summaries={}, rollouts=[])
    for replan in (1, args.chunk):
        rows = []
        label = f"SMD_ACT_r{replan}"
        for s in TEST_SEEDS:
            obs, info = env.reset(seed=s)
            hold, max_hold, max_cov, cov = 0, 0, 0.0, 0.0
            official, success = False, False
            pred = None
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
    with open(os.path.join(PDIR, "eval_pusht_smd.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("[eval done]", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["collect", "train", "eval"])
    ap.add_argument("--K", type=int, default=6)
    ap.add_argument("--H", type=int, default=24)
    ap.add_argument("--steps", type=int, default=8000)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=1111)
    ap.add_argument("--chunk", type=int, default=8)
    ap.add_argument("--device", default="cuda:0")
    args = ap.parse_args()
    {"collect": collect, "train": train, "eval": eval_smd}[args.mode](args)


if __name__ == "__main__":
    main()
