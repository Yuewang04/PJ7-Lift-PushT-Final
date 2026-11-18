#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""347 - v3.45 ORB 300 DPI evidence figures.

  fig_v3_v345_orb.png     A three-stage design / B load-bearing surface + novelty
                            C PROBE statistic-scope incident + rev1 runner
                            / D integrity chain
  fig_v3_v345_blind.png   A paired blind effect / B pool consistency
                            C criteria + mechanism activation / D CI + honesty
  ppt_v345a.png, ppt_v345b.png  large-type assets for the two new slides

Every RESULT number is read from frozen v3.45 certificates (above all
v345_verdict.json).  NO result value is typed by hand and NO verdict is
recomputed.  If the result is negative, the figures say so.

Certificate field names follow the REAL v3.45 producers:
  340_v345_novelty.py  -> v345_orb_novelty_certificate.json
  341_v345_spec.py     -> v345_orb_preregistration.json
  342_v345_make_runner.py -> v345_runner_derivation.json (revision=1)
  343_v345_probe_incident.py -> v345_probe_stat_incident.json
The generic dev/gate/bit/verdict certificates use the v3.45 names from the
delivery mapping.  v3.44's boot/teacher offline-asset certificates DO NOT exist in v3.45;
no reference to them remains here.  v3.45 DOES have its own
v345_gate_check_correction.json (353, disclosed BEFORE the blind test);
it is asserted in 351/352 and disclosed in the report, but it is not a
figure input.
"""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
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
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


NOV = jload("v345_orb_novelty_certificate.json")
SPEC = jload("v345_orb_preregistration.json")
DESC = jload("v345_dev_descriptive.json")
GATE = jload("v345_stage2_gate.json")
BIT = jload("v345_bit_identity_check.json")
DER = jload("v345_runner_derivation.json")
INC = jload("v345_probe_stat_incident.json")
V = jload("v345_verdict.json")
P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]

assert NOV["orthogonal"] is True and NOV["episodes_run"] == 0
assert SPEC["episodes_run"] == 0
assert BIT.get("identical", False) is True
assert GATE.get("gate_pass", False) is True
assert V["episodes_run_by_this_script"] == 0
assert INC["effect_estimation_episodes_run_before_fix"] == 0

NEG = P["delta"] <= 0
TREND = "负向" if NEG else "正向"
CI_CROSS = P["delta_ci_95"][0] <= 0 <= P["delta_ci_95"][1]

# Real v3.45 certificate fields (no v3.44 boot/tdb/asset keys).
SS = NOV["source_scan"]
PRIOR = NOV["prior_art"]
PE = INC["probe_evidence"]
N_HIST = SPEC["seeds"]["historical_declared_seed_numbers"]
N_NEW = SPEC["seeds"]["n_effect_seeds"]


def text_panel(ax, title, subtitle, lines, step=0.088, y0=0.850):
    ax.set_axis_off()
    FS.headline(ax, title, subtitle)
    y = y0
    for txt, color, size, bold in lines:
        ax.text(0.030, y, txt, transform=ax.transAxes, fontsize=size,
                color=color, va="top",
                fontweight="bold" if bold else "normal")
        y -= step


def large_asset(path, title, subtitle, items, footer, stamp):
    f, ax = plt.subplots(figsize=(13.6, 7.2))
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.add_patch(plt.Rectangle((0, 0.885), 1, 0.115,
                               color=FS.C["blue"], transform=ax.transAxes))
    ax.text(0.022, 0.942, title, fontsize=23, color="white",
            fontweight="bold", transform=ax.transAxes, va="center")
    ax.text(0.022, 0.845, subtitle, fontsize=14.0, color=FS.C["sub"],
            transform=ax.transAxes, va="top")
    y = 0.730
    for k, txt in items:
        ax.text(0.022, y, k, fontsize=15.0, color=FS.C["blue"],
                fontweight="bold", transform=ax.transAxes, va="top")
        ax.text(0.180, y, txt, fontsize=13.0, color=FS.C["ink"],
                transform=ax.transAxes, va="top")
        y -= 0.102
    ax.text(0.022, 0.045, footer, fontsize=13.2, color=FS.C["red"],
            fontweight="bold", transform=ax.transAxes, va="top")
    ax.text(0.978, 0.045, stamp, fontsize=11.0, color=FS.C["sub"],
            transform=ax.transAxes, va="top", ha="right")
    FS.save(f, path)
    print("wrote", path)


def fig_orb():
    fig, ax = plt.subplots(2, 2, figsize=(15.6, 8.8))

    # A -- three-stage real episodes: CAL excluded, DEV descriptive,
    #      BLIND the only effect estimate.  All counts read from JSON.
    a = ax[0][0]
    cal, d1, d2 = DESC["cal"], DESC["dev_pools"]["D1"], DESC["dev_pools"]["D2"]
    blind_off, blind_on = P["off_success"], P["on_success"]
    labels = ["CAL\n(永久排除)", "DEV D1\n(描述性)", "DEV D2\n(描述性)",
              "盲测 B1+B2\n(唯一效应)"]
    offs = [cal["off"], d1["off"], d2["off"], blind_off]
    ons = [cal["on"], d1["on"], d2["on"], blind_on]
    ns = [len(SPEC["seeds"]["CAL_excluded"]), d1["n"], d2["n"], P["N"]]
    xs = np.arange(4)
    w = 0.36
    b1 = a.bar(xs - w / 2, offs, w, color=FS.C["blue2"],
               label="OFF 冻结 110", zorder=3)
    b2 = a.bar(xs + w / 2, ons, w, color=FS.C["teal"],
               label="ON ORB", zorder=3)
    a.set_xticks(xs)
    a.set_xticklabels(labels, fontsize=8.8)
    FS.headline(a, "A  三阶段真实 episode：盲测是唯一效应估计",
                "CAL 永久排除｜DEV 描述性｜唯一盲测必跑（无论 DEV 好坏）")
    for bi, v, n in zip(b1, offs, ns):
        a.text(bi.get_x() + bi.get_width() / 2, v + 0.8,
               "%d/%d" % (v, n), ha="center", fontsize=8.8,
               color=FS.C["ink"], fontweight="bold")
    for bi, v, n in zip(b2, ons, ns):
        a.text(bi.get_x() + bi.get_width() / 2, v + 0.8,
               "%d/%d" % (v, n), ha="center", fontsize=8.8,
               color=FS.C["ink"], fontweight="bold")
    a.set_ylim(0, max(offs + ons) * 1.28 + 2)
    a.set_ylabel("成功 seed 数")
    a.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)
    a.legend(frameon=False, fontsize=8.8, loc="upper left", ncol=2)

    # B -- load-bearing surface + novelty orthogonality (text panel).
    b = ax[0][1]
    lines = [
        ("承重面  第一层检索邻居的来源（非打分/触发/重排）",
         FS.C["blue"], 10.2, True),
        ("机制  episode 内把「实测覆盖增益>0 的已执行 16 步片段」存入在线 bank；"
         "后续规划步按冻结 AP 度量注入为额外候选",
         FS.C["ink"], 9.4, False),
        ("库 每 episode 起始为空、不跨 episode、不重建冻结全局 cKDTree",
         FS.C["ink"], 9.4, False),
        ("扫描 %d 脚本 / 原始命中 %d 条 / 未裁定 %d 处 / orthogonal = %s"
         % (SS["files_scanned"], SS["raw_hits"], SS["unresolved"],
            NOV["orthogonal"]), FS.C["teal"], 9.8, True),
        ("%d 类先验工作全部裁定 NOT_ORB（离线库合并/打分/触发/重排均排除）"
         % len(PRIOR), FS.C["teal"], 9.6, True),
        ("零新超参 %s / OFF 逐位等价 110 = %s / 零 episode = %d"
         % (NOV["zero_new_hyperparameters"],
            NOV["off_path_bit_identical_to_frozen_110"], NOV["episodes_run"]),
         FS.C["teal"], 9.4, True),
        ("§6.9 SCGR：策略与有偏估计器联合标定，改感知无效 → 改候选来源",
         FS.C["ink"], 9.4, False),
    ]
    text_panel(b, "B  承重面与新颖性正交性（逐条裁定）",
               "证书 episodes_run = %d" % NOV["episodes_run"],
               lines, step=0.098, y0=0.860)

    # C -- PROBE statistic-scope incident -> rev1 runner (NOT an outcome).
    c = ax[1][0]
    pe0 = PE[0] if PE else {"per_row_plans": [], "file": "",
                            "monotonic_non_decreasing": False}
    vals = list(pe0["per_row_plans"])
    bars = c.bar(range(len(vals)), vals, color=FS.C["red"],
                 width=0.62, zorder=3)
    c.set_xticks(range(len(vals)))
    c.set_xticklabels(["P%d" % (i + 1) for i in range(len(vals))],
                      fontsize=9.0)
    c.set_xlabel("PROBE episode（技术 seed，仅 %s）" % pe0["file"],
                 fontsize=8.8)
    FS.headline(c, "C  PROBE 统计口径事故 → rev1 runner（非结果判定）",
                "修订前效果 episode = %d｜rev0 计数单调非降 = %s（累积缺陷）"
                % (INC["effect_estimation_episodes_run_before_fix"],
                   pe0["monotonic_non_decreasing"]))
    for bi, v in zip(bars, vals):
        c.text(bi.get_x() + bi.get_width() / 2, v + max(vals or [1]) * 0.012,
               str(v), ha="center", fontsize=9.0, color=FS.C["ink"],
               fontweight="bold")
    if vals:
        c.set_ylim(0, max(vals) * 1.24)
    c.set_ylabel("每行 plans（rev0 累积）")
    c.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)

    # D -- integrity chain, ORB C5 and discipline.
    lines = [
        ("完整性  seed 零重叠：历史声明 %d / 新增 %d / 重叠 %d"
         % (N_HIST, N_NEW, len(SPEC["seeds"]["overlap"])),
         FS.C["teal"], 9.8, True),
        ("Stage-2 纯完整性门 %d/%d（不读 DEV 成败，盲测必跑）"
         % (GATE.get("n_pass", 0), GATE.get("n_checks", 0)),
         FS.C["teal"], 9.6, True),
        ("PROBE 事故  %s｜%d 个效果 episode 前修复｜rev1 = %s"
         % (INC["kind"], INC["effect_estimation_episodes_run_before_fix"],
            DER["revision"]), FS.C["sub"], 8.8, False),
        ("runner %d 处断言式替换；OFF 逐位等价 110（%d seed 全曲线）"
         % (DER["n_substitutions"], BIT.get("n_probe_seeds", 0)),
         FS.C["ink"], 9.6, False),
        ("C5  至少 5% 规划步注入 ORB 候选（plans_with_orb / plans >= 0.05）",
         FS.C["red"], 9.4, True),
        ("激活  %d/%d = %.4f（阈值 %.2f）；orb_cands/total_cands %d/%d"
         % (ACT["plans_with_orb"], ACT["plans"], ACT["activation_rate"],
            ACT["threshold"], ACT["orb_cands"], ACT["total_cands"]),
         FS.C["teal"], 9.2, True),
        ("固定流程  CAL 排除 → DEV 描述性 → 完整性门 → 唯一盲测必跑",
         FS.C["ink"], 9.4, False),
        ("纪律  不回捞盲测 / 不追加 seed / 不改判据或 Tier",
         FS.C["ink"], 9.4, False),
        ("结果  Δ %+.4f｜p %.6f｜%d/5 → %s（%s；激活≠有效）"
         % (P["delta"], P["mcnemar_exact_two_sided_p"],
            CR["n_pass"], CR["tier"], TREND),
         FS.C["red"] if NEG else FS.C["teal"], 9.2, True),
        ("历史 45/60=75%、17/20 vs 7/20、p=0.012939、Tier 1、教师 90% 一字未改",
         FS.C["ink"], 8.9, False),
    ]
    text_panel(ax[1][1], "D  完整性链、ORB 激活与纪律",
               "门禁通过是完整性标志，不是效果达标标志｜数字动态读出",
               lines, step=0.077, y0=0.880)

    fig.suptitle("v3.45  ORB：episode 内覆盖增益验证片段的在线检索邻居注入 · "
                 "预注册唯一盲测（%s）" % TREND,
                 fontsize=13.4, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.992)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    out = os.path.join(OUT_DIR, "fig_v3_v345_orb.png")
    FS.save(fig, out)
    print("wrote", out)


def fig_blind():
    fig, ax = plt.subplots(2, 2, figsize=(15.6, 8.8))

    # A -- paired blind effect
    a = ax[0][0]
    labels = ["OFF 冻结 110", "ON ORB", "gained 0→1", "lost 1→0"]
    vals = [P["off_success"], P["on_success"], P["n_gained"], P["n_lost"]]
    cols = [FS.C["blue2"], FS.C["teal"], FS.C["red"], FS.C["grid"]]
    bars = a.bar(range(4), vals, color=cols, width=0.60, zorder=3)
    a.set_xticks(range(4))
    a.set_xticklabels(labels, fontsize=9.2)
    FS.headline(a, "A  唯一盲测配对结果（N = %d，%s）" % (P["N"], TREND),
                "Δ = %+.4f｜net %+d｜McNemar 精确双侧 p = %.6f"
                % (P["delta"], P["net"], P["mcnemar_exact_two_sided_p"]))
    for bi, v in zip(bars, vals):
        a.text(bi.get_x() + bi.get_width() / 2, v + max(vals) * 0.016,
               str(v), ha="center", fontsize=10.0, color=FS.C["ink"],
               fontweight="bold")
    a.set_ylim(0, max(vals) * 1.24)
    a.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)
    a.set_ylabel("seed 数")
    a.text(0.02, 0.95, CR["tier"], transform=a.transAxes, ha="left",
           va="top", fontsize=10.2,
           color=FS.C["teal"] if CR["n_pass"] >= 4 else FS.C["red"],
           fontweight="bold",
           bbox=dict(facecolor="white", edgecolor="none", pad=2.0))

    # B -- pool consistency (seed ranges read from the frozen prereg)
    b = ax[0][1]
    ps = ["B1", "B2"]
    xs = np.arange(2)
    w = 0.36
    offs = [V["pools"][p]["off"] for p in ps]
    ons = [V["pools"][p]["on"] for p in ps]
    b1 = b.bar(xs - w / 2, offs, w, color=FS.C["blue2"],
               label="OFF", zorder=3)
    b2 = b.bar(xs + w / 2, ons, w, color=FS.C["teal"],
               label="ON", zorder=3)
    b.set_xticks(xs)
    b.set_xticklabels(["盲测池 B1\n%d–%d" % (SPEC["seeds"]["B1"][0],
                                              SPEC["seeds"]["B1"][-1]),
                       "盲测池 B2\n%d–%d" % (SPEC["seeds"]["B2"][0],
                                              SPEC["seeds"]["B2"][-1])],
                      fontsize=9.0)
    pool_word = ("一致" if (V["pools"]["B1"]["delta"] > 0)
                 == (V["pools"]["B2"]["delta"] > 0) else "不一致")
    FS.headline(b, "B  两个独立盲测池的方向%s" % pool_word,
                "B1 Δ %+.4f / B2 Δ %+.4f；C3 要求两池均不劣，不允许事后挑池"
                % (V["pools"]["B1"]["delta"], V["pools"]["B2"]["delta"]))
    for bi, v in zip(b1, offs):
        b.text(bi.get_x() + bi.get_width() / 2, v + 0.5, str(v),
               ha="center", fontsize=9.6, color=FS.C["ink"],
               fontweight="bold")
    for bi, v in zip(b2, ons):
        b.text(bi.get_x() + bi.get_width() / 2, v + 0.5, str(v),
               ha="center", fontsize=9.6, color=FS.C["ink"],
               fontweight="bold")
    b.set_ylim(0, max(offs + ons) * 1.26 + 2)
    b.set_ylabel("成功 seed 数")
    b.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)
    b.legend(frameon=False, fontsize=9.0, loc="upper right", ncol=2)

    # C -- criteria + mechanism activation (plans_with_orb / orb_cands)
    c = ax[1][0]
    ks = ["C1", "C2", "C3", "C4", "C5"]
    vs = [1.0 if CR["results"][k] else 0.0 for k in ks]
    cols = [FS.C["teal"] if v else FS.C["red"] for v in vs]
    bars = c.bar(range(5), vs, color=cols, width=0.58, zorder=3)
    c.set_xticks(range(5))
    c.set_xticklabels(ks, fontsize=10.0)
    FS.headline(c, "C  事前 C1–C5 逐条判定（%d/5）" % CR["n_pass"],
                "激活 %d/%d = %.4f（阈值 %.2f）｜orb cands %d/%d｜激活 ≠ 有效"
                % (ACT["plans_with_orb"], ACT["plans"],
                   ACT["activation_rate"], ACT["threshold"],
                   ACT["orb_cands"], ACT["total_cands"]))
    for bi, v in zip(bars, vs):
        c.text(bi.get_x() + bi.get_width() / 2, v + 0.035,
               "PASS" if v else "FAIL", ha="center", fontsize=9.4,
               color=FS.C["ink"], fontweight="bold")
    c.set_ylim(0, 1.32)
    c.set_yticks([0, 1])
    c.set_yticklabels(["FAIL", "PASS"], fontsize=9.0)
    c.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)

    # D -- effect size, CI and honesty boundaries
    lo, hi = P["delta_ci_95"]
    d = ax[1][1]
    d.set_axis_off()
    FS.headline(d, "D  效应量 Δ、95%% CI 与诚实边界（%s）" % TREND,
                "Clopper-Pearson 映射到配对差；口径与 v3.39 不同")
    d.plot([lo, hi], [0.50, 0.50], color=FS.C["blue"], lw=7,
           solid_capstyle="butt")
    d.plot([P["delta"], P["delta"]], [0.42, 0.58], color=FS.C["red"],
           lw=2.6)
    d.axvline(0, color=FS.C["sub"], ls="--", lw=1.2, zorder=1)
    d.set_xlim(min(lo, -0.02) - 0.02, max(hi, 0.02) + 0.02)
    d.set_ylim(0, 1)
    d.text(P["delta"], 0.62, "Δ = %+.4f" % P["delta"], ha="center",
           fontsize=11.0, color=FS.C["red"], fontweight="bold")
    for x in (lo, hi):
        d.plot([x, x], [0.465, 0.535], color=FS.C["dark"], lw=1.5,
               zorder=4)
    lines = [
        "95%% CI [%+.4f, %+.4f]%s"
        % (lo, hi, "；跨 0（不显著）" if CI_CROSS else "；未跨 0"),
        "配对 McNemar 精确双侧 p = %.6f，α = %.2f；未做事后放宽"
        % (P["mcnemar_exact_two_sided_p"], P["alpha"]),
        "CI 口径与 v3.39 等 Wilson/Newcombe 不同，不可横向比较",
        "C5：至少 5% 规划步注入 ORB 候选；激活率高 ≠ 有效",
        "CAL/DEV 不入效应；PROBE 事故不是结果；确认集零接触",
        "%s结果如实发布；激活≠有效、流程全绿≠效果提升；不回捞/不改判据"
        % TREND,
    ]
    y = 0.34
    for t in lines:
        d.text(0.03, y, t, transform=d.transAxes, fontsize=9.4,
               color=FS.C["ink"], va="top")
        y -= 0.052

    fig.suptitle("v3.45  ORB 唯一盲测裁决 · %s（%s）" % (CR["tier"], TREND),
                 fontsize=14.6, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.992)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    out = os.path.join(OUT_DIR, "fig_v3_v345_blind.png")
    FS.save(fig, out)
    print("wrote", out)


def main():
    fig_orb()
    fig_blind()

    lo, hi = P["delta_ci_95"]
    sign = ("提分" if P["delta"] > 0 else
            "未提分" if P["delta"] < 0 else "持平")
    large_asset(
        os.path.join(OUT_DIR, "ppt_v345a.png"),
        "v3.45 ORB｜换承重面：episode 内覆盖增益验证片段的在线检索邻居注入",
        "不改打分 / 不改触发 / 不改重排；只换第一层检索邻居的来源（在线、episode 内）",
        [
            ("承重面", "第一层检索邻居来源：冻结全局库 + episode 内在线 bank"),
            ("机制", "实测覆盖增益>0 的已执行片段入库；后续规划步按冻结 AP 注入为额外候选"),
            ("零超参", "W/phi/AP/top_B=6/EXEC=16/L=32/KNN/判据/Tier 一律不变"),
            ("正交性", "扫 %d 脚本 / %d 类先验工作全部 NOT_ORB / 未裁定 %d 处"
             % (SS["files_scanned"], len(PRIOR), SS["unresolved"])),
            ("PROBE 事故", "%s；%d 个效果 episode 前修复 → rev1 runner（非结果判定）"
             % (INC["kind"], INC["effect_estimation_episodes_run_before_fix"])),
            ("纪律", "CAL 排除 / DEV 描述性 / 完整性门 / 唯一盲测必跑"),
        ],
        "盲测%s Δ%+.4f p%.6f %d/5 %s｜激活≠有效｜全新 %d seed｜确认集零接触"
        % (TREND, P["delta"], P["mcnemar_exact_two_sided_p"],
           CR["n_pass"], CR["tier"], N_NEW),
        "V345 · 341 事前冻结")
    large_asset(
        os.path.join(OUT_DIR, "ppt_v345b.png"),
        "v3.45 ORB｜唯一一次预注册盲测：%s（%s）" % (sign, TREND),
        "OFF 冻结 110_pusht_lbx.py vs ON 350_pusht_orb.py --orb，"
        "N = %d，配对 McNemar 精确双侧" % P["N"],
        [
            ("主效应", "%d/%d → %d/%d，Δ = %+.4f，net %+d"
             % (P["off_success"], P["N"], P["on_success"], P["N"],
                P["delta"], P["net"])),
            ("显著性", "精确双侧 p = %.6f；95%% CI [%+.4f, %+.4f]%s"
             % (P["mcnemar_exact_two_sided_p"], lo, hi,
                "（跨 0，不显著）" if CI_CROSS else "")),
            ("两池", "B1 Δ %+.4f / B2 Δ %+.4f（不允许事后挑池）"
             % (V["pools"]["B1"]["delta"], V["pools"]["B2"]["delta"])),
            ("机制激活", "plans_with_orb %d/%d = %.4f；orb cands %d/%d（激活≠有效）"
             % (ACT["plans_with_orb"], ACT["plans"],
                ACT["activation_rate"], ACT["orb_cands"],
                ACT["total_cands"])),
            ("判定", "C1–C5 %d/5 → %s" % (CR["n_pass"], CR["tier"])),
            ("纪律", "%s如实发布；激活≠有效、流程全绿≠效果提升；不回捞/不改判据"
             % TREND),
        ],
        "历史 45/60=75%、17/20 vs 7/20、p=0.012939、Tier 1、教师 90% "
        "一字未改｜激活≠有效、流程全绿≠效果提升",
        "V345 · 唯一盲测裁决")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
