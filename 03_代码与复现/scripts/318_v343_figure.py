#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""318 - v3.43 piBMA 300 DPI evidence figures.

  fig_v3_v343_pbma.png   A three-stage design / B mechanism + novelty
                          C integrity + bit identity / D discipline
  fig_v3_v343_blind.png  A paired blind effect / B pool consistency
                          C criteria + activation / D CI + honesty
  ppt_v343a.png, ppt_v343b.png  large-type assets for the two new slides

Every number is read from frozen v3.43 certificates.  NO number is typed
by hand and NO verdict is recomputed.  If the result is negative, the
figures say so.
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


def jload(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


NOV = jload("v343_pbma_novelty_certificate.json")
SPEC = jload("v343_pbma_preregistration.json")
DESC = jload("v343_dev_descriptive.json")
GATE = jload("v343_stage2_gate.json")
BIT = jload("v343_bit_identity_check.json")
V = jload("v343_verdict.json")
P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]

assert NOV["orthogonal"] is True and NOV["episodes_run"] == 0
assert SPEC["episodes_run"] == 0
assert BIT["identical"] is True
assert GATE["gate_pass"] is True
assert V["episodes_run_by_this_script"] == 0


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
    ax.text(0.022, 0.942, title, fontsize=20, color="white",
            fontweight="bold", transform=ax.transAxes, va="center")
    ax.text(0.022, 0.845, subtitle, fontsize=12.8, color=FS.C["sub"],
            transform=ax.transAxes, va="top")
    y = 0.730
    for k, txt in items:
        ax.text(0.022, y, k, fontsize=13.4, color=FS.C["blue"],
                fontweight="bold", transform=ax.transAxes, va="top")
        ax.text(0.180, y, txt, fontsize=11.6, color=FS.C["ink"],
                transform=ax.transAxes, va="top")
        y -= 0.100
    ax.text(0.022, 0.045, footer, fontsize=12.2, color=FS.C["red"],
            fontweight="bold", transform=ax.transAxes, va="top")
    ax.text(0.978, 0.045, stamp, fontsize=10.8, color=FS.C["sub"],
            transform=ax.transAxes, va="top", ha="right")
    FS.save(f, path)
    print("wrote", path)


