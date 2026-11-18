"""v3 统计: Wilson 95% CI + McNemar 精确配对检验 + 配对 bootstrap 效应量 CI
+ 真实多种子聚合 (补上 v2 的 multi_seed={} 软肋)。

所有数字从实际评测 JSON 读取, 不硬编码结论。
"""
import os
import sys
import re
import json
import glob
import traceback

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EVAL_DIR, REPORT_DIR, ACT_DIR
from stats_utils import wilson_ci, mcnemar_exact

B_BOOT = 10000

V3_PAIRS = [
    ("ACT_n50_r1", "ACT_v3d_n50_r1", "v2: 纯RGB -> VGE-3D 静态平面"),
    ("ACT_v3d_n50_r1", "ACT_cals_n50_r1", "v3 单变量: 启发式平面 -> 绝对度量定标"),
    ("ACT_cals_n50_r1", "ACT_call_n50_r1", "v3: 固定目标点 -> 抓取锁存"),
    ("ACT_cal_n50_r1", "ACT_call_n50_r1", "v3 表示选择: 逐帧面积跟踪 -> 抓取锁存"),
    ("ACT_call_n50_r1", "ACT_aug_n50_r1", "纯视觉主方案 -> 特权上界"),
    ("r32_call", "r1_call", "推理: 动作块 32 -> 1 (call)"),
    ("r1_call", "aar_call", "推理: 固定每步重规划 -> AAR 激进"),
    ("r1_call", "aar2_call", "推理: 固定每步重规划 -> AAR 保守"),
    ("aar_call", "aar2_call", "推理: AAR 激进 -> AAR 保守"),
    ("r1_call", "te_call", "推理: 无集成 -> 时序动作集成 TE"),
    ("r1_call", "aarte_call", "推理: 无集成 -> AAR+TE"),
    ("r32_call", "aar_call", "推理: 固定32 -> AAR 自适应"),
]


def method_of(r):
    """SVSR 评测的 rollout 用 label 区分训练种子; 其它 JSON 只有 method。"""
    return r.get("label") or r.get("method")


def svsr_analysis(by_method, svsr_path):
    """SVSR: 3 个独立训练种子共用一套伺服参数, 逐种子配对检验 + 跨种子聚合。

    这里同时给出预注册判定 C1/C2/C3 所需的量, 但**不在统计脚本里下结论**,
    结论由报告依据这些数字动态生成, 避免把判定写死。
    """
    d = json.load(open(svsr_path, encoding="utf-8")) if os.path.exists(svsr_path) else {}
    if not d.get("summaries"):
        return {}
    sums = d["summaries"]
    seeds = sorted({int(v["train_seed"]) for v in sums.values()})
    conds = sorted({v["cond"] for v in sums.values()})
    per_cond = {}
    for c in conds:
        per = {str(s): sums.get(f"{c}_s{s}", {}).get("success_rate") for s in seeds}
        per = {k: float(v) for k, v in per.items() if v is not None}
        v = np.asarray(list(per.values()), dtype=np.float64)
        per_cond[c] = dict(per_seed={k: round(x, 4) for k, x in per.items()},
                           n_train_seeds=len(per),
                           mean_rate=round(float(v.mean()), 4) if v.size else None,
                           std=round(float(v.std(ddof=1)), 4) if v.size > 1 else None,
                           mean_max_lift=round(float(np.mean([
                               sums[f"{c}_s{s}"]["mean_max_lift"] for s in seeds
                               if f"{c}_s{s}" in sums])), 4))

    pairs = []
    for s in seeds:
        for b in ["svsr", "svsr_constw", "svsr_randdir", "svsr_fullw"]:
            a, bb = f"act_only_s{s}", f"{b}_s{s}"
            if a not in by_method or bb not in by_method:
                continue
            sa, sb = by_method[a], by_method[bb]
            common = sorted(set(sa) & set(sb))
            t = mcnemar_exact([sa[x] for x in common], [sb[x] for x in common])
            pairs.append(dict(comparison=f"seed {s}: act_only -> {b}",
                              train_seed=s, method_a=a, method_b=bb,
                              rate_a=round(float(np.mean(list(sa.values()))), 4),
                              rate_b=round(float(np.mean(list(sb.values()))), 4),
                              n_paired=len(common), **t,
                              bootstrap=paired_bootstrap(sa, sb, seed=20261106 + s)))
    # 真方向 vs 随机方向: 机制可证伪性的关键配对
    for s in seeds:
        a, bb = f"svsr_s{s}", f"svsr_randdir_s{s}"
        if a in by_method and bb in by_method:
            sa, sb = by_method[a], by_method[bb]
            common = sorted(set(sa) & set(sb))
            pairs.append(dict(comparison=f"seed {s}: real visual direction -> random direction",
                              train_seed=s, method_a=a, method_b=bb,
                              rate_a=round(float(np.mean(list(sa.values()))), 4),
                              rate_b=round(float(np.mean(list(sb.values()))), 4),
                              n_paired=len(common),
                              **mcnemar_exact([sa[x] for x in common],
                                              [sb[x] for x in common]),
                              bootstrap=paired_bootstrap(sa, sb, seed=30000 + s)))
    return dict(conditions=per_cond, paired=pairs, train_seeds=seeds,
                servo_fit=d.get("config", {}).get("servo", {}),
                n_episodes=len(d.get("rollouts", [])),
                preregistered=json.load(open(
                    os.path.join(EVAL_DIR, "svsr_preregistration.json"),
                    encoding="utf-8"))
                if os.path.exists(os.path.join(EVAL_DIR, "svsr_preregistration.json")) else {},
                source=os.path.basename(svsr_path),
                note=("One shared servo parameter set across all training seeds; "
                      "no per-seed tuning. ACT + explicit visual feedback hybrid."))


