#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""367 - v3.46 TBF 300 DPI evidence figures.  ZERO episodes.

  fig_v3_v346_tbf.png    A 三阶段真实 episode / B 承重面改动 + 双假设
                            rollout + Beta(1,1) belief / C runner 派生与
                            OFF 逐位等价 / D 完整性链、C5 与纪律
  fig_v3_v346_blind.png  A 配对盲测 / B 两池一致性 / C 判据与机制激活
                            / D 效应量 Δ、95% CI 与诚实边界
  ppt_v346a.png, ppt_v346b.png  两张 Pre 大字图页（300 DPI）

Every RESULT number (OFF/ON 成功数、Δ、p、95% CI、C1–C5、Tier、两池、
激活计数) is read DYNAMICALLY from the frozen v3.46 certificates, above all
06_pusht/v346_verdict.json.  NO result value is typed by hand.

NARRATIVE RED LINE (v3.46 correction, disclosed in
06_pusht/v346_narrative_correction.json): the verdict language is derived
from the PRE-REGISTERED TIER (plus C2 / p / CI-crossing-zero), NEVER from
the sign of delta.  Δ > 0 with p = 0.86005007, a CI crossing 0 and 2/5
criteria is a NEGATIVE verdict -- writing "正向 / 净收益 / 有效" from
delta > 0 would be spin.  The word "提分" is never used anywhere.

Certificate field names follow the REAL v3.46 producers:
  360_v346_diagnosis.py   -> v346_bearing_diagnosis.json
                             v346_tbf_novelty_certificate.json
  361_v346_spec.py        -> v346_tbf_preregistration.json
  362_v346_make_runner.py -> v346_runner_derivation.json
  363_v346_probe.py       -> v346_probe_verdict.json
  364_v346_dev_descriptive.py -> v346_dev_descriptive.json
                                v346_bit_identity_check.json
  365_v346_stage2_gate.py -> v346_stage2_gate.json
  366_v346_verdict.py     -> v346_verdict.json

Any LITERAL '%' inside a %-formatted string is escaped as '%%' (v3.45
tripped over "unsupported format character" here).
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


DIAG = jload("v346_bearing_diagnosis.json")
NOV = jload("v346_tbf_novelty_certificate.json")
SPEC = jload("v346_tbf_preregistration.json")
DER = jload("v346_runner_derivation.json")
PROBE = jload("v346_probe_verdict.json")
BIT = jload("v346_bit_identity_check.json")
DESC = jload("v346_dev_descriptive.json")
GATE = jload("v346_stage2_gate.json")
V = jload("v346_verdict.json")
P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]
ATTR = V["mechanism_attribution"]
IND = V["independent_recompute"]

assert NOV["orthogonal"] is True and NOV["episodes_run"] == 0
assert DIAG["episodes_run"] == 0
assert SPEC["episodes_run"] == 0
assert SPEC["registered_before_any_effect_episode"] is True
assert BIT.get("identical") is True
assert GATE.get("gate_pass") is True and GATE.get("integrity_only") is True
assert V["episodes_run_by_this_script"] == 0
assert PROBE.get("effect_episodes_run") == 0
assert DER["episodes_run"] == 0 and DER["n_substitutions"] == 10

# ---- NARRATIVE RED LINE: verdict from TIER, NEVER from delta sign ----
# A positive delta with p >> alpha, a CI crossing 0 and 2/5 criteria is a
# NEGATIVE verdict.  "正向 / 净收益 / 有效" must NEVER be inferred from
# P["delta"] > 0.  "提分" is deliberately not written anywhere.
TIER12 = (CR["tier"].startswith("TIER-1")
          or CR["tier"].startswith("TIER-2"))
CI_CROSS = P["delta_ci_95"][0] <= 0 <= P["delta_ci_95"][1]
P_SIG = P["mcnemar_exact_two_sided_p"] < P["alpha"]
EFFECT = bool(TIER12 and CR["results"]["C2"] and P_SIG and not CI_CROSS)
assert ("NEGATIVE" in CR["tier"]) == (not EFFECT), \
    "tier and narrative classification disagree"
VERDICT = "正向裁决" if EFFECT else "负面裁决"
NEG = not EFFECT
DELTA_WORD = ("数值为正" if P["delta"] > 0 else
              "数值为负" if P["delta"] < 0 else "为零")
TREND = VERDICT  # legacy name; now TIER-derived, NOT sign-derived

SS = DIAG["scan"]
PRIOR = NOV["prior_work_adjudication"]
PA = PROBE["on_activation"]
N_HIST = SPEC["seeds"]["historical_declared_seed_numbers"]
N_NEW = SPEC["seeds"]["n_effect_seeds"]
N_PROBE = SPEC["seeds"]["n_probe_seeds"]
NHYPER = SPEC["mechanism"]["new_hyperparameters"]