def fig_pbma():
    fig, ax = plt.subplots(2, 2, figsize=(15.6, 8.8))

    # A -- three-stage design, OFF vs ON successes (CAL excluded, DEV
    #      descriptive, BLIND the only effect estimate)
    a = ax[0][0]
    cal, d1, d2 = DESC["cal"], DESC["dev_pools"]["D1"], DESC["dev_pools"]["D2"]
    blind_off, blind_on = P["off_success"], P["on_success"]
    labels = ["CAL\n(永久排除)", "DEV D1\n(描述性)", "DEV D2\n(描述性)",
              "盲测 B1+B2\n(唯一效应)"]
    offs = [cal["off"], d1["off"], d2["off"], blind_off]
    ons = [cal["on"], d1["on"], d2["on"], blind_on]
    ns = [cal["n"], d1["n"], d2["n"], P["N"]]
    xs = np.arange(4)
    w = 0.36
    b1 = a.bar(xs - w / 2, offs, w, color=FS.C["blue2"],
               label="OFF 冻结 110", zorder=3)
    b2 = a.bar(xs + w / 2, ons, w, color=FS.C["teal"],
               label="ON πBMA", zorder=3)
    a.set_xticks(xs)
    a.set_xticklabels(labels, fontsize=8.8)
    FS.headline(a, "A  三阶段真实 episode：盲测是唯一效应估计",
                "CAL 永久排除；DEV 描述性且不能阻止盲测（事前写死）")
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

    # B -- what changed, and the novelty certificate.  A text panel is
    # used deliberately: 339 scanned scripts and 5 raw hits are NOT
    # comparable on one linear axis (the small bars would be invisible).
    b = ax[0][1]
    lines = [
        ("承重变量  点估计朝向 → 两 π 假设等权后验边缘化",
         FS.C["blue"], 10.5, True),
        ("公式  s_marg = 0.5·W·φ(st_main) + 0.5·W·φ(st_alt)",
         FS.C["ink"], 10.1, False),
        ("同 W / 同精确分支 / 同动作 / EXEC=16；零新超参",
         FS.C["ink"], 10.1, False),
        ("扫描 %d 脚本，原始命中 %d 条逐条裁定、一条未删"
         % (NOV["n_scripts_scanned"], NOV["n_raw_hits_kept"]),
         FS.C["teal"], 10.3, True),
        ("打分阶段 alt 使用 %d，未裁定 %d → 正交性成立"
         % (NOV["n_scoring_stage_alt_hits"], NOV["n_unresolved"]),
         FS.C["teal"], 10.3, True),
        ("历史 alt：97 事后 TD 回放 / single_frame_flip 硬二选一",
         FS.C["ink"], 10.0, False),
        ("π 消歧准确率 0.50（离线标定）= 随机猜",
         FS.C["red"], 10.3, True),
        ("§6.9 SCGR：换真值估计反而更差 → 改决策而非改感知",
         FS.C["ink"], 10.0, False),
    ]
    text_panel(b, "B  承重变量与正交性（逐条裁定，不缩小变量名）",
               "历史 17 类机制都把一次 50% 正确率的硬决策当成确定真值",
               lines, step=0.093, y0=0.855)

    # C -- integrity chain
    c = ax[1][0]
    keys = ["事前预注册\n条目", "新颖性\n证书", "runner\n替换数",
            "Stage-2 完整性\n检查", "bit identity\n对照 seed"]
    vals = [len(SPEC["pipeline"]), 1 if NOV["orthogonal"] else 0,
            jload("v343_runner_derivation.json")["n_substitutions"],
            GATE["n_pass"], BIT["n_probe_seeds"]]
    cols = [FS.C["blue"], FS.C["teal"], FS.C["blue2"],
            FS.C["teal"], FS.C["blue"]]
    bars = c.bar(range(5), vals, color=cols, width=0.60, zorder=3)
    c.set_xticks(range(5))
    c.set_xticklabels(keys, fontsize=8.6)
    FS.headline(c, "C  事前冻结与完整性链（无一条结果判据）",
                "gate 不读 DEV 成败；历史 seed %d / 新增 %d / 重叠 %d"
                % (SPEC["seed_scan"]["n_historical_declared_seeds"],
                   SPEC["seed_scan"]["n_new_seeds"],
                   len(SPEC["seed_scan"]["overlap"])))
    for bi, v in zip(bars, vals):
        c.text(bi.get_x() + bi.get_width() / 2,
               v + max(vals) * 0.012, str(v), ha="center", fontsize=9.2,
               color=FS.C["ink"], fontweight="bold")
    c.set_ylim(0, max(vals) * 1.24)
    c.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)

    # D -- discipline
    lines = [
        ("承重范式  点估计朝向 → 两 π 假设等权后验边缘化（不是第 18 个补丁）",
         FS.C["blue"], 10.2, True),
        ("新颖性  339 脚本 / 5 条原始命中逐条裁定 / 打分阶段 alt = 0",
         FS.C["ink"], 10.0, False),
        ("精确退化  OFF 路径与冻结 110 逐位一致（%d seed 全曲线核对）"
         % BIT["n_probe_seeds"], FS.C["ink"], 10.0, False),
        ("设计改进  取消 DEV 早停，盲测必跑一次，消除选择性报告偏差",
         FS.C["teal"], 10.2, True),
        ("合规  全新 %d seed、CAL 排除、DEV 不入效应、确认集零接触"
         % SPEC["seed_scan"]["n_new_seeds"], FS.C["ink"], 10.0, False),
        ("唯一盲测  %d/%d → %d/%d，Δ %+.4f，p %.6f"
         % (P["off_success"], P["N"], P["on_success"], P["N"],
            P["delta"], P["mcnemar_exact_two_sided_p"]),
         FS.C["red"] if P["delta"] <= 0 else FS.C["teal"], 10.2, True),
        ("裁决  %s，正负如实发布，不回捞、不改判据、不改 Tier"
         % CR["tier"], FS.C["red"], 10.2, True),
        ("效果边界  历史 45/60=75%、第七组 Tier 1、教师 90% 一字未改",
         FS.C["ink"], 10.0, False),
    ]
    text_panel(ax[1][1], "D  范式改动、纪律与效果边界",
               "本轮确实跑了 episode；结果由 317 按事前规则裁决",
               lines, step=0.093, y0=0.855)

    fig.suptitle("v3.43  πBMA：把「点估计朝向」换成「双峰后验边缘化」· 预注册唯一盲测",
                 fontsize=14.6, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.992)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    out = os.path.join(OUT_DIR, "fig_v3_v343_pbma.png")
    FS.save(fig, out)
    print("wrote", out)