def cac_analysis(by_method):
    """CAC(接触感知动作块): 训练目标创新, 3 个独立训练种子共用一套训练目标参数。

    与 SVSR 不同, CAC 不改推理、不改状态表示、不改评测口径, 因此可与
    ACT_call_n50_s*_r1 做严格单变量对照。判定量在此计算, 结论由报告动态生成。
    """
    seeds = [1111, 2222, 3333]
    conds = ["CAC", "CACR", "CACS", "CACW", "CACN"]

    def rmean(m):
        return (float(np.mean(list(by_method[m].values())))
                if m in by_method else None)

    def mname(c, s):
        return f"{c}_ACT_call_n50_s{s}_r1"

    def agg(per):
        v = np.asarray(list(per.values()), dtype=np.float64)
        return dict(per_seed={k: round(float(x), 4) for k, x in per.items()},
                    n_train_seeds=len(per),
                    mean_rate=round(float(v.mean()), 4) if v.size else None,
                    std=round(float(v.std(ddof=1)), 4) if v.size > 1 else None)

    per_cond = {}
    for c in conds:
        per = {str(s): rmean(mname(c, s)) for s in seeds}
        per = {k: v for k, v in per.items() if v is not None}
        if per:
            per_cond[c] = agg(per)
    base = {str(s): rmean(f"ACT_call_n50_s{s}_r1") for s in seeds}
    base = {k: v for k, v in base.items() if v is not None}
    baseline = agg(base) if base else {}

    pairs = []
    for s in seeds:
        for b in ["CAC", "CACR", "CACS", "CACW", "CACN"]:
            a, bb = f"ACT_call_n50_s{s}_r1", mname(b, s)
            if a not in by_method or bb not in by_method:
                continue
            sa, sb = by_method[a], by_method[bb]
            common = sorted(set(sa) & set(sb))
            pairs.append(dict(comparison=f"seed {s}: baseline -> {b}",
                              train_seed=s, method_a=a, method_b=bb,
                              rate_a=round(float(np.mean(list(sa.values()))), 4),
                              rate_b=round(float(np.mean(list(sb.values()))), 4),
                              n_paired=len(common),
                              **mcnemar_exact([sa[x] for x in common],
                                              [sb[x] for x in common]),
                              bootstrap=paired_bootstrap(sa, sb, seed=40000 + s)))
        # 关键可证伪配对: 真事件 vs 随机置换事件
        a, bb = mname("CAC", s), mname("CACR", s)
        if a in by_method and bb in by_method:
            sa, sb = by_method[a], by_method[bb]
            common = sorted(set(sa) & set(sb))
            pairs.append(dict(comparison=f"seed {s}: real contact events -> permuted events",
                              train_seed=s, method_a=a, method_b=bb,
                              rate_a=round(float(np.mean(list(sa.values()))), 4),
                              rate_b=round(float(np.mean(list(sb.values()))), 4),
                              n_paired=len(common),
                              **mcnemar_exact([sa[x] for x in common],
                                              [sb[x] for x in common]),
                              bootstrap=paired_bootstrap(sa, sb, seed=50000 + s)))

    crit = {}
    main, ctrl = per_cond.get("CAC", {}), per_cond.get("CACR", {})
    if main.get("mean_rate") is not None and baseline.get("mean_rate") is not None:
        crit["C1_mean_improves"] = bool(main["mean_rate"] > baseline["mean_rate"])
        both = [s for s in seeds
                if str(s) in main["per_seed"] and str(s) in baseline["per_seed"]]
        crit["C2_no_seed_degrades"] = bool(
            both and all(main["per_seed"][str(s)] >= baseline["per_seed"][str(s)]
                         for s in both))
        crit["C3_std_decreases"] = bool(
            main.get("std") is not None and baseline.get("std") is not None
            and main["std"] < baseline["std"])
        crit["C4_beats_permuted_control"] = bool(
            ctrl.get("mean_rate") is not None
            and main["mean_rate"] > ctrl["mean_rate"])
        crit["all_claim_criteria"] = bool(all(crit.values()))

    # 单变量对照的口径校验: 不启用任何机制的 CACN 与原训练脚本应逐位一致
    protocol = {}
    pa = os.path.join(ACT_DIR, "train_call_n50_seed1111.json")
    pb = os.path.join(ACT_DIR, "train_cac_CACN_n50_seed1111.json")
    if os.path.exists(pa) and os.path.exists(pb):
        ra = json.load(open(pa, encoding="utf-8"))["loss"][0]
        rb = json.load(open(pb, encoding="utf-8"))["loss"][0]
        keys = ["l1", "kl", "loss"]
        protocol = dict(
            step=1, keys=keys,
            baseline={k: ra.get(k) for k in keys},
            cacn={k: rb.get(k) for k in keys},
            identical=bool(all(abs(ra[k] - rb[k]) < 1e-12 for k in keys
                               if ra.get(k) is not None and rb.get(k) is not None)))

    gp_path = os.path.join(EVAL_DIR, "cac_gradient_probe.json")
    gradient_probe = (json.load(open(gp_path, encoding="utf-8"))
                      if os.path.exists(gp_path) else {})

    wc_path = os.path.join(EVAL_DIR, "cacn_weight_check.json")
    if os.path.exists(wc_path):
        protocol["weight_check"] = json.load(open(wc_path, encoding="utf-8"))

    prereg_path = os.path.join(EVAL_DIR, "cac_preregistration.json")
    return dict(conditions=per_cond, baseline=baseline, paired=pairs,
                criteria=crit, train_seeds=seeds, protocol_check=protocol,
                gradient_probe=gradient_probe,
                preregistered=json.load(open(prereg_path, encoding="utf-8"))
                if os.path.exists(prereg_path) else {},
                note=("Training-objective change ONLY; inference, state representation "
                      "and evaluation protocol unchanged. ONE shared parameter set "
                      "across all training seeds; CACR permutes event positions to "
                      "falsify the contact-event mechanism."))