def text_panel(ax, title, subtitle, lines, step=0.088, y0=0.850):
    ax.set_axis_off()
    FS.headline(ax, title, subtitle)
    y = y0
    for txt, color, size, bold in lines:
        ax.text(0.030, y, txt, transform=ax.transAxes, fontsize=size,
                color=color, va="top",
                fontweight="bold" if bold else "normal")
        y -= step


def large_asset(path, title, subtitle, items, footer, stamp,
                footer_size=13.2):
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
    ax.text(0.022, 0.045, footer, fontsize=footer_size, color=FS.C["red"],
            fontweight="bold", transform=ax.transAxes, va="top")
    ax.text(0.978, 0.045, stamp, fontsize=11.0, color=FS.C["sub"],
            transform=ax.transAxes, va="top", ha="right")
    FS.save(f, path)
    print("wrote", path)


def fig_tbf():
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
               label="ON TBF", zorder=3)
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

    # B -- bearing-surface change + dual rollout + belief (text panel).
    b = ax[0][1]
    lines = [
        ("承重变量  点状态估计 st → 跨帧后验 belief（非第 21 个补丁）",
         FS.C["blue"], 10.0, True),
        ("旧范式  single_frame_flip 硬判决 → 单一点状态 st → 全部候选"
         "在 st 上 exact rollout 打分", FS.C["ink"], 9.0, False),
        ("新范式  每个候选在 st 与 alt_state(...) 两个物理 π 假设上分别"
         "exact rollout；b*v_main+(1-b)*v_alt", FS.C["ink"], 9.0, False),
        ("belief  Beta(1,1) 跨帧后验，仅用已可观测的 pred-real coverage "
         "gain 投票更新；零阈值/零温度/零新权重", FS.C["ink"], 9.0, False),
        ("零新超参 %s / 零特权状态 / 不新增候选来源 / OFF 逐位等价 110"
         % (NHYPER,), FS.C["teal"], 9.2, True),
        ("扫描 %d 脚本 / %d 个机制标题 / 双重候选 rollout 命中文件 %d / "
         "orthogonal = %s" % (SS["n_scripts_scanned"],
                              SS["n_mechanism_headings"],
                              len(SS["files_with_dual_candidate_rollout"]),
                              NOV["orthogonal"]), FS.C["teal"], 9.2, True),
        ("%d 类先验工作全部裁定 NOT_TBF（含 v3.43 πBMA 固定 0.5/0.5 边缘化）"
         % len(PRIOR), FS.C["teal"], 9.0, True),
    ]
    text_panel(b, "B  改承重变量 + 双假设 rollout + Beta(1,1) belief",
               "诊断/新颖性证书 episodes_run = %d" % DIAG["episodes_run"],
               lines, step=0.096, y0=0.870)

    # C -- runner derivation + OFF bit identity + PROBE activation.
    c = ax[1][0]
    ks = ["plans_with_dual", "belief_updates", "belief_nonprior_plans",
          "votes_main", "votes_alt"]
    vals = [int(PA.get(k, 0)) for k in ks]
    bars = c.bar(range(len(vals)), vals, color=FS.C["blue2"],
                 width=0.60, zorder=3)
    c.set_xticks(range(len(vals)))
    c.set_xticklabels(["dual\nplans", "belief\nupdates",
                       "belief\nnonprior", "votes\nmain", "votes\nalt"],
                      fontsize=8.4)
    FS.headline(c, "C  runner 派生 / OFF 等价 / PROBE 技术 smoke",
                "%d 处断言式替换｜OFF identical = %s｜效果 episode = %d"
                % (DER["n_substitutions"], BIT.get("identical"),
                   PROBE.get("effect_episodes_run", 0)))
    for bi, v in zip(bars, vals):
        c.text(bi.get_x() + bi.get_width() / 2,
               v + max(vals or [1]) * 0.012, str(v), ha="center",
               fontsize=9.0, color=FS.C["ink"], fontweight="bold")
    if vals:
        c.set_ylim(0, max(vals) * 1.26)
    c.set_ylabel("PROBE 计数（非效果 seed）")
    c.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)

    # D -- integrity chain, C5, mechanism activation vs effect, discipline.
    lines = [
        ("完整性  seed 零重叠：历史声明 %d / 新增 %d / 重叠 %d"
         % (N_HIST, N_NEW, len(SPEC["seeds"]["overlap"])),
         FS.C["teal"], 9.6, True),
        ("Stage-2 纯完整性门 %d/%d（不读 DEV 成败，盲测必跑）"
         % (GATE.get("n_pass", 0), GATE.get("n_checks", 0)),
         FS.C["teal"], 9.4, True),
        ("runner %d 处断言式替换；OFF 逐位等价 110（%d PROBE seed）"
         % (DER["n_substitutions"], BIT.get("n_probe_seeds", 0)),
         FS.C["ink"], 9.2, False),
        ("C5  belief 偏离 0.5 先验的规划步比例 ≥ 0.05 且 belief_updates ≥ 1",
         FS.C["red"], 9.2, True),
        ("激活  dual %d/%d = %.4f｜belief 偏离 %d/%d = %.4f｜updates %d"
         % (ACT["plans_with_dual"], ACT["plans"], ACT["dual_rate"],
            ACT["belief_nonprior_plans"], ACT["plans"],
            ACT["belief_departure_rate"], ACT["belief_updates"]),
         FS.C["teal"], 9.0, True),
        ("固定流程  CAL 排除 → DEV 描述性 → 完整性门 → 唯一盲测必跑",
         FS.C["ink"], 9.2, False),
        ("纪律  不回捞盲测 / 不追加 seed / 不改判据或 Tier",
         FS.C["ink"], 9.2, False),
        ("结果  Δ %+.4f｜p %.6f｜%d/5 → %s（%s；激活≠有效）"
         % (P["delta"], P["mcnemar_exact_two_sided_p"],
            CR["n_pass"], CR["tier"], TREND),
         FS.C["red"] if NEG else FS.C["teal"], 9.2, True),
        ("历史 45/60=75%、17/20 vs 7/20、p=0.012939、Tier 1、教师 90% 一字未改",
         FS.C["ink"], 8.7, False),
    ]
    text_panel(ax[1][1], "D  完整性链、C5 与机制激活（激活≠有效）",
               "门禁通过是完整性标志，不是效果达标标志｜数字动态读出",
               lines, step=0.074, y0=0.890)

    fig.suptitle("v3.46  TBF：把点状态估计 st 换成跨帧后验 belief · "
                 "双假设 exact rollout · 预注册唯一盲测（%s）" % TREND,
                 fontsize=13.0, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.992)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    out = os.path.join(OUT_DIR, "fig_v3_v346_tbf.png")
    FS.save(fig, out)
    print("wrote", out)


