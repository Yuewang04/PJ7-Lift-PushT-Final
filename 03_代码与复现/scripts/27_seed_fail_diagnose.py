"""v3.1 诊断: 训练种子方差到底坏在哪个环节?

背景
----
6.3 节发现 3 个独立训练种子的闭环成功率差异 (call 80/5/0%, vis3d 25/95/25%)
远大于方法间差异。但"BC 不稳定"只是复述现象, 不是机理。本脚本不重新跑仿真,
只读已保存的逐 episode rollout, 把失败按「末端是否已到位」拆开:

  final_grasp_dist < NEAR_D (0.10 m, 与评测口径 GRASP_DIST_MAX 一致)
      -> 末端已经贴到 cube 却 max_lift≈0: 接触/抓取阶段时序失效
  final_grasp_dist >= NEAR_D
      -> 末端根本没到目标附近: 定位/接近阶段失效

若不同训练种子的这两类占比显著不同, 就能把「种子敏感性」定位到具体子环节,
并决定推理侧机制该改位置还是改时序。所有数据来自既有 JSON, 不新增评测口径。
"""
import os
import json
import glob
import collections

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np

from common import EVAL_DIR, GRASP_DIST_MAX

NEAR_D = GRASP_DIST_MAX          # 0.10 m, 直接复用预先固定的评测常量
INPUTS = ["eval_v3_multiseed.json", "eval_v3_imgaug.json"]


def classify(rec):
    """只用 episode 结束时可得的量分类, 不看物体真值以外的任何东西。"""
    if rec.get("success"):
        return "success"
    near = float(rec.get("final_grasp_dist", 9.9)) < NEAR_D
    lift = float(rec.get("max_lift", 0.0))
    if near and lift < 0.03:
        return "到位但未抓取/未抬起"
    if near:
        return "到位但抬升或保持失败"
    if lift < 0.03:
        return "未接近目标(末端跑偏)"
    return "已抬起但未稳定保持"


def main():
    rows = []
    src = []
    for fn in INPUTS:
        p = os.path.join(EVAL_DIR, fn)
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        rows.extend(d.get("rollouts", []))
        src.append(fn)
    # 排除 HOLDOUT_ / IA_ 之外的口径混杂: 这里就是要看这两组, 但保留标签区分
    by = collections.defaultdict(list)
    for r in rows:
        by[r["method"]].append(r)

    groups = {}
    for m in sorted(by):
        rs = by[m]
        cnt = collections.Counter(classify(r) for r in rs)
        n = len(rs)
        ok = sum(1 for r in rs if r["success"])
        failures = [r for r in rs if not r["success"]]
        gd = np.asarray([float(r.get("final_grasp_dist", np.nan)) for r in rs])
        lift = np.asarray([float(r.get("max_lift", np.nan)) for r in rs])
        near_fail = sum(1 for r in failures
                        if float(r.get("final_grasp_dist", 9.9)) < NEAR_D)
        groups[m] = dict(
            n_episodes=n, n_success=ok, success_rate=ok / n,
            failure_types={k: int(v) for k, v in sorted(cnt.items())},
            n_failures=len(failures),
            n_near_but_failed=near_fail,
            frac_near_but_failed=round(near_fail / len(failures), 4) if failures else None,
            mean_final_grasp_dist=round(float(np.nanmean(gd)), 4),
            mean_max_lift=round(float(np.nanmean(lift)), 4),
            median_final_grasp_dist=round(float(np.nanmedian(gd)), 4),
            train_seed=int(rs[0].get("train_seed", -1)),
            state_mode=rs[0].get("state_mode", "?"))

    # 按表示聚合: 同一训练种子下, 失败类型是否随种子翻转
    per_mode = collections.defaultdict(list)
    for m, g in groups.items():
        if m.startswith(("HOLDOUT_", "IA_")):
            continue
        per_mode[g["state_mode"]].append(g)

    out = dict(
        config=dict(inputs=src, near_dist=NEAR_D,
                    note=("NEAR_D 直接取 GRASP_DIST_MAX, 未针对本诊断调参; "
                          "final_grasp_dist 只用于离线归因, 不参与任何成功判定")),
        groups=groups,
        per_mode_seeds={
            mode: [dict(train_seed=g["train_seed"],
                        success_rate=g["success_rate"],
                        failure_types=g["failure_types"],
                        frac_near_but_failed=g["frac_near_but_failed"])
                   for g in sorted(gs, key=lambda x: x["train_seed"])]
            for mode, gs in sorted(per_mode.items())},
        interpretation=(
            "若某训练种子的失败几乎全是「未接近目标(末端跑偏)」, 瓶颈在接近阶段定位; "
            "若几乎全是「到位但未抓取/未抬起」, 瓶颈在接触阶段时序, "
            "位置伺服类机制先验上无法修复后者。"))
    p = os.path.join(EVAL_DIR, "seed_fail_diagnose.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("[27] wrote", p, "groups", len(groups), flush=True)
    for m, g in groups.items():
        print(f"  {m:28s} ok={g['n_success']:2d}/{g['n_episodes']:2d} "
              f"near_fail={g['n_near_but_failed']:2d}/{g['n_failures']:2d} "
              f"gd={g['mean_final_grasp_dist']:.3f} lift={g['mean_max_lift']:.3f} "
              f"{g['failure_types']}", flush=True)


if __name__ == "__main__":
    main()
