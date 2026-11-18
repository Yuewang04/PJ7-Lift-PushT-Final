#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""734 - v3.57 300 DPI figures (ZERO EPISODE).

Six figures: Q1/Q2 premise, ACID transfer mechanism, bearing-surface
orthogonality, frozen-gate scoreboard, and two 16:9 deck pages.

The scatter data are RE-DERIVED from the frozen dataset and asserted equal
to the premise certificate's measurement_arrays_sha256, so the figures can
never silently disagree with the published verdict.
"""
import os
import json
import hashlib
import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image
import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
RDIR = os.path.join(ROOT, "results")
PDIR = os.path.join(ROOT, "06_pusht")
NPZ = os.path.join(PDIR, "v357_idm_dataset.npz")
PREM = os.path.join(PDIR, "v357_premise_measurement.json")
ORTHO = os.path.join(PDIR, "v357_orthogonality.json")
SCOPE = os.path.join(PDIR, "v357_scope_preregistration.json")
NEG = os.path.join(PDIR, "v357_negative_release.json")
DATA = os.path.join(PDIR, "v357_idm_dataset.json")
OUT = os.path.join(RDIR, "v357", "v357_figure_certificate.json")

plt.rcParams["font.sans-serif"] = [
    "Noto Sans CJK SC", "Noto Sans CJK JP", "Noto Sans CJK TC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.facecolor"] = "white"

RED = "#c0392b"
GREEN = "#1e8449"
GREY = "#7f8c8d"
BLUE = "#2c3e50"
GOLD = "#d68910"
LIGHT = "#ecf0f1"
PALE_RED = "#fdecea"
PALE_GREEN = "#eafaf1"
PALE_BLUE = "#eaf2f8"


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def save(fig, name, cert):
    p = os.path.join(RDIR, name)
    fig.savefig(p, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    with Image.open(p) as im:
        dpi = im.info.get("dpi", (0, 0))
        assert abs(dpi[0] - 300) < 0.01 and abs(dpi[1] - 300) < 0.01, name
        size = im.size
    cert.append({"file": name, "dpi": [300, 300],
                 "pixels": list(size), "sha256": sha(p)})


pr, orr, sc, neg, dc = J(PREM), J(ORTHO), J(SCOPE), J(NEG), J(DATA)
q1, q2 = pr["Q1_idm_validity"], pr["Q2_residual_informativeness"]

# ---- re-derive the exact arrays used by the verdict ----------------------
Z = np.load(NPZ)
X, Y, tr, te = Z["X"], Z["Y"], Z["tr_idx"], Z["te_idx"]
q2d, q2v, q2O, q2A = Z["q2_d"], Z["q2_valid"], Z["q2_O_pred"], Z["q2_A"]
lam = float(sc["idm_definition"]["ridge_lambda_FROZEN"])


def design(M):
    return np.concatenate([np.asarray(M, np.float64),
                           np.ones((len(M), 1), np.float64)], axis=1)


Dtr = design(X[tr])
W = np.linalg.solve(Dtr.T @ Dtr + lam * np.eye(Dtr.shape[1]), Dtr.T @ Y[tr])
valid = np.asarray(q2v, bool) & np.isfinite(q2d)
res, div = [], []
for i in np.flatnonzero(valid):
    O = np.asarray(q2O[i], np.float64)
    Aseq = np.asarray(q2A[i], np.float64)
    Xin = np.concatenate([O[:-1], O[1:]], axis=1)
    ahat = design(Xin) @ W
    res.append(float(np.mean(np.linalg.norm(ahat - Aseq, axis=1))))
    div.append(float(q2d[i]))
res, div = np.asarray(res), np.asarray(div)
assert hashlib.sha256(np.concatenate([res, div]).tobytes()).hexdigest() == \
    pr["measurement_arrays_sha256"], "figure arrays disagree with the verdict"
assert len(res) == q2["n_valid_pairs"]

cert = []
render_disclosures = [
    {"issue": "mechanism diagram title almost touched the two upper boxes",
     "fix": "lower both upper boxes from y=0.55,h=0.38 to y=0.53,h=0.36 "
            "and move the 'preconditions differ' annotation down accordingly",
     "layer": "render_only", "scientific_changes": "NONE"},
    {"issue": "two deck pages left excessive blank space below the main card",
     "fix": "extend the lower full-width card from y=0.135,h=0.32 to "
            "y=0.075,h=0.38; all text stays inside the card",
     "layer": "render_only", "scientific_changes": "NONE"},
    {"issue": "a verbatim English quote was labelled as a paraphrase",
     "fix": "relabel 'the transition (原文要旨·译述)' as "
            "'the transition (原文逐字引句)' on deck page A",
     "layer": "caption_accuracy_only", "scientific_changes": "NONE"},
]

# =========================================================================
# 1. Q1 / Q2 premise
# =========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.6))
vals = [q1["mae_idm"], q1["mae_constant_baseline"]]
bars = ax1.bar(["训练出的 IDM", "常数基线"], vals,
               color=[GREEN, GREY], width=0.55)
ax1.set_ylabel("held-out 动作预测 MAE（/512 归一化）", fontsize=11)
ax1.set_title("Q1 通过：IDM 确实学得出来", fontsize=12.5, color=BLUE, pad=12)
ax1.set_ylim(0, max(vals) * 1.28)
for b, v in zip(bars, vals):
    ax1.text(b.get_x() + b.get_width() / 2, v + max(vals) * 0.028,
             "%.6f" % v, ha="center", va="bottom", fontsize=10.5, color=BLUE)
ax1.text(0.02, 0.95,
         "相对改进 96.11%\nPearson corr = 0.9992\nheld-out = 960 个转移",
         transform=ax1.transAxes, fontsize=10.2, va="top", color=BLUE,
         bbox=dict(boxstyle="round,pad=0.45", fc=PALE_GREEN, ec=GREEN, lw=1.0))
ax1.grid(axis="y", alpha=0.25)

ax2.scatter(res, div, s=15, alpha=0.42, color=BLUE, edgecolors="none")
if len(res) > 3:
    cf = np.polyfit(res, div, 1)
    xs = np.linspace(float(res.min()), float(res.max()), 50)
    ax2.plot(xs, np.polyval(cf, xs), color=GOLD, lw=1.8,
             label="最小二乘趋势线（描述性）")
ax2.set_xlabel("逆动力学动作一致性残差 r", fontsize=11)
ax2.set_ylabel("真实预测-实绩覆盖率分歧 d", fontsize=11)
ax2.set_title("Q2 失败：残差不携带分歧信息", fontsize=12.5, color=BLUE, pad=12)
ax2.legend(fontsize=9, loc="upper left", framealpha=0.95)
ax2.text(0.97, 0.95,
         "n = 480 有效对\nSpearman ρ = +0.05036\n冻结下限 ρ ≥ 0.15\n"
         "置换 p = 0.27936（2000 次）\n残差 std = 0.001509",
         transform=ax2.transAxes, fontsize=9.6, va="top", ha="right",
         color=RED, bbox=dict(boxstyle="round,pad=0.45",
                              fc=PALE_RED, ec=RED, lw=1.0))
ax2.grid(alpha=0.22)
fig.suptitle("v3.57 零 episode 前提检验 · 0 policy episode · 0 seed",
             fontsize=13.2, color=BLUE, y=1.02)
fig.tight_layout()
save(fig, "fig_v3_v357_premise.png", cert)

# =========================================================================
# 2. ACID transfer mechanism
# =========================================================================
fig, ax = plt.subplots(figsize=(13.4, 6.4))
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")


def box(x, y, w, h, title, lines, fc, ec, fs=10.0):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.012",
        facecolor=fc, edgecolor=ec, linewidth=1.5))
    ax.text(x + w / 2, y + h - 0.055, title, ha="center", va="top",
            fontsize=11.6, color=ec, fontweight="bold")
    for k, ln in enumerate(lines):
        ax.text(x + 0.018, y + h - 0.115 - k * 0.052, ln,
                ha="left", va="top", fontsize=fs, color=BLUE)


box(0.02, 0.53, 0.44, 0.36, "ACID 原文（S4，arXiv:2607.02403v2）", [
    "learned visual world model 预测潜在转移",
    "中间转移可能物理上不可实现（幻觉）",
    "IDM 从 (o_t, o_{t+1}) 反推动作 â_t",
    "一致性残差检出幻觉 → 规划代价惩罚",
], PALE_BLUE, BLUE)
box(0.54, 0.53, 0.44, 0.36, "PJ7 冻结 110 / 510 规划器", [
    "86_pusht_bcp.py::rollout → fast_step",
    "与 IDM 训练数据同一个 pymunk 物理模拟器",
    "没有 learned world model，没有幻觉转移",
    "条件动作几乎可被平凡复原（Q1 corr 0.9992）",
], PALE_GREEN, GREEN)
ax.annotate("", xy=(0.52, 0.70), xytext=(0.48, 0.70),
            arrowprops=dict(arrowstyle="<->", color=GOLD, lw=2.0))
ax.text(0.50, 0.745, "前提不同", ha="center", fontsize=10.5, color=GOLD)

box(0.02, 0.10, 0.96, 0.36, "零 episode 实测结论 · 方向 A 关闭", [
    "Q1 通过：IDM 可学（MAE 0.006253 vs 0.160911，相对改进 96.11%，corr 0.9992）。",
    "Q2 失败：残差 std 0.001509（非退化）、480 有效对、2000 次置换，ρ = +0.05036 仍远低于冻结下限 0.15，p = 0.27936。",
    "机制归因：真实分歧来自单帧状态估计误差，而 exact-physics rollout 的一致性残差与起点误差结构性解耦。",
    "因此「照抄 ACID 模块」在 exact-SFC planner 上不成立——这是读原文才得到的判断，不是又一轮补丁失败。",
], PALE_RED, RED, fs=10.2)
ax.text(0.5, 0.965, "为什么最可迁移的外部方向反而不可迁移",
        ha="center", va="top", fontsize=14, color=BLUE, fontweight="bold")
ax.text(0.5, 0.025,
        "来源：v3.56 诊断报告 §2.3 / §6 方向 A；原文引句均为逐字引用，二手数值已排除。",
        ha="center", fontsize=9, color=GREY)
save(fig, "fig_v3_v357_transfer.png", cert)

# =========================================================================
# 3. orthogonality
# =========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.6),
                               gridspec_kw={"width_ratios": [1.0, 1.35]})
ax1.axis("off")
ax1.set_title("承重面正交性 · AST + 字面扫描", fontsize=12.5,
              color=BLUE, pad=12)
rows = [
    ("扫描历史 Python 文件", orr["python_files_scanned"]),
    ("解析失败", orr["python_parse_failures"]),
    ("函数 / 赋值目标命中", orr["n_function_or_store_target_hits"]),
    ("字面命中（逐条裁定）", orr["n_literal_hits"]),
    ("其中属规划代价 IDM 残差", orr["n_planner_cost_idm_residual_hits"]),
]
y = 0.88
for name, v in rows:
    ax1.text(0.03, y, name, fontsize=10.6, color=BLUE, va="center")
    col = RED if (name.startswith("其中") or name.startswith("函数")) and v else BLUE
    ax1.text(0.97, y, str(v), fontsize=11.4, color=col,
             ha="right", va="center", fontweight="bold")
    y -= 0.135
ax1.text(0.03, 0.10, "结论：orthogonal = True\n冻结 510 打分锚点仍在，512 runner 不存在",
         fontsize=10.2, color=GREEN, va="bottom",
         bbox=dict(boxstyle="round,pad=0.45", fc=PALE_GREEN, ec=GREEN, lw=1.0))

layers = [
    ("POLICY_CLASS / TRAINING_OBJECTIVE", "别人换过", "PJ7 从未换"),
    ("REPRESENTATION / WORLD_MODEL", "别人换过", "PJ7 从未换"),
    ("PLANNING_OBJECTIVE", "别人换过", "v3.57 首次检验 → 关闭"),
    ("EXECUTION_MONITORING", "别人换过", "PJ7 从未换"),
    ("COMMITMENT_BOUNDARY", "别人换过", "v3.55 已试 TIER-3"),
    ("STATE_ESTIMATION", "PJ7 换过", "v3.53→v3.54 唯一 TIER-1"),
]
ax2.set_xlim(0, 1)
ax2.set_ylim(0, 1)
ax2.axis("off")
ax2.set_title("别人的承重面 vs PJ7 的 12 轮", fontsize=12.5,
              color=BLUE, pad=12)
ax2.text(0.02, 0.95, "承重面", fontsize=9.8, color=GREY)
ax2.text(0.68, 0.95, "外部 SOTA", fontsize=9.8, color=GREY)
ax2.text(0.98, 0.95, "PJ7", fontsize=9.8, color=GREY, ha="right")
for i, (a, b, c) in enumerate(layers):
    yy = 0.86 - i * 0.145
    fc = PALE_RED if i == 2 else (PALE_GREEN if i == 5 else LIGHT)
    ax2.add_patch(FancyBboxPatch(
        (0.01, yy - 0.045), 0.98, 0.115,
        boxstyle="round,pad=0.004,rounding_size=0.008",
        facecolor=fc, edgecolor="none"))
    ax2.text(0.025, yy + 0.008, a, fontsize=9.4, color=BLUE, va="center")
    ax2.text(0.68, yy + 0.008, b, fontsize=9.2, color=BLUE, va="center")
    ax2.text(0.975, yy + 0.008, c, fontsize=9.2,
             color=RED if i in (2, 4) else GREEN,
             va="center", ha="right")
ax2.text(0.5, 0.015,
         "v3.56 元分析：11/12 轮 TIER-3；C5 12/12 说明机制全都生效，瓶颈不是「没触发」。",
         ha="center", fontsize=9.2, color=GREY)
fig.tight_layout()
save(fig, "fig_v3_v357_orthogonality.png", cert)

# =========================================================================
# 4. frozen gate scoreboard
# =========================================================================
fig, ax = plt.subplots(figsize=(12.6, 6.6))
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.set_title("730 事前冻结判据 · 732 实测结果（不可事后修改）",
             fontsize=13.4, color=BLUE, pad=14, fontweight="bold")
cols = [0.025, 0.235, 0.50, 0.735, 0.965]
heads = ["判据", "事前冻结阈值", "实测值", "结果"]
for x, h in zip(cols[:4], heads):
    ax.text(x, 0.915, h, fontsize=10.6, color=GREY, fontweight="bold")
ax.plot([0.02, 0.98], [0.895, 0.895], color=BLUE, lw=1.2)

rows = [
    ("Q1 · MAE 相对改进", "≥ 0.10", "0.9611", True),
    ("Q1 · Pearson corr", "≥ 0.40", "0.9992", True),
    ("Q1 · held-out 数", "≥ 800", "960", True),
    ("Q2 · 残差 std", "≥ 1e-6", "0.001509", True),
    ("Q2 · Spearman ρ", "≥ 0.15", "+0.05036", False),
    ("Q2 · 置换 p（双尾）", "< 0.05", "0.27936", False),
    ("Q2 · 四分位 gap", "> 0", "+0.003759", True),
    ("Q2 · 有效对数", "≥ 200", "480", True),
]
yy = 0.855
for name, thr, got, ok in rows:
    ax.add_patch(FancyBboxPatch(
        (0.015, yy - 0.032), 0.97, 0.075,
        boxstyle="round,pad=0.003,rounding_size=0.006",
        facecolor=PALE_GREEN if ok else PALE_RED, edgecolor="none"))
    ax.text(cols[0], yy, name, fontsize=10.0, color=BLUE, va="center")
    ax.text(cols[1], yy, thr, fontsize=10.0, color=BLUE, va="center")
    ax.text(cols[2], yy, got, fontsize=10.2, color=BLUE, va="center",
            fontweight="bold")
    ax.text(cols[4], yy, "PASS" if ok else "FAIL", fontsize=10.2,
            color=GREEN if ok else RED, va="center", ha="right",
            fontweight="bold")
    yy -= 0.092

ax.text(0.02, 0.075,
        "总裁决：Q1 PASS / Q2 FAIL → PREMISE_FAILED_ZERO_EPISODE_NEGATIVE_NO_BLIND_TEST",
        fontsize=11.0, color=RED, fontweight="bold", va="center")
ax.text(0.02, 0.028,
        "失败规则（730 冻结）：不开盲测、不放宽门槛、不换信号、不补探针、不派生 runner、不消耗 seed。",
        fontsize=9.6, color=BLUE, va="center")
save(fig, "fig_v3_v357_gates.png", cert)

# =========================================================================
# 5-6. two 16:9 deck pages
# =========================================================================
def page(name, title, subtitle, cards, footer):
    fig, ax = plt.subplots(figsize=(13.333, 7.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0.90), 1, 0.10,
                               transform=ax.transAxes, facecolor=BLUE,
                               edgecolor="none"))
    ax.text(0.035, 0.955, title, fontsize=19, color="white",
            va="center", fontweight="bold")
    ax.text(0.965, 0.955, "v3.57 · ZERO EPISODE", fontsize=11,
            color="#d6e4f0", va="center", ha="right")
    ax.text(0.035, 0.865, subtitle, fontsize=11.4, color=BLUE, va="center")
    for (x, y, w, h, head, lines, fc, ec) in cards:
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.010,rounding_size=0.010",
            facecolor=fc, edgecolor=ec, linewidth=1.4))
        ax.text(x + 0.018, y + h - 0.035, head, fontsize=12.2,
                color=ec, va="top", fontweight="bold")
        for k, ln in enumerate(lines):
            ax.text(x + 0.018, y + h - 0.085 - k * 0.048, ln,
                    fontsize=10.0, color=BLUE, va="top")
    ax.text(0.5, 0.028, footer, fontsize=9.2, color=GREY, ha="center")
    save(fig, name, cert)


page("ppt_v357_a.png",
     "为什么照抄 ACID 不成立",
     "v3.56 报告 §6 方向 A 的零 episode 可证伪检验 · 读原文而非抄模块",
     [
         (0.025, 0.50, 0.455, 0.32, "ACID 的前提",
          ["learned visual world model 会幻觉出",
           "不可实现的中间转移；IDM 一致性残差",
           "正是用来检出这些幻觉。",
           "原文：realizability is a property of",
           "the transition（原文逐字引句）"],
          PALE_BLUE, BLUE),
         (0.52, 0.50, 0.455, 0.32, "PJ7 的实际情况",
          ["110/510 用 exact-SFC rollout：",
           "fast_step 在同一个 pymunk 模拟器上。",
           "没有 learned world model，就没有",
           "可被 IDM 检出的幻觉转移。",
           "承重面根本不同。"],
          PALE_GREEN, GREEN),
         (0.025, 0.075, 0.95, 0.38, "零 episode 实测（0 policy episode / 0 seed）",
          ["Q1 通过：IDM 可学，held-out MAE 0.006253 vs 常数 0.160911，Pearson 0.9992（960 个转移）。",
           "Q2 失败：480 个有效对、2000 次事前冻结置换，Spearman ρ = +0.05036 < 冻结下限 0.15，p = 0.27936。",
           "残差非退化（std 0.001509）却与真实覆盖率分歧结构性解耦 → 不是样本不足，是前提不成立。",
           "结论：方向 A 关闭。这是机制级负面结果，不是第 34 个补丁又没触发。"],
          PALE_RED, RED),
     ],
     "来源：arXiv:2607.02403v2 原文 + v3.56 外部文献诊断报告；二手摘要数值已被排除，不同环境数字不可并列比较。")

page("ppt_v357_b.png",
     "零 episode 负面发布 · 红线与下一步",
     "按 730 事前冻结的失败规则执行，没有开盲测",
     [
         (0.025, 0.50, 0.455, 0.32, "本轮做了 / 没做",
          ["做了：承重面正交性（574 文件 0 命中）、",
           "  离线 IDM 数据集、Q1/Q2 前提测量。",
           "没做：runner、盲测预注册、seed、",
           "  policy episode、新 Tier、新成功率。",
           "0 episode · 0 seed · 0 提分"],
          PALE_BLUE, BLUE),
         (0.52, 0.50, 0.455, 0.32, "红线不变",
          ["Δ > 0 ≠ 显著性 ≠ Tier-1/2 ≠ 提分；",
           "p<0.05 且 Δ<0 是显著变差。",
           "CAL 永久排除；DEV 描述性；",
           "teacher gain 是特权上界；",
           "不追加 seed、不合并 p、不改判据。"],
          PALE_RED, RED),
         (0.025, 0.075, 0.95, 0.38, "下一轮（待检验假设，不是结论，本轮不授权任何 episode）",
          ["B：在线漂移监测 + 事件触发截断 + 恢复性重规划（VLA-Corrector）；v3.55 只做了静态承诺缩短，缺后两件。",
           "C-lite：learned chunk-value / 规划目标——12 轮唯一 TIER-1 来自换承重面并引入真实训练组件。",
           "任何新效果实验必须另起全新 seed 池 + 零 episode 前提 + 新预注册 + 唯一一次新盲测。",
           "v3.54 TIER-1 仍是本项目唯一可部署统计显著正向效应；v3.53 / v3.55 的 TIER-3 永久不变。"],
          PALE_GREEN, GREEN),
     ],
     "审计 / final gate / packed verify / 归档 md5 全绿都不等于可部署提分；正负结果一律如实发布。")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
fc = {
    "certificate": "V357 300 DPI FIGURE CERTIFICATE",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "premise_sha256": sha(PREM),
    "negative_release_sha256": sha(NEG),
    "measurement_arrays_sha256": pr["measurement_arrays_sha256"],
    "figure_data_rederived_and_verified": True,
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
    "scientific_changes": "NONE",
    "render_fix_disclosures": render_disclosures,
    "figures": cert,
    "n_figures": len(cert),
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(fc, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V357 FIGURES", len(cert), "at 300 DPI")
for c in cert:
    print(" ", c["file"], c["pixels"], c["sha256"][:12])
print("arrays verified against verdict:", fc["figure_data_rederived_and_verified"])