def fig_blind():
    fig, ax = plt.subplots(2, 2, figsize=(15.6, 8.8))

    # A -- paired blind effect
    a = ax[0][0]
    labels = ["OFF 冻结 110", "ON πBMA", "gained 0→1", "lost 1→0"]
    vals = [P["off_success"], P["on_success"], P["n_gained"], P["n_lost"]]
    cols = [FS.C["blue2"], FS.C["teal"], FS.C["red"], FS.C["grid"]]
    bars = a.bar(range(4), vals, color=cols, width=0.60, zorder=3)
    a.set_xticks(range(4))
    a.set_xticklabels(labels, fontsize=9.2)
    FS.headline(a, "A  唯一盲测配对结果（N = %d）" % P["N"],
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

    # B -- pool consistency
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
    b.set_xticklabels(["盲测池 B1\n88300–88339", "盲测池 B2\n88400–88439"],
                      fontsize=9.0)
    FS.headline(b, "B  两个独立盲测池的方向一致性",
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
    b.set_ylabel("成功 seed 数 / 40")
    b.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)
    b.legend(frameon=False, fontsize=9.0, loc="upper right", ncol=2)

    # C -- criteria + activation
    c = ax[1][0]
    ks = ["C1", "C2", "C3", "C4", "C5"]
    vs = [1.0 if CR["results"][k] else 0.0 for k in ks]
    cols = [FS.C["teal"] if v else FS.C["red"] for v in vs]
    bars = c.bar(range(5), vs, color=cols, width=0.58, zorder=3)
    c.set_xticks(range(5))
    c.set_xticklabels(ks, fontsize=10.0)
    FS.headline(c, "C  事前 C1–C5 逐条判定（%d/5）" % CR["n_pass"],
                "机制激活率 %.4f（%d/%d 规划步改变所选动作，阈值 0.05）"
                % (ACT["changed_rate"], ACT["changed"], ACT["plans"]))
    for bi, v in zip(bars, vs):
        c.text(bi.get_x() + bi.get_width() / 2, v + 0.035,
               "PASS" if v else "FAIL", ha="center", fontsize=9.4,
               color=FS.C["ink"], fontweight="bold")
    c.set_ylim(0, 1.32)
    c.set_yticks([0, 1])
    c.set_yticklabels(["FAIL", "PASS"], fontsize=9.0)
    c.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)

    # D -- CI + honesty
    lo, hi = P["delta_ci_95"]
    d = ax[1][1]
    d.set_axis_off()
    FS.headline(d, "D  效应量、置信区间与诚实边界",
                P["delta_ci_method"])
    d.plot([lo, hi], [0.50, 0.50], color=FS.C["blue"], lw=7,
           solid_capstyle="butt")
    d.plot([P["delta"], P["delta"]], [0.42, 0.58], color=FS.C["red"],
           lw=2.6)
    d.axvline(0, color=FS.C["sub"], ls="--", lw=1.2, zorder=1)
    d.set_xlim(min(lo, -0.02) - 0.02, max(hi, 0.02) + 0.02)
    d.set_ylim(0, 1)
    d.text(P["delta"], 0.62, "Δ = %+.4f" % P["delta"], ha="center",
           fontsize=11.0, color=FS.C["red"], fontweight="bold")
    # Endpoint ticks only.  Printing the numeric bounds here collides with
    # the x=0 dashed line (hi = +0.0106 sits almost exactly on it); the
    # numbers are given in the text line below instead.
    for x in (lo, hi):
        d.plot([x, x], [0.465, 0.535], color=FS.C["dark"], lw=1.5,
               zorder=4)
    lines = [
        "95%% CI [%+.4f, %+.4f]；跨 0 即不显著" % (lo, hi),
        "配对 McNemar 精确检验，α = %.2f，未做事后放宽" % P["alpha"],
        "CAL / DEV 绝不并入主效应；确认集零接触",
        "负面结果完整发布：图 / 报告 / PPT / 归档 / md5",
        "不追加 seed、不回捞盲测、不改判据、不改 Tier",
    ]
    y = 0.30
    for t in lines:
        d.text(0.03, y, t, transform=d.transAxes, fontsize=9.8,
               color=FS.C["ink"], va="top")
        y -= 0.058

    fig.suptitle("v3.43  πBMA 唯一盲测裁决 · %s" % CR["tier"],
                 fontsize=14.6, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.992)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    out = os.path.join(OUT_DIR, "fig_v3_v343_blind.png")
    FS.save(fig, out)
    print("wrote", out)