def paired_bootstrap(sa, sb, b=B_BOOT, seed=20261106):
    """同一批固定初态上有放回重采样, 给出成功率差的 95% 百分位 CI。"""
    common = sorted(set(sa) & set(sb))
    if not common:
        return None
    a = np.asarray([sa[s] for s in common], dtype=np.float64)
    x = np.asarray([sb[s] for s in common], dtype=np.float64)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(common), size=(b, len(common)))
    d = (x[idx] - a[idx]).mean(1)
    return dict(delta=round(float(x.mean() - a.mean()), 4),
                ci95=[round(float(np.quantile(d, 0.025)), 4),
                      round(float(np.quantile(d, 0.975)), 4)],
                p_delta_gt_0=round(float((d > 0).mean()), 4),
                n_paired=len(common), n_bootstrap=b)


def main():
    os.makedirs(REPORT_DIR, exist_ok=True)
    files = [os.path.join(EVAL_DIR, "eval_summary.json")] + sorted(
        glob.glob(os.path.join(EVAL_DIR, "eval_v3_*.json")))
    by_method = {}
    compute = {}
    provenance = {}
    for p in files:
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        rows = d.get("rollouts", [])
        for r in rows:
            m = method_of(r)
            if not m:
                continue
            by_method.setdefault(m, {})[int(r["seed"])] = bool(r.get("success"))
            if "n_replans" in r:
                compute.setdefault(m, []).append(r["n_replans"])
            provenance[m] = os.path.basename(p)
    print(f"[stats_v3] files={len(files)} methods={len(by_method)}", flush=True)

    method_ci = {}
    for m, sa in by_method.items():
        k, n = int(sum(sa.values())), len(sa)
        lo, hi = wilson_ci(k, n)
        method_ci[m] = dict(k=k, n=n, rate=round(k / n, 4),
                            ci95=[round(lo, 4), round(hi, 4)],
                            source=provenance[m])
    for m, vals in compute.items():
        method_ci[m]["mean_n_replans"] = round(float(np.mean(vals)), 2)
        method_ci[m]["mean_compute_ratio"] = round(float(np.mean(vals)) / 250.0, 4)

    paired_tests = []
    for a, b, desc in V3_PAIRS:
        if a not in by_method or b not in by_method:
            continue
        sa, sb = by_method[a], by_method[b]
        paired = sorted(set(sa) & set(sb))
        t = mcnemar_exact([sa[s] for s in paired], [sb[s] for s in paired])
        bs = paired_bootstrap(sa, sb)
        paired_tests.append(dict(comparison=desc, method_a=a, method_b=b,
                                 rate_a=round(float(np.mean(list(sa.values()))), 4),
                                 rate_b=round(float(np.mean(list(sb.values()))), 4),
                                 **t, bootstrap=bs))

    # --- 真实多种子聚合: method 名里带 _s<seed>_ 的视为同一种方法的不同训练种子 ---
    multi = {}
    for m, sa in by_method.items():
        # HOLDOUT_ 是「留存初态泛化诊断」, 同一训练种子的另一批测试初态,
        # 不是新的训练种子, 绝不能混进多种子聚合。
        if m.startswith("HOLDOUT_"):
            continue
        hit = re.search(r"_s(\d+)_", m)
        if not hit:
            continue
        base = m[:hit.start()] + m[hit.end() - 1:]
        base = base.replace("_r1", "").replace("_r32", "")
        multi.setdefault(base, {})[int(hit.group(1))] = sum(sa.values()) / len(sa)
    multi_seed = {}
    for base, per in sorted(multi.items()):
        v = np.asarray(list(per.values()), dtype=np.float64)
        boot = np.asarray([np.mean(np.random.default_rng(9000 + i).choice(v, size=len(v)))
                           for i in range(2000)])
        multi_seed[base] = dict(
            n_train_seeds=len(per), per_seed={str(k): round(float(x), 4) for k, x in per.items()},
            mean_rate=round(float(v.mean()), 4), std=round(float(v.std(ddof=1)), 4)
            if len(v) > 1 else 0.0,
            ci95=[round(float(np.quantile(boot, 0.025)), 4),
                  round(float(np.quantile(boot, 0.975)), 4)])

    # --- 方法层面证据 ---
    evidence = {}
    for fn, key in [("vge_dyn_probe.json", "vge_dyn_probe"),
                    ("vge_cal_probe.json", "vge_cal_probe")]:
        p = os.path.join(EVAL_DIR, fn)
        if os.path.exists(p):
            evidence[key] = json.load(open(p, encoding="utf-8"))

    svsr = svsr_analysis(by_method,
                         os.path.join(EVAL_DIR, "eval_v3_svsr.json"))
    cac = cac_analysis(by_method)
    out = dict(method_ci=method_ci, paired_tests=paired_tests,
               multi_seed=multi_seed, evidence=evidence, svsr=svsr, cac=cac,
               note=("Wilson 95% CI; McNemar 精确双侧检验; 配对 bootstrap 10000 次给出"
                     "成功率差的百分位 CI; 多种子为真实重复训练(非同一模型的重复评测)。"))
    with open(os.path.join(REPORT_DIR, "stats_v3.json"), "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("=== METHODS ===", json.dumps(
        {k: v["rate"] for k, v in method_ci.items()}, indent=2), flush=True)
    print("=== PAIRED ===", json.dumps(
        [{k: t[k] for k in ["comparison", "rate_a", "rate_b", "p_value"]}
         for t in paired_tests], indent=2), flush=True)
    print("=== MULTI SEED ===", json.dumps(multi_seed, indent=2), flush=True)
    if svsr:
        print("=== SVSR ===", json.dumps(
            {k: v["mean_rate"] for k, v in svsr["conditions"].items()},
            indent=2), flush=True)
        for t in svsr["paired"]:
            print(f"  {t['comparison']}: {t['rate_a']} -> {t['rate_b']} "
                  f"p={t.get('p_value')}", flush=True)
    if cac.get("conditions"):
        print("=== CAC ===", json.dumps(
            {"baseline": cac["baseline"],
             **{k: v["mean_rate"] for k, v in cac["conditions"].items()}},
            indent=2), flush=True)
        print("=== CAC CRITERIA ===", json.dumps(cac["criteria"], indent=2),
              flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
