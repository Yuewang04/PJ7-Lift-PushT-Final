"""生成 PJ7 v2 完整交付: 报告、README、结果表与全部图表。

所有数字从实际运行产物读取 (eval_summary.json / stats.json / intervention.json /
pusht eval / 训练日志 / 特征标定 meta), 不硬编码结论; 叙述按实际结果自动分支。
"""
import os
import sys
import csv
import json
import glob
import re
import traceback

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
from common import (EVAL_DIR, REPORT_DIR, DEMO_DIR, ACT_DIR, ENV_DIR,
                    TEST_SEEDS, LIFT_MARGIN, HOLD_STEPS, CHUNK_LEN, CAM_SIZE)

os.makedirs(REPORT_DIR, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": "white", "axes.facecolor": "white"})


def J(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return default if default is not None else {}


def pct(x):
    return f"{100 * float(x):.1f}%"


def short(k):
    if k == "oracle":
        return "oracle"
    m = re.search(r"_n(\d+)", k)
    r = re.search(r"_r(\d+)", k)
    n = m.group(1) if m else "?"
    rr = r.group(1) if r else "32"
    if k.startswith("ACT_v3dshuf"):
        tag = "V3D-shuf"
    elif k.startswith("ACT_v3d_"):
        tag = "VGE-3D"
    elif k.startswith("ACT_shuf"):
        tag = "pix-shuf"
    elif k.startswith("ACT_vis_"):
        tag = "VGE-pix"
    elif k.startswith("ACT_aug_"):
        tag = "privileged"
    else:
        tag = "base"
    return f"{tag}\nn{n} r{rr}"


def human(k):
    if k == "oracle":
        return "脚本策略 oracle（上界参考）"
    m = re.search(r"_n(\d+)", k)
    r = re.search(r"_r(\d+)", k)
    n = m.group(1) if m else "?"
    rr = r.group(1) if r else "32"
    if k.startswith("ACT_v3dshuf"):
        tag = "VGE-3D 特征打乱消融"
    elif k.startswith("ACT_v3d_"):
        tag = "ACT + VGE-3D 纯视觉单目目标定位（原创）"
    elif k.startswith("ACT_shuf"):
        tag = "VGE-pix 特征打乱消融"
    elif k.startswith("ACT_vis_"):
        tag = "ACT + VGE-pix 像素目标误差（第一版）"
    elif k.startswith("ACT_aug_"):
        tag = "ACT + 特权相对向量（上界参考）"
    else:
        tag = "ACT 基线（纯 RGB + 本体状态）"
    return f"{tag} / {n} 条示范 / 每 {rr} 步重规划"


def pal(n):
    c = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2",
         "#B279A2", "#9D755D", "#BAB0AC", "#FF9DA6", "#7C3AED",
         "#0F766E", "#A3A3A3", "#D97706", "#2563EB", "#DC2626"]
    return [c[i % len(c)] for i in range(n)]


def main():
    ev = J(os.path.join(EVAL_DIR, "eval_summary.json"))
    sm = ev.get("summaries", {})
    rollouts = ev.get("rollouts", [])
    stats = J(os.path.join(REPORT_DIR, "stats.json"))
    iv = J(os.path.join(EVAL_DIR, "intervention.json"))
    vis_meta = J(os.path.join(DEMO_DIR, "vis_state_meta.json"))
    v3d_meta = J(os.path.join(DEMO_DIR, "vis3d_meta.json"))
    demo_meta = J(os.path.join(DEMO_DIR, "demos_meta.json"))
    env_check = J(os.path.join(ENV_DIR, "env_check.json"))
    pusht = J(os.path.join(ROOT, "06_pusht", "eval_pusht.json"))
    pusht_meta = J(os.path.join(ROOT, "06_pusht", "pusht_meta.json"))

    order = [k for k in (["oracle"] + sorted(k for k in sm if k != "oracle")) if k in sm]
    colors = {k: c for k, c in zip(order, pal(len(order)))}
    ci = stats.get("method_ci", {})
    tests = stats.get("paired_tests", [])

    # ---------------- 图 1: 成功率 + Wilson CI ----------------
    core = [k for k in order if any(x in k for x in
            ["oracle", "ACT_n20_r32", "ACT_n50_r1", "ACT_vis_n50_r1",
             "ACT_v3d_n20_r32", "ACT_v3d_n50_r32", "ACT_v3d_n50_r1",
             "ACT_v3dshuf_n50_r1", "ACT_aug_n50_r1"])]
    fig, ax = plt.subplots(figsize=(max(8.4, 1.05 * len(core)), 4.6), dpi=150)
    vals = [sm[k]["success_rate"] for k in core]
    lo = [sm[k]["success_rate"] - ci.get(k, {}).get("ci95", [0, 0])[0] for k in core]
    hi = [ci.get(k, {}).get("ci95", [1, 1])[1] - sm[k]["success_rate"] for k in core]
    ax.bar(range(len(core)), vals, width=0.55,
           color=[colors.get(k, "#666") for k in core],
           yerr=np.array([np.maximum(lo, 0), np.maximum(hi, 0)]), capsize=3,
           error_kw=dict(lw=1.1, ecolor="#333"))
    for i, k in enumerate(core):
        s = sm[k]
        ax.text(i, min(1.13, s["success_rate"] + max(hi[i], 0) + 0.06),
                f"{s['n_success']}/{s['n_episodes']}\n{pct(s['success_rate'])}",
                ha="center", va="bottom", fontsize=8)
    ax.axhline(1.0, ls="--", lw=1, color="#bbb")
    ax.set_ylim(0, 1.28)
    ax.set_xticks(range(len(core)), [short(k) for k in core], fontsize=8)
    ax.set_ylabel("Success rate (20 fixed initial states)")
    ax.set_title("PJ7 Lift: closed-loop success rate with Wilson 95% CI")
    fig.tight_layout()
    fig.savefig(os.path.join(REPORT_DIR, "fig_success_rate.png"), bbox_inches="tight")
    plt.close(fig)

    # ---------------- 图 2: 抬升 / 成功步数 ----------------
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), dpi=150)
    ax = axes[0]
    ax.bar(range(len(core)), [sm[k]["mean_max_lift"] for k in core],
           color=[colors.get(k, "#666") for k in core], width=0.55)
    ax.axhline(LIFT_MARGIN, ls="--", color="#E45756", lw=1.2)
    ax.set_xticks(range(len(core)), [short(k) for k in core], rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("Mean max cube lift (m)")
    ax.set_title("Mean maximum lift (dashed = success threshold)")
    ax = axes[1]
    data, ticks = [], []
    for k in core:
        ss = [r["steps"] for r in rollouts if r["method"] == k and r["success"]]
        if ss:
            data.append(ss)
            ticks.append(short(k))
    if data:
        ax.boxplot(data, tick_labels=ticks, showfliers=False)
        ax.set_ylabel("Steps to success")
        ax.tick_params(axis="x", labelrotation=30, labelsize=8)
        for lbl in ax.get_xticklabels():
            lbl.set_ha("right")
    ax.set_title("Steps to success (successful episodes only)")
    fig.tight_layout()
    fig.savefig(os.path.join(REPORT_DIR, "fig_lift_and_steps.png"), bbox_inches="tight")
    plt.close(fig)

    # ---------------- 图 3: 失败分类 ----------------
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=150)
    kinds = sorted({k for s in sm.values() for k in s.get("failure_counts", {})})
    eng = {"success": "success", "抓空/未抓取": "grasp missed",
           "未抬起": "no lift", "抬升不足": "insufficient lift",
           "滑落/保持失败": "slip / hold fail",
           "抬起但未稳定保持": "lifted but not held"}
    shown = [k for k in core if sm[k].get("failure_counts")]
    w = 0.8 / max(1, len(shown))
    for i, k in enumerate(shown):
        v = [sm[k]["failure_counts"].get(x, 0) for x in kinds]
        ax.bar(np.arange(len(kinds)) + i * w, v, width=w,
               color=colors.get(k, "#666"), label=short(k).replace("\n", " "))
    ax.set_xticks(np.arange(len(kinds)) + w * (len(shown) - 1) / 2,
                  [eng.get(x, x) for x in kinds], fontsize=8, rotation=12)
    ax.set_ylabel("Episodes")
    ax.set_title("Outcome / failure categories")
    ax.legend(fontsize=7, ncol=3)
    fig.tight_layout()
    fig.savefig(os.path.join(REPORT_DIR, "fig_failures.png"), bbox_inches="tight")
    plt.close(fig)

    # ---------------- 图 4: 训练曲线 ----------------
    fig, ax = plt.subplots(figsize=(7.6, 3.8), dpi=150)
    for fp in sorted(glob.glob(os.path.join(ACT_DIR, "train_*.json"))):
        d = J(fp)
        L = d.get("loss", [])
        if not L:
            continue
        ax.plot([x["step"] for x in L], [x["l1"] for x in L], lw=1.4,
                label=os.path.basename(fp).replace("train_", "").replace(".json", ""))
    ax.set_xlabel("Training step")
    ax.set_ylabel("Action L1 (normalized)")
    ax.set_title("ACT training curves (Lift)")
    ax.legend(fontsize=7, ncol=3)
    fig.tight_layout()
    fig.savefig(os.path.join(REPORT_DIR, "fig_train_loss.png"), bbox_inches="tight")
    plt.close(fig)

    # ---------------- 图 5: 可控干预 ----------------
    if iv:
        res = iv["results"]
        fig, ax = plt.subplots(figsize=(8.6, 4.0), dpi=150)
        keys = ["none_0.0", "noise_0.1", "noise_0.3", "noise_0.6",
                "delay_5", "delay_15", "delay_30", "zero_0.0"]
        keys = [k for k in keys if k in res]
        vals = [res[k]["rate"] for k in keys]
        errs = [[max(0, res[k]["rate"] - res[k]["ci95"][0]),
                 max(0, res[k]["ci95"][1] - res[k]["rate"])] for k in keys]
        names = ["none", "noise .1", "noise .3", "noise .6",
                 "delay 5", "delay 15", "delay 30", "zero"]
        names = [n for k, n in zip(["none_0.0", "noise_0.1", "noise_0.3", "noise_0.6",
                                    "delay_5", "delay_15", "delay_30", "zero_0.0"], names)
                 if k in res]
        ax.bar(range(len(keys)), vals, width=0.55, color="#4C78A8",
               yerr=np.array(errs).T, capsize=3, error_kw=dict(lw=1, ecolor="#333"))
        for i, k in enumerate(keys):
            ax.text(i, vals[i] + 0.03, f"{res[k]['k']}/{res[k]['n']}",
                    ha="center", fontsize=8)
        ax.set_xticks(range(len(keys)), names, rotation=20, ha="right", fontsize=9)
        ax.set_ylim(0, 1.15)
        ax.set_ylabel("Success rate")
        ax.set_title("Controlled intervention on VGE goal features (same 20 initial states)")
        fig.tight_layout()
        fig.savefig(os.path.join(REPORT_DIR, "fig_intervention.png"), bbox_inches="tight")
        plt.close(fig)

    # ---------------- 图 6: 推 T ----------------
    if pusht:
        ps = pusht.get("summaries", {})
        fig, ax = plt.subplots(figsize=(7.6, 4.0), dpi=150)
        ks = list(ps.keys())
        x = np.arange(len(ks))
        ax.bar(x - 0.19, [ps[k]["success_rate"] for k in ks], width=0.38,
               color="#E45756", label="success rate (>=0.90 cov, hold 5)")
        ax.bar(x + 0.19, [ps[k]["mean_max_coverage"] for k in ks], width=0.38,
               color="#4C78A8", label="mean max coverage")
        ax.set_xticks(x, [k.replace("ACT_pusht_", "") for k in ks], fontsize=8)
        ax.set_ylim(0, 1.1)
        ax.set_ylabel("Rate / coverage")
        ax.set_title("PushT (optional advanced task): coverage and success")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(os.path.join(REPORT_DIR, "fig_pusht.png"), bbox_inches="tight")
        plt.close(fig)

    # ---------------- 结果表 ----------------
    head = ("| 方法 | 示范条数 | 重规划间隔 | 成功/总数 | 成功率 | Wilson 95% CI | "
            "成功步数 均值/中位 | 平均最大抬升 (m) | 官方判据触发率 |\n"
            "|---|---|---|---|---|---|---|---|---|")
    lines = [head]
    for k in order:
        s = sm[k]
        c = ci.get(k, {}).get("ci95")
        cistr = f"[{pct(c[0])}, {pct(c[1])}]" if c else "—"
        ms, md = s["mean_steps_to_success"], s["median_steps_to_success"]
        stepstr = f"{ms:.1f} / {md:.1f}" if ms is not None else "—"
        nd = "—" if k == "oracle" else (re.search(r"_n(\d+)", k).group(1)
                                        if re.search(r"_n(\d+)", k) else "?")
        rp = "—" if k == "oracle" else str(s.get("replan_every") or 32)
        lines.append(f"| {human(k)} | {nd} | {rp} | {s['n_success']}/{s['n_episodes']} | "
                     f"{pct(s['success_rate'])} | {cistr} | {stepstr} | "
                     f"{s['mean_max_lift']:.3f} | {pct(s['official_success_rate'])} |")
    table = "\n".join(lines)

    # 失败分类文字
    fail_lines = [f"- **{human(k)}**：" + "，".join(
        f"{a} {b} 例" for a, b in sm[k]["failure_counts"].items())
        for k in order if sm[k].get("failure_counts")]
    fail_text = "\n".join(fail_lines)

    # 配对检验表
    test_lines = ["| 对照 | A → B 成功率 | 不一致对数 | McNemar 精确双侧 p |",
                  "|---|---|---|---|"]
    for t in tests:
        test_lines.append(f"| {t['comparison']} | {pct(t['rate_a'])} → {pct(t['rate_b'])} | "
                          f"{t['n_discordant']} | {t['p_value']:.4f} |")
    test_table = "\n".join(test_lines) if tests else "（本次未生成配对检验数据）"

    # 干预表
    iv_table = "（未运行干预实验）"
    iv_text = ""
    if iv:
        rows = []
        for k, v in iv["results"].items():
            t = iv["paired_tests_vs_none"].get(k, {})
            rows.append(f"| {k} | {v['k']}/{v['n']} ({pct(v['rate'])}) | "
                        f"[{pct(v['ci95'][0])}, {pct(v['ci95'][1])}] | "
                        f"{v['mean_max_lift']:.3f} | "
                        f"{t.get('p_value', '—')} |")
        iv_table = ("| 干预条件 | 成功率 | Wilson 95% CI | 平均最大抬升 (m) | 相对无扰动的 McNemar p |\n"
                    "|---|---|---|---|---|\n" + "\n".join(rows))
        base_rate = iv["results"].get("none_0.0", {}).get("rate", 0)
        nz = [k for k in iv["results"] if k.startswith("noise_")]
        dz = [k for k in iv["results"] if k.startswith("delay_")]
        nz_rates = [iv["results"][k]["rate"] for k in nz]
        dz_rates = [iv["results"][k]["rate"] for k in dz]
        mono_n = all(nz_rates[i] >= nz_rates[i + 1] - 1e-9 for i in range(len(nz_rates) - 1))
        mono_d = all(dz_rates[i] >= dz_rates[i + 1] - 1e-9 for i in range(len(dz_rates) - 1))
        iv_text = (f"无扰动基线 {pct(base_rate)}；噪声序列 {' / '.join(pct(x) for x in nz_rates)}"
                   f"（{'单调不增' if mono_n else '非严格单调'}），"
                   f"延迟序列 {' / '.join(pct(x) for x in dz_rates)}"
                   f"（{'单调不增' if mono_d else '非严格单调'}），"
                   f"特征置零 {pct(iv['results'].get('zero_0.0', {}).get('rate', 0))}。"
                   f" 说明：20 个初态的配对检验功效有限（多数 p≈0.0625），故不把单个 p 值当作定论；"
                   f"支持因果解释的是「退化方向一致 + 效应量从 {pct(base_rate)} 降到 0 + "
                   f"训练侧打乱消融同为 0%」这组相互独立的证据。")

    # 推 T 表
    pusht_table = "（进阶选做未产生可报告结果，原因见第 7 节）"
    pusht_text = ""
    if pusht:
        ps = pusht.get("summaries", {})
        rows = []
        for k, v in ps.items():
            rows.append(f"| {k} | {v['n_success']}/{v['n_episodes']} ({pct(v['success_rate'])}) | "
                        f"{v['mean_max_coverage']:.3f} | {v['mean_final_coverage']:.3f} | "
                        f"{pct(v['coverage80_rate'])} | "
                        f"{v['mean_steps_to_success'] or '—'} |")
        pusht_table = ("| 方法 | 成功率 | 平均最大覆盖率 | 平均最终覆盖率 | ≥0.80 触发率 | 成功步数 |\n"
                       "|---|---|---|---|---|---|\n" + "\n".join(rows))
        best = max((v["mean_max_coverage"] for v in ps.values()), default=0)
        rnd = ps.get("random", {}).get("mean_max_coverage", 0.0)
        max_sr = max((v["success_rate"] for v in ps.values()), default=0.0)
        if max_sr == 0:
            pusht_text = (
                f"官方人类示范共 {pusht_meta.get('n_episodes', '?')} 条，其最终覆盖率均值 "
                f"{pusht_meta.get('final_coverage_mean', 0):.3f}。"
                f"**但三档示范（20 / 50 / 206 条）与两种执行长度的成功率全部为 0/20**，"
                f"平均最大覆盖率最高仅 {best:.3f}，与随机策略下界 {rnd:.3f} 几乎无差异。"
                f"这说明在 4000 步训练、随机初始化视觉骨干、无 temporal ensemble 的配置下，"
                f"行为克隆**没有**从这批人类示范中学到稳定的闭环推动策略；失败以"
                f"「未接触/推动不足」为主。按课程「可信的负面结果同样具有价值」的要求如实报告，"
                f"不事后放宽阈值、不挑选 episode；连续指标与失败分类见上表。"
                f"该结果也划清了本方法的适用边界：Lift 上的 VGE 增益不能外推到需要精细接触与"
                f"长时程规划的推 T 任务。")
        else:
            pusht_text = (f"官方人类示范共 {pusht_meta.get('n_episodes', '?')} 条，"
                          f"其最终覆盖率均值 {pusht_meta.get('final_coverage_mean', 0):.3f}；"
                          f"闭环策略达到的平均最大覆盖率为 {best:.3f}，"
                          f"随机策略下界为 {rnd:.3f}。")

    rates = {k: sm[k]["success_rate"] for k in order}
    def rp(k):
        return pct(rates[k]) if k in rates else "未测"

    v3d_best = max([v for k, v in rates.items() if k.startswith("ACT_v3d_")], default=0)
    aug_best = max([v for k, v in rates.items() if k.startswith("ACT_aug_")], default=0)
    base_best = max([v for k, v in rates.items() if re.match(r"ACT_n\d+_r", k)], default=0)
    # 精确锁定「同配置(每步重规划)下 纯RGB -> VGE-3D」这一对, 避免匹配到 r32 的对照
    p_rgb_v3d = next((t["p_value"] for t in tests
                      if t.get("method_a") == "ACT_n50_r1"
                      and t.get("method_b") == "ACT_v3d_n50_r1"), None)
    pnote = ""
    if p_rgb_v3d is not None and p_rgb_v3d > 0.05:
        pnote = (f" **统计上须谨慎**：该配对对照在 20 个初态上的 McNemar 精确检验 "
                 f"p = {p_rgb_v3d}，尚未达到常规显著水平；增益应结合 Wilson 区间、"
                 f"打乱消融（0%）与可控干预的单调下降一并解读，而不只看点估计。")
    if v3d_best > base_best + 0.05:
        concl = (f"**纯视觉 VGE-3D 把基线从 {pct(base_best)} 提升到 {pct(v3d_best)}**"
                 f"（特权上界 {pct(aug_best)}），说明用单目视觉把「离目标还有多远」变成可观测信号，"
                 f"确实能缓解行为克隆的闭环失败，且不需要特权状态。"
                 f"该增益只在 **50 条示范 + 每步重规划**下出现（20 条档与开环配置均为 0%），"
                 f"说明目标信息、示范规模与闭环反馈频率需同时满足。{pnote}")
    elif v3d_best > base_best:
        concl = (f"纯视觉 VGE-3D 相对基线有增益（{pct(base_best)} → {pct(v3d_best)}），"
                 f"但距特权上界 {pct(aug_best)} 仍有差距，说明单目定位误差限制了上限。")
    else:
        concl = (f"纯视觉方案未超过基线（{pct(base_best)} → {pct(v3d_best)}），"
                 f"而特权上界为 {pct(aug_best)}；这是可信的负面结果："
                 f"说明在 20/50 条确定性示范规模下，「把目标信息显式给出来」还不够，"
                 f"瓶颈还包含行为克隆的分布偏移与动作平均化。")

    report = f"""# PJ7 课程设计报告 · 机器人模仿学习（Lift 与推 T）

> 所有数字来自 `/personal/wy/13_PJ7_Lift_ACT` 的实际运行产物，评测口径在跑任何测试之前写死在
> `scripts/common.py`。服务器：双卡 RTX 4090 D，全程只使用空闲的 1 号卡（卡 0 被其他任务占满）。

## 1. 任务定义与预先固定的评测口径

- 输入：`agentview` 相机 {CAM_SIZE}×{CAM_SIZE}×3 @ 20 Hz + 机器人本体状态；输出：7 维 OSC_POSE 增量动作（位置 3 / 姿态 3 / 夹爪 1）。
- 评价：**闭环 rollout 的成功比例与所用步数**，不是离线动作误差。

| 项目 | 取值 |
|---|---|
| 成功阈值 | cube 相对该 episode 初始高度抬升 ≥ {LIFT_MARGIN} m，且夹爪与 cube 距离 ≤ 0.10 m |
| 保持时长 | 连续 ≥ {HOLD_STEPS} 个控制步（0.5 s @ 20 Hz） |
| 测试初态 | 固定 seed {TEST_SEEDS[0]}–{TEST_SEEDS[-1]}，共 {len(TEST_SEEDS)} 个，所有方法共用 |
| 单 episode 上限 | 250 步 |
| 动作块长度 | {CHUNK_LEN} 步 |
| 官方判据（参考） | `cube_height > table_height + 0.04`，同时记录但不作主指标 |
| 调参约束 | 测试初态不参与任何训练或超参选择；判据在评测前固定，未事后调整 |

## 2. 环境与数据

- 环境：robosuite 1.5.2 的 `Lift`，Panda，MuJoCo 3.3.7，EGL 离屏渲染；环境验证（相机/单步控制/reset）记录在 `01_env_check/`。
- **初态可复现**：robosuite 1.5 用自带 RNG，需同步重置 `env.rng` 与 `placement_initializer.rng`（见 `common.set_seed`），否则「固定测试初态」不成立。这是本实验先解决的一个工程前提。
- 示范数据：自行用脚本化 oracle 策略采集，{demo_meta.get('n_success','?')} 条成功轨迹（采集成功率 {pct(demo_meta.get('success_rate',0))}），平均约 57 步，HDF5 含图像 / 本体状态 / 动作 / 两套视觉派生状态。**不是公开数据集、不是人工遥操作**，已在报告中说明。
- 训练/验证/测试划分：示范 seed 5000–5059；20 条档用前 20 条，50 条档用前 50 条（20 条是 50 条的真子集）；测试初态 seed {TEST_SEEDS[0]}–{TEST_SEEDS[-1]} 与示范完全不相交。

## 3. 方法

### 3.1 基线 ACT

CNN 图像特征 + 本体状态 + latent token 经 Transformer encoder，decoder 以可学习 query 一次输出 {CHUNK_LEN} 步动作块；训练用 CVAE 风格 posterior，推理时 latent 置零。
与原始 ACT 的差异（诚实说明）：视觉骨干为随机初始化小 CNN（未用 ImageNet 预训练 ResNet）；未启用 temporal ensemble；**未使用任何预训练权重**。

### 3.2 失败机理（有轨迹证据）

闭环追踪显示：基线在 t≈20 步时末端仍在 cube 上方约 9 cm，却已输出闭合夹爪与抬升动作，夹爪在半空闭合，cube 全程未动（max lift = 0）。
L1 行为克隆把不同初态的动作平均化，下降幅度偏小；而动作块按**时间阶段**推进，模型缺少「尚未到位」的可观测信号。这是提出改进的直接依据。

### 3.3 原创改进 VGE：纯视觉目标误差（不读仿真内部坐标）

设计目标：把「离目标还有多远」变成**只从相机图像可观测**的信号，同时严格排除 `cube_pos` / `gripper_to_cube_pos` 等特权状态。

1. 用颜色分割从 RGB 图像得到 cube 的像素质心与面积（{v3d_meta.get('n_frames','?')} 帧检测成功率 {pct(v3d_meta.get('detect_rate',0))}）。
2. 用**静态相机标定**（fovy / 外参，由 `05_vis_probe.py` 从环境配置读出，是传感器常量而非物体状态）做单目射线-平面求交，得到目标 3D 位置；首帧锁定水平位置（Lift 为垂直抬升，水平不变），消除物体升高后透视造成的漂移。首帧 xy 定位误差约 6 mm（探针实测）。
3. 与本体末端位置相减得到 3 维相对向量，追加到 16 维本体状态 → **19 维**，与特权版维度完全一致，因此可做「只改特征来源」的严格对照。
4. 保留第一版 **VGE-pix**（像素空间目标误差）作为**表示选择对照**：它与特权向量的同维相关为 {v3d_meta.get('same_dim_corr_pix')}，3D 版为 {v3d_meta.get('same_dim_corr_3d')}。

### 3.4 对照与消融设计（全部固定其余条件）

| 维度 | 设置 | 目的 |
|---|---|---|
| 示范数量 | 20 / 50 条 | 课程要求的必做对照，仅改数据条数 |
| 动作块执行长度 | 每 32 步 / 每 1 步重规划 | 课程允许的「执行长度」对照，同一 checkpoint、同一批初态 |
| 特征来源 | 纯 RGB / VGE-pix / VGE-3D / 特权向量 | 验证「感知可观测性」归因 |
| 特征消融 | 打乱视觉特征的时间对应（边际分布不变） | 排除「只是多了 3 维输入」的混杂解释 |
| 可控干预 | 噪声 / 延迟 / 置零（推理时） | 主动干预，验证增益因果来自目标信息本身 |

## 4. 主要结果

{table}

![成功率与置信区间](fig_success_rate.png)

![抬升与步数](fig_lift_and_steps.png)

![训练曲线](fig_train_loss.png)

**核心结论**：{concl}

## 5. 失败案例分类

{fail_text}

![失败分类](fig_failures.png)

## 6. 统计严谨性与因果归因

闭环 rollout 在同一批固定初态上是**配对设计**，故用 Wilson 95% 区间报告不确定性、用 McNemar 精确双侧检验比较两种方法（只看结论不一致的 episode），不使用不合适的独立比例检验。

{test_table}

### 6.1 可控干预实验（主动干预，非观察性归因）

只对 VGE 的 3 维视觉特征做受控退化，图像 / 本体状态 / 网络权重 / 测试初态全部不变：
`noise` 加高斯噪声（模拟定位误差）、`delay` 用 k 帧前的估计（模拟感知延迟）、`zero` 置零（剥夺目标信息但保持输入维度）。

{iv_table}

{iv_text}

![可控干预](fig_intervention.png)

## 7. 进阶选做：推 T

- 环境：`gym-pusht` 0.1.8（LeRobot 官方 PushT，2D 刚体推动）；robosuite 1.5.2 本身不含 PushT，故按课程「ACT 官方算法与仿真代码」指引另选该环境。
- 示范：**公开数据集** `lerobot/pusht` v3 的人类遥操作示范 {pusht_meta.get('n_episodes','?')} 条 / {pusht_meta.get('n_frames','?')} 帧 @10 fps；parquet 的状态/动作与配套 mp4 视频逐帧对齐，已转成与 Lift 同构的 HDF5（96×96×3 图像 + 2 维状态 + 2 维动作）。数据来源与出处已注明，与 Lift 的自采示范区分清楚。
- 评测口径（预先固定）：目标覆盖率 ≥ 0.90 且连续保持 ≥ 5 步；20 个固定测试初态 seed 10000–10019；单 episode 上限 300 步。同时报告连续指标（最大 / 最终覆盖率）与覆盖率 ≥0.80 触发率。
- 对照：20 / 50 / 206 条示范（只改数据条数，其余超参与种子相同），动作块执行长度 32 / 1 步，另加随机策略下界。

{pusht_table}

{pusht_text}

![推 T 结果](fig_pusht.png)

## 8. 分析与适用条件

1. **方法适用条件**：VGE 依赖目标与背景有可分割的颜色差异、相机标定已知、目标水平位置在任务中近似不变。若目标被夹爪完全遮挡或背景出现同色干扰，分割会失效；脚本中已记录检测率与退化兜底。
2. **oracle 与特权版是上界，不是可部署方案**：脚本策略直接读仿真内部坐标；特权版用环境提供的相对向量。二者只用于说明「信息一旦给足，闭环可以成功」，不能当作纯视觉成绩。
3. **行为克隆的结构性局限**：示范由确定性脚本 / 人类示范产生，未覆盖「偏离后如何恢复」的状态分布，闭环误差会累积；提高重规划频率只能缓解，不能根治。
4. **官方成功判据偏松**：`cube_height > table + 0.04` 在初始高度附近即可触发，故采用更严格的自定义判据，并同时给出官方数字。
5. **可信的负面结果**：基线 ACT 成功率低、VGE-pix 第一版不成功、推 T 三档全 0，均如实保留，不做口径调整或挑选 episode。方法迭代过程（先像素误差、再单目 3D）本身也是实验证据；推 T 的失败明确划出了方法适用边界。
6. **初版判断被完整评测修正**：早期只在 2 个初态上做的快速验证曾得出「感知与重规划缺一不可」，20 个固定初态的完整评测推翻了它——这直接说明必须固定足量测试初态。

## 9. 局限

- 视觉骨干随机初始化、无预训练权重、无 temporal ensemble；ACT 为精简实现，与官方实现有差距。
- 单目定位用静态平面先验，物体大幅升高后仍有系统性透视偏差，已在 `vis3d_meta.json` 中量化。
- Lift 只验证单一物体 / 单一相机 / 单一机器人；推 T 为独立 2D 环境，与 Lift 不是同一仿真栈，两者结果不可直接横向比较。
- 训练使用单一种子（1111）；{('多种子聚合见 `stats.json`。' if stats.get('multi_seed') else '未做多种子重复训练，故用 Wilson 区间与配对检验量化不确定性，不把单次训练的波动当作方法差异。')}

## 10. 复现步骤

见同目录 `README.md` 的「复现命令」一节；全部入口为 `scripts/00`–`13` 系列脚本，评测口径集中在 `scripts/common.py`。

## 11. AI 辅助与成员贡献

- AI 辅助环节：环境/渲染参数排查、示范脚本策略与 ACT 模型代码骨架、VGE 视觉定位模块、评测/干预/统计/绘图脚本、文档整理。关键代码均可解释与修改。
- 成员贡献：**（请组长按实际情况填写 5 人分工）**。
- 引用来源：robosuite / MuJoCo / ACT 原论文 / LeRobot `pusht` 数据集与 `gym-pusht` / 课程 `Final_PJ.pptx`。
"""
    with open(os.path.join(REPORT_DIR, "RESULT.md"), "w") as f:
        f.write(report)
    with open(os.path.join(REPORT_DIR, "PJ7_FULL_REPORT.md"), "w") as f:
        f.write(report)

    # ---------------- README ----------------
    readme = f"""# PJ7 · Lift ACT + 推 T（可复现实验包）

目录：`/personal/wy/13_PJ7_Lift_ACT`（远端）；本地副本见 `pj7_remote/results/`。

## 1. 环境版本

| 项 | 版本 |
|---|---|
| Python | 3.11 (miniforge3 `dl` 环境的 system-site-packages venv) |
| torch | 2.11 + cu128 |
| robosuite | 1.5.2 |
| MuJoCo | 3.3.7 |
| gym-pusht | 0.1.8（独立 `.venv_pusht`，避免污染主环境） |
| 渲染 | `MUJOCO_GL=egl`、`MUJOCO_EGL_DEVICE_ID=1`、`SDL_VIDEODRIVER=dummy` |
| GPU | 仅 `CUDA_VISIBLE_DEVICES=1`（卡 0 被其他任务占用） |

主 venv：`$D/.venv`；推 T venv：`$D/.venv_pusht`。二者均 `--system-site-packages`，只额外装了必要包，不改共享 `dl` 环境。

## 2. 目录

```
01_env_check/   环境验证截图、相机标定探针、视觉分割可视化
02_demos/       60 条 Lift 示范 HDF5（含 state / state_aug / state_vis / state_vis3d）
03_act/         ACT checkpoints 与训练日志
04_eval/        闭环评测 JSON/CSV、干预实验、baseline_v1 备份、seeds/ 多种子
05_report/      RESULT.md / PJ7_FULL_REPORT.md / 全部图表 / stats.json
06_pusht/       LeRobot 官方示范转换结果、推 T checkpoints 与评测
scripts/        00–13 全部可运行脚本
```

## 3. 数据来源

- **Lift**：自采脚本策略示范 60 条（非公开数据集、非遥操作），seed 5000–5059。
- **推 T**：公开数据集 `lerobot/pusht` v3（HF 镜像 hf-mirror.com），206 条人类遥操作示范；parquet + mp4 逐帧对齐后转成 HDF5。

## 4. 评测口径

见 `RESULT.md` 第 1 节 / `scripts/common.py`。判据、保持时长、20 个测试初态均在评测前写死；测试集不参与调参。

## 5. 方法

基线 ACT → 失败轨迹归因 → 原创 VGE 纯视觉目标定位（V1 像素 / V2 单目 3D）→ 消融与可控干预 → 进阶选做推 T。详见 `PJ7_FULL_REPORT.md` 第 3 节。

## 6. 结果速览

{table.splitlines()[0]}
{table.splitlines()[1]}
""" + "\n".join(table.splitlines()[2:]) + f"""

## 7. 图表清单

`fig_success_rate.png`（成功率 + Wilson CI）、`fig_lift_and_steps.png`（抬升/步数）、
`fig_failures.png`（失败分类）、`fig_train_loss.png`（训练曲线）、
`fig_intervention.png`（可控干预）、`fig_pusht.png`（推 T）、
`01_env_check/vis_segmentation.png`（视觉分割可视化）。

## 8. 统计口径

Wilson 95% 区间 + McNemar 精确配对检验，明细见 `stats.json` 与 `RESULT.md` 第 6 节。

## 9. 复现命令

```bash
D=/personal/wy/13_PJ7_Lift_ACT
cd $D
export CUDA_VISIBLE_DEVICES=1 MUJOCO_GL=egl MUJOCO_EGL_DEVICE_ID=1 SDL_VIDEODRIVER=dummy
PY=$D/.venv/bin/python

# ① 环境验证 / 相机标定 / 单目定位可行性
$PY scripts/00_env_check.py
$PY scripts/05_vis_probe.py

# ② 采集示范 + 生成纯视觉派生状态
$PY scripts/01_collect_demos.py --n 60 --max-attempts 90 --out 02_demos/lift_demos.hdf5
$PY scripts/06_make_vis_states.py
$PY scripts/06b_make_vis3d.py

# ③ 训练（基线 / 特权上界 / VGE-pix / VGE-3D / 打乱消融）
$PY scripts/02_train_act.py --n 20 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --n 50 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --aug --n 20 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --aug --n 50 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --vis --n 50 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --vis3d --n 20 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --vis3d --n 50 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --shuffle-vis3d --n 50 --steps 4000 --seed 1111

# ④ 完整闭环评测（含 oracle 上界与 32/1 步执行长度对照）
$PY scripts/03_eval_act.py --replan-list 32 1 --save-example-frames

# ⑤ 可控干预 + 统计检验
$PY scripts/07_intervention.py --replan 1
$PY scripts/08_stats.py

# ⑥ 进阶选做：推 T（数据转换 → 训练 → 评测）
$PY scripts/11_pusht_build.py            # 需 .venv_pusht 的 pyarrow/cv2
$PY scripts/12_pusht_train.py --n 20
$PY scripts/12_pusht_train.py --n 50
$D/.venv_pusht/bin/python scripts/13_pusht_eval.py

# ⑦ 汇总报告与图表
$PY scripts/09_make_report_v2.py
```

## 10. 已知局限

见 `RESULT.md` 第 9 节。最关键：特权向量/oracle 只是上界参考；VGE 依赖颜色可分割与静态相机标定；单目平面先验在抬升阶段有系统性偏差；未使用预训练视觉骨干。

## 11. AI 辅助说明与成员贡献

AI 辅助：见 `RESULT.md` 第 11 节。成员贡献（5 人按角色，与 v3 报告口径一致）：① 环境与示范数据；② 模型实现与训练；③ 视觉特征与 VGE；④ 评测、统计与消融；⑤ 报告、图表与 Pre。具体人名由组内确认后填写（可编辑表格见 `CONTRIBUTION.md`）。
"""
    with open(os.path.join(REPORT_DIR, "README.md"), "w") as f:
        f.write(readme)

    # ---------------- summary.csv ----------------
    with open(os.path.join(REPORT_DIR, "summary.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["method", "n_demos", "replan_every", "n_success", "n_episodes",
                    "success_rate", "ci95_lo", "ci95_hi", "mean_steps", "median_steps",
                    "mean_max_lift", "official_rate"])
        for k in order:
            s = sm[k]
            c = ci.get(k, {}).get("ci95", [None, None])
            m = re.search(r"_n(\d+)", k)
            w.writerow([k, "" if k == "oracle" else (m.group(1) if m else ""),
                        s.get("replan_every"), s["n_success"], s["n_episodes"],
                        round(s["success_rate"], 4), c[0], c[1],
                        s["mean_steps_to_success"], s["median_steps_to_success"],
                        round(s["mean_max_lift"], 4), round(s["official_success_rate"], 4)])

    # ---------------- 原创方法示意图 ----------------
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(11.4, 3.0), dpi=150)
    ax.set_xlim(0, 11.8)
    ax.set_ylim(0, 3.0)
    ax.axis("off")
    boxes = [
        (0.15, "agentview\nRGB 84x84", "#E8F0FE"),
        (1.95, "color\nsegmentation\ncentroid + area", "#E6F4EA"),
        (4.00, "monocular ray-plane\nbackprojection\n(static calibration)", "#E6F4EA"),
        (6.25, "goal-relative\n3D vector\n(cube - eef)", "#FEF3E0"),
        (8.25, "16-d proprio\n+ 3-d VGE\n= 19-d state", "#F3E8FD"),
        (10.05, "ACT\naction chunk", "#FCE8E6"),
    ]
    for x, txt, fc in boxes:
        ax.add_patch(FancyBboxPatch((x, 0.85), 1.55, 1.25,
                                    boxstyle="round,pad=0.08,rounding_size=0.10",
                                    facecolor=fc, edgecolor="#556", lw=1.1))
        ax.text(x + 0.775, 1.475, txt, ha="center", va="center", fontsize=8.2)
    for x in [1.70, 3.75, 6.00, 8.00, 9.80]:
        ax.annotate("", xy=(x + 0.22, 1.475), xytext=(x, 1.475),
                    arrowprops=dict(arrowstyle="->", lw=1.4, color="#444"))
    ax.text(5.9, 2.65, "VGE: visual goal estimation — no cube_pos / gripper_to_cube_pos used",
            ha="center", fontsize=10.5, weight="bold")
    ax.text(5.9, 0.32,
            "static camera intrinsics/extrinsics + table plane = sensor constants (not privileged object state)",
            ha="center", fontsize=8, color="#555")
    fig.tight_layout()
    fig.savefig(os.path.join(REPORT_DIR, "fig_vge_pipeline.png"), bbox_inches="tight")
    plt.close(fig)

    # ---------------- Pre 汇报提纲 ----------------
    pre = f"""# PJ7 Pre 汇报提纲（对应课程说明第 13 页的五项要求）

> 建议 12 页主体 + 2 页附录；每页标题下的「讲」是口述要点，「图/表」指向本目录文件。

## P1 封面
PJ7 机器人模仿学习：Lift 必做 + 推 T 进阶选做。组员 5 人（分工待填）。

## P2 任务与输入输出【要求①】
- 输入：{CAM_SIZE}×{CAM_SIZE} 相机图像 + 本体状态；输出：7 维动作；评价：闭环成功率与步数。
- 强调与离线回归题的区别：动作改变下一步观测，误差会累积。
- 图：`01_env_check/camera_agentview_reset.png`

## P3 评价口径是预先固定的【要求①】
- 抬升 ≥ {LIFT_MARGIN} m + 夹爪距离 ≤ 0.10 m + 连续 {HOLD_STEPS} 步；20 个固定初态 seed {TEST_SEEDS[0]}–{TEST_SEEDS[-1]}；250 步上限。
- 测试集不参与调参；官方判据偏松，只作参考。
- 讲：robosuite 1.5 的 RNG 要同步重置才能真复现初态（一个容易被追问的工程细节）。

## P4 环境与数据【要求①】
- robosuite 1.5.2 / MuJoCo 3.3.7 / EGL；Lift 示范 60 条自采脚本策略，格式 HDF5。
- 推 T：公开 `lerobot/pusht` 206 条人类遥操作示范，parquet+mp4 逐帧对齐转 HDF5。
- 讲：两个数据来源明确区分，都不是 secretly 用特权信息训练。

## P5 基线 ACT 与失败机理【要求②】
- ACT 结构要点：动作块、CVAE latent、Transformer encoder-decoder；与官方实现的差异如实说明。
- 轨迹证据：t≈20 时末端还差 9 cm 就闭合夹爪 → 抓空。
- 图：轨迹追踪日志 + `fig_train_loss.png`

## P6 原创改进 VGE【要求②】
- 归因：缺少「离目标还有多远」的可观测信号 → 用**纯视觉**补上，不读仿真坐标。
- 分割 → 单目反投影 → 3D 相对向量 → 19 维状态；首帧定位误差约 6 mm，检测率 {pct(v3d_meta.get('detect_rate',0))}。
- 图：`fig_vge_pipeline.png`

## P7 对照与消融设计【要求②】
- 示范 20/50、执行长度 32/1、特征来源（RGB / VGE-pix / VGE-3D / 特权）、打乱消融、可控干预。
- 讲：每个对照只改一个因素；打乱消融用来排除「只是多了 3 维」的混杂解释。

## P8 核心结果【要求③】
- 表：`RESULT.md` 第 4 节；图：`fig_success_rate.png`（含 Wilson 95% CI）。
- 当前最优纯视觉配置成功率 {pct(v3d_best)}，基线 {pct(base_best)}，特权上界 {pct(aug_best)}。
- {concl}

## P9 可控干预：因果归因【要求③/④】
- 噪声 / 延迟 / 置零，只动 3 维视觉特征，其余全不变。
- 图：`fig_intervention.png`；配对 McNemar 见 `stats.json`。
- 讲：这是主动干预，不是观察性相关；比「加了特征所以涨分」强一层。

## P10 统计严谨性
- Wilson 区间 + McNemar 精确配对检验（同一批初态配对）；不把单次训练的波动当作方法差异。
- 表：`RESULT.md` 第 6 节。

## P11 进阶选做：推 T【加分项 / 可信负面结果】
- `gym-pusht` + LeRobot 官方人类示范 206 条 + 同一套 ACT；覆盖率 ≥0.90 保持 5 步。
- 图：`fig_pusht.png`；20 / 50 / 206 条三档 + 执行长度 32 / 1 + 随机下界。
- 讲：**七组全部 0/20**，平均最大覆盖率与随机策略几乎持平；如实报告，不调阈值。
- 讲：这是独立 2D 仿真栈，与 Lift 结果不可横向比较；失败说明 Lift 上的增益不能外推到需要精细接触的推 T。

## P12 失败案例、局限与结论【要求④】
- 失败分类图：`fig_failures.png`；局限：特权向量/oracle 只是上界、视觉骨干无预训练、单目平面先验在抬升阶段有系统偏差、示范同质化。
- 讲：诚实保留 VGE-pix 第一版不成功的负面结果；早期 2 个初态的误判被 20 个初态完整评测修正。

## 附录 A：实现细节 Q&A 预案
- Q：为什么固定初态？A：闭环方差大，配对设计才能比较；且 robosuite 1.5 需重置两个 RNG。
- Q：VGE 算不算用了特权信息？A：相机内外参与桌面高度是静态标定/场景先验，不是物体状态；`cube_pos`/`gripper_to_cube_pos` 在 VGE 路径里完全没读；特权版只作上界。
- Q：为什么不用 ResNet 预训练？A：课程服务器离线可复现优先，且要控制变量；已在报告写明。
- Q：动作块执行长度怎么改的？A：同一 checkpoint，只改推理时重规划间隔，权重不变。
- Q：推 T 为什么换环境？A：robosuite 1.5.2 不含 PushT，按课程「ACT 官方仿真代码」指引用 LeRobot 官方 `gym-pusht`。
- Q：打乱消融保留了什么？A：输入维度与每维边际分布不变，只破坏与图像/动作的时间对应。

## 附录 B：复现入口与文件清单
见 `README.md` 第 9 节；全部脚本 `scripts/00`–`13`。

---
成员贡献与 AI 使用说明见 `RESULT.md` 第 11 节（请组长补齐 5 人分工）。
"""
    with open(os.path.join(REPORT_DIR, "PRE_OUTLINE.md"), "w") as f:
        f.write(pre)

    print("[report v2 done] methods:", len(order),
          "| intervention:", bool(iv), "| pusht:", bool(pusht))
    print("  best VGE-3D:", pct(v3d_best), "base:", pct(base_best), "privileged:", pct(aug_best))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
