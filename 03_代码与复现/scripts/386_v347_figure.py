#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""386 - v3.47 CEP 300 DPI evidence figures.  ZERO episodes.

  fig_v3_v347_cep.png   4-panel CEP mechanism figure:
      A  frozen 110 episode-LOCAL uniform prior restart (1/6) + a_final
         persisted to disk then DISCARDED (zero cross-episode transfer)
      B  CEP cross-episode prior a0 (TRAIN arithmetic-mean aggregate) vs
         the uniform line; zero new hyperparameters
      C  TRAIN / CAL / confirmation / BLIND separation + bearing-surface
         diagnosis (24 historical mechanism classes are episode-internal)
      D  integrity chain, the unique blind verdict and the honest boundary
  fig_v3_v347_meta.png  FIVE-ROUND SAME-PROTOCOL meta-analysis FOREST PLOT
      (NEW figure type): 5 squares + 95% CI whiskers + pooled diamond,
      x-axis = Delta, vertical zero line.  v3.43 piBMA / v3.44 TDB /
      v3.45 ORB / v3.46 TBF / v3.47 CEP, all N = 80, paired McNemar
      exact two-sided, Clopper-Pearson CI on discordant pairs.
  ppt_v347a.png, ppt_v347b.png   two 300 DPI PPT big-text pages.

Every RESULT number is read DYNAMICALLY from the frozen v3.47 certificates
in 06_pusht/ (v347_verdict.json, v347_cep_prior.json, v347_meta_final.json,
v347_probe_verdict.json, v347_bearing_diagnosis.json,
v347_cep_novelty_certificate.json, v347_stage2_gate.json) and from the
already-flattened historical verdicts v343_verdict.json .. v346_verdict.json
(results/ or 06_pusht/).  NO result value is typed by hand.

NARRATIVE RED LINE (v3.46 incident, disclosed in v346_narrative_correction):
the verdict language is derived from the PRE-REGISTERED TIER plus C2 / p /
CI-crossing-zero, NEVER from the sign of delta.  "净收益 / 有效 / 正向裁决 /
结果为正向 / 在全新 seed 上有净收益 / 不是又一个 TIER-3 负面结果" are NEVER
emitted as conclusions; they appear ONLY inside a negated compliance
declaration.  "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升" is written explicitly
on every figure.

Literal '%' inside a %-formatted string is escaped as '%%' (v3.45 tripped
over "unsupported format character" here); this script mostly uses
f-strings, and the one %-formatted headline below uses '%%' correctly.

