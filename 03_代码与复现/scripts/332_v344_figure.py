#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""332 - v3.44 TDB 300 DPI evidence figures.

  fig_v3_v344_tdb.png    A three-stage design / B load-bearing surface + novelty
                           C asset incident + rev1 revision / D integrity chain
  fig_v3_v344_blind.png   A paired blind effect / B pool consistency
                           C criteria + mechanism activation / D CI + honesty
  ppt_v344a.png, ppt_v344b.png  large-type assets for the two new slides

Every number is read from frozen v3.44 certificates.  NO result value is
typed by hand and NO verdict is recomputed.  If the result is negative, the
figures say so.  v344_verdict.json must exist (produced after the verdict).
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


NOV = jload("v344_tdb_novelty_certificate.json")
SPEC = jload("v344_tdb_preregistration.json")
DESC = jload("v344_dev_descriptive.json")
GATE = jload("v344_stage2_gate.json")
BIT = jload("v344_bit_identity_check.json")
DER = jload("v344_runner_derivation.json")
INC = jload("v344_asset_generation_incident.json")
BOOT = jload("v344_boot_library_certificate.json")
V = jload("v344_verdict.json")
P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]

assert NOV["orthogonal"] is True and NOV["episodes_run"] == 0
assert SPEC["episodes_run"] == 0
assert BIT["identical"] is True
assert GATE["gate_pass"] is True
assert V["episodes_run_by_this_script"] == 0
assert INC["effect_estimation_episodes_run_before_revision"] == 0
assert BOOT["generator_privileged_state_used"] is False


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


