"""PJ7 v3.2 原创创新: Contact-Aware Action Chunking (CAC, 接触感知动作块训练)。

动机 (由 27_seed_fail_diagnose.py 的闭环失效诊断给出):
  坏种子 (call seed3333) 的 20/20 失败全部是「末端已到位却不闭合夹爪 / 不抬起」,
  即接触阶段的锐利时序切换失效; 而三个训练种子的 best_l1 几乎相同,
  说明均匀 L1 开环拟合指标根本没有在优化闭环需要的时序。

定量事实 (只用 50 条训练示范, 2850 帧):
  每条示范的夹爪动作都存在一次 -1 -> +1 的翻转 (50/50), 中位在第 17.5 帧;
  但这一决定性事件帧只占 2850 帧的 1.75%, 在均匀 L1 下只拿到 1.75% 的梯度份额。

方法 (只改训练目标, 不改模型 / 状态表示 / 推理 / 评测):
  1) 事件检测: 仅从示范动作标签第 7 维(夹爪) 检测首次 -1 -> +1 翻转 -> t_evt。
     不读物体真值, 不读图像, 不用测试集。
  2) 事件对齐采样: 以固定概率让 chunk 的起始 t = t_evt - k (k ~ U[0,K)),
     使接触事件必然落在动作块内。
  3) 块内时序加权: w_k = 1 + lambda * exp(-|t+k - t_evt| / tau),
     loss = sum(per_step * mask * w) / sum(mask * w)。
  4) 关键可证伪对照 CACR: 把 t_evt 在 episode 之间随机置换 (边际分布完全相同,
     只破坏与真实接触的对应关系)。若 CACR 与 CAC 相当, 则增益只是「改了采样分布」,
     接触事件信息并未被利用, 机制解释被证伪。

所有超参在评测前写入 cac_preregistration.json, 三个训练种子共用一套, 不逐种子调参。
日志记录未加权 l1_raw, 保证 best_l1 与基线可比 (加权 loss 尺度不同, 不可直接比)。
"""
import os
import sys
import json
import time
import argparse
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DEMO_DIR, ACT_DIR, STATE_DIM_VIS, ACT_DIM, CHUNK_LEN, CAM_SIZE
from act_model import ACT
from importlib.machinery import SourceFileLoader

_tr = SourceFileLoader("train_mod", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "02_train_act.py")).load_module()

# ---- 预注册常量: 与 cac_preregistration.json 一致, 评测前固定, 不调 ----
P_EVENT = 0.50          # 事件对齐采样比例
LAMBDA = 3.0            # 事件附近权重倍数
TAU = 4.0               # 块内时序加权宽度(帧)
EVENT_PERM_SEED = 424242  # CACR 随机置换的固定种子(确定、可复现)

CONDS = {
    # cond: (事件对齐采样, 块内加权, 事件来源)
    "CAC":  (True,  True,  "real"),
    "CACS": (True,  False, "real"),   # 消融: 仅事件对齐采样
    "CACW": (False, True,  "real"),   # 消融: 仅块内加权
    "CACR": (True,  True,  "permute"),  # 关键可证伪对照: 事件位置随机置换
    "CACN": (False, False, "none"),   # 口径校验: 与 02_train_act.py 完全等价
}


