"""PJ7 必做②(后半): 用示范轨迹训练 ACT。

两档对照 (20 / 50 条示范) 除示范条数外, 架构 / 步数 / 学习率 / 随机种子 / chunk 长度
全部相同, 以便把差异归因于数据量。
"""
import os
import sys
import json
import time
import argparse
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import h5py
import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (DEMO_DIR, ACT_DIR, STATE_DIM, STATE_DIM_AUG, STATE_DIM_VIS,
                    ACT_DIM, CHUNK_LEN, CAM_SIZE)
from act_model import ACT


def load_demos(path, n, state_key="obs/state"):
    eps = []
    with h5py.File(path, "r") as f:
        names = sorted(f["data"].keys())
        for name in names[:n]:
            g = f["data"][name]
            eps.append(dict(
                imgs=g["obs/agentview_image"][:],
                states=g[state_key][:].astype(np.float32),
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


def sample_batch(eps, norm, B, K, rng, device, state_dim, img_aug=False):
    imgs = np.zeros((B, 3, CAM_SIZE, CAM_SIZE), dtype=np.float32)
    states = np.zeros((B, state_dim), dtype=np.float32)
    actions = np.zeros((B, K, ACT_DIM), dtype=np.float32)
    mask = np.zeros((B, K), dtype=np.float32)
    for b in range(B):
        i = int(rng.integers(0, len(eps)))
        e = eps[i]
        t = int(rng.integers(0, len(e["acts"])))
        im = np.transpose(e["imgs"][t], (2, 0, 1)).astype(np.float32) / 255.0
        if img_aug:
            # 光度抖动 + 轻微平移: 只扰动像素, 动作标签与本体状态不变
            im = np.clip(im * float(rng.uniform(0.85, 1.15))
                         + float(rng.uniform(-0.06, 0.06)), 0.0, 1.0)
            dy, dx = int(rng.integers(-3, 4)), int(rng.integers(-3, 4))
            if dy or dx:
                sh = np.zeros_like(im)
                ys0, ys1 = max(0, dy), min(CAM_SIZE, CAM_SIZE + dy)
                xs0, xs1 = max(0, dx), min(CAM_SIZE, CAM_SIZE + dx)
                yd0, xd0 = max(0, -dy), max(0, -dx)
                sh[:, ys0:ys1, xs0:xs1] = im[:, yd0:yd0 + (ys1 - ys0),
                                             xd0:xd0 + (xs1 - xs0)]
                im = sh
        imgs[b] = im
        states[b] = (e["states"][t] - norm["state_mean"]) / norm["state_std"]
        chunk = (e["acts"][t:t + K] - norm["act_mean"]) / norm["act_std"]
        L = len(chunk)
        actions[b, :L] = chunk
        if L < K:
            actions[b, L:] = chunk[-1]
        mask[b, :L] = 1.0
    return (torch.from_numpy(imgs).to(device),
            torch.from_numpy(states).to(device),
            torch.from_numpy(actions).to(device),
            torch.from_numpy(mask).to(device))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demos", default=os.path.join(DEMO_DIR, "lift_demos.hdf5"))
    ap.add_argument("--n", type=int, required=True, help="使用多少条示范 (20 / 50)")
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=1111)
    ap.add_argument("--kl-weight", type=float, default=1e-2)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--aug", action="store_true", help="改进方案: state 追加夹爪->方块相对向量(特权)")
    ap.add_argument("--vis", action="store_true", help="原创改进 VGE: 19 维纯视觉像素目标误差")
    ap.add_argument("--shuffle-vis", action="store_true",
                    help="消融对照: 打乱视觉特征与图像的时间对应, 保留边际分布(控制维度混杂)")
    ap.add_argument("--vis3d", action="store_true", help="VGE-3D: 单目反投影 3D 相对向量(v2)")
    ap.add_argument("--shuffle-vis3d", action="store_true", help="VGE-3D 的打乱消融对照")
    ap.add_argument("--cal", action="store_true", help="v3-a: VGE-Cal 绝对定标 + 逐帧面积跟踪")
    ap.add_argument("--cals", action="store_true", help="v3-b: 绝对定标 + 固定目标点(与v2单变量对照)")
    ap.add_argument("--call", action="store_true", help="v3-c: 绝对定标 + 抓取锁存(主方案)")
    ap.add_argument("--shuffle-cal", action="store_true", help="VGE-Cal 的打乱消融对照")
    ap.add_argument("--img-aug", action="store_true",
                    help="训练侧图像增广: 亮度/对比度抖动 + 随机平移(不改变动作标签)")
    args = ap.parse_args()

    os.makedirs(ACT_DIR, exist_ok=True)
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    rng = np.random.default_rng(args.seed)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")

    if args.call:
        mode, tag = "call", "act_call"
    elif args.cals:
        mode, tag = "cals", "act_cals"
    elif args.shuffle_cal:
        mode, tag = "cal", "act_calshuf"
    elif args.cal:
        mode, tag = "cal", "act_cal"
    elif args.shuffle_vis3d:
        mode, tag = "vis3d", "act_v3dshuf"
    elif args.vis3d:
        mode, tag = "vis3d", "act_v3d"
    elif args.shuffle_vis:
        mode, tag = "vis", "act_shuf"
    elif args.vis:
        mode, tag = "vis", "act_vis"
    elif args.aug:
        mode, tag = "aug", "act_aug"
    else:
        mode, tag = "base", "act"
    state_dim = STATE_DIM if mode == "base" else STATE_DIM_VIS
    state_key = {"base": "obs/state", "aug": "obs/state_aug",
                 "vis": "obs/state_vis", "vis3d": "obs/state_vis3d",
                 "cal": "obs/state_cal", "cals": "obs/state_cals",
                 "call": "obs/state_call"}[mode]
    eps = load_demos(args.demos, args.n, state_key=state_key)
    if args.shuffle_vis or args.shuffle_vis3d or args.shuffle_cal:
        # 只打乱最后 3 维的时间对应关系: 输入维度/边际分布不变, 但目标信息被破坏
        for e in eps:
            v = e["states"][:, 16:19].copy()
            for j in range(3):
                e["states"][:, 16 + j] = rng.permutation(v[:, j])
    norm = compute_norm(eps)
    model = ACT(state_dim, ACT_DIM, chunk_len=CHUNK_LEN).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.steps, eta_min=args.lr * 0.05)

    log = {"args": vars(args), "n_params": n_params,
           "n_frames": int(sum(len(e["acts"]) for e in eps)),
           "demo_seeds": [e["seed"] for e in eps], "loss": []}
    print(f"[train] n_demos={len(eps)} frames={log['n_frames']} params={n_params} "
          f"device={device} steps={args.steps}", flush=True)
    t0 = time.time()
    best = 1e9
    model.train()
    for step in range(1, args.steps + 1):
        img, st, act, mask = sample_batch(eps, norm, args.batch, CHUNK_LEN, rng,
                                          device, state_dim, img_aug=args.img_aug)
        pred, aux = model(img, st, actions=act, kl_weight=args.kl_weight, training=True)
        per_step = F.l1_loss(pred, act, reduction="none").mean(dim=-1)
        l1 = (per_step * mask).sum() / mask.sum()
        loss = l1 + aux["kl_loss"]
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if step % 100 == 0 or step == 1:
            rec = dict(step=step, l1=float(l1.detach().cpu()),
                       kl=aux["kl"], loss=float(loss.detach().cpu()),
                       lr=float(sched.get_last_lr()[0]))
            log["loss"].append(rec)
            print(f"  step {step:5d} loss={rec['loss']:.4f} l1={rec['l1']:.4f} "
                  f"kl={rec['kl']:.4f} lr={rec['lr']:.2e} "
                  f"t={time.time()-t0:.0f}s", flush=True)
            if rec["l1"] < best:
                best = rec["l1"]

    ckpt = dict(model=model.state_dict(),
                norm={k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in norm.items()},
                config=dict(state_dim=state_dim, act_dim=ACT_DIM, chunk_len=CHUNK_LEN,
                            cam_size=CAM_SIZE, n_demos=args.n, steps=args.steps,
                            seed=args.seed, lr=args.lr, kl_weight=args.kl_weight,
                            aug=args.aug, mode=mode, img_aug=args.img_aug,
                            shuffle_vis=bool(args.shuffle_vis or args.shuffle_vis3d
                                             or args.shuffle_cal)),
                train_log=log)
    ia = "_ia" if args.img_aug else ""
    path = os.path.join(ACT_DIR, f"{tag}_n{args.n}_seed{args.seed}{ia}.pt")
    torch.save(ckpt, path)
    log["best_l1"] = best
    log["elapsed_sec"] = time.time() - t0
    log["ckpt"] = path
    suffix = {"act": "", "act_aug": "aug_", "act_vis": "vis_", "act_shuf": "shuf_",
              "act_v3d": "v3d_", "act_v3dshuf": "v3dshuf_",
              "act_cal": "cal_", "act_calshuf": "calshuf_",
              "act_cals": "cals_", "act_call": "call_"}[tag]
    # 多种子训练日志必须带 seed, 否则互相覆盖; 同时保留 v2 旧文件名兼容报告脚本
    names = [f"train_{suffix}n{args.n}_seed{args.seed}{ia}.json"]
    if args.seed == 1111 and not args.img_aug and tag not in ("act_cal", "act_calshuf"):
        names.append(f"train_{suffix}n{args.n}.json")
    for nm in names:
        with open(os.path.join(ACT_DIR, nm), "w") as f:
            json.dump(log, f, indent=2, ensure_ascii=False)
    print("[done]", json.dumps({k: log[k] for k in ["best_l1", "elapsed_sec", "ckpt"]}), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