def fig_tdb():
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
    ns = [cal["n"], d1["n"], d2["n"], P["N"]]
    xs = np.arange(4)
    w = 0.36
    b1 = a.bar(xs - w / 2, offs, w, color=FS.C["blue2"],
               label="OFF 冻结 110", zorder=3)
    b2 = a.bar(xs + w / 2, ons, w, color=FS.C["teal"],
               label="ON TDB", zorder=3)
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

    # B -- load-bearing surface + novelty orthogonality (text panel: the
    #      scanned-script counts are not comparable on one linear axis).
    b = ax[0][1]
    lines = [
        ("承重面  候选动作序列的离线来源 B['acts']（非打分/触发/重排）",
         FS.C["blue"], 10.2, True),
        ("机制  B_aug = UNION(官方示范, 自举轨迹)；并集重建 PCA+cKDTree；零新超参",
         FS.C["ink"], 9.6, False),
        ("扫描 %d 脚本 / 保留 %d 条原始命中 / %d 处 build-merge 逐条裁定"
         % (NOV["n_scripts_scanned"], NOV["n_raw_hits_kept"],
            NOV["n_build_merge_hits"]), FS.C["teal"], 9.8, True),
        ("注入 LBX 库 %d / 未裁定 %d / orthogonal = %s / episodes_run = %d"
         % (NOV["n_teacher_traj_into_lbx_demo_lib"], NOV["n_unresolved"],
            NOV["orthogonal"], NOV["episodes_run"]), FS.C["teal"], 9.6, True),
        ("NOT_TDB  43_smd_act / 41·48·51 特权教师 / 58_srh 冻结官方库",
         FS.C["ink"], 9.4, False),
        ("64_demo_ceiling / 65_gsbc / 11_build / 314_pbma(改打分) / 300_v341",
         FS.C["ink"], 9.4, False),
        ("novelty_scope 仅覆盖离线示范库来源，与打分/触发/重排正交",
         FS.C["sub"], 9.4, False),
        ("§6.9 SCGR：策略与有偏估计器联合标定，改感知无效 → 改候选分布",
         FS.C["ink"], 9.4, False),
    ]
    text_panel(b, "B  承重面与新颖性正交性（逐条裁定）",
               "证书 episodes_run = %d" % NOV["episodes_run"],
               lines, step=0.090, y0=0.860)

    # C -- asset feasibility incident -> rev1 revision (NOT an outcome).
    c = ax[1][0]
    vals = [INC["n_frames_generated"], BOOT["n_frames"]]
    bars = c.bar([0, 1], vals, color=[FS.C["red"], FS.C["teal"]],
                 width=0.52, zorder=3)
    c.set_xticks([0, 1])
    c.set_xticklabels(["rev0 特权 CEM 教师\n(资产可行性失败)",
                       "rev1 可部署策略自举\n(零特权状态)"], fontsize=9.0)
    FS.headline(c, "C  资产事故 → rev1 修订（非结果判定）",
                "修订前效果 episode = %d｜outcome 选生成器 = %s"
                % (INC["effect_estimation_episodes_run_before_revision"],
                   INC["outcome_data_used_to_choose_new_generator"]))
    lab0 = "%d 条 / %.2f%%" % (INC["n_success_trajectories"],
                               INC["fraction_of_official"] * 100)
    lab1 = "%d 条 / %.2f%%" % (BOOT["n_success_trajectories"],
                               BOOT["fraction_of_official"] * 100)
    for bi, v, lab in zip(bars, vals, (lab0, lab1)):
        c.text(bi.get_x() + bi.get_width() / 2, v + max(vals) * 0.012,
               lab, ha="center", fontsize=9.4, color=FS.C["ink"],
               fontweight="bold")
    c.set_ylim(0, max(vals) * 1.24)
    c.set_ylabel("成功轨迹帧数")
    c.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)

    # D -- integrity chain, C5 terminology migration and discipline.
    lines = [
        ("完整性  seed 零重叠：历史 %d / 新增 %d / 重叠 %d"
         % (SPEC["seed_scan"]["n_historical_declared_seeds"],
            SPEC["seed_scan"]["n_new_seeds"],
            len(SPEC["seed_scan"]["overlap"])), FS.C["teal"], 9.8, True),
        ("Stage-2 纯完整性门 %d/%d（不读 DEV 成败，盲测必跑）"
         % (GATE["n_pass"], GATE["n_checks"]), FS.C["teal"], 9.6, True),
        ("runner %d 处断言式替换；OFF 逐位等价 110（%d seed 全曲线）"
         % (DER["n_substitutions"], BIT["n_probe_seeds"]),
         FS.C["ink"], 9.6, False),
        ("C5 术语  判据仍写「teacher-library frame」（逐字节不变）",
         FS.C["red"], 9.6, True),
        ("实现按 bootstrap/self-rollout 帧 (j>=n_official) 统计；未事后改判据",
         FS.C["ink"], 9.4, False),
        ("固定流程  CAL 排除 → DEV 描述性 → 完整性门 → 唯一盲测必跑",
         FS.C["ink"], 9.4, False),
        ("纪律  不回捞盲测 / 不追加 seed / 不改判据或 Tier",
         FS.C["ink"], 9.4, False),
        ("效果边界  流程全绿 ≠ 效果提升；资产事故不是结果",
         FS.C["ink"], 9.4, False),
        ("历史 45/60=75%、第七组 Tier 1、教师 90% 一字未改",
         FS.C["ink"], 9.4, False),
    ]
    text_panel(ax[1][1], "D  完整性链、C5 术语迁移与纪律",
               "所有结果数字由冻结证书动态读出", lines, step=0.090, y0=0.860)

    fig.suptitle("v3.44  TDB：换承重面（候选动作序列的离线来源）· 预注册唯一盲测",
                 fontsize=14.2, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.992)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    out = os.path.join(OUT_DIR, "fig_v3_v344_tdb.png")
    FS.save(fig, out)
    print("wrote", out)


