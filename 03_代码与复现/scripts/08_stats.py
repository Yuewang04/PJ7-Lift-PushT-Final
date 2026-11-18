"""统计汇总: Wilson 95% CI、McNemar 配对检验、多种子均值±标准差。

读取 04_eval 下的主评测 / 多种子评测 / 干预实验, 输出 05_report/stats.json,
供报告脚本引用。所有检验都在同一批固定初态上配对进行。
"""
import os
import sys
import json
import glob
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import EVAL_DIR, REPORT_DIR
from stats_utils import wilson_ci, mcnemar_exact, aggregate_seeds

KEY_PAIRS = [
    ("ACT_n20_r32", "ACT_n50_r32", "示范数量 20→50（基线）"),
    ("ACT_v3d_n20_r32", "ACT_v3d_n50_r32", "示范数量 20→50（VGE-3D）"),
    ("ACT_n50_r32", "ACT_v3d_n50_r32", "输入: 纯RGB→VGE-3D 纯视觉目标定位"),
    ("ACT_v3dshuf_n50_r32", "ACT_v3d_n50_r32", "消融: 打乱VGE-3D特征→真实特征"),
    ("ACT_v3d_n50_r32", "ACT_aug_n50_r32", "VGE-3D→特权向量（上界）"),
    ("ACT_v3d_n50_r32", "ACT_v3d_n50_r1", "动作块执行长度 32→1（VGE-3D）"),
    ("ACT_aug_n50_r32", "ACT_aug_n50_r1", "动作块执行长度 32→1（特权版）"),
    ("ACT_vis_n50_r32", "ACT_v3d_n50_r32", "表示选择: VGE-pix→VGE-3D"),
    ("ACT_n50_r1", "ACT_v3d_n50_r1", "输入: 纯RGB→VGE-3D（每步重规划）"),
]


def paired(rollouts, m1, m2):
    d = {(r["method"], int(r["seed"])): int(r["success"]) for r in rollouts}
    s1 = {s for (m, s) in d if m == m1}
    s2 = {s for (m, s) in d if m == m2}
    common = sorted(s1 & s2)
    if not common:
        return None
    return [d[(m1, s)] for s in common], [d[(m2, s)] for s in common], len(common)


def main():
    os.makedirs(REPORT_DIR, exist_ok=True)
    main_path = os.path.join(EVAL_DIR, "eval_summary.json")
    with open(main_path) as f:
        ev = json.load(f)
    rollouts = ev["rollouts"]

    ci = {}
    for m, s in ev["summaries"].items():
        k, n = s["n_success"], s["n_episodes"]
        lo, hi = wilson_ci(k, n)
        ci[m] = dict(k=k, n=n, rate=s["success_rate"], ci95=[round(lo, 4), round(hi, 4)])

    tests = []
    for a, b, desc in KEY_PAIRS:
        p = paired(rollouts, a, b)
        if p is None:
            continue
        t = mcnemar_exact(p[0], p[1])
        tests.append(dict(comparison=desc, method_a=a, method_b=b, n_paired=p[2],
                          rate_a=round(sum(p[0]) / p[2], 4),
                          rate_b=round(sum(p[1]) / p[2], 4), **t))

    # 多种子: 04_eval/seeds/*.json 每个文件对应一个训练种子
    seed_files = sorted(glob.glob(os.path.join(EVAL_DIR, "seeds", "*.json")))
    seed_rates = {}
    for fp in seed_files:
        with open(fp) as f:
            d = json.load(f)
        for m, s in d.get("summaries", {}).items():
            seed_rates.setdefault(m, []).append(s["success_rate"])
    multi_seed = {m: aggregate_seeds(v) for m, v in seed_rates.items() if len(v) > 1}

    ipath = os.path.join(EVAL_DIR, "intervention.json")
    intervention = None
    if os.path.exists(ipath):
        with open(ipath) as f:
            iv = json.load(f)
        intervention = dict(conditions=iv["config"]["conditions"],
                            results=iv["results"],
                            paired_tests_vs_none=iv["paired_tests_vs_none"])

    out = dict(method_ci=ci, paired_tests=tests, multi_seed=multi_seed,
               n_seed_files=len(seed_files), intervention=intervention,
               note="Wilson 95% CI; McNemar 精确双侧检验, 同一 test seed 配对。")
    with open(os.path.join(REPORT_DIR, "stats.json"), "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("=== Wilson 95% CI ===")
    for m, v in ci.items():
        print(f"  {m:24s} {v['k']:2d}/{v['n']} = {v['rate']:.3f}  CI {v['ci95']}")
    print("=== paired McNemar ===")
    for t in tests:
        print(f"  {t['comparison']}: {t['rate_a']:.3f} -> {t['rate_b']:.3f} "
              f"discordant={t['n_discordant']} p={t['p_value']}")
    print("=== multi-seed ===", json.dumps(multi_seed, ensure_ascii=False))
    print("[done] ->", os.path.join(REPORT_DIR, "stats.json"))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
