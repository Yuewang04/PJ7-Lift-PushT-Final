"""生成 v3.7/v3.8 推 T 诊断图（300 DPI，三面板，统一视觉系统）。

v3.7 旧版把「终止悬崖」示意直接叠在角度纠错图上，导致右下角文字互相压盖、
图例压参考线。v3.8 改为 2×2 GridSpec：主图横跨两列，两个纠错面板各占一格，
所有注释都有独立空间，不再使用叠加坐标系。

只读取已落盘 JSON，不跑任何实验、不改任何结果数字。
"""
import os
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import figure_style as FS

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
FS.apply_rc()
C = FS.C


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def main():
    d = J("pusht_v37_diagnostics.json")
    pose = J("visual_pose_cal.json")
    conds = [c for c in d["conditions"] if c.get("status") == "OK"]
    labels = [c["label"].replace("RHC_", "RHC\n").replace("ACT_", "ACT\n")
              for c in conds]
    vals = [float(c["mean_max_coverage"]) for c in conds]
    raw = float(pose["raw_angle_offset_rad"]["median_abs"])
    fixed = float(pose["after_minus_pi2"]["median_abs"])

    fig = plt.figure(figsize=(14.2, 9.4), dpi=FS.DPI, facecolor="white")
    gs = fig.add_gridspec(
        2, 2, height_ratios=[1.16, 1.0],
        hspace=0.52, wspace=0.26,
        left=0.072, right=0.982, top=0.875, bottom=0.105)
    ax = fig.add_subplot(gs[0, :])
    ax2 = fig.add_subplot(gs[1, 0])
    ax3 = fig.add_subplot(gs[1, 1])

    # ---------- 主图：10 组配置的可解性上限 ----------
    deploy = ["GEOM" in c["label"] or "EGO" in c["label"] for c in conds]
    colors = [C["teal"] if dep else C["blue2"] for dep in deploy]
    colors[int(max(range(len(vals)), key=vals.__getitem__))] = C["blue"]
    bars = ax.bar(range(len(vals)), vals, color=colors, width=0.66, zorder=2)
    FS.bar_value_labels(ax, bars, vals, fmt="{:.3f}", dy=0.016, size=9.5)
    FS.refline(ax, 0.855, "primary-metric floor 0.855  (reward ≥ 0.90 × 5 steps)",
               color=C["red"], ls="--", lw=1.5)
    FS.refline(ax, max(vals), f"observed ceiling {max(vals):.3f}",
               color=C["amber"], ls=":", lw=1.5, x=0.995)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=0, ha="center", fontsize=9.5)
    ax.set_ylim(0, 1.02)
    ax.set_ylabel("Mean max coverage", labelpad=9)
    FS.headline(ax,
                "Six controller / representation families all hit the same wall",
                "TRAIN seeds 5000–5009 only  ·  teal = deployable (RGB + agent_pos only)"
                "  ·  no test-set numbers in this round")
    FS.style_axes(ax)

    # ---------- 纠错一：视觉位姿 π/2 偏置 ----------
    b2 = ax2.bar([0, 1], [raw, fixed], color=[C["slate"], C["teal"]],
                 width=0.5, zorder=2)
    ax2.set_yscale("log")
    ax2.set_ylim(1e-3, 6.0)
    ax2.set_xlim(-0.62, 1.62)
    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(["v3.6 claim\n(raw)", "after −π/2\nbias fix"], fontsize=10)
    ax2.set_ylabel("Median |angle error|  (rad, log)")
    for b, v in zip(b2, [raw, fixed]):
        ax2.text(b.get_x() + b.get_width() / 2, v * 1.22, f"{v:.4f}",
                 ha="center", va="bottom", fontsize=11,
                 fontweight="bold", color=C["ink"])
    FS.headline(ax2, "Correction #1 · perception was observable",
                "220 standard resets  ·  π/2 coordinate bias removed → 27× smaller")
    ax2.text(0.98, 0.06, "−π/2", transform=ax2.transAxes,
             ha="right", va="bottom", fontsize=11, fontweight="bold",
             color=C["red"])
    FS.style_axes(ax2)

    # ---------- 纠错二：终止悬崖 ----------
    ax3.set_xlim(0, 1.06)
    ax3.set_ylim(0, 1)
    ax3.axis("off")
    ax3.text(0, 0.98, "Correction #2 · the termination cliff",
             fontsize=13, fontweight="bold", color=C["ink"], va="top")
    ax3.text(0, 0.905, "reward = clip(coverage / 0.95, 0, 1)",
             fontsize=9, color=C["sub"], va="top")
    ax3.text(0, 0.862, "terminated = (coverage > 0.95)",
             fontsize=9, color=C["sub"], va="top")

    y0, h = 0.625, 0.175
    ax3.add_patch(Rectangle((0, y0), 0.855, h, facecolor=C["light"],
                            edgecolor="none"))
    ax3.add_patch(Rectangle((0.855, y0), 0.095, h, facecolor=C["teal2"],
                            edgecolor="none"))
    ax3.add_patch(Rectangle((0.95, y0), 0.10, h, facecolor=C["red"],
                            edgecolor="none"))
    # 窄带只有 0.095 宽，文字一律放到带外，用刻度与引线说明，避免挤压
    for xv, s in [(0.0, "0"), (0.855, "0.855"), (0.95, "0.95"),
                  (1.05, "coverage")]:
        ax3.plot([xv, xv], [y0 - 0.018, y0], color=C["sub"], lw=0.9)
        ax3.text(xv, y0 - 0.055, s, ha="center", va="top",
                 fontsize=9, color=C["sub"])
    # 不再往色带上方放任何标签：那里是两行源码副标题的空间；
    # 「保持 5 步」的信息由下方 notes 第一条承载，避免任何压盖。

    notes = [
        "Main metric requires HOLDING coverage in the narrow band for 5 steps.",
        "Push too accurately → episode ends after ONE step → main metric fails.",
        "v3.6 seed 10017: reward 0.8677 → 1.0, max_hold = 1, is_success = True.",
        "Finding the artifact does NOT relax the pre-registered rule.",
    ]
    for i, s in enumerate(notes):
        ax3.text(0, 0.40 - i * 0.095, "•  " + s, fontsize=9.5,
                 color=C["ink"] if i < 3 else C["red"], va="top")

    # 只保留顶部一行 eyebrow：居中大标题会与左对齐的面板标题抢同一块空间
    fig.text(0.012, 0.968, "PJ7 · v3.7 DIAGNOSTICS", fontsize=9,
             color=C["blue"], fontweight="bold", va="top")
    fig.text(0.982, 0.968,
             "metric correction  /  falsified solvability ceiling",
             fontsize=9, color=C["sub"], ha="right", va="top")

    out = os.path.join(RDIR, "fig_v3_pusht_v37.png")
    FS.save(fig, out, pad=0.12)
    print("[v37/v38 fig] wrote", out, "size", os.path.getsize(out), flush=True)


if __name__ == "__main__":
    main()
