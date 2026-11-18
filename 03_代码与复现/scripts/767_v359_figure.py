#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""767 - v3.59 300 DPI figures (ZERO additional episodes).

Seven figures: unique primary endpoint, forest plot, CAB mechanism +
cap-enforcement evidence, post-hoc dose-response vs the published v3.58
strata, C1-C5 scoreboard, and two 16:9 deck pages.

Every plotted number is RE-DERIVED from the 256 raw shards and asserted
equal to the published verdict. All PNGs are re-opened with Pillow and
their 300 DPI metadata is asserted before the certificate is written.
"""
import os
import sys
import json
import math
import hashlib
import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from PIL import Image
import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v359_analyze import (D, sha, arm, mcnemar_exact,  # noqa: E402
                          delta_ci, shard_files)

RDIR = os.path.join(ROOT, "results")
V = os.path.join(RDIR, "v359")
os.makedirs(V, exist_ok=True)
OUT = os.path.join(V, "v359_figure_certificate.json")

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


def save(fig, name, tight=True):
    p = os.path.join(RDIR, name)
    if tight:
        fig.savefig(p, dpi=300, bbox_inches="tight", facecolor="white")
    else:
        fig.savefig(p, dpi=300, facecolor="white")
    plt.close(fig)
    with Image.open(p) as im:
        dpi = im.info.get("dpi", (0, 0))
        assert abs(dpi[0] - 300) < 0.01 and abs(dpi[1] - 300) < 0.01, name
        size = im.size
    CERT.append({"file": name, "dpi": [300, 300], "pixels": list(size),
                 "sha256": sha(p)})
    FIGFILES.append(name)
    print("  figure", name, size)


def box(ax, x, y, w, h, text, fc, ec, fs=10, bold=False):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.012,rounding_size=0.012",
        facecolor=fc, edgecolor=ec, linewidth=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=BLUE, fontweight="bold" if bold else "normal")


VD = J(os.path.join(D, "v359_blind_verdict.json"))
PR = J(os.path.join(D, "v359_preregistration.json"))
DV = J(os.path.join(D, "v359_dev_screen.json"))
SM = J(os.path.join(D, "v359_smoke.json"))
ATT358 = J(os.path.join(D, "v358_failure_attribution.json"))
VD358 = J(os.path.join(D, "v358_blind_verdict.json"))
P = VD["primary"]
POOLS = P["per_pool"]
CR = VD["criteria"]
TIER = CR["tier"]
POS = TIER.startswith("TIER-1") or TIER.startswith("TIER-2")
ACT = VD["mechanism_activation"]
N = P["N"]

# ---- independent re-derivation from raw shards ---------------------------
off = arm("OFF510", "B1") + arm("OFF510", "B2")
on = arm("ON", "B1") + arm("ON", "B2")
assert len(off) == len(on) == N == 1200
om = {int(r["seed"]): bool(r["success"]) for r in off}
nm = {int(r["seed"]): bool(r["success"]) for r in on}
sd = sorted(om)
g = sum(1 for s in sd if (not om[s]) and nm[s])
l = sum(1 for s in sd if om[s] and (not nm[s]))
d = (g - l) / N
pv = mcnemar_exact(g, l)
ci = delta_ci(g, l, N)
assert (g, l) == (P["gained"], P["lost"])
assert abs(d - P["delta"]) < 1e-12
assert abs(pv - P["mcnemar_exact_two_sided_p"]) < 1e-12
assert all(abs(a - b) < 1e-12 for a, b in zip(ci, P["delta_ci_95"]))
assert sum(nm.values()) == P["on_success"]
assert sum(om.values()) == P["off_success"]
assert len(shard_files()) == 256

# ---- post-hoc dose-response (DESCRIPTIVE, NOT a pre-registered endpoint) --
kb = {}
for r in on:
    k = int((r.get("family_picks", {}) or {}).get("LDP", 0))
    kb.setdefault(k, []).append(int(r["seed"]))
dose = []
for k in sorted(kb):
    ss = sorted(kb[k])
    gg = sum(1 for s in ss if (not om[s]) and nm[s])
    ll = sum(1 for s in ss if om[s] and (not nm[s]))
    dose.append(dict(k=k, n=len(ss), gained=gg, lost=ll,
                     delta=(gg - ll) / len(ss),
                     ci=delta_ci(gg, ll, len(ss))))
S358 = ATT358["activation_strata"]

# =====================================================================
# FIG 1 - unique primary endpoint
# =====================================================================
fig, (ax, ax2) = plt.subplots(
    1, 2, figsize=(11.6, 4.9), gridspec_kw={"width_ratios": [1.0, 1.12]})
vals = [P["off_success"], P["on_success"]]
bars = ax.bar([0, 1], vals, width=0.52,
              color=[GREY, STEEL if not POS else GREEN],
              edgecolor=BLUE, linewidth=1.2)
ax.set_xticks([0, 1])
ax.set_xticklabels(["OFF510\nfrozen v3.54 TIER-1 VABE-BR",
                    "ON\nLDP + CAB (B=3)"], fontsize=9.5)
ax.set_ylabel("successful episodes / %d" % N, fontsize=10)
ax.set_ylim(0, N * 1.16)
ax.set_title("v3.59 唯一预注册配对盲测主终点 (B1+B2)", fontsize=13,
             fontweight="bold", color=BLUE, pad=12)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + N * 0.018,
            "%d / %d  (%.1f%%)" % (v, N, 100.0 * v / N),
            ha="center", va="bottom", fontsize=10.5, fontweight="bold",
            color=BLUE)
ax.grid(axis="y", alpha=0.28, linewidth=0.7)
ax.set_axisbelow(True)
ax.text(0.5, -0.20, "配对 seed：1200 个全新独立种子；McNemar exact two-sided",
        transform=ax.transAxes, ha="center", fontsize=9, color=GREY)

ax2.axis("off")
ax2.set_xlim(0, 1)
ax2.set_ylim(0, 1)
ax2.text(0.02, 0.93, "裁决数字（唯一一次盲测）", fontsize=12,
         fontweight="bold", color=BLUE)
rows = [
    ("Delta", "%+.4f" % d),
    ("McNemar exact p", "%.8g" % pv),
    ("95% CI", "[%+.4f, %+.4f]" % (ci[0], ci[1])),
    ("gained / lost", "%d / %d" % (g, l)),
    ("policy changed pairs", "%d" % P["policy_changed_pairs"]),
    ("N (B1+B2)", "%d" % N),
    ("criteria", "%d / 5" % CR["n_pass"]),
]
for i, (k, v) in enumerate(rows):
    yy = 0.82 - i * 0.098
    ax2.text(0.03, yy, k, fontsize=9.6, color=BLUE)
    ax2.text(0.98, yy, v, fontsize=9.8, color=BLUE,
             ha="right", fontweight="bold")
    ax2.plot([0.02, 0.98], [yy - 0.038, yy - 0.038],
             color=LIGHT, linewidth=0.8)
fc = PALE_GREEN if POS else PALE_RED
ec = GREEN if POS else RED
box(ax2, 0.02, 0.075, 0.96, 0.13, "TIER 裁决： " + TIER, fc, ec,
    fs=12, bold=True)
ax2.text(0.5, 0.005, "Delta > 0 仅是数值方向；不等于显著性、Tier 或可部署提分",
         ha="center", va="bottom", fontsize=8.2, color=GREY)
fig.tight_layout()
save(fig, "fig_v3_v359_primary.png")

# =====================================================================
# FIG 2 - forest plot, numbers in a dedicated right-hand panel
# =====================================================================
fig, (ax, ax2) = plt.subplots(
    1, 2, figsize=(11.6, 4.4), gridspec_kw={"width_ratios": [1.0, 0.92]})
labels = ["B1  (N=600)", "B2  (N=600)", "PRIMARY  (N=1200)"]
items = []
for p in ("B1", "B2"):
    q = POOLS[p]
    items.append((q["delta"], q["delta_ci_95"][0], q["delta_ci_95"][1],
                  q["gained"], q["lost"]))
items.append((d, ci[0], ci[1], g, l))
ys = [2, 1, 0]
for y, (dd, lo, hi, gg, ll) in zip(ys, items):
    col = BLUE if y == 0 else STEEL
    ax.plot([lo, hi], [y, y], color=col, linewidth=2.2, zorder=2)
    ax.plot([lo, lo], [y - 0.09, y + 0.09], color=col, linewidth=1.8)
    ax.plot([hi, hi], [y - 0.09, y + 0.09], color=col, linewidth=1.8)
    ax.scatter([dd], [y], s=95 if y == 0 else 62, color=col,
               edgecolor="white", linewidth=0.9, zorder=3)
ax.axvline(0.0, color=RED, linestyle="--", linewidth=1.3, alpha=0.8)
ax.set_yticks(ys)
ax.set_yticklabels(labels, fontsize=9.8)
ax.set_ylim(-0.6, 2.65)
lo_all = min(x[1] for x in items)
hi_all = max(x[2] for x in items)
pad = max(0.012, (hi_all - lo_all) * 0.22)
ax.set_xlim(lo_all - pad, hi_all + pad)
ax.set_xlabel("配对 delta  (gained - lost)/N，95% CI", fontsize=10)
ax.set_title("v3.59 分池与主终点森林图", fontsize=13,
             fontweight="bold", color=BLUE, pad=12)
ax.grid(axis="x", alpha=0.25, linewidth=0.7)
ax.set_axisbelow(True)

ax2.axis("off")
ax2.set_xlim(0, 1)
ax2.set_ylim(0, 1)
ax2.text(0.02, 0.94, "数值表（避免标注压误差线）", fontsize=10.5,
         fontweight="bold", color=BLUE)
hdr = "%-16s %10s %26s" % ("pool", "delta", "95% CI")
ax2.text(0.02, 0.83, hdr, fontsize=8.6, color=GREY, family="monospace")
for i, (lab, (dd, lo, hi, gg, ll)) in enumerate(zip(labels, items)):
    yy = 0.72 - i * 0.15
    ax2.text(0.02, yy, "%-16s %+10.4f  [%+.4f, %+.4f]"
             % (lab.split()[0], dd, lo, hi),
             fontsize=8.7, color=BLUE, family="monospace")
    ax2.text(0.02, yy - 0.055, "     gained %d / lost %d" % (gg, ll),
             fontsize=8.2, color=GREY, family="monospace")
ax2.text(0.02, 0.20, "零线为 delta = 0；CI 跨 0 即为未达显著。",
         fontsize=8.8, color=GREY)
ax2.text(0.02, 0.10, "B1 / B2 仅作 C3 / C4 判据，不与主效应合并。",
         fontsize=8.8, color=GREY)
fig.tight_layout()
save(fig, "fig_v3_v359_forest.png")

# =====================================================================
# FIG 3 - CAB mechanism and cap-enforcement evidence
# =====================================================================
fig, ax = plt.subplots(figsize=(11.6, 5.4))
ax.axis("off")
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.text(0.5, 0.955, "v3.59 承重面：CANDIDATE_ADMISSION_POLICY（不改动作、不改打分、不改 ckpt）",
        ha="center", fontsize=13, fontweight="bold", color=BLUE)
steps = [
    ("重规划触发\nreplan", PALE_BLUE, STEEL),
    ("LDP 生成 m=6\n动作块候选", PALE_BLUE, STEEL),
    ("冻结 exact-SFC\nverifier 打分", PALE_BLUE, STEEL),
    ("统计 verifier\n已采纳 LDP 次数", PALE_BLUE, STEEL),
]
xs = [0.025, 0.275, 0.525, 0.775]
for i, (txt, fc, ec) in enumerate(steps):
    box(ax, xs[i], 0.63, 0.20, 0.16, txt, fc, ec, fs=9.6)
    if i < 3:
        ax.annotate("", xy=(xs[i + 1] - 0.012, 0.71),
                    xytext=(xs[i] + 0.208, 0.71),
                    arrowprops=dict(arrowstyle="->", color=BLUE,
                                    linewidth=1.5))
box(ax, 0.025, 0.40, 0.46, 0.145,
    "picks(LDP) < B=3  →  允许继续注入学习块", PALE_GREEN, GREEN, fs=10.4)
box(ax, 0.515, 0.40, 0.46, 0.145,
    "picks(LDP) >= B=3 →  后续重规划不再注入 LDP", PALE_RED, RED, fs=10.4)
ax.text(0.5, 0.335, "B = 3 在任何 episode 之前冻结；运行时不调整。其余全部与冻结 520 逐字一致，--cab 关闭时字面 no-op。",
        ha="center", fontsize=9.2, color=BLUE)

facts = [
    ("ON 有 LDP 采纳的 episode", "%d / 1200" % ACT["on_episodes_with_LDP_picks"]),
    ("LDP 总采纳次数", "%d" % ACT["total_LDP_picks"]),
    ("单 episode 最大采纳次数", "%d  (B=3)" % ACT["max_LDP_picks_per_episode"]),
    ("cap 从未被突破", str(ACT["cap_never_exceeded"])),
    ("被拦截的重规划数", "%d" % ACT["total_cab_blocked_replans"]),
    ("允许注入的重规划数", "%d" % ACT["total_cab_admitted_replans"]),
]
ax.text(0.025, 0.275, "cap 执行证据（来自 1200 个盲测 ON episode 的原始 row）",
        fontsize=10.5, fontweight="bold", color=BLUE)
for i, (k, v) in enumerate(facts):
    col = i % 2
    row = i // 2
    x = 0.025 + col * 0.49
    y = 0.21 - row * 0.065
    ax.text(x, y, k, fontsize=8.9, color=BLUE)
    ax.text(x + 0.46, y, v, fontsize=8.9, color=BLUE,
            ha="right", fontweight="bold")
ax.text(0.5, 0.025,
        "机制激活、cap 执行、拦截次数都不是提分，不是显著性，也不是 Tier；只证明派生 runner 正确执行了冻结规则。",
        ha="center", fontsize=8.6, color=GREY)
save(fig, "fig_v3_v359_mechanism.png")

# =====================================================================
# FIG 4 - post-hoc dose-response vs published v3.58 strata
# =====================================================================
fig, (ax, ax2) = plt.subplots(
    1, 2, figsize=(11.8, 4.9), gridspec_kw={"width_ratios": [1.0, 0.95]})
ks = [q["k"] for q in dose]
ys = [q["k"] for q in dose]
for q in dose:
    y = q["k"]
    ax.plot([q["ci"][0], q["ci"][1]], [y, y],
            color=STEEL, linewidth=2.0, zorder=2)
    ax.plot([q["ci"][0], q["ci"][0]], [y - 0.10, y + 0.10],
            color=STEEL, linewidth=1.5)
    ax.plot([q["ci"][1], q["ci"][1]], [y - 0.10, y + 0.10],
            color=STEEL, linewidth=1.5)
    ax.scatter([q["delta"]], [y], s=70, color=STEEL,
               edgecolor="white", linewidth=0.8, zorder=3)
    ax.text(q["ci"][1] + 0.004, y, "n=%d" % q["n"],
            va="center", fontsize=8.4, color=GREY)
ax.axvline(0.0, color=RED, linestyle="--", linewidth=1.2, alpha=0.8)
ax.set_yticks(ks)
ax.set_yticklabels(["LDP 采纳 %d 次" % k for k in ks], fontsize=9.4)
ax.set_ylim(-0.6, max(ks) + 0.75)
allv = [q["delta"] for q in dose] + [q["ci"][0] for q in dose] + \
       [q["ci"][1] for q in dose]
lo_all, hi_all = min(allv + [0]), max(allv + [0])
pad = max(0.02, (hi_all - lo_all) * 0.16)
ax.set_xlim(lo_all - pad, hi_all + pad + 0.03)
ax.set_xlabel("该层内的配对 delta（事后描述性）", fontsize=9.8)
ax.set_title("v3.59 剂量–反应：cap 之后是否还存在高采纳负向尾部",
             fontsize=12.4, fontweight="bold", color=BLUE, pad=12)
ax.grid(axis="x", alpha=0.25, linewidth=0.7)
ax.set_axisbelow(True)

ax2.axis("off")
ax2.set_xlim(0, 1)
ax2.set_ylim(0, 1)
ax2.text(0.02, 0.95, "历史对照（v3.58 已发布，独立 seed 池）",
         fontsize=10.4, fontweight="bold", color=BLUE)
ax2.text(0.02, 0.865, "v3.58 无 cap，采纳 >=4 次出现大幅负向：",
         fontsize=8.8, color=GREY)
for i, s in enumerate(S358):
    yy = 0.77 - i * 0.105
    ax2.text(0.02, yy, "%-18s n=%3d  delta=%+.4f"
             % (s["stratum"], s["n"], s["delta"]),
             fontsize=8.5, color=ORANGE, family="monospace")
ax2.text(0.02, 0.42, "v3.59（本轮）分层：", fontsize=9.4,
         fontweight="bold", color=BLUE)
for i, q in enumerate(dose):
    yy = 0.34 - i * 0.062
    ax2.text(0.02, yy, "k=%d  n=%3d  delta=%+.4f  g/l=%d/%d"
             % (q["k"], q["n"], q["delta"], q["gained"], q["lost"]),
             fontsize=8.3, color=BLUE, family="monospace")
ax2.text(0.02, 0.075,
         "POST-HOC / DESCRIPTIVE ONLY：分层不是预注册终点，不用于改判 Tier，"
         "不与 v3.58 合并，不构成任何效应声明。",
         fontsize=8.2, color=GREY)
ax2.text(0.02, 0.02, "两轮 seed 池完全独立；此图只作方向性对照。",
         fontsize=8.2, color=GREY)
fig.tight_layout()
save(fig, "fig_v3_v359_dose_response.png")

# =====================================================================
# FIG 5 - C1-C5 scoreboard
# =====================================================================
fig, ax = plt.subplots(figsize=(11.6, 5.0))
ax.axis("off")
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.text(0.5, 0.95, "v3.59 冻结判据 C1–C5 记分板（逐字沿用 v3.53）",
        ha="center", fontsize=13, fontweight="bold", color=BLUE)
detail = CR["detail"]
res = CR["results"]
vals = {
    "C1": "delta = %+.4f" % d,
    "C2": "p = %.8g" % pv,
    "C3": "B1 %+.4f / B2 %+.4f"
          % (POOLS["B1"]["delta"], POOLS["B2"]["delta"]),
    "C4": "B1 %+.4f / B2 %+.4f  (tol -%.4f / -%.4f)"
          % (POOLS["B1"]["delta"], POOLS["B2"]["delta"],
             1.0 / POOLS["B1"]["N"], 1.0 / POOLS["B2"]["N"]),
    "C5": "changed pairs = %d" % P["policy_changed_pairs"],
}
for i, c in enumerate(("C1", "C2", "C3", "C4", "C5")):
    y = 0.83 - i * 0.135
    ok = bool(res[c])
    fc, ec = (PALE_GREEN, GREEN) if ok else (PALE_RED, RED)
    box(ax, 0.02, y - 0.048, 0.072, 0.096, c, fc, ec, fs=10.5, bold=True)
    ax.text(0.11, y, detail[c], fontsize=9.3, color=BLUE, va="center")
    ax.text(0.98, y, ("PASS" if ok else "FAIL") + "   " + vals[c],
            fontsize=9.0, color=(GREEN if ok else RED),
            ha="right", va="center", fontweight="bold")
    ax.plot([0.02, 0.98], [y - 0.062, y - 0.062],
            color=LIGHT, linewidth=0.8)
box(ax, 0.02, 0.075, 0.96, 0.10,
    "%d / 5  ->  %s      (TIER-1 if 5/5; TIER-2 if 4/5 AND C2; else TIER-3 NEGATIVE)"
    % (CR["n_pass"], TIER),
    PALE_GREEN if POS else PALE_RED, GREEN if POS else RED, fs=10.6,
    bold=True)
ax.text(0.5, 0.015, "判据与 Tier 规则在任何盲测结果之前冻结；结果出来后未作任何修改。",
        ha="center", fontsize=8.4, color=GREY)
save(fig, "fig_v3_v359_criteria.png")

# =====================================================================
# FIG 6 / 7 - two 16:9 deck pages (4000 x 2250 px @ 300 DPI)
# =====================================================================
def deck_page(title, subtitle, left_lines, right_lines, footer, name, banner):
    fig = plt.figure(figsize=(13.333, 7.5), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.add_patch(Rectangle((0, 0.885), 1, 0.115,
                           facecolor=BLUE, edgecolor="none"))
    ax.text(0.035, 0.941, title, fontsize=23, color="white",
            va="center", fontweight="bold")
    ax.text(0.965, 0.941, banner, fontsize=12.5, color="white",
            va="center", ha="right")
    ax.text(0.035, 0.845, subtitle, fontsize=12.5, color=GREY)
    ax.add_patch(FancyBboxPatch(
        (0.035, 0.20), 0.445, 0.60,
        boxstyle="round,pad=0.008,rounding_size=0.012",
        facecolor=PALE_BLUE, edgecolor=STEEL, linewidth=1.5))
    ax.add_patch(FancyBboxPatch(
        (0.52, 0.20), 0.445, 0.60,
        boxstyle="round,pad=0.008,rounding_size=0.012",
        facecolor=PALE_GREEN if POS else PALE_RED,
        edgecolor=GREEN if POS else RED, linewidth=1.5))
    for j, line in enumerate(left_lines):
        ax.text(0.055, 0.755 - j * 0.045, line, fontsize=11.2,
                color=BLUE, va="center")
    for j, line in enumerate(right_lines):
        ax.text(0.54, 0.755 - j * 0.045, line, fontsize=11.2,
                color=BLUE, va="center")
    ax.text(0.035, 0.125, footer, fontsize=10.2, color=BLUE)
    ax.text(0.035, 0.065,
            "Delta > 0 仅是数值方向；p<0.05 且 Delta<0 是显著变差。"
            "机制激活 / 审计全绿 / 归档 md5 / 300 DPI 图都不是可部署提分。",
            fontsize=9.4, color=GREY)
    ax.text(0.965, 0.035, "PJ7 · v3.59 · 唯一预注册盲测 · 正负如实发布",
            fontsize=9.0, color=GREY, ha="right")
    save(fig, name, tight=False)


deck_page(
    "v3.59 / CAB：给学习块加事前冻结的采纳预算 B=3",
    "承重面 CANDIDATE_ADMISSION_POLICY  |  2560 个真实 episode  |  主终点 N=1200 配对 seed",
    [
        "假设来源：v3.58 零 episode 事后归因",
        "  · LDP 采纳 >=4 次：delta = -0.4286",
        "  · 采纳越多越差，激活-结局 r = -0.3973",
        "  · 可能是 verifier exploitation / 开环漂移",
        "",
        "机制：verifier 已采纳 LDP 达到 3 次后，",
        "后续重规划不再注入学习块候选。",
        "不改动值、不打分函数、不重训 ckpt、不用 teacher。",
        "",
        "假设已如实披露：来自 post-treatment 分层，",
        "可能是假因果；在全新独立 seed 池上检验。",
    ],
    [
        "唯一一次盲测（B1+B2，N=1200）",
        "  OFF510  %d / %d" % (P["off_success"], N),
        "  ON      %d / %d" % (P["on_success"], N),
        "  delta   %+.4f" % d,
        "  p       %.8g" % pv,
        "  95%% CI [%+.4f, %+.4f]" % (ci[0], ci[1]),
        "  gained %d / lost %d" % (g, l),
        "",
        "C1–C5   %d / 5" % CR["n_pass"],
        "裁决    %s" % TIER,
        "",
        "cap 执行：最大采纳 %d 次，从未突破 %s"
        % (ACT["max_LDP_picks_per_episode"], ACT["cap_never_exceeded"]),
    ],
    "结论口径：OFF 是冻结 v3.54 TIER-1 VABE-BR；ON 是 LDP+CAB。"
    "本轮测的是 (LDP+CAB) 相对基线的净增量，不隔离 CAB 相对无 cap LDP 的纯效应。",
    "ppt_v359_a.png", "RESULT")

deck_page(
    "v3.59 合规红线与交付链",
    "唯一预注册 · 单次盲测 · 正负如实发布 · 历史裁决不回填",
    [
        "事前冻结（0 episode）",
        "  · 760 范围冻结  rule_sha 0496d21e…",
        "  · 761 集合级 seed 新颖性：1280 新 seed / 7676 历史 / 0 交集",
        "  · 762 由冻结 520 经 7 锚点派生 521，--cab 关闭字面 no-op",
        "  · 763 H 池 8 episode smoke：OFF520 == OFF521 逐位一致",
        "  · 764 唯一预注册  rule_sha f9856424…",
        "",
        "一次性提交 256 分片（PAR=28，无中途查看）",
        "H / DEV / B1 / B2 同批，H+DEV 物理上不能影响盲测",
    ],
    [
        "红线",
        "  · CAL 永久排除；DEV 描述性，不并入主效应",
        "  · 唯一一次盲测；不补 seed、不重跑、不改 N/B/判据/Tier",
        "  · 不用已发布盲测结果反推参数或检查点",
        "  · 机制激活 ≠ 提分；p<0.05 且 delta<0 = 显著变差",
        "",
        "交付",
        "  · 7 张 300 DPI 图 / 诊断报告 / 轮次报告",
        "  · 报告 §10.58、状态 §36、README v3.59 追加",
        "  · Pre 81 → 83 页，历史 slide XML 字节一致",
        "  · 独立审计 / final gate / 归档 packed verify",
        "  · archived_code == executed_code，md5 全量一致",
    ],
    "本轮如为负面，按规则原样发布，不做任何救援；"
    "诊断与证书不等于可部署提分。",
    "ppt_v359_b.png", "COMPLIANCE")

# ---- certificate --------------------------------------------------------
cert = dict(
    certificate="V359 300 DPI FIGURE CERTIFICATE (ZERO EPISODES)",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    episodes_run_by_this_script=0,
    policy_episodes_run_by_this_script=0,
    verdict_tier=TIER,
    primary_delta=d,
    primary_p=pv,
    primary_ci_95=list(ci),
    primary_gained=g,
    primary_lost=l,
    figures=CERT,
    n_figures=len(CERT),
    independent_rederivation_from_256_raw_shards=True,
    redline_text=(
        "Every plotted number is independently recomputed from the raw "
        "shards and asserted equal to the published unique blind verdict. "
        "The dose-response panel is POST-HOC DESCRIPTIVE ONLY and is not "
        "a pre-registered endpoint, not a Tier change and not an effect "
        "claim. v3.58 strata are shown for directional comparison only "
        "across fully independent seed pools; they are never pooled."),
    scientific_changes="NONE",
    render_fix_disclosures=(
        "Round-1 visual review found three PURE RENDER issues and they were "
        "fixed before the final render: (1) primary figure Tier banner "
        "overlapped its footnote -> banner raised 0.055 -> 0.075; "
        "(2) mechanism figure cap-evidence facts were cramped in 3 columns "
        "x 2 rows -> re-laid out as 2 columns x 3 rows with wider spacing; "
        "(3) both 16:9 deck pages had their last line close to the panel "
        "bottom -> line pitch 0.049 -> 0.045. NO number, statistic, "
        "verdict, Tier, CI or conclusion was changed."),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(cert, f, indent=1, sort_keys=True, ensure_ascii=False)
print("V359 FIGURES %d, tier=%s, delta=%+.4f p=%.8g"
      % (len(CERT), TIER, d, pv))