def fig_blind():
    fig, ax = plt.subplots(2, 2, figsize=(15.6, 8.8))

    # A -- paired blind effect
    a = ax[0][0]
    labels = ["OFF 冻结 110", "ON TBF", "gained 0→1", "lost 1→0"]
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

    # C -- criteria + mechanism activation (dual / belief departure)
    c = ax[1][0]
    ks = ["C1", "C2", "C3", "C4", "C5"]
    vs = [1.0 if CR["results"][k] else 0.0 for k in ks]
    cols = [FS.C["teal"] if v else FS.C["red"] for v in vs]
    bars = c.bar(range(5), vs, color=cols, width=0.58, zorder=3)
    c.set_xticks(range(5))
    c.set_xticklabels(ks, fontsize=10.0)
    FS.headline(c, "C  事前 C1–C5 逐条判定（%d/5）" % CR["n_pass"],
                "dual %d/%d = %.4f｜belief 偏离 %d/%d = %.4f｜激活 ≠ 有效"
                % (ACT["plans_with_dual"], ACT["plans"], ACT["dual_rate"],
                   ACT["belief_nonprior_plans"], ACT["plans"],
                   ACT["belief_departure_rate"]))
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
        "Δ %+.4f（%s，仅数值方向）｜95%% CI [%+.4f, %+.4f]%s"
        % (P["delta"], DELTA_WORD, lo, hi,
           "；跨 0（不显著）" if CI_CROSS else "；未跨 0"),
        "McNemar p = %.6f｜α = %.2f｜%s；Δ 符号 ≠ 显著性 ≠ Tier"
        % (P["mcnemar_exact_two_sided_p"], P["alpha"],
           "不显著" if not P_SIG else "显著"),
        "独立重算：p/CI/Tier 与裁决%s（口径与旧 Wilson/Newcombe 不同）"
        % ("一致" if (IND.get("mcnemar_p_match") and IND.get("ci_match")
                     and IND.get("tier_match")) else "不一致"),
        "C5：belief 偏离先验的规划步 ≥ 0.05 且 belief_updates ≥ 1",
        "机制激活率高 / 双 rollout 全覆盖 ≠ 有效；审计全绿 ≠ 效果提升",
        "mean_final_belief %.4f｜policy_changed %s（归因是事后解释，不改 Tier）"
        % (ATTR["mean_final_belief"], ATTR["policy_changed"]),
        "CAL/DEV 不入效应；确认集零接触；不回捞 / 不追加 seed / 不改判据",
        "%s结果如实发布（Δ %s ≠ 效果提升）；历史数字 / Tier / 预注册 sha 一字未改"
        % (VERDICT, DELTA_WORD),
    ]
    y = 0.40
    for t in lines:
        d.text(0.03, y, t, transform=d.transAxes, fontsize=8.9,
               color=FS.C["ink"], va="top")
        y -= 0.047

    fig.suptitle("v3.46  TBF 唯一盲测裁决 · %s（%s）" % (CR["tier"], TREND),
                 fontsize=14.6, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.992)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    out = os.path.join(OUT_DIR, "fig_v3_v346_blind.png")
    FS.save(fig, out)
    print("wrote", out)


