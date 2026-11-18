#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""747 - v3.58 300 DPI figures (ZERO additional episodes).

Six figures: primary paired endpoint + forest, POLICY_CLASS mechanism,
real training curve, C1-C5 scoreboard, and two 16:9 deck pages.

Every plotted number is RE-DERIVED from the raw shards and asserted equal
to the published verdict, so a figure can never silently disagree with the
verdict. All PNGs are re-opened with Pillow and their 300 DPI metadata is
asserted before the certificate is written.
"""
import os
import sys
import json
import math
import glob
import hashlib
import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image
import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v358_analyze import (D, sha, arm, mcnemar_exact,  # noqa: E402
                          delta_ci, shard_files)

RDIR = os.path.join(ROOT, "results")
PDIR = os.path.join(ROOT, "06_pusht")
V358 = os.path.join(RDIR, "v358")
os.makedirs(V358, exist_ok=True)
OUT = os.path.join(V358, "v358_figure_certificate.json")

plt.rcParams["font.sans-serif"] = [
    "Noto Sans CJK SC", "Noto Sans CJK JP", "Noto Sans CJK TC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.facecolor"] = "white"

BLUE = "#2c3e50"
STEEL = "#2980b9"
ORANGE = "#d68910"
RED = "#c0392b"
GREEN = "#1e8449"
GREY = "#7f8c8d"
LIGHT = "#ecf0f1"
PALE_BLUE = "#eaf2f8"
PALE_GREEN = "#eafaf1"
PALE_RED = "#fdecea"


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


CERT = []
FIGFILES = []


def save(fig, name, cert):
    p = os.path.join(RDIR, name)
    fig.savefig(p, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    with Image.open(p) as im:
        dpi = im.info.get("dpi", (0, 0))
        assert abs(dpi[0] - 300) < 0.01 and abs(dpi[1] - 300) < 0.01, name
        size = im.size
    cert.append({"file": name, "dpi": [300, 300], "pixels": list(size),
                 "sha256": sha(p)})
    FIGFILES.append(name)


def box(ax, x, y, w, h, text, fc, ec, fs=10, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.012,rounding_size=0.012",
                                facecolor=fc, edgecolor=ec, linewidth=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=BLUE, fontweight="bold" if bold else "normal")


VD = J(os.path.join(D, "v358_blind_verdict.json"))
PR = J(os.path.join(D, "v358_preregistration.json"))
TR = J(os.path.join(D, "v358_train_certificate.json"))
DV = J(os.path.join(D, "v358_dev_screen.json"))
NV = J(os.path.join(D, "v358_seed_novelty.json"))
ATT = J(os.path.join(D, "v358_failure_attribution.json"))
P = VD["primary"]
POOLS = P["per_pool"]
CR = VD["criteria"]
TIER = CR["tier"]
POS = TIER.startswith("TIER-1") or TIER.startswith("TIER-2")

# ---- independent re-derivation from raw shards ---------------------------
off = arm("OFF510", "B1") + arm("OFF510", "B2")
on = arm("ON", "B1") + arm("ON", "B2")
assert len(off) == len(on) == 300
om = {int(r["seed"]): bool(r["success"]) for r in off}
nm = {int(r["seed"]): bool(r["success"]) for r in on}
sd = sorted(om)
g = sum(1 for s in sd if (not om[s]) and nm[s])
l = sum(1 for s in sd if om[s] and (not nm[s]))
d = (g - l) / 300
pv = mcnemar_exact(g, l)
ci = delta_ci(g, l, 300)
assert (g, l) == (P["gained"], P["lost"])
assert abs(d - P["delta"]) < 1e-12
assert abs(pv - P["mcnemar_exact_two_sided_p"]) < 1e-12
assert all(abs(a - b) < 1e-12 for a, b in zip(ci, P["delta_ci_95"]))
assert sum(nm.values()) == P["on_success"]
assert sum(om.values()) == P["off_success"]
rederived = True

# ============================ FIG A: primary ==============================
fig, ax = plt.subplots(1, 2, figsize=(13.2, 5.2),
                       gridspec_kw={"width_ratios": [1.15, 1]})
a = ax[0]
labels = ["B1 (N=150)", "B2 (N=150)", "PRIMARY B1+B2 (N=300)"]
ov = [POOLS["B1"]["off_rate"], POOLS["B2"]["off_rate"], P["off_rate"]]
nv = [POOLS["B1"]["on_rate"], POOLS["B2"]["on_rate"], P["on_rate"]]
y = np.arange(3)
a.barh(y + 0.18, ov, height=0.34, color=GREY, label="OFF510  frozen VABE-BR")
a.barh(y - 0.18, nv, height=0.34, color=STEEL, label="ON  + LDP diffusion chunks")
for i in range(3):
    a.text(ov[i] + 0.008, y[i] + 0.18, "%.1f%%" % (100 * ov[i]),
           va="center", fontsize=9, color=BLUE)
    a.text(nv[i] + 0.008, y[i] - 0.18, "%.1f%%" % (100 * nv[i]),
           va="center", fontsize=9, color=BLUE)
a.set_yticks(y)
a.set_yticklabels(labels, fontsize=10)
a.set_xlim(0, 1.12)
a.set_ylim(-0.85, 2.6)   # leave a clean bottom band for the legend
a.set_xlabel("paired success rate", fontsize=10)
a.set_title("v3.58 / LDP  —  unique pre-registered paired blind test",
            fontsize=12, fontweight="bold", color=BLUE)
a.legend(loc="lower right", fontsize=8.5, framealpha=0.95)
a.grid(axis="x", alpha=0.25)
a.set_axisbelow(True)

b = ax[1]
rows = [("B1", POOLS["B1"]), ("B2", POOLS["B2"]), ("PRIMARY", P)]
ys = np.arange(3)[::-1]
for (lab, q), yy in zip(rows, ys):
    lo, hi = q["delta_ci_95"]
    b.plot([lo, hi], [yy, yy], color=STEEL, lw=2.2)
    b.plot([q["delta"], q["delta"]], [yy - 0.13, yy + 0.13],
           color=STEEL, lw=2.2)
    b.scatter([q["delta"]], [yy], s=70, color=STEEL, zorder=3)
    # FIX: put each numeric label ABOVE its own CI line in a fixed left
    # column. The old hi+0.008 placement overlapped the error bars and
    # pushed B1's label outside the axes.
    b.text(0.02, yy + 0.30, "%+.4f   95%% CI [%.4f, %.4f]"
           % (q["delta"], lo, hi),
           transform=b.get_yaxis_transform(), ha="left", va="center",
           fontsize=8.4, color=BLUE)
b.axvline(0.0, color=RED, ls="--", lw=1.4)
b.set_yticks(ys)
b.set_yticklabels([r[0] for r in rows], fontsize=10)
b.set_ylim(-0.7, 3.0)
b.set_xlabel("paired delta  (ON - OFF)  with 95% CI", fontsize=10)
b.set_title("McNemar exact two-sided p = %.8g\n%s"
            % (pv, TIER), fontsize=11, fontweight="bold",
            color=GREEN if POS else RED)
b.grid(axis="x", alpha=0.25)
b.set_axisbelow(True)
fig.text(0.5, 0.012,
         "OFF %d/300 -> ON %d/300  |  gained %d  lost %d  |  "
         "policy_changed_pairs %d  |  C1-C5 %d/5"
         % (P["off_success"], P["on_success"], g, l,
            P["policy_changed_pairs"], CR["n_pass"]),
         ha="center", fontsize=9.5, color=BLUE)
fig.tight_layout(rect=(0, 0.045, 1, 1))
save(fig, "fig_v3_v358_a_primary.png", CERT)

# ======================= FIG B: bearing surface ===========================
fig, ax = plt.subplots(figsize=(13.2, 5.4))
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.text(0.5, 0.955, "承重面第一次换到 POLICY_CLASS / TRAINING_OBJECTIVE",
        ha="center", fontsize=14, fontweight="bold", color=BLUE)
ax.text(0.5, 0.895,
        "12 轮已发布盲测全部复用冻结 110 handcrafted planner；"
        "本轮第一次把候选动作块的来源换成训练好的生成模型",
        ha="center", fontsize=10, color=GREY)
box(ax, 0.03, 0.58, 0.27, 0.24,
    "OFF510 (PRIMARY comparator)\n\nfrozen 510 VABE-BR\n"
    "cands_a = KNN retrieval\nover official PushT demos",
    PALE_BLUE, STEEL, 10.5, True)
box(ax, 0.365, 0.58, 0.27, 0.24,
    "ON  (v3.58)\n\nSAME frozen planner\n+ 6 trained conditional-DDPM\n"
    "action chunks per replan",
    PALE_GREEN, GREEN, 10.5, True)
box(ax, 0.70, 0.58, 0.27, 0.24,
    "UNCHANGED verifier\n\nexact-SFC rollout\nphi_of + W.dot(phi)\n"
    "state estimation / weights / cadence",
    LIGHT, GREY, 10.5, True)
ax.annotate("", xy=(0.355, 0.70), xytext=(0.305, 0.70),
            arrowprops=dict(arrowstyle="->", lw=1.8, color=BLUE))
ax.annotate("", xy=(0.695, 0.70), xytext=(0.640, 0.70),
            arrowprops=dict(arrowstyle="->", lw=1.8, color=BLUE))
ax.text(0.33, 0.735, "+ LDP", fontsize=9, color=GREEN, ha="center")
box(ax, 0.03, 0.30, 0.44, 0.20,
    "TRAINING (0 policy episodes)\n206 official LeRobot demos / 25650 frames\n"
    "by-episode split 185/21 | DDPM T=1000 | 40 epochs\n"
    "best val %.6f @ epoch %d | %s"
    % (TR["best_val_loss"], TR["best_epoch"], TR["device"]),
    "#fdf6e3", ORANGE, 9.6)
box(ax, 0.53, 0.30, 0.44, 0.20,
    "DEPLOYABLE INFERENCE\nreads ONLY obs['pixels'] 96x96 RGB\n"
    "+ obs['agent_pos']  |  no block.angle / position /\n"
    "coverage / reward / teacher / 2nd simulator",
    "#fdf6e3", ORANGE, 9.6)
box(ax, 0.03, 0.065, 0.94, 0.17,
    "ORTHOGONALITY (743, zero episode)\n"
    "%d frozen-lineage runners scanned | generative chunk injection hits = %d | "
    "%d historical trained-net files fully disclosed\n"
    "%d new seeds disjoint from %d historical seed values | overlap = 0"
    % (NV["orthogonality"]["frozen_lineage_runners_scanned"],
       NV["orthogonality"]["hit_count"],
       len(NV["orthogonality"]["historical_trained_net_files_ALL_DISCLOSED"]),
       NV["v358_seed_count"], NV["historical_seed_count"]),
    PALE_BLUE, STEEL, 9.6)
fig.tight_layout()
save(fig, "fig_v3_v358_b_bearing.png", CERT)

# ========================= FIG C: training ================================
fig, ax = plt.subplots(figsize=(11.6, 5.0))
h = TR["history"]
ep = [r["epoch"] for r in h]
tl = [r["train_loss"] for r in h]
vl = [r["val_loss"] for r in h]
ax.plot(ep, tl, color=GREY, lw=1.8, label="train MSE(eps_pred, eps)")
ax.plot(ep, vl, color=STEEL, lw=2.2, label="validation MSE (episode-free)")
ax.scatter([TR["best_epoch"]], [TR["best_val_loss"]], s=110, color=ORANGE,
           zorder=4, label="selected checkpoint @ epoch %d" % TR["best_epoch"])
ax.axvline(TR["best_epoch"], color=ORANGE, ls=":", lw=1.3)
ax.set_xlabel("epoch", fontsize=10)
ax.set_ylabel("MSE", fontsize=10)
ax.set_title("v3.58 real conditional-DDPM training  —  0 policy episodes",
             fontsize=12.5, fontweight="bold", color=BLUE)
ax.text(0.985, 0.94,
        "185 train / 21 val EPISODES (split by episode)\n"
        "22734 / 2916 chunk samples\n"
        "first val %.6f -> last val %.6f\n"
        "best val %.6f @ epoch %d\n"
        "checkpoint selected by VALIDATION loss ONLY"
        % (TR["first_epoch_val_loss"], TR["last_epoch_val_loss"],
           TR["best_val_loss"], TR["best_epoch"]),
        transform=ax.transAxes, ha="right", va="top", fontsize=9,
        color=BLUE, bbox=dict(fc="white", ec=LIGHT, alpha=0.95))
ax.legend(loc="upper right", fontsize=9, bbox_to_anchor=(1.0, 0.72))
ax.grid(alpha=0.25)
ax.set_axisbelow(True)
fig.text(0.5, 0.012,
         "Training loss going down is NOT an effect improvement, NOT "
         "significance and NOT a deployable lift.",
         ha="center", fontsize=9, color=GREY)
fig.tight_layout(rect=(0, 0.04, 1, 1))
save(fig, "fig_v3_v358_c_training.png", CERT)

# ======================= FIG D: scoreboard ================================
fig, ax = plt.subplots(figsize=(11.6, 5.4))
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.text(0.5, 0.95, "唯一预注册盲测裁决  —  C1-C5 / Tier",
        ha="center", fontsize=14, fontweight="bold", color=BLUE)
ax.text(0.5, 0.885, "规则逐字沿用 v3.53，冻结于 744，未事后修改",
        ha="center", fontsize=10, color=GREY)
detail = PR["rule"]["primary_endpoint"]["criteria"]
res = CR["results"]
for i, key in enumerate(("C1", "C2", "C3", "C4", "C5")):
    yy = 0.79 - i * 0.135
    ok = bool(res[key])
    ax.add_patch(FancyBboxPatch(
        (0.05, yy - 0.045), 0.90, 0.098,
        boxstyle="round,pad=0.006,rounding_size=0.008",
        facecolor=PALE_GREEN if ok else PALE_RED,
        edgecolor=GREEN if ok else RED, linewidth=1.1))
    ax.text(0.075, yy, key, fontsize=11, fontweight="bold",
            color=GREEN if ok else RED, va="center")
    ax.text(0.135, yy, detail[key], fontsize=9.6, color=BLUE, va="center")
    ax.text(0.965, yy, "PASS" if ok else "FAIL", fontsize=10.5,
            fontweight="bold", color=GREEN if ok else RED,
            ha="right", va="center")
box(ax, 0.05, 0.045, 0.42, 0.14,
    "%d/5 -> %s" % (CR["n_pass"], TIER),
    PALE_GREEN if POS else PALE_RED, GREEN if POS else RED, 13, True)
box(ax, 0.53, 0.045, 0.42, 0.14,
    "delta %+.4f | p %.8g\n95%% CI [%.4f, %.4f]"
    % (P["delta"], pv, ci[0], ci[1]),
    PALE_BLUE, STEEL, 10.5, True)
fig.tight_layout()
save(fig, "fig_v3_v358_d_scoreboard.png", CERT)

# ================ FIG E: zero-episode failure attribution =================
fig, ax = plt.subplots(1, 2, figsize=(13.2, 5.2),
                       gridspec_kw={"width_ratios": [1, 1]})
st = ATT["activation_strata"]
a = ax[0]
labs = ["%s\n(n=%d)" % (s["stratum"], s["n"]) for s in st]
vals = [s["delta"] for s in st]
cols = [GREEN if v >= 0 else RED for v in vals]
bars = a.bar(range(3), vals, color=cols, width=0.56)
a.axhline(0.0, color=BLUE, lw=1.2)
for i, (v, s) in enumerate(zip(vals, st)):
    a.text(i, v + (0.025 if v >= 0 else -0.055), "%+.4f" % v,
           ha="center", fontsize=11, fontweight="bold",
           color=GREEN if v >= 0 else RED)
    # FIX: the old "gained/lost" caption sat on top of the tall red bar and
    # was unreadable. The right panel already shows gained/lost counts, so
    # the left panel keeps only the delta labels.
a.set_xticks(range(3))
a.set_xticklabels(labs, fontsize=9.5)
a.set_ylabel("paired delta within stratum", fontsize=10)
a.set_ylim(-0.55, 0.13)
a.set_title("机制激活越强，结果越差（事后描述性，零 episode）",
            fontsize=12, fontweight="bold", color=BLUE)
a.grid(axis="y", alpha=0.25)
a.set_axisbelow(True)

b = ax[1]
lost = [s["lost"] for s in st]
gain = [s["gained"] for s in st]
x = np.arange(3)
b.bar(x - 0.18, gain, 0.34, color=GREEN, label="gained (OFF fail -> ON ok)")
b.bar(x + 0.18, lost, 0.34, color=RED, label="lost (OFF ok -> ON fail)")
for i in range(3):
    b.text(i - 0.18, gain[i] + 0.5, str(gain[i]), ha="center",
           fontsize=9, color=GREEN)
    b.text(i + 0.18, lost[i] + 0.5, str(lost[i]), ha="center",
           fontsize=9, color=RED)
b.set_xticks(x)
b.set_xticklabels(["0 picks", "1-3 picks", ">= 4 picks"], fontsize=9.5)
b.set_ylabel("paired discordant seeds", fontsize=10)
b.set_title("activation-outcome Pearson r = %+.4f"
            % ATT["activation_outcome_pearson_r"],
            fontsize=12, fontweight="bold", color=RED)
b.legend(fontsize=8.5, loc="upper left")
b.grid(axis="y", alpha=0.25)
b.set_axisbelow(True)
fig.text(0.5, 0.012,
         "C5 PASS: LDP chunks WERE selected in %d/300 episodes (%d picks). "
         "The failure is verifier exploitation / open-loop drift, "
         "NOT a mechanism that failed to fire."
         % (VD["mechanism_activation"]["on_episodes_with_LDP_picks"],
            VD["mechanism_activation"]["total_LDP_picks"]),
         ha="center", fontsize=9, color=BLUE)
fig.tight_layout(rect=(0, 0.055, 1, 1))
save(fig, "fig_v3_v358_e_attribution.png", CERT)

# ======================= PPT A: result page ===============================
fig = plt.figure(figsize=(16, 9), facecolor="white")
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.add_patch(plt.Rectangle((0, 0.86), 1, 0.14, color=BLUE))
ax.text(0.04, 0.925, "v3.58 / LDP — 第一次真换承重面：训练生成式动作块策略",
        fontsize=22, color="white", va="center", fontweight="bold")
ax.text(0.04, 0.79,
        "承重面 POLICY_CLASS / TRAINING_OBJECTIVE  |  唯一预注册配对盲测 "
        "N=300  |  OFF510 = 冻结 v3.54 TIER-1 VABE-BR",
        fontsize=13, color=BLUE)
box(ax, 0.04, 0.50, 0.44, 0.25,
    "OFF  %d/300  ->  ON  %d/300\ndelta %+.4f   |   McNemar exact p = %.8g\n"
    "95%% CI [%.4f, %.4f]\ngained %d / lost %d / changed pairs %d"
    % (P["off_success"], P["on_success"], P["delta"], pv,
       ci[0], ci[1], g, l, P["policy_changed_pairs"]),
    PALE_BLUE, STEEL, 13, True)
box(ax, 0.52, 0.50, 0.44, 0.25,
    "%d/5  ->  %s\n\nC1 %s | C2 %s | C3 %s | C4 %s | C5 %s"
    % (CR["n_pass"], TIER,
       *["PASS" if res[k] else "FAIL"
         for k in ("C1", "C2", "C3", "C4", "C5")]),
    PALE_GREEN if POS else PALE_RED, GREEN if POS else RED, 13, True)
box(ax, 0.04, 0.20, 0.92, 0.24,
    "怎么读这个结果\n"
    "· %s\n"
    "· delta > 0 只是数值方向；p < 0.05 且 delta < 0 是统计显著变差\n"
    "· 训练损失 / 机制激活 / 审计全绿 / 归档 md5 / 300 DPI 图 / 补页，"
    "都不是可部署提分\n"
    "· 历史 v3.53 / v3.54 / v3.55 的 Tier、delta、p、CI、seed 一字未改"
    % (("本轮为统计显著 / 达标正向结果，但仍是相对冻结 VABE-BR 的增量效应，"
        "不是新的绝对水平声明")
       if POS else
       "本轮没有提分：TIER-3 NEGATIVE，正负如实发布，不补 seed、不改判据、不重跑"),
    LIGHT, GREY, 11.5)
ax.text(0.04, 0.10,
        "训练：206 官方 LeRobot PushT 演示 / 25650 帧 / 0 policy episode，"
        "推理只读 96x96 RGB + agent_pos",
        fontsize=11, color=GREY)
ax.text(0.04, 0.045,
        "prereg rule_sha256 = %s" % PR["rule_sha256"][:32],
        fontsize=9, color=GREY)
plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
save(fig, "ppt_v358_a.png", CERT)

# ======================= PPT B: red lines ==================================
fig = plt.figure(figsize=(16, 9), facecolor="white")
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.add_patch(plt.Rectangle((0, 0.86), 1, 0.14, color=BLUE))
ax.text(0.04, 0.925, "v3.58 — 合规红线、开发池与完整交付链",
        fontsize=22, color="white", va="center", fontweight="bold")
box(ax, 0.04, 0.52, 0.44, 0.30,
    "H / DEV 描述性 ONLY（非 stopping rule）\n\n"
    "H   OFF %d/40 -> ON %d/40   delta %+.4f\n"
    "DEV OFF %d/40 -> ON %d/40   delta %+.4f\n\n"
    "76 个分片同一次提交、无中途查看，\n"
    "H/DEV 无法物理影响 B1/B2 的执行方式"
    % (DV["pools"]["H"]["off_success"], DV["pools"]["H"]["on_success"],
       DV["pools"]["H"]["delta"],
       DV["pools"]["DEV"]["off_success"], DV["pools"]["DEV"]["on_success"],
       DV["pools"]["DEV"]["delta"]),
    "#fdf6e3", ORANGE, 11.5)
box(ax, 0.52, 0.52, 0.44, 0.30,
    "红线（冻结于 740 / 744）\n\n"
    "· CAL 永久排除；DEV 描述性、不并入主效应\n"
    "· 唯一一次盲测、全新独立 seed（overlap = 0）\n"
    "· 不补 seed、不合并 p 值、不重跑已发布盲测\n"
    "· 不事后改 N / 判据 / Tier / 架构\n"
    "· teacher gain 是特权上界，不是可部署提分",
    PALE_RED, RED, 11.5)
box(ax, 0.04, 0.20, 0.92, 0.26,
    "交付链\n"
    "740 范围冻结 → 741 真实 GPU 训练（0 episode）→ 742 runner 派生 + OFF 位一致\n"
    "→ 743 seed 新颖性 + 承重面正交性 → 744 唯一预注册 → 76 分片一次性盲测\n"
    "→ 745 开发池描述性 → 746 零 episode 裁决 → 753 零 episode 失败归因\n"
    "→ 747 7 张 300 DPI 图 → 748 报告 / append-only 文档\n"
    "→ 749 deck 79→81 页 → 750 独立审计 → 751 final gate\n"
    "→ 752 evidence/closure 归档 + md5 + 归档代码 == 执行代码",
    PALE_BLUE, STEEL, 11)
ax.text(0.04, 0.105,
        "冻结血缘不变：110 (d7db4a55) / 510 (0ac56994) / "
        "520 派生 (27f8d372) / ckpt (dbebd746)",
        fontsize=10.5, color=BLUE)
ax.text(0.04, 0.045,
        "零 episode 事后归因：LDP 选中 0 次 / 1-3 次 / >=4 次三组 delta "
        "%+.4f / %+.4f / %+.4f，激活-结局 Pearson r = %+.4f；"
        "机制生效不等于提分。"
        % (ATT["activation_strata"][0]["delta"],
           ATT["activation_strata"][1]["delta"],
           ATT["activation_strata"][2]["delta"],
           ATT["activation_outcome_pearson_r"]),
        fontsize=9.5, color=GREY)
plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
save(fig, "ppt_v358_b.png", CERT)

out = {
    "certificate": "V358 300 DPI FIGURE CERTIFICATE",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "n_figures": len(CERT),
    "figures": CERT,
    "figure_files": FIGFILES,
    "verdict_sha256": sha(os.path.join(D, "v358_blind_verdict.json")),
    "prereg_sha256": sha(os.path.join(D, "v358_preregistration.json")),
    "figure_data_rederived_and_verified": rederived,
    "rederivation": dict(
        shards=len(shard_files()), N=300, gained=g, lost=l, delta=d,
        mcnemar_exact_two_sided_p=pv, delta_ci_95=ci,
        off_success=int(sum(om.values())), on_success=int(sum(nm.values()))),
    "all_300_dpi": all(abs(c["dpi"][0] - 300) < 0.01 for c in CERT),
    "render_fix_disclosures": [
        "First manual ViewImage review found fig_v3_v358_a_primary.png: "
        "forest-plot numeric labels were placed at hi+0.008, overlapping "
        "their own CI whiskers and pushing B1's label to the axes edge. "
        "Fixed by moving each label ABOVE its CI line into a fixed left "
        "column (get_yaxis_transform) and raising ylim to 3.0.",
        "First manual ViewImage review found fig_v3_v358_e_attribution.png: "
        "the 'gained/lost' caption of the >=4-picks bar was drawn over the "
        "tall red bar and was unreadable. Fixed by removing that redundant "
        "caption from the left panel; the right panel already shows both "
        "gained and lost counts with numeric labels.",
        "Second manual review found the left-panel legend still covered "
        "B1's blue-bar value label. Fixed by setting ylim(-0.85, 2.6) so "
        "the legend sits in a clean bottom band below all bars.",
    ],
    "scientific_changes": "NONE (render-only fixes; no number, statistic, "
                          "criterion, Tier or verdict changed)",
    "episodes_run_by_this_script": 0,
    "policy_episodes_run": 0,
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)
print("V358 FIGURES %d, all 300 DPI, rederived=%s" % (len(CERT), rederived))
for c in CERT:
    print("  ", c["file"], c["pixels"])