def fig_blind():
    fig, ax = plt.subplots(2, 2, figsize=(15.6, 8.8))

    # A -- paired blind effect
    a = ax[0][0]
    labels = ["OFF 冻结 110", "ON TDB", "gained 0→1", "lost 1→0"]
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
    b.set_ylabel("成功 seed 数")
    b.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)
    b.legend(frameon=False, fontsize=9.0, loc="upper right", ncol=2)

    # C -- criteria + mechanism activation (plans_with_boot / boot_cands)
    c = ax[1][0]
    ks = ["C1", "C2", "C3", "C4", "C5"]
    vs = [1.0 if CR["results"][k] else 0.0 for k in ks]
    cols = [FS.C["teal"] if v else FS.C["red"] for v in vs]
    bars = c.bar(range(5), vs, color=cols, width=0.58, zorder=3)
    c.set_xticks(range(5))
    c.set_xticklabels(ks, fontsize=10.0)
    FS.headline(c, "C  事前 C1–C5 逐条判定（%d/5）" % CR["n_pass"],
                "激活 %d/%d = %.4f（阈值 %.2f）｜boot cands %d/%d"
                % (ACT["plans_with_boot"], ACT["plans"],
                   ACT["activation_rate"], ACT["threshold"],
                   ACT["boot_cands"], ACT["total_cands"]))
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
    FS.headline(d, "D  效应量 Δ、95% CI 与诚实边界",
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
    # Endpoint ticks only; numeric bounds are given in the text below to
    # avoid any collision with the x=0 dashed line.
    for x in (lo, hi):
        d.plot([x, x], [0.465, 0.535], color=FS.C["dark"], lw=1.5,
               zorder=4)
    lines = [
        "95%% CI [%+.4f, %+.4f]；跨 0 即不显著" % (lo, hi),
        "配对 McNemar 精确双侧，α = %.2f；未做事后放宽" % P["alpha"],
        "CI 口径与 v3.39 等 Wilson/Newcombe 不同，不可横向比较",
        "C5 文字保留 teacher-library frame；按 bootstrap 帧统计",
        "CAL/DEV 不入效应；资产事故不是结果；确认集零接触",
        "负面如实发布；不回捞 / 不追加 seed / 不改判据或 Tier",
    ]
    y = 0.34
    for t in lines:
        d.text(0.03, y, t, transform=d.transAxes, fontsize=9.4,
               color=FS.C["ink"], va="top")
        y -= 0.052

    fig.suptitle("v3.44  TDB 唯一盲测裁决 · %s" % CR["tier"],
                 fontsize=14.6, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.992)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    out = os.path.join(OUT_DIR, "fig_v3_v344_blind.png")
    FS.save(fig, out)
    print("wrote", out)


def main():
    fig_tdb()
    fig_blind()

    lo, hi = P["delta_ci_95"]
    sign = ("提分" if P["delta"] > 0 else
            "未提分" if P["delta"] < 0 else "持平")
    large_asset(
        os.path.join(OUT_DIR, "ppt_v344a.png"),
        "v3.44 TDB｜换承重面：候选动作序列来自哪份离线示范库",
        "不改打分 / 不改触发 / 不改重排；只换 B['acts'] 的离线来源与 PCA+cKDTree 并集",
        [
            ("承重面", "候选动作序列来自哪份离线示范库；打分/触发/重排全不动"),
            ("机制", "B_aug = UNION(官方示范库, 自举成功轨迹)；并集重建 PCA+cKDTree"),
            ("零超参", "W/phi/精确分支/EXEC=16/L=32/KNN/判据/Tier 一律不变"),
            ("正交性", "扫 %d 脚本 / %d 处 build-merge 逐条裁定 / 注入 LBX 库 %d"
             % (NOV["n_scripts_scanned"], NOV["n_build_merge_hits"],
                NOV["n_teacher_traj_into_lbx_demo_lib"])),
            ("资产事故", "rev0 %d 条·%d 帧·%.2f%% → rev1 %d 条·%d 帧·%.2f%%（非结果判定）"
             % (INC["n_success_trajectories"], INC["n_frames_generated"],
                INC["fraction_of_official"] * 100,
                BOOT["n_success_trajectories"], BOOT["n_frames"],
                BOOT["fraction_of_official"] * 100)),
            ("纪律", "CAL 排除 / DEV 描述性 / 完整性门 / 唯一盲测必跑"),
        ],
        "全新 %d seed｜CAL 永久排除｜DEV 描述性｜确认集零接触"
        % SPEC["seed_scan"]["n_new_seeds"],
        "V344 · 325b 事前冻结")
    large_asset(
        os.path.join(OUT_DIR, "ppt_v344b.png"),
        "v3.44 TDB｜唯一一次预注册盲测：%s" % sign,
        "OFF 冻结 build() vs ON TDB build_tdb()，N = %d，配对 McNemar 精确双侧" % P["N"],
        [
            ("主效应", "%d/%d → %d/%d，Δ = %+.4f，net %+d"
             % (P["off_success"], P["N"], P["on_success"], P["N"],
                P["delta"], P["net"])),
            ("显著性", "精确双侧 p = %.6f；95%% CI [%+.4f, %+.4f]"
             % (P["mcnemar_exact_two_sided_p"], lo, hi)),
            ("两池", "B1 Δ %+.4f / B2 Δ %+.4f（不允许事后挑池）"
             % (V["pools"]["B1"]["delta"], V["pools"]["B2"]["delta"])),
            ("机制激活", "plans_with_boot %d/%d = %.4f；boot cands %d/%d"
             % (ACT["plans_with_boot"], ACT["plans"],
                ACT["activation_rate"], ACT["boot_cands"],
                ACT["total_cands"])),
            ("判定", "C1–C5 %d/5 → %s" % (CR["n_pass"], CR["tier"])),
            ("纪律", "正负如实发布；不回捞 / 不追加 seed / 不改判据或 Tier"),
        ],
        "历史 45/60=75%、第七组 Tier 1、教师 90% 一字未改",
        "V344 · 331 裁决")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
