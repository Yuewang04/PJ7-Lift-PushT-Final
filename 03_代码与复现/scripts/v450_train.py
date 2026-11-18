"""v450 训练: 配方与 v3-c 完全一致, 只把 3 维视觉特征换成修正标定版本 (cal3)。"""
import argparse
import json
import os
import sys
import time
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from act_model import ACT  # noqa: E402
from common import ACT_DIM, ACT_DIR, CAM_SIZE, CHUNK_LEN, DEMO_DIR, STATE_DIM_VIS  # noqa: E402
from v449_train_hist import compute_norm, load_demos, sample_batch  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demos", default=os.path.join(DEMO_DIR, "lift_demos_cal3.hdf5"))
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=1111)
    ap.add_argument("--kl-weight", type=float, default=1e-2)
    ap.add_argument("--device", default="cuda:0")
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    rng = np.random.default_rng(args.seed)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")

    eps = load_demos(args.demos, args.n, "obs/state_cal3")
    norm = compute_norm(eps)
    model = ACT(STATE_DIM_VIS, ACT_DIM, chunk_len=CHUNK_LEN).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.steps,
                                                       eta_min=args.lr * 0.05)
    log = {"args": vars(args), "n_frames": int(sum(len(e["acts"]) for e in eps)),
           "demo_seeds": [e["seed"] for e in eps], "loss": []}
    t0 = time.time()
    best = 1e9
    model.train()
    for step in range(1, args.steps + 1):
        img, st, act, mask = sample_batch(eps, norm, args.batch, CHUNK_LEN, rng,
                                          device, STATE_DIM_VIS, 1)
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
            rec = dict(step=step, l1=float(l1.detach().cpu()), kl=aux["kl"])
            log["loss"].append(rec)
            print(f"  step {step:5d} l1={rec['l1']:.4f} kl={rec['kl']:.4f} "
                  f"t={time.time()-t0:.0f}s", flush=True)
            best = min(best, rec["l1"])

    ckpt = dict(model=model.state_dict(),
                norm={k: (v.tolist() if isinstance(v, np.ndarray) else v)
                      for k, v in norm.items()},
                config=dict(state_dim=STATE_DIM_VIS, act_dim=ACT_DIM, chunk_len=CHUNK_LEN,
                            cam_size=CAM_SIZE, n_demos=args.n, steps=args.steps,
                            seed=args.seed, lr=args.lr, kl_weight=args.kl_weight,
                            mode="cal3", hist=1, img_channels=3),
                train_log=log)
    path = os.path.join(ACT_DIR, f"act_v450_cal3_n{args.n}_seed{args.seed}_s{args.steps}.pt")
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
