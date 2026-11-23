# -*- coding: utf-8 -*-
"""生成 PJ7 交付看板信息图：老师布置了什么 / 完成了什么 / 诚信边界。

用法：python 03_代码与复现/scripts_v4xx/make_delivery_dashboard.py
输出：assets/delivery_dashboard.png

图中所有数字与 README / 00_任务完成度总览.md / verify_task_completion.py 同源；
本脚本只做可视化，不改任何成绩口径。
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

# 中文字体：优先思源黑体 / 微软雅黑，保证 PDF 与 GitHub 都能正确显示
plt.rcParams["font.sans-serif"] = ["Noto Sans SC", "Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

BG    = "#F4F7FB"
NAVY  = "#1F3A5F"
INK   = "#1F2937"
MUTED = "#5B6B80"
GREEN = "#1A7F37"
AMBER = "#B45309"
RED   = "#B91C1C"
BLUE  = "#2563EB"
WHITE = "#FFFFFF"
LINE  = "#D8E0EC"

fig = plt.figure(figsize=(16, 11), dpi=180, facecolor=BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")


def box(x, y, w, h, fc, ec="none", r=0.012, lw=0.8):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0,rounding_size={r}",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=1))


def txt(x, y, s, sz=12, c=INK, w="normal", ha="left", va="center", z=3):
    ax.text(x, y, s, fontsize=sz, color=c, fontweight=w,
            ha=ha, va=va, zorder=z, transform=ax.transAxes)


def segments(x, y, w, h, parts):
    """按 [(占比, 颜色), ...] 画分段进度条。"""
    cur = x
    for frac, color in parts:
        if frac <= 0:
            continue
        ax.add_patch(Rectangle((cur, y), w * frac, h,
                               facecolor=color, edgecolor="none", zorder=3))
        cur += w * frac


# ---------- 标题带 ----------
box(0.02, 0.930, 0.96, 0.065, NAVY, ec=NAVY, r=0.010)
txt(0.035, 0.963, "PJ7 · 机器人模仿学习：Lift 与推 T", 22, WHITE, "bold")
txt(0.035, 0.941, "老师布置了什么 · 我们完成了什么 · 哪些诚实标注", 11, "#BFD3F0")
txt(0.965, 0.962, "交付看板  2026-11-24", 12, "#BFD3F0", ha="right")

# ---------- 顶部 5 个大数字 ----------
stats = [
    ("20", "老师布置项数", NAVY),
    ("18", "已完成", GREEN),
    ("2", "待本人填（人事）", AMBER),
    ("22", "权威数字核验通过", BLUE),
    ("4", "TEST 盲测次数", MUTED),
]
for i, (num, lab, col) in enumerate(stats):
    x = 0.02 + i * 0.196
    box(x, 0.790, 0.181, 0.125, WHITE, ec=LINE)
    txt(x + 0.0905, 0.874, num, 30, col, "bold", ha="center")
    txt(x + 0.0905, 0.813, lab, 10.5, MUTED, ha="center")

# ---------- 主区块：老师布置来源 → 完成情况 ----------
box(0.02, 0.300, 0.58, 0.470, WHITE, ec=LINE)
txt(0.042, 0.741, "老师布置来源 → 完成情况", 15, NAVY, "bold")
txt(0.042, 0.710, "逐条对应 README 的 T01–T20 编号；绿色=完成，黄色=待本人填", 9.5, MUTED)
rows = [
    ("第 11 页 · PJ7 任务本体", 7, 7, 0, "7 全部完成", GREEN),
    ("第 12 页 · 统一作业要求", 4, 4, 0, "4 全部完成", GREEN),
    ("第 13 页 · 提交材料",     5, 3, 2, "3 完成 · 2 人事待填", AMBER),
    ("老师鼓励 · 拓展实验",     4, 4, 0, "4 均出结果", GREEN),
]
ys = [0.655, 0.560, 0.465, 0.370]
for (name, total, done, pending, status, col), yy in zip(rows, ys):
    txt(0.045, yy + 0.014, name, 11.5, INK, "bold")
    txt(0.578, yy + 0.014, f"{total} 项 · {status}", 10.5, col, "bold", ha="right")
    parts = [(done / total, GREEN)]
    if pending:
        parts.append((pending / total, "#F0B429"))
    segments(0.045, yy - 0.020, 0.533, 0.015, parts)

# ---------- 右下：核心成绩 2×2 ----------
box(0.620, 0.550, 0.360, 0.220, WHITE, ec=LINE)
txt(0.635, 0.751, "核心成绩（权威口径）", 14, NAVY, "bold")
cards = [
    (0.630, 0.647, "必做 · Lift",   "20/20",   "100% 满分",        GREEN),
    (0.806, 0.647, "选做 · PushT",  "19/20",   "95% 达标",         BLUE),
    (0.630, 0.563, "形状迁移",      "268/270", "99.3% 单 ckpt",    GREEN),
    (0.806, 0.563, "双臂接力",      "58/60",   "96.7% · 新带28/30", AMBER),
]
for x, y, title, num, sub, col in cards:
    box(x, y, 0.166, 0.072, "#F8FAFD", ec=LINE, r=0.008)
    txt(x + 0.008, y + 0.058, title, 9.5, MUTED, "bold")
    txt(x + 0.008, y + 0.031, num, 17, col, "bold")
    txt(x + 0.008, y + 0.009, sub, 8.3, MUTED)

# ---------- 右中：种子对齐三档 ----------
box(0.620, 0.300, 0.360, 0.235, WHITE, ec=LINE)
txt(0.635, 0.516, "种子对齐 · 三档如实披露", 13.5, NAVY, "bold")
seed_lines = [
    ("① 严格对齐", "同 seed + 同初态：cube vs rect、PushT 三带、双臂新旧带、位姿锁定带", GREEN),
    ("② 号同态不同", "cube vs cylinder：构造消耗随机数不同，独立样本 p=1.0", AMBER),
    ("③ 不可跨带", "TEST 账本 4 次；11000/12000/14000/17000 各组不合并", RED),
]
for i, (tag, desc, col) in enumerate(seed_lines):
    yy = 0.470 - i * 0.063
    txt(0.635, yy, tag, 10.5, col, "bold")
    txt(0.635, yy - 0.027, desc, 8.6, INK)

# ---------- 底部：诚信清单 ----------
box(0.02, 0.060, 0.96, 0.220, WHITE, ec=LINE)
txt(0.040, 0.253, "诚信清单 · 哪些能直接引用 / 哪些必须带前缀 / 哪些已撤回", 14, NAVY, "bold")
box(0.60, 0.238, 0.375, 0.036, GREEN, ec=GREEN, r=0.006)
txt(0.787, 0.256, "本轮新突破  同色干扰 0/60 → 58/60（v486 视觉消歧）",
    10, WHITE, "bold", ha="center")

box(0.040, 0.080, 0.445, 0.150, "#FDECEC", ec="#E8AAAA", r=0.008, lw=0.6)
txt(0.056, 0.212, "已撤回 · 禁止作为成绩引用", 11, RED, "bold")
for i, s in enumerate([
    "双臂 10/10 —— 人工挑种子，全带复跑仅 2/30",
    "PushT 488/500 —— 两个不同策略被错误相加",
    "旧双环境 17/20 Tier1 —— 环境口径不符",
]):
    txt(0.056, 0.182 - i * 0.032, "• " + s, 9.5, INK)

box(0.505, 0.080, 0.455, 0.150, "#FEF3E2", ec="#E8C48A", r=0.008, lw=0.6)
txt(0.521, 0.212, "黄色 · 引用必须带前缀", 11, AMBER, "bold")
for i, s in enumerate([
    "268/270 须按形状标口径（rect 是权重+补丁）",
    "双臂 30/30 仅该带上限，泛化用新带 28/30",
    "PushT 196/200 是附加泛化，非 TEST 主成绩",
]):
    txt(0.521, 0.182 - i * 0.032, "• " + s, 9.5, INK)

# ---------- 页脚 ----------
txt(0.5, 0.028,
    "成绩口径零改动 · 全部证据可点开 · CI 每次 push 自动核验 20 项任务 + 25 个权威数字",
    10, MUTED, ha="center")

out = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "assets", "delivery_dashboard.png")
fig.savefig(out, dpi=180, facecolor=BG)
print("saved:", out)