def main():
    fig_tbf()
    fig_blind()

    lo, hi = P["delta_ci_95"]
    # No "提分", no "净收益/有效/正向" inferred from a positive delta.
    # Keep the blue title bar SHORT (it is a fixed-width rectangle): a long
    # title is clipped.  The Δ-sign caveat lives in the subtitle / items.
    short = "唯一盲测裁决：%s" % CR["tier"]
    large_asset(
        os.path.join(OUT_DIR, "ppt_v346a.png"),
        "v3.46 TBF｜换承重变量：点状态估计 → 双物理 π 假设上的跨帧 belief",
        "每个候选在两个假设状态 st 与 alt_state(...) 上分别 exact rollout，"
        "b*v_main+(1-b)*v_alt；belief 只用 pred-real coverage gain 投票",
        [
            ("承重变量", "状态估计本身：单帧硬判决点估计 → 跨帧后验 belief"),
            ("机制", "双假设 exact rollout + Beta(1,1) 后验加权；"
                     "仅用已可观测覆盖增益差投票，零阈值/零温度"),
            ("零超参", "W/phi_of/EXEC=16/L=32/KNN=6/M_DIVERSE=6/"
                       "COV_TH=0.90/HOLD_STEPS=5/MAX_STEPS=300 全冻结"),
            ("正交性", "扫 %d 脚本 / %d 个机制标题 / %d 类先验全部 NOT_TBF / "
                       "双重候选 rollout 命中 %d"
             % (SS["n_scripts_scanned"], SS["n_mechanism_headings"],
                len(PRIOR), len(SS["files_with_dual_candidate_rollout"]))),
            ("派生", "10 处断言式替换；OFF 逐位等价冻结 110（结果多 1 个 inert tbf 字段）"),
            ("纪律", "CAL 排除 / DEV 描述性 / 完整性门 / 唯一盲测必跑"),
        ],
        "%s Δ%+.4f p%.6f %d/5 %s｜激活≠有效｜全新 %d seed"
        % (VERDICT, P["delta"], P["mcnemar_exact_two_sided_p"],
           CR["n_pass"], CR["tier"], N_NEW),
        "V346 · 361 事前冻结", footer_size=12.0)
    large_asset(
        os.path.join(OUT_DIR, "ppt_v346b.png"),
        "v3.46 TBF｜%s" % short,
        "OFF 冻结 110_pusht_lbx.py vs ON 370_pusht_tbf.py --tbf，"
        "N = %d，配对 McNemar 精确双侧｜Δ 符号 ≠ 显著性 ≠ Tier" % P["N"],
        [
            ("主效应", "%d/%d → %d/%d，Δ = %+.4f，net %+d"
             % (P["off_success"], P["N"], P["on_success"], P["N"],
                P["delta"], P["net"])),
            ("显著性", "精确双侧 p = %.6f；95%% CI [%+.4f, %+.4f]%s"
             % (P["mcnemar_exact_two_sided_p"], lo, hi,
                "（跨 0，不显著）" if CI_CROSS else "")),
            ("两池", "B1 Δ %+.4f / B2 Δ %+.4f（不允许事后挑池）"
             % (V["pools"]["B1"]["delta"], V["pools"]["B2"]["delta"])),
            ("机制激活", "dual %d/%d = %.4f｜belief 偏离 %d/%d = %.4f"
                        "｜updates %d（激活≠有效）"
             % (ACT["plans_with_dual"], ACT["plans"], ACT["dual_rate"],
                ACT["belief_nonprior_plans"], ACT["plans"],
                ACT["belief_departure_rate"], ACT["belief_updates"])),
            ("机制归因", "mean_final_belief %.4f｜policy_changed %s｜"
                        "归因是事后解释，不改 Tier"
             % (ATTR["mean_final_belief"], ATTR["policy_changed"])),
            ("判定", "C1–C5 %d/5 → %s" % (CR["n_pass"], CR["tier"])),
            ("边界", "Δ 符号≠显著性≠Tier；审计全绿≠效果提升；"
                     "历史数字/Tier/预注册 sha 一字未改；不回捞/不改判据"),
        ],
        "历史 45/60=75%、17/20 vs 7/20、p=0.012939、Tier 1、教师 90% "
        "一字未改｜审计全绿≠效果提升",
        "V346 · 盲测裁决", footer_size=12.0)
    print("episodes_run_by_this_script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