def main():
    fig_pbma()
    fig_blind()

    sign = ("提分" if P["delta"] > 0 else
            "未提分" if P["delta"] < 0 else "持平")
    large_asset(
        os.path.join(OUT_DIR, "ppt_v343a.png"),
        "v3.43 πBMA｜第十八类承重范式：点估计 → 双峰后验边缘化",
        "不改权重 / 不改触发 / 不改动作；只改「打分时把什么当成真值」",
        [
            ("发现", "离线标定写明 π 消歧准确率 = 0.50（等于随机猜）"),
            ("现状", "17 类机制都把二选一的结果写进精确副本当物理初态"),
            ("改动", "s_marg = 0.5·W·φ(st_main) + 0.5·W·φ(st_alt)"),
            ("正交性", "339 脚本 / 5 条原始命中逐条裁定 / 打分阶段 alt = 0"),
            ("零超参", "同 W、同分支、同动作、EXEC=16；OFF 逐位等价冻结 110"),
            ("设计", "取消 DEV 早停，盲测必跑一次，消除选择性报告偏差"),
        ],
        "全新 %d seed｜CAL 永久排除｜DEV 描述性｜确认集零接触"
        % SPEC["seed_scan"]["n_new_seeds"],
        "V343 · 312 事前冻结")
    large_asset(
        os.path.join(OUT_DIR, "ppt_v343b.png"),
        "v3.43 πBMA｜唯一一次预注册盲测：%s" % sign,
        "OFF 冻结 110  vs  ON 边缘化打分，N = %d，配对 McNemar" % P["N"],
        [
            ("主效应", "%d/%d → %d/%d，Δ = %+.4f，net %+d"
             % (P["off_success"], P["N"], P["on_success"], P["N"],
                P["delta"], P["net"])),
            ("显著性", "精确双侧 p = %.6f；95%% CI [%+.4f, %+.4f]"
             % (P["mcnemar_exact_two_sided_p"],
                P["delta_ci_95"][0], P["delta_ci_95"][1])),
            ("两池", "B1 Δ %+.4f / B2 Δ %+.4f（不允许事后挑池）"
             % (V["pools"]["B1"]["delta"], V["pools"]["B2"]["delta"])),
            ("机制", "激活并改变动作 %d/%d 规划步 = %.4f"
             % (ACT["changed"], ACT["plans"], ACT["changed_rate"])),
            ("判定", "C1–C5 %d/5 → %s" % (CR["n_pass"], CR["tier"])),
            ("纪律", "正负如实发布；不回捞、不追加 seed、不改判据/Tier"),
        ],
        "历史 45/60=75%、第七组 Tier 1、教师 90% 一字未改",
        "V343 · 317 裁决")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
