"""可控干预实验 (主动干预, 而非观察性归因)。

对 VGE 的 3 维纯视觉目标特征做三类**受控退化**, 其余一切不变:
  - noise : 加高斯噪声 σ, 模拟视觉定位误差
  - delay : 用 k 帧前的估计, 模拟感知/传输延迟
  - zero  : 置零, 剥夺目标信息但保持输入维度不变
  - 另在训练侧有 shuffle-vis 消融(打乱时间对应, 边际分布不变)

若成功率随退化程度单调下降, 则「增益来自目标信息本身」得到因果支持,
而非来自「多了 3 维输入」或「特征分布变化」等混杂解释。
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
from importlib.machinery import SourceFileLoader

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import make_env, TEST_SEEDS, ACT_DIR, EVAL_DIR, CHUNK_LEN
from stats_utils import rate_with_ci, mcnemar_exact

E = SourceFileLoader("eval_act", os.path.join(HERE, "03_eval_act.py")).load_module()

CONDITIONS = [("none", 0.0),
              ("noise", 0.1), ("noise", 0.3), ("noise", 0.6),
              ("delay", 5), ("delay", 15), ("delay", 30),
              ("zero", 0.0)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default=os.path.join(ACT_DIR, "act_v3d_n50_seed1111.pt"))
    ap.add_argument("--state-mode", default="vis3d",
                    choices=["vis", "vis3d", "aug"],
                    help="被扰动的 3 维增广特征属于哪个方案")
    ap.add_argument("--replan", type=int, default=1)
    ap.add_argument("--seeds", nargs="*", type=int, default=None)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--out", default=os.path.join(EVAL_DIR, "intervention.json"))
    args = ap.parse_args()

    seeds = args.seeds if args.seeds else TEST_SEEDS
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    env = make_env()
    model, norm, ck = E.load_model(args.ckpt, device)
    print(f"[intervention] ckpt={args.ckpt} mode={args.state_mode} "
          f"replan={args.replan} seeds={len(seeds)}", flush=True)

    t0 = time.time()
    results, all_rows = {}, {}
    for kind, level in CONDITIONS:
        key = f"{kind}_{level}"
        rows = []
        for seed in seeds:
            rec, _ = E.run_policy(env, "act", model, norm, device, seed,
                                  replan_every=args.replan, state_mode=args.state_mode,
                                  perturb=dict(kind=kind, level=level))
            rows.append(rec)
        all_rows[key] = rows
        s = rate_with_ci(rows)
        s["mean_max_lift"] = round(float(np.mean([r["max_lift"] for r in rows])), 4)
        s["mean_steps"] = round(float(np.mean([r["steps"] for r in rows])), 1)
        s["failure_counts"] = {k: sum(1 for r in rows if r["failure"] == k)
                               for k in sorted(set(r["failure"] for r in rows))}
        results[key] = s
        print(f"  {key:12s} {s['k']:2d}/{s['n']} = {s['rate']:.3f} "
              f"CI95={s['ci95']} lift={s['mean_max_lift']:.3f}", flush=True)

    # 与无扰动条件做 McNemar 精确配对检验
    base = [int(r["success"]) for r in all_rows["none_0.0"]]
    tests = {}
    for key, rows in all_rows.items():
        if key == "none_0.0":
            continue
        tests[key] = mcnemar_exact(base, [int(r["success"]) for r in rows])
    out = dict(config=dict(ckpt=args.ckpt, state_mode=args.state_mode,
                           replan_every=args.replan,
                           test_seeds=seeds, conditions=CONDITIONS,
                           note="只在推理时扰动 VGE 的 3 维视觉特征; 图像/本体状态/权重/初态均不变"),
               results=results, paired_tests_vs_none=tests,
               rollouts=all_rows, elapsed_sec=time.time() - t0)
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("=== paired tests vs none ===", json.dumps(tests, indent=2), flush=True)
    print(f"[done] {time.time()-t0:.0f}s -> {args.out}", flush=True)
    env.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