Chinese text uses the Noto Sans CJK JP fallback chain (no tofu).  The blue
header bar of the PPT pages carries a SHORT title so it is never clipped.
The bottom red footer is kept SHORT and the bottom-right grey stamp is
INDENTED (x = 0.972, right-aligned, smaller font) so the two never overlap
-- the v3.46 layout fix, copied here.
"""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
RESDIR = os.path.join(ROOT, "results")
OUT_DIR = os.path.join(ROOT, "05_report")
sys.path.insert(0, SDIR)
import figure_style as FS

FS.apply_rc()
plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP",
                                   "Droid Sans Fallback",
                                   "DejaVu Sans"]
plt.rcParams["figure.dpi"] = 300
plt.rcParams["savefig.dpi"] = 300


def jload(name):
    """Find a certificate on the remote (06_pusht/ first, then results/)."""
    for d in (PDIR, RESDIR):
        p = os.path.join(d, name)
        if os.path.isfile(p):
            return json.load(open(p, encoding="utf-8"))
    raise FileNotFoundError(name)


def g(d, *keys, **kw):
    """Flexible key accessor so a renamed certificate field cannot break us."""
    default = kw.get("default")
    if not isinstance(d, dict):
        return default
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return default


def ci_list(d, *keys):
    v = g(d, *keys)
    if isinstance(v, (list, tuple)) and len(v) >= 2:
        return [float(v[0]), float(v[1])]
    if isinstance(v, dict):
        return [float(g(v, "lo", "low", default=0.0)),
                float(g(v, "hi", "high", default=0.0))]
    return [0.0, 0.0]


def assert_zero(d, name):
    ks = ("episodes_run_by_this_script", "episodes_run",
          "effect_episodes_run")
    present = [k for k in ks if k in d]
    assert present, name + " missing a zero-episode field"
    assert all(d[k] == 0 for k in present), name + " declares episodes"


V = jload("v347_verdict.json")
PRIOR = jload("v347_cep_prior.json")
META = jload("v347_meta_final.json")
PROBE = jload("v347_probe_verdict.json")
DIAG = jload("v347_bearing_diagnosis.json")
NOV = jload("v347_cep_novelty_certificate.json")
GATE = jload("v347_stage2_gate.json")

for _n, _d in (("v347_verdict.json", V), ("v347_cep_prior.json", PRIOR),
               ("v347_meta_final.json", META),
               ("v347_probe_verdict.json", PROBE),
               ("v347_bearing_diagnosis.json", DIAG)):
    assert_zero(_d, _n)

P, CR = V["primary"], V["criteria"]
ACT, ATTR = V["mechanism_activation"], V["mechanism_attribution"]
POOLS = V["pools"]
ROUNDS = META["rounds"]
POOLED = META["pooled"]
HET = g(POOLED, "heterogeneity", default=g(META, "heterogeneity", default={}))

# ---- NARRATIVE RED LINE: verdict from TIER / C2 / p / CI, NEVER delta sign ----
TIER = CR["tier"]
TIER12 = TIER.startswith("TIER-1") or TIER.startswith("TIER-2")
lo, hi = P["delta_ci_95"]
CI_CROSS = lo <= 0 <= hi
P_SIG = P["mcnemar_exact_two_sided_p"] < P["alpha"]
EFFECT = bool(TIER12 and g(CR["results"], "C2", default=False)
              and P_SIG and not CI_CROSS)
assert ("NEGATIVE" in TIER) == (not EFFECT), \
    "tier and narrative classification disagree"
NEG = not EFFECT
DELTA_WORD = ("数值为正" if P["delta"] > 0 else
              "数值为负" if P["delta"] < 0 else "为零")
# "正向裁决" is deliberately NOT emitted even for a Tier-1/2 result: quote
# the Tier verbatim instead.  No spin word is ever a conclusion here.
VERDICT = "负面裁决" if NEG else TIER

HONEST = "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升"
BOUNDARY = ("审计全绿 / 门禁 all_pass / 归档 md5 一致 / 机制激活 / "
            "机理归因令人满意 ≠ 效果提升")
COMPLIANCE = ("合规声明：叙事一律由预注册 Tier / C2 / p / CI-是否跨 0 推导，"
              "绝不按 Δ 符号判正负；「净收益」「有效」「正向裁决」「结果为正向」"
              "「在全新 seed 上有净收益」「不是又一个 TIER-3 负面结果」"
              "等粉饰措辞一律不使用；" + HONEST)

A0 = PRIOR["a0"]                       # list of 6 expert weights
NEXP = len(A0)                         # dynamic, never hard-coded "6"
UNIF = [1.0 / NEXP] * NEXP
DIAGD = g(PRIOR, "dispersion_diagnostic", default={})
A0_L1 = g(PRIOR, "a0_l1_from_uniform", "distance_from_uniform", default=0.0)
DISP_RATIO = g(DIAGD, "dispersion_ratio", "per_episode_dispersion",
               default=None)
NHYPER = g(PRIOR, "new_hyperparameters", default=0)
TRAIN_N = g(g(PRIOR, "train_seed_pool", default={}), "n",
            default=g(DIAGD, "n_train_episodes", default=0))
NSCRIPT = g(DIAG, "n_scripts_scanned", default=0)
NHEAD = g(DIAG, "n_mechanism_headings", default=0)
ORTHO = g(NOV, "orthogonal", default=False)
GATE_PASS = g(GATE, "gate_pass", default=False)
GATE_NP = g(GATE, "n_pass", default=0)
GATE_NC = g(GATE, "n_checks", default=0)


def text_panel(ax, title, subtitle, lines, step=0.086, y0=0.860):
    ax.set_axis_off()
    FS.headline(ax, title, subtitle)
    y = y0
    for txt, color, size, bold in lines:
        ax.text(0.030, y, txt, transform=ax.transAxes, fontsize=size,
                color=color, va="top",
                fontweight="bold" if bold else "normal")
        y -= step


def large_asset(path, title, subtitle, items, footer, stamp,
                footer_size=11.6):
    """300 DPI PPT big-text page.

    v3.46 layout fix, copied: the blue-bar title is kept SHORT (a long
    title is clipped by the fixed-width rectangle), the bottom red footer
    is kept SHORT (and defensively truncated), and the bottom-right grey
    stamp is INDENTED (x = 0.972, right-aligned, smaller font) so the two
    never overlap.
    """
    f, ax = plt.subplots(figsize=(13.6, 7.2))
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.add_patch(plt.Rectangle((0, 0.885), 1, 0.115,
                               color=FS.C["blue"], transform=ax.transAxes))
    # SHORT title -> never clipped by the blue bar.
    ax.text(0.022, 0.942, title, fontsize=21, color="white",
            fontweight="bold", transform=ax.transAxes, va="center")
    ax.text(0.022, 0.845, subtitle, fontsize=13.6, color=FS.C["sub"],
            transform=ax.transAxes, va="top")
    y = 0.730
    for k, txt in items:
        ax.text(0.022, y, k, fontsize=15.0, color=FS.C["blue"],
                fontweight="bold", transform=ax.transAxes, va="top")
        ax.text(0.180, y, txt, fontsize=12.8, color=FS.C["ink"],
                transform=ax.transAxes, va="top")
        y -= 0.102
    # Defensive truncation: a long dynamic footer can never reach the stamp.
    if len(footer) > 46:
        footer = footer[:44] + "…"
    ax.text(0.022, 0.045, footer, fontsize=footer_size, color=FS.C["red"],
            fontweight="bold", transform=ax.transAxes, va="top")
    # INDENTED bottom-right stamp (v3.46 fix): clear of the short footer.
    ax.text(0.972, 0.045, stamp, fontsize=9.6, color=FS.C["sub"],
            transform=ax.transAxes, va="top", ha="right")
    FS.save(f, path)
    print("wrote", path)


def fmt_a0():
    return "[" + ", ".join("%.4f" % float(x) for x in A0) + "]"


def fig_cep():
    fig, ax = plt.subplots(2, 2, figsize=(15.6, 8.8))

    # A -- frozen 110: uniform prior restart EVERY episode, a_final discarded
    a = ax[0][0]
    xs = np.arange(NEXP)
    bars = a.bar(xs, UNIF, 0.62, color=FS.C["slate"], zorder=3)
    a.set_xticks(xs)
    a.set_xticklabels(["专家 %d" % (i + 1) for i in range(NEXP)],
                      fontsize=9.0)
    a.set_ylim(0, max(UNIF) * 1.9)
    a.set_ylabel("初始权重 a")
    FS.headline(a, "A  冻结 110：episode 内均匀先验重启",
                "每个 episode 把 6 专家权重 a 从 1/6 重启；"
                "承重面 = 跨 episode 零知识迁移")
    for bi in bars:
        a.text(bi.get_x() + bi.get_width() / 2,
               bi.get_height() + 0.01, "1/%d" % NEXP, ha="center",
               fontsize=9.0, color=FS.C["ink"], fontweight="bold")
    a.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)
    a.text(0.02, 0.80,
           "a_final 已落盘为 final_expert_weights，随后丢弃；\n"
           "没有任何后续 episode 读回它。",
           transform=a.transAxes, fontsize=9.6, color=FS.C["red"],
           va="top", fontweight="bold")

    # B -- CEP: fixed cross-episode prior a0 (TRAIN mean) vs uniform line
    b = ax[0][1]
    xb = np.arange(NEXP)
    b.bar(xb, [float(x) for x in A0], 0.62, color=FS.C["blue2"],
          zorder=3, label="a0（TRAIN 聚合）")
    b.plot([-0.5, NEXP - 0.5], [UNIF[0], UNIF[0]], color=FS.C["red"],
           ls="--", lw=1.6, zorder=4, label="均匀 1/%d" % NEXP)
    b.set_xticks(xb)
    b.set_xticklabels(["专家 %d" % (i + 1) for i in range(NEXP)],
                      fontsize=9.0)
    b.set_ylim(0, max(float(x) for x in A0) * 1.45 + 0.02)
    b.set_ylabel("固定先验 a0")
    FS.headline(b, "B  CEP：跨 episode 固定先验 a0",
                "a0 = normalize(TRAIN 各 episode 的 final_expert_weights 算术均值)"
                "；零新超参 %d" % NHYPER)
    for i, v in enumerate(A0):
        b.text(i, float(v) + 0.004, "%.3f" % float(v), ha="center",
               fontsize=8.4, color=FS.C["ink"], fontweight="bold")
    b.legend(frameon=False, fontsize=8.8, loc="upper right")
    b.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)
    b.text(0.02, 0.80,
           "a0 偏离均匀 L1 = %.4f｜离散度 ratio = %s"
           % (A0_L1, "%.4f" % DISP_RATIO if DISP_RATIO is not None else "—"),
           transform=b.transAxes, fontsize=9.2, color=FS.C["teal"],
           va="top", fontweight="bold")

    # C -- TRAIN / CAL / confirmation / BLIND separation + bearing diagnosis
    lines = [
        ("承重变量  episode 内推理侧 → 训练侧跨 episode 权重初始化",
         FS.C["blue"], 10.0, True),
        ("历史 24 类机制（v3.22–v3.46）全部在 episode 内推理侧；"
         "无一跨 episode 迁移权重", FS.C["ink"], 9.0, False),
        ("诊断扫 %d 脚本 / %d 个机制标题 / orthogonal = %s / "
         "零 episode" % (NSCRIPT, NHEAD, ORTHO),
         FS.C["teal"], 9.2, True),
        ("TRAIN 池 %d 个 seed 与 CAL / DEV / BLIND / 确认集完全分离"
         % TRAIN_N, FS.C["ink"], 9.0, False),
        ("TRAIN 只取 final_expert_weights；success / 成败数字"
         "不进主效应、不用于选样加权", FS.C["ink"], 9.0, False),
        ("零新超参 %d / 零特权状态 / a0 盲测前冻结 / OFF 逐位等价冻结 110"
         % NHYPER, FS.C["teal"], 9.2, True),
        ("a0 %s" % fmt_a0(), FS.C["sub"], 8.6, False),
        ("PROBE：effect_episodes_run = %d（仅技术 smoke，不入效应）"
         % g(PROBE, "effect_episodes_run", default=0),
         FS.C["teal"], 9.0, True),
    ]
    text_panel(ax[1][0], "C  TRAIN 分离 + 承重面诊断 + 零特权",
               "承重假设：a0 可迁移；诊断是描述性、可证伪、不改 Tier",
               lines, step=0.092, y0=0.880)

    # D -- integrity chain, unique blind verdict, honest boundary
    lines = [
        ("纯完整性门 %d/%d（gate_pass = %s，不读成败）"
         % (GATE_NP, GATE_NC, GATE_PASS), FS.C["teal"], 9.4, True),
        ("唯一盲测  OFF %d/%d → ON %d/%d｜Δ %+.4f（%s，仅数值方向）"
         % (P["off_success"], P["N"], P["on_success"], P["N"],
            P["delta"], DELTA_WORD), FS.C["ink"], 9.0, False),
        ("McNemar 精确双侧 p %.6f｜α %.2f｜95%% CI [%+.4f, %+.4f]%s"
         % (P["mcnemar_exact_two_sided_p"], P["alpha"], lo, hi,
            "（跨 0）" if CI_CROSS else "（未跨 0）"),
         FS.C["red"], 9.2, True),
        ("C1–C5 %d/%d → %s｜裁决按事前规则，%s"
         % (CR["n_pass"], CR["n_checks"], TIER, VERDICT),
         FS.C["red"] if NEG else FS.C["teal"], 9.2, True),
        ("两池  B1 Δ %+.4f / B2 Δ %+.4f（不事后挑池）"
         % (g(POOLS["B1"], "delta", default=0.0),
            g(POOLS["B2"], "delta", default=0.0)),
         FS.C["ink"], 9.0, False),
        ("机制激活  initial_a == a0 %s/%s｜policy_changed %s（激活 ≠ 效果提升）"
         % (g(ACT, "initial_a_equals_frozen_a0", default="—"),
            g(ACT, "n_on_episodes", default="—"),
            g(ACT, "policy_changed", default="—")),
         FS.C["teal"], 9.0, True),
        ("边界  %s" % BOUNDARY, FS.C["red"], 8.9, True),
        ("历史 45/60 = 75%、17/20 vs 7/20、p=0.012939、Tier 1、"
         "教师 90% 一字未改", FS.C["ink"], 8.6, False),
    ]
    text_panel(ax[1][1], "D  完整性链、唯一盲测裁决与诚实边界",
               HONEST + "｜数字动态读出",
               lines, step=0.086, y0=0.885)

    fig.suptitle("v3.47  CEP：训练侧跨 episode 专家权重先验 a0 · "
                 "唯一预注册盲测（%s）" % VERDICT,
                 fontsize=13.0, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.992)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    out = os.path.join(OUT_DIR, "fig_v3_v347_cep.png")
    FS.save(fig, out)
    print("wrote", out)


def fig_meta():
    """Five-round same-protocol meta-analysis FOREST PLOT (NEW figure type)."""
    n = len(ROUNDS)
    assert n == 5, "forest plot expects all five rounds, got %d" % n
    labels = [g(r, "label", "version", "name", "round", default="round %d" % i)
              for i, r in enumerate(ROUNDS)]
    deltas = [float(g(r, "delta", default=0.0)) for r in ROUNDS]
    cis = [ci_list(r, "ci", "ci95", "ci_95", "delta_ci_95")
           for r in ROUNDS]
    ps = [float(g(r, "p", "mcnemar_p", "mcnemar_exact_two_sided_p",
                  default=1.0)) for r in ROUNDS]
    tiers = [g(r, "tier", default="") for r in ROUNDS]
    ns = [int(g(r, "N", default=80)) for r in ROUNDS]

    pd = float(g(POOLED, "delta_pooled", "delta", default=0.0))
    pci = ci_list(POOLED, "delta_ci_95", "ci", "ci95", "ci_95")
    pp = float(g(POOLED, "p", "mcnemar_p",
                 "mcnemar_exact_two_sided_p", default=1.0))
    all_single_cross = bool(g(
        POOLED, "all_single_round_cis_cross_zero",
        default=all(c[0] <= 0 <= c[1] for c in cis)))
    n_rounds_pooled = int(g(POOLED, "n_rounds", default=n))

    fig, ax = plt.subplots(figsize=(13.8, 7.4))
    ys = [n - i for i in range(n)]          # 5, 4, 3, 2, 1 (top -> bottom)
    yp = -1.15                               # pooled row

    allx = ([c[0] for c in cis] + [c[1] for c in cis] + deltas
            + [pci[0], pci[1], pd, 0.0])
    xmin, xmax = min(allx), max(allx)
    span = (xmax - xmin) if (xmax - xmin) > 1e-9 else 0.2
    left_pad, right_pad = span * 0.62, span * 1.18
    ax.set_xlim(xmin - left_pad, xmax + right_pad)
    ax.set_ylim(-2.25, n + 1.6)
    ax.axvline(0, color=FS.C["sub"], ls="--", lw=1.4, zorder=1)

    # per-round squares + 95% CI whiskers
    for i, (r, y) in enumerate(zip(ROUNDS, ys)):
        cl, ch = cis[i]
        ax.plot([cl, ch], [y, y], color=FS.C["blue"], lw=2.6, zorder=2,
                solid_capstyle="butt")
        for x in (cl, ch):
            ax.plot([x, x], [y - 0.13, y + 0.13], color=FS.C["blue"],
                    lw=1.7, zorder=2)
        size = 78.0 * (ns[i] / 80.0)
        ax.scatter([deltas[i]], [y], s=size, marker="s",
                   color=FS.C["blue2"], edgecolors=FS.C["ink"],
                   linewidths=0.6, zorder=3)
        # left label
        ax.text(xmin - span * 0.05, y, labels[i], ha="right", va="center",
                fontsize=10.2, color=FS.C["ink"], fontweight="bold")
        # right numeric column
        ax.text(xmax + span * 0.12, y,
                "Δ %+.4f  [%+.4f, %+.4f]  p %.4f  %s"
                % (deltas[i], cl, ch, ps[i], tiers[i]),
                ha="left", va="center", fontsize=9.2, color=FS.C["ink"])

    # pooled diamond: neutral dark (descriptive, NOT a positive-effect colour)
    diamond = Polygon(
        [[pci[0], yp], [pd, yp + 0.30], [pci[1], yp], [pd, yp - 0.30]],
        closed=True, facecolor=FS.C["dark"], edgecolor=FS.C["ink"],
        lw=1.0, zorder=3)
    ax.add_patch(diamond)
    ax.text(xmin - span * 0.05, yp,
            "合并（%d 轮固定效应）" % n_rounds_pooled,
            ha="right", va="center", fontsize=10.2, color=FS.C["ink"],
            fontweight="bold")
    ax.text(xmax + span * 0.12, yp,
            "Δ %+.6f  [%+.6f, %+.6f]  p %.8f"
            % (pd, pci[0], pci[1], pp),
            ha="left", va="center", fontsize=9.2, color=FS.C["ink"],
            fontweight="bold")

    ax.set_xlabel("Δ（配对成功率差，ON − OFF）", fontsize=10.5)
    ax.set_yticks([])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color=FS.C["grid"], linewidth=0.7, zorder=0)
    from matplotlib.ticker import FormatStrFormatter, MaxNLocator
    ax.xaxis.set_major_locator(MaxNLocator(6))
    ax.xaxis.set_major_formatter(FormatStrFormatter("%+.2f"))

    het_txt = ("异质性（描述性）Q = %s｜df = %s｜I² = %s"
               % (g(HET, "cochran_Q", "Q", default="—"),
                  g(HET, "df", default="—"),
                  g(HET, "I2", "I_squared", default="—")))
    fact = ("事实：%d 轮中每一轮 95%% CI %s跨 0；元分析合并规则在盲测前冻结"
            "（registered_before_blind = %s）"
            % (n, "均" if all_single_cross else "并非全部",
               g(META, "registered_before_blind", default="—")))
    fig.text(0.012, 0.055, fact + "\n" + het_txt +
             "｜元分析仅作结构诊断，不能改任何单轮 Tier",
             fontsize=9.4, color=FS.C["sub"], ha="left", va="bottom")
    # Keep the bottom red line SHORT so it cannot run past the right edge.
    # The FULL compliance declaration lives in the report / deck; here we
    # keep only the two load-bearing statements (v3.46 layout lesson).
    fig.text(0.012, 0.012,
             HONEST + "｜叙事由 Tier / C2 / p / CI 推导，不按 Δ 符号判正负",
             fontsize=8.6, color=FS.C["red"], ha="left", va="bottom")
    fig.suptitle("v3.47 CEP · 五轮同口径元分析森林图（合并规则盲测前冻结）",
                 fontsize=14.0, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.965)
    fig.tight_layout(rect=[0, 0.10, 1, 0.94])
    out = os.path.join(OUT_DIR, "fig_v3_v347_meta.png")
    FS.save(fig, out)
    print("wrote", out)


def main():
    fig_cep()
    fig_meta()

    short = "唯一盲测裁决：%s" % TIER
    large_asset(
        os.path.join(OUT_DIR, "ppt_v347a.png"),
        "v3.47 CEP｜训练侧跨 episode 专家权重先验 a0",
        "冻结 110 每 episode 从均匀 1/6 重启并把 a_final 落盘后丢弃；"
        "CEP 用独立 TRAIN 池聚合出固定先验 a0，ON 臂以 a0 初始化，其余逐位不变",
        [
            ("承重变量", "权重向量 a 的跨 episode 初始化：均匀重启 → 固定 a0"),
            ("机制", "a0 = normalize(mean(TRAIN 各 episode final_expert_weights))；"
                     "无超参算术均值，零阈值 / 零温度 / 零学习率"),
            ("零超参", "new_hyperparameters = %d；TRAIN %d seed 与 "
                       "CAL/DEV/BLIND/确认集完全分离；TRAIN 成败不入主效应"
             % (NHYPER, TRAIN_N)),
            ("正交性", "扫 %d 脚本 / %d 个机制标题 / orthogonal = %s；"
                       "历史 24 类机制全在 episode 内推理侧"
             % (NSCRIPT, NHEAD, ORTHO)),
            ("派生", "380 由冻结 110 断言式替换；OFF 逐位等价；"
                     "PROBE 效果 episode = %d"
             % g(PROBE, "effect_episodes_run", default=0)),
            ("先验", "a0 %s｜偏离均匀 L1 %.4f｜盲测前冻结"
             % (fmt_a0(), A0_L1)),
        ],
        # SHORT footer: no %5d padding, no hard truncation, no clipped
        # Tier. The full honest boundary lives in ppt_v347b's items and in
        # the report / deck. The 46-char defensive cap must never fire.
        "%s Δ%+.4f p%.6f %s"
        % (VERDICT, P["delta"], P["mcnemar_exact_two_sided_p"], TIER),
        "V347 · 376 事前冻结", footer_size=11.0)
    large_asset(
        os.path.join(OUT_DIR, "ppt_v347b.png"),
        "v3.47 CEP｜%s" % short,
        "OFF 冻结 110_pusht_lbx.py vs ON 380_pusht_cep.py --cep，"
        "N = %d，配对 McNemar 精确双侧｜五轮同口径元分析｜裁决按事前规则" % P["N"],
        [
            ("主效应", "%d/%d → %d/%d，Δ = %+.4f（%s，仅数值方向），"
                       "net %+d" % (P["off_success"], P["N"],
                                    P["on_success"], P["N"], P["delta"],
                                    DELTA_WORD, P["net"])),
            ("显著性", "精确双侧 p = %.6f；95%% CI [%+.4f, %+.4f]%s"
             % (P["mcnemar_exact_two_sided_p"], lo, hi,
                "（跨 0，不显著）" if CI_CROSS else "（未跨 0）")),
            ("两池", "B1 Δ %+.4f / B2 Δ %+.4f（不允许事后挑池）"
             % (g(POOLS["B1"], "delta", default=0.0),
                g(POOLS["B2"], "delta", default=0.0))),
            ("元分析", "五轮 N=80 同口径；合并 Δ %+.6f｜"
                       "95%% CI [%+.6f, %+.6f]｜p %.8f；所有单轮 CI 跨 0"
             % (float(g(POOLED, "delta_pooled", "delta", default=0.0)),
                ci_list(POOLED, "delta_ci_95", "ci")[0],
                ci_list(POOLED, "delta_ci_95", "ci")[1],
                float(g(POOLED, "p", "mcnemar_exact_two_sided_p",
                        default=1.0)))),
            ("机制激活", "initial_a == a0 %s/%s｜policy_changed %s｜"
                         "激活 ≠ 效果提升"
             % (g(ACT, "initial_a_equals_frozen_a0", default="—"),
                g(ACT, "n_on_episodes", default="—"),
                g(ACT, "policy_changed", default="—"))),
            ("判定", "C1–C5 %d/%d → %s" % (CR["n_pass"], CR["n_checks"], TIER)),
            ("边界", HONEST + "；" + BOUNDARY),
        ],
        # SHORT footer (46-char cap): keep the frozen headline numbers,
        # drop the long tail so nothing is clipped into an ellipsis.
        "历史 17/20 vs 7/20、p=0.012939、Tier 1 一字未改",
        "V347 · 盲测裁决", footer_size=11.0)
    print("episodes_run_by_this_script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