def detect_contact_events(eps):
    """只从训练示范的动作标签检测接触事件, 不读任何物体状态。"""
    ev = []
    for e in eps:
        g = e["acts"][:, -1]
        s = np.where((g[:-1] < 0) & (g[1:] >= 0))[0]
        ev.append(int(s[0] + 1) if len(s) else int(len(g) // 3))
    return np.asarray(ev, dtype=np.int64)


def build_events(eps, cond):
    ev = detect_contact_events(eps)
    if cond[2] == "permute":
        # 在 episode 之间随机置换: 边际分布与真实事件完全相同, 只破坏对应关系
        r = np.random.default_rng(EVENT_PERM_SEED)
        ev = r.permutation(ev)
    return np.asarray([min(max(int(x), 1), len(e["acts"]) - 1)
                       for x, e in zip(ev, eps)], dtype=np.int64), detect_contact_events(eps)


def sample_batch_cac(eps, norm, events, cond, B, K, rng, device, state_dim):
    align, weighted, _ = cond
    imgs = np.zeros((B, 3, CAM_SIZE, CAM_SIZE), dtype=np.float32)
    states = np.zeros((B, state_dim), dtype=np.float32)
    actions = np.zeros((B, K, ACT_DIM), dtype=np.float32)
    mask = np.zeros((B, K), dtype=np.float32)
    cw = np.ones((B, K), dtype=np.float32)
    for b in range(B):
        i = int(rng.integers(0, len(eps)))
        e = eps[i]
        T = len(e["acts"])
        if align and rng.random() < P_EVENT:
            k = int(rng.integers(0, K))
            t = int(np.clip(events[i] - k, 0, T - 1))
        else:
            t = int(rng.integers(0, T))
        imgs[b] = np.transpose(e["imgs"][t], (2, 0, 1)).astype(np.float32) / 255.0
        states[b] = (e["states"][t] - norm["state_mean"]) / norm["state_std"]
        chunk = (e["acts"][t:t + K] - norm["act_mean"]) / norm["act_std"]
        L = len(chunk)
        actions[b, :L] = chunk
        if L < K:
            actions[b, L:] = chunk[-1]
        mask[b, :L] = 1.0
        if weighted:
            kk = t + np.arange(K)
            cw[b] = 1.0 + LAMBDA * np.exp(-np.abs(kk - events[i]) / TAU)
    return (torch.from_numpy(imgs).to(device),
            torch.from_numpy(states).to(device),
            torch.from_numpy(actions).to(device),
            torch.from_numpy(mask).to(device),
            torch.from_numpy(cw).to(device))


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
    ap.add_argument("--cond", required=True, choices=list(CONDS))
    args = ap.parse_args()

    os.makedirs(ACT_DIR, exist_ok=True)
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    rng = np.random.default_rng(args.seed)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")

    cond = CONDS[args.cond]
    # 状态表示固定为 call, 与基线 act_call 严格单变量对照(只改训练目标)
    state_key = "obs/state_call"
    state_dim = STATE_DIM_VIS
    eps = _tr.load_demos(args.demos, args.n, state_key=state_key)
    events, real_events = build_events(eps, cond)
    norm = _tr.compute_norm(eps)
    model = ACT(state_dim, ACT_DIM, chunk_len=CHUNK_LEN).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(
        opt, T_max=args.steps, eta_min=args.lr * 0.05)

    log = {"args": vars(args), "n_params": n_params,
           "n_frames": int(sum(len(e["acts"]) for e in eps)),
           "demo_seeds": [e["seed"] for e in eps], "loss": [],
           "cac": dict(p_event=P_EVENT, lambda_=LAMBDA, tau=TAU,
                       event_perm_seed=EVENT_PERM_SEED, chunk_len=CHUNK_LEN,
                       align=bool(cond[0]), weighted=bool(cond[1]),
                       event_source=cond[2],
                       real_event_frames=[int(x) for x in real_events],
                       used_event_frames=[int(x) for x in events])}
    print(f"[CAC] cond={args.cond} n_demos={len(eps)} frames={log['n_frames']} "
          f"steps={args.steps} seed={args.seed} device={device}", flush=True)
    t0 = time.time()
    best = 1e9
    model.train()
    for step in range(1, args.steps + 1):
        img, st, act, mask, cw = sample_batch_cac(
            eps, norm, events, cond, args.batch, CHUNK_LEN, rng, device, state_dim)
        pred, aux = model(img, st, actions=act, kl_weight=args.kl_weight, training=True)
        per_step = F.l1_loss(pred, act, reduction="none").mean(dim=-1)
        # l1_raw 与 02_train_act.py 完全同口径, 用于可比的最佳指标与曲线
        l1_raw = (per_step * mask).sum() / mask.sum()
        w = cw * mask
        l1_w = (per_step * w).sum() / w.sum().clamp(min=1e-6)
        loss = l1_w + aux["kl_loss"]
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if step % 100 == 0 or step == 1:
            rec = dict(step=step, l1=float(l1_raw.detach().cpu()),
                       l1_weighted=float(l1_w.detach().cpu()),
                       kl=aux["kl"], loss=float(loss.detach().cpu()),
                       lr=float(sched.get_last_lr()[0]))
            log["loss"].append(rec)
            print(f"  step {step:5d} l1_raw={rec['l1']:.4f} "
                  f"l1_w={rec['l1_weighted']:.4f} kl={rec['kl']:.4f} "
                  f"t={time.time()-t0:.0f}s", flush=True)
            if rec["l1"] < best:
                best = rec["l1"]

    ckpt = dict(model=model.state_dict(),
                norm={k: v.tolist() if isinstance(v, np.ndarray) else v
                      for k, v in norm.items()},
                config=dict(state_dim=state_dim, act_dim=ACT_DIM,
                            chunk_len=CHUNK_LEN, cam_size=CAM_SIZE,
                            n_demos=args.n, steps=args.steps, seed=args.seed,
                            lr=args.lr, kl_weight=args.kl_weight,
                            aug=False, mode="call", img_aug=False,
                            shuffle_vis=False,
                            cac_cond=args.cond, cac=log["cac"]),
                train_log=log)
    path = os.path.join(ACT_DIR, f"act_cac_{args.cond}_n{args.n}_seed{args.seed}.pt")
    torch.save(ckpt, path)
    log["best_l1"] = best
    log["elapsed_sec"] = time.time() - t0
    log["ckpt"] = path
    with open(os.path.join(
            ACT_DIR, f"train_cac_{args.cond}_n{args.n}_seed{args.seed}.json"), "w") as f:
        json.dump(log, f, indent=2, ensure_ascii=False)
    print("[done]", json.dumps(
        {k: log[k] for k in ["best_l1", "elapsed_sec", "ckpt"]}), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
