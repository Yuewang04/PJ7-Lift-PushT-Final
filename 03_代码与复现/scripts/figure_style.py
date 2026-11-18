"""PJ7 v3.8 统一图表设计系统（只影响视觉，不改动任何结果数字）。

设计目标：替换 v3.7 之前的 matplotlib 默认皮肤（彩虹配色、深灰粗网格、
斜排小字、标题里塞技术注释），并作为所有 fig_v3_*.png 的唯一视觉来源。

用法:
    import figure_style as FS
    FS.apply_rc()               # 脚本开头调一次
    FS.style_axes(ax)           # 可选：单轴微调
    FS.save(fig, out)           # 统一 300 DPI / 白底 / 留白
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import rcParams

# ---- 语义色板（与 PPT header #1E4FA8 一致） ----
C = dict(
    ink="#1A2230",       # 主文字
    sub="#6B7688",       # 次要文字 / 刻度
    grid="#E9EDF3",      # 网格
    border="#D8DEE8",    # 轴线
    blue="#1E4FA8",      # 主方法
    blue2="#4C7FD0",     # 主方法浅
    blue3="#9DBBEA",     # 主方法更浅
    teal="#2E7D5B",      # 可部署 / 正面
    teal2="#69B394",
    amber="#E08A3C",     # 警示 / 参考线
    red="#C0392B",       # 门槛 / 负面
    slate="#8A97A8",     # 基线
    dark="#3A4657",      # oracle / 上界
    band="#F4F7FB",      # 浅底
    light="#DCE6F4",
)

# 顺序色阶：基线 → 递进改进 → 最佳 → 上界，避免无语义的彩虹色
SEQ = [C["slate"], C["blue3"], C["blue2"], C["blue"],
       C["teal"], C["teal2"], C["dark"]]

DPI = 300


def apply_rc():
    """一次性设置全局 rcParams；所有绘图脚本在 import 后调用。"""
    rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10.5,
        "text.color": C["ink"],
        "axes.labelcolor": C["ink"],
        "axes.edgecolor": C["border"],
        "axes.linewidth": 0.9,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlepad": 13,
        "axes.labelsize": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.prop_cycle": plt.cycler(
            color=[C["blue"], C["teal"], C["amber"], C["red"],
                   C["blue3"], C["dark"], C["slate"]]),
        "grid.color": C["grid"],
        "grid.linewidth": 0.9,
        "grid.alpha": 1.0,
        "xtick.color": C["sub"],
        "ytick.color": C["sub"],
        "xtick.labelsize": 9.5,
        "ytick.labelsize": 9.5,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "xtick.minor.size": 0,
        "ytick.minor.size": 0,
        "legend.frameon": False,
        "legend.fontsize": 9.5,
        "legend.handlelength": 1.8,
        "legend.borderpad": 0.4,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "savefig.dpi": DPI,
        "lines.linewidth": 2.0,
        "lines.markersize": 6.5,
        "errorbar.capsize": 3.0,
    })


def style_axes(ax, ygrid=True, xgrid=False):
    """统一去掉边框、只留浅色 y 网格。"""
    ax.set_facecolor("white")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(C["border"])
        ax.spines[side].set_linewidth(0.9)
    ax.set_axisbelow(True)
    ax.grid(axis="y" if ygrid else "none", color=C["grid"],
            linewidth=0.9, alpha=1.0)
    if xgrid:
        ax.grid(axis="x", color=C["grid"], linewidth=0.7, alpha=0.8)
    ax.tick_params(axis="both", colors=C["sub"], labelsize=9.5, length=0)


def headline(ax, main, sub=""):
    """左对齐主标题 + 一行灰色副标题，把技术口径从标题里移出来。"""
    ax.set_title(main, loc="left", fontsize=13, fontweight="bold",
                 color=C["ink"], pad=15)
    if sub:
        ax.text(0.0, 1.005, sub, transform=ax.transAxes,
                fontsize=9.5, color=C["sub"], ha="left", va="bottom")


def bar_value_labels(ax, bars, values, fmt="{:.2f}", dy=0.012, size=9.5):
    """柱顶数值，统一深色，不压误差棒。"""
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, v + dy, fmt.format(v),
                ha="center", va="bottom", fontsize=size,
                color=C["ink"], fontweight="bold")


def refline(ax, y, text, color=None, ls="--", lw=1.4, x=0.995):
    """参考线 + 右端 inline 标签（替代会压数据的图例）。"""
    color = color or C["red"]
    ax.axhline(y, color=color, ls=ls, lw=lw, zorder=0)
    ax.text(x, y + 0.012, text, transform=ax.get_yaxis_transform(),
            ha="right", va="bottom", fontsize=9, color=color,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.5))


def save(fig, out, pad=0.14):
    """统一输出：300 DPI、白底、适度留白，之后关闭 figure。"""
    fig.savefig(out, dpi=DPI, facecolor="white",
                bbox_inches="tight", pad_inches=pad)
    plt.close(fig)


def eyebrow(fig, text, y=0.975):
    """顶部小标签，建立统一的版式层级。"""
    fig.text(0.012, y, text, fontsize=8.5, color=C["sub"],
             ha="left", va="top", fontweight="bold",
             bbox=dict(facecolor="white", edgecolor="none", pad=0))
