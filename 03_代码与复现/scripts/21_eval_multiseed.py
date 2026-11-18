"""v3 多种子评测: 把 v2 的「单训练种子」软肋补成真实重复实验。

复用 03_eval_act.py 的 run_policy / load_model, 保证评测口径与 v1/v2 完全一致,
只额外把 train_seed 写进每条 rollout, 便于统计脚本按训练种子聚合。
"""
import os
import sys
import json
import time
import glob
import argparse
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (make_env, TEST_SEEDS, EVAL_DIR, ACT_DIR, CHUNK_LEN,
                    mode_of_config, LIFT_MARGIN, HOLD_STEPS, MAX_STEPS)
from importlib.machinery import SourceFileLoader

_eval = SourceFileLoader("eval_mod", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "03_eval_act.py")).load_module()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpts", nargs="*", default=None)
    ap.add_argument("--seeds", nargs="*", type=int, default=None)
    ap.add_argument("--replan-list", nargs="*", type=int, default=[1])
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--out-prefix", default="eval_v3_multiseed")
    ap.add_argument("--label-prefix", default="",
                    help="给 method 名加前缀, 用于把留存初态诊断与正式多种子评测隔离")
    args = ap.parse_args()

    os.makedirs(EVAL_DIR, exist_ok=True)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    seeds = args.seeds if args.seeds else TEST_SEEDS
    ckpts = args.ckpts if args.ckpts else sorted(
        glob.glob(os.path.join(ACT_DIR, "act_*.pt")))
    env = make_env()
    all_rows, summaries = [], {}
    t0 = time.time()
    for p in ckpts:
        model, norm, ck = _eval.load_model(p, device)
        cfg = ck["config"]
        mode = mode_of_config(cfg)
        tseed = int(cfg.get("seed", 1111))
        for replan in args.replan_list:
            # CAC 训练脚本在 config 里写入 cac_cond; 未显式给 label-prefix 时
            # 自动按条件生成前缀, 避免同一训练种子的不同条件互相覆盖 label。
            auto = (f"{cfg['cac_cond']}_" if cfg.get("cac_cond")
                    and not args.label_prefix else "")
            label = (f"{args.label_prefix}{auto}ACT_{mode}_n{cfg['n_demos']}"
                     f"_s{tseed}_r{replan}")
            rows = []
            print(f"=== {label} ({os.path.basename(p)}) ===", flush=True)
            for seed in seeds:
                rec, _ = _eval.run_policy(env, "act", model, norm, device, seed,
                                          replan_every=replan, state_mode=mode)
                rec["method"] = label
                rec["train_seed"] = tseed
                rec["state_mode"] = mode
                rec["ckpt"] = os.path.basename(p)
                rows.append(rec)
                all_rows.append(rec)
                print(f"  seed={seed} {'OK ' if rec['success'] else 'FAIL'} "
                      f"steps={rec['steps']:3d} max_lift={rec['max_lift']:+.3f} "
                      f"{rec['failure']}", flush=True)
            n_ok = sum(r["success"] for r in rows)
            summaries[label] = dict(
                n_episodes=len(rows), n_success=n_ok, success_rate=n_ok / len(rows),
                train_seed=tseed, state_mode=mode, replan_every=replan,
                mean_max_lift=float(np.mean([r["max_lift"] for r in rows])),
                mean_steps=float(np.mean([r["steps"] for r in rows])),
                ckpt=os.path.basename(p))
            print(f"  -> {label}: {n_ok}/{len(rows)} = {n_ok/len(rows):.3f}\n", flush=True)
    env.close()

    out = dict(config=dict(test_seeds=seeds, lift_margin=LIFT_MARGIN,
                           hold_steps=HOLD_STEPS, max_steps=MAX_STEPS,
                           replan_list=args.replan_list, n_ckpts=len(ckpts),
                           label_prefix=args.label_prefix),
               summaries=summaries, rollouts=all_rows, elapsed_sec=time.time() - t0)
    with open(os.path.join(EVAL_DIR, f"{args.out_prefix}.json"), "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("[done]", json.dumps({k: v["success_rate"] for k, v in summaries.items()},
                               indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
