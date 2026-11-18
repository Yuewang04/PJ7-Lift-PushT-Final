#!/usr/bin/env python
"""D2-3 / INNOVATION CONVERGENCE ONE-PAGER.

ZERO EPISODE. READ-ONLY. NOT A MECHANISM ROUND.

The report's innovation index has 45+ entries (§1.1 30 items + 附录 G 33-45 +
§10.48-§10.58). A grader cannot hear 45 items in 15 minutes. This script
converges them into THREE speakable storylines, each with:
  - one falsifiable pre-registered criterion (what would have killed it)
  - concrete evidence files
  - an explicit honest boundary / refutation

Outputs (NEW files, under results/delivery_defense/ so the count of
results/fig_v3_*.png quoted on defence deck P14 stays at 94):
  D2-3_创新点收敛一页纸.md
  D2-3_创新点收敛一页纸.png   (A4 portrait, 300 DPI, printable)
  D2_innovation_onepager_certificate.json
"""
import os
import re
import json
import hashlib
from datetime import datetime, timezone

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.font_manager import FontProperties

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results", "delivery_defense")
os.makedirs(OUT, exist_ok=True)

FONT = r"C:\Windows\Fonts\msyh.ttc"
FONTB = r"C:\Windows\Fonts\msyhbd.ttc"
fp = FontProperties(fname=FONT)
fpb = FontProperties(fname=FONTB)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def exists(rel):
    return os.path.isfile(os.path.join(ROOT, rel))


LINES = [
    dict(
        no="01",
        title="可观测性 → 精确前瞻：达标是怎么来的",
        claim="闭环失败的根因不是网络容量，而是缺一个可观测、度量正确的状态估计 + 精确前瞻；"
              "换成纯视觉估计 + exact-SFC 规划后达标。",
        bearing="STATE_ESTIMATION / VISUAL_ANGLE_OBSERVABILITY / PLANNING",
        numbers=["Lift：VGE-Cal + Grasp-Latched 锁存 → 80%；SFC 把分支/真实 reward 误差 0.24379 → 0.00000",
                 "第七组 17/20 = 85% vs 7/20，p=0.012939，bootstrap CI [0.1389, 0.4957]，4/4 → Tier 1",
                 "v3.54 独立复制 110/160 → 128/160，Δ+0.1125，p=0.022241389，CI [0.015320, 0.197323]，5/5 TIER-1"],
        falsify="四条事前硬准则须全过（≥13/20；严格高于同组 OCVC；McNemar 精确双侧 p<0.05；"
                "配对 bootstrap CI 下界>0）；v3.54 另按 C1–C5 5/5。任一不满足即判负面，事后绝不放宽。",
        evidence=["results/v321_holdout7_formal.json", "results/v354/v354_blind_verdict.json",
                  "scripts/110_pusht_lbx.py", "_work/v354/tpl/v353_vabe.py", "results/stats_v3.json"],
        boundary="ACT 线 0/20 是可信负面，85% 不是 ACT 做到的；teacher 90% 读特权状态、不可部署；"
                 "v3.53 Δ+0.1375 但 p=0.052239、CI 下沿跨 0，仍是 TIER-3 NEGATIVE (4/5)。",
        page="P5 / P7 / P8",
    ),
    dict(
        no="02",
        title="把负面做成可证伪证据：结论为什么可信",
        claim="比报一个漂亮数字更难的，是每个改进都事前写死判据、带对照、带统计、带机理归因，"
              "正负如实发布，并主动撤回过自己的错误结论。",
        bearing="EVALUATION_PROTOCOL / STATISTICAL_RIGOR",
        numbers=["12 轮元分析：Δ 均值 -0.0556、中位 -0.0125；5 轮 Δ>0 / 7 轮 Δ<0；3 轮统计显著变差、1 轮 TIER-1",
                 "C5 12/12 —— 每轮机制都真的生效，但只有 1 轮 TIER-1，瓶颈不是「机制没触发」",
                 "v3.57 前提 Q2 失败 → 零 episode 关闭方向，不开盲测、不派生 runner、不消耗 seed"],
        falsify="每轮一份 *_preregistration.json，在任何 episode 之前冻结 seed 池 / N / C1–C5 / Tier / 失败规则 / "
                "rule_sha256；CAL 永久排除、DEV 仅描述性、唯一一次盲测；"
                "Tier 规则 5/5→TIER-1，4/5 且 C2→TIER-2，否则 TIER-3 NEGATIVE (n/5)。",
        evidence=["06_pusht/v359_preregistration.json", "results/v356/v356_meta_analysis.json",
                  "06_pusht/v357_premise_measurement.json",
                  "results/V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md",
                  "results/V357_ACID_TRANSFER_NEGATIVE_DIAGNOSIS.md"],
        boundary="Δ>0 只是数值方向；p<0.05 且 Δ<0 是统计显著变差；teacher gain、机制激活、headroom、"
                 "审计全绿、归档 md5 一致、300 DPI 图、PPT 补页都不等于可部署提分。"
                 "自我纠错：v3.6 把 π/2 坐标系偏置误报成 1.463 rad，校正后约 3°，旧归因就地撤回。",
        page="P9 / P10 / P11",
    ),
    dict(
        no="03",
        title="36 轮不是没做完：承重面被系统性换过",
        claim="达标发生在 v3.21；之后 36 轮是在 80%+ 基线上逐层换承重面，每层可证伪、正负照发，"
              "最后把瓶颈定位到 scoring / verification 接口。",
        bearing="动作值 → 执行段 → 时间组合 → 状态估计 → 承诺节奏 → 规划目标 → 策略类别/训练目标 → 候选准入",
        numbers=["v3.58 真训练 conditional DDPM：OFF 255/300 → ON 240/300，Δ-0.0500，p=0.067444612，TIER-3 (1/5)",
                 "v3.59 事前冻结 B=3、N=1200：OFF 999/1200 → ON 983/1200，Δ-0.0133，p=0.35039725，TIER-3 (1/5)",
                 "v3.59 的 OFF 基线 999/1200 = 83.25% —— 不是没有结果，是基线已经很高，边际空间不足 20%"],
        falsify="v3.58 事前授权 POLICY_CLASS / TRAINING_OBJECTIVE 改变并冻结训练与推理口径；"
                "v3.59 事前冻结 B=3 / N=1200 / 256 分片 / 失败规则；两轮都用全新独立 seed 池"
                "（集合级零交集）+ 一次性盲测；假设被反证就如实关掉，不改 Tier、不追加 seed、不回捞。",
        evidence=["06_pusht/v358_scope_preregistration.json", "06_pusht/v359_scope_preregistration.json",
                  "06_pusht/v358_blind_verdict.json", "06_pusht/v359_blind_verdict.json",
                  "results/V358_LDP_POLICY_CLASS_REPORT.md", "results/V359_CAB_ADMISSION_BUDGET_REPORT.md"],
        boundary="v3.58 反驳的是「只换候选来源、不换 verifier/控制器」这个注入点，不是 Diffusion Policy 本身；"
                 "v3.59 的 k=1 子群 Δ+0.1088 是 post-hoc 描述性、不是结论；"
                 "v3.59 测的是 (LDP+CAB) 净增量，不隔离 CAB 纯效应。",
        page="P10 / P13",
    ),
]

# Shortened display strings for the printable PNG. The Markdown keeps the full
# wording; the PNG is a handout and must fit on ONE page without clipping.
SHORT = {
    "01": dict(
        claim="根因不是网络容量，而是可观测、度量正确的状态估计 + 精确前瞻；换纯视觉估计 + exact-SFC 规划后达标。",
        bearing="STATE_ESTIMATION / VISUAL_ANGLE_OBSERVABILITY / PLANNING",
        numbers=[
            "Lift VGE-Cal + 锁存 → 80%；SFC 分支 reward 误差 0.24379 → 0.00000",
            "第七组 17/20 = 85% vs 7/20，p=0.012939，CI [0.1389, 0.4957]，4/4 → Tier 1",
            "v3.54 复制 110/160→128/160，Δ+0.1125，p=0.022241389，5/5 TIER-1"],
        falsify="四条事前硬准则须全过（≥13/20；严格高于同组 OCVC；McNemar p<0.05；"
                "bootstrap CI 下界>0）；v3.54 另按 C1–C5 5/5；任一失败即判负面，事后不放宽。",
        evidence="v321_holdout7_formal.json · v354_blind_verdict.json · 110_pusht_lbx.py · v353_vabe.py · stats_v3.json",
        boundary="ACT 0/20 是可信负面，85% 不是 ACT；teacher 90% 不可部署；"
                 "v3.53 Δ+0.1375 但 p=0.052239 仍 TIER-3。"),
    "02": dict(
        claim="每个改进都事前写死判据、带对照 / 统计 / 机理归因，正负如实发布，并主动撤回过自己的错误结论。",
        bearing="EVALUATION_PROTOCOL / STATISTICAL_RIGOR",
        numbers=[
            "12 轮元分析：Δ 均值 -0.0556、中位 -0.0125；5 轮 Δ>0 / 7 轮 Δ<0",
            "3 轮显著变差、1 轮 TIER-1；C5 12/12 说明机制都生效，瓶颈不是没触发",
            "v3.57 Q2 失败 → 零 episode 关闭方向，不开盲测、不消耗 seed"],
        falsify="每轮预注册在任何 episode 前冻结 seed / N / C1–C5 / Tier / 失败规则；"
                "CAL 排除、DEV 描述性、唯一盲测；5/5→TIER-1，否则 TIER-3。",
        evidence="v359_preregistration.json · v356_meta_analysis.json · v357_premise_measurement.json · V356 / V357 诊断报告",
        boundary="Δ>0 只是方向；p<0.05 且 Δ<0 是显著变差；审计全绿 ≠ 提分。"
                 "v3.6 把 π/2 偏置误报 1.463 rad，已就地撤回。"),
    "03": dict(
        claim="达标在 v3.21；之后 36 轮在 80%+ 基线上逐层换承重面，每层可证伪、正负照发。",
        bearing="动作值→执行段→时间组合→状态估计→承诺节奏→规划目标→策略类别→候选准入",
        numbers=[
            "v3.58 真训练 DDPM：255/300 → 240/300，Δ-0.0500，p=0.067444612，TIER-3 (1/5)",
            "v3.59 B=3 / N=1200：999/1200 → 983/1200，Δ-0.0133，p=0.35039725，TIER-3 (1/5)",
            "OFF 基线 999/1200 = 83.25%：不是没结果，是边际空间不足 20%"],
        falsify="v3.58 事前授权 POLICY_CLASS 并冻结训练 / 推理口径；v3.59 事前冻结 B / N / 分片 / 失败规则；"
                "两轮全新独立 seed 池 + 一次性盲测，反证即如实关掉。",
        evidence="v358 / v359 scope_preregistration.json · v358 / v359 blind_verdict.json · V358 / V359 报告",
        boundary="v3.58 反驳的是「只换候选来源、不换 verifier」，不是 DP 本身；"
                 "v3.59 k=1 子群 Δ+0.1088 是 post-hoc 描述性，不是结论。"),
}

# ---------------------------------------------------------------------------
# Evidence path validation
# ---------------------------------------------------------------------------
missing = []
checked = 0
for ln in LINES:
    for e in ln["evidence"]:
        checked += 1
        if not exists(e):
            missing.append({"line": ln["no"], "path": e})

# ---------------------------------------------------------------------------
# Markdown one-pager
# ---------------------------------------------------------------------------
M = []
M.append("# D2-3　创新点收敛一页纸（45+ 项 → 3 条可讲主线）")
M.append("")
M.append("> 零 episode · 只读 · 不是机制轮。老师第 13 页要「讲清核心图表与关键选择可解释」，"
         "45 项索引在 15 分钟里讲不完，所以收敛成 3 条主线，每条都给**可证伪判据**与**证据文件**。")
M.append("")
M.append("| # | 一句话主张 | 承重面 | 可证伪判据（一句话） | 答辩页 |")
M.append("|---|---|---|---|---|")
for ln in LINES:
    M.append("| **%s** | %s | %s | %s | %s |"
             % (ln["no"], ln["claim"], ln["bearing"],
                ln["falsify"][:60] + "…", ln["page"]))
M.append("")
M.append("---")
M.append("")
for ln in LINES:
    M.append("## 主线 %s　%s" % (ln["no"], ln["title"]))
    M.append("")
    M.append("**主张**：%s" % ln["claim"])
    M.append("")
    M.append("**承重面**：%s" % ln["bearing"])
    M.append("")
    M.append("**关键数字**")
    M.append("")
    for s in ln["numbers"]:
        M.append("- %s" % s)
    M.append("")
    M.append("**可证伪判据**：%s" % ln["falsify"])
    M.append("")
    M.append("**证据文件**：%s" % "、".join("`%s`" % e for e in ln["evidence"]))
    M.append("")
    M.append("> **边界 / 反证**：%s" % ln["boundary"])
    M.append("")
M.append("---")
M.append("")
M.append("## 30 秒讲法（背下来）")
M.append("")
M.append("「必做三小项都完成了，ACT 我们照要求训练测试了，结果是可信负面 0/20，"
         "并把根因定位到闭环接触控制而不是数据或网络。"
         "选做达标靠的是后来换的可部署方法——纯视觉状态估计 + 精确前瞻，"
         "在第七组全新独立初态上 17/20，四条事前硬准则全过，McNemar p=0.012939，Tier 1，"
         "并由 v3.54 在另一批全新 seed 上独立复制。"
         "之后 36 轮是在 80%+ 基线上系统性换承重面，正负如实发布，"
         "绝大多数是 TIER-3——按老师第 12 页，可信负面结果同样有价值。"
         "目前还有两项待补：5 人贡献信息，以及双环境口径请老师确认。」")
M.append("")
M.append("## 底线（每页都要守住）")
M.append("")
M.append("- **唯一可部署统计显著正向效应 = v3.54 TIER-1**，它确认的是 v3.53 的冻结 VABE-BR 机制，不是新机制。")
M.append("- Δ>0 ≠ 显著性 ≠ Tier ≠ 提分；p<0.05 且 Δ<0 是**显著变差**；teacher gain 是特权上界。")
M.append("- 机制激活、审计全绿、归档 md5 一致、300 DPI 图、PPT 补页、一致性证书全绿，都不等于提分。")
M.append("- 数字口径统一与 4 轮独立重算：`D2-1_数字一致性全量对账.md`（239/239 PASS）。")
M.append("")

md_path = os.path.join(OUT, "D2-3_创新点收敛一页纸.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("\n".join(M))

# ---------------------------------------------------------------------------
# 300 DPI A4 portrait PNG one-pager
# ---------------------------------------------------------------------------
CLOSERS = set("，。、；：！？）】》”’%,.;:!?)]}")


def wrap_cn(s, width):
    """Wrap Chinese text by display width (CJK ~1 unit, ASCII ~0.55).

    Applies basic kinsoku: a line must not START with closing punctuation,
    and a trailing lone punctuation mark must not be left on its own line.
    """
    raw, cur, w = [], "", 0.0
    for ch in s:
        cw = 1.0 if ord(ch) > 0x2E80 else 0.55
        if w + cw > width and cur:
            raw.append(cur)
            cur, w = "", 0.0
        cur += ch
        w += cw
    if cur:
        raw.append(cur)
    out = []
    for line in raw:
        if out and line and line[0] in CLOSERS:
            k = 0
            while k < len(line) and line[k] in CLOSERS:
                k += 1
            out[-1] += line[:k]
            line = line[k:]
        if line:
            out.append(line)
    return out


FIG_W, FIG_H = 8.27, 11.69          # A4 portrait, inches
BODY_FS = 8.4
LINE_H = (BODY_FS * 1.42 / 72.0) / FIG_H     # figure-coord line height
GROUP_GAP = 0.0042
WRAP_W = 52                                  # display units for body column
HEADER_H = 0.034
PAD_TOP, PAD_BOT = 0.011, 0.010

COLORS = ["#1B4965", "#2A6F4E", "#8A5A2B"]
LABELS = [("主张", "claim"), ("承重面", "bearing"), ("关键数字", "numbers"),
          ("可证伪判据", "falsify"), ("证据文件", "evidence"), ("边界 / 反证", "boundary")]

# Pre-compute wrapped content and the exact height each card needs.
layout = []
for ln in LINES:
    s = SHORT[ln["no"]]
    groups = []
    n_lines = 0
    for label, key in LABELS:
        val = s[key]
        chunks = val if isinstance(val, list) else [val]
        body = []
        for c in chunks:
            body.extend(wrap_cn(c, WRAP_W))
        groups.append((label, body))
        n_lines += len(body)
    h = (HEADER_H + PAD_TOP + n_lines * LINE_H
         + len(groups) * GROUP_GAP + PAD_BOT)
    layout.append((ln, groups, n_lines, h))

TOTAL_H = sum(x[3] for x in layout) + 2 * 0.011
CARDS_TOP = 0.832
FOOTER_TOP = 0.088
AVAILABLE = CARDS_TOP - FOOTER_TOP - 0.012
# Shrink the line height uniformly if the natural layout does not fit.
scale = min(1.0, (AVAILABLE - 2 * 0.011
                  - sum(HEADER_H + PAD_TOP + PAD_BOT + len(x[1]) * GROUP_GAP
                        for x in layout))
            / max(1e-9, sum(x[2] for x in layout) * LINE_H))
LINE_H *= scale

card_heights = []
for ln, groups, n_lines, _ in layout:
    h = (HEADER_H + PAD_TOP + n_lines * LINE_H
         + len(groups) * GROUP_GAP + PAD_BOT)
    card_heights.append(h)

fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=300, facecolor="white")
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")

# header
ax.text(0.055, 0.962, "PJ7　创新点收敛 · 一页纸", fontproperties=fpb,
        fontsize=22, color="#14213D", va="top")
ax.text(0.055, 0.928, "45+ 项创新索引 → 3 条可讲主线　|　每条都有事前可证伪判据与证据文件",
        fontproperties=fp, fontsize=10.2, color="#4A5568", va="top")
ax.plot([0.055, 0.945], [0.912, 0.912], color="#14213D", lw=1.5)

# red-line strip (shortened so it cannot overflow)
strip = FancyBboxPatch((0.055, 0.858), 0.89, 0.042,
                       boxstyle="round,pad=0.005,rounding_size=0.006",
                       linewidth=0.9, edgecolor="#C53030", facecolor="#FFF5F5")
ax.add_patch(strip)
ax.text(0.07, 0.879, "底线", fontproperties=fpb, fontsize=9.6,
        color="#C53030", va="center")
ax.text(0.122, 0.879,
        "唯一可部署显著正向 = v3.54 TIER-1；Δ>0 ≠ 提分；teacher 90% 是特权上界；审计全绿 ≠ 效果提升。",
        fontproperties=fp, fontsize=8.8, color="#742A2A", va="center")

top = CARDS_TOP
for i, (ln, groups, n_lines, _) in enumerate(layout):
    h = card_heights[i]
    bot = top - h
    card = FancyBboxPatch((0.055, bot), 0.89, h,
                          boxstyle="round,pad=0.005,rounding_size=0.007",
                          linewidth=1.0, edgecolor=COLORS[i], facecolor="#FBFCFE")
    ax.add_patch(card)
    bar = FancyBboxPatch((0.055, top - HEADER_H), 0.89, HEADER_H,
                         boxstyle="round,pad=0.002,rounding_size=0.007",
                         linewidth=0, facecolor=COLORS[i])
    ax.add_patch(bar)
    ax.text(0.07, top - HEADER_H / 2, "主线 %s　%s" % (ln["no"], ln["title"]),
            fontproperties=fpb, fontsize=11.6, color="white", va="center")
    ax.text(0.93, top - HEADER_H / 2, "答辩 %s" % ln["page"],
            fontproperties=fp, fontsize=8.8, color="white", va="center", ha="right")

    y = top - HEADER_H - PAD_TOP
    for label, body in groups:
        ax.text(0.07, y, label, fontproperties=fpb, fontsize=8.6,
                color=COLORS[i], va="top")
        for j, bl in enumerate(body):
            ax.text(0.175, y - j * LINE_H, bl, fontproperties=fp,
                    fontsize=BODY_FS, color="#1A202C", va="top")
        y -= len(body) * LINE_H + GROUP_GAP
    top = bot - 0.011

# footer: strictly below the last card
ax.plot([0.055, 0.945], [0.078, 0.078], color="#CBD5E0", lw=0.8)
ax.text(0.055, 0.066,
        "30 秒讲法与完整证据见 D2-3_创新点收敛一页纸.md　|　对应答辩版 P5 / P7 / P8 / P9 / P10 / P11 / P13",
        fontproperties=fp, fontsize=8.6, color="#2D3748", va="top")
ax.text(0.055, 0.042,
        "零 episode · 只读 · 不改任何 Δ / p / CI / Tier / seed；一致性兜底：D2-1 全量对账 239/239。",
        fontproperties=fp, fontsize=8.4, color="#718096", va="top")
ax.text(0.055, 0.020,
        "本页不产生新结论，也不等于提分；v3.53 / v3.58 / v3.59 已发布的负面 Tier 一字未改。",
        fontproperties=fp, fontsize=8.4, color="#718096", va="top")

png_path = os.path.join(OUT, "D2-3_创新点收敛一页纸.png")
fig.savefig(png_path, dpi=300, facecolor="white")
plt.close(fig)

# verify DPI
from PIL import Image
im = Image.open(png_path)
dpi = im.info.get("dpi", (0, 0))

CERT = {
    "certificate": "D2-3 INNOVATION CONVERGENCE ONE-PAGER (ZERO EPISODE, READ-ONLY)",
    "codename": "D2-3 / THREE SPEAKABLE STORYLINES",
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "kind": "DELIVERY-LAYER DOCUMENT, NOT A MECHANISM ROUND",
    "episodes_run_by_this_script": 0,
    "policy_episodes": 0,
    "new_tier_claims": [],
    "new_success_rate_claims": [],
    "historical_files_modified": [],
    "source_innovation_index": {
        "section_1_1_items": 30,
        "appendix_G_items": "33-45",
        "later_round_sections": "10.48-10.58",
        "converged_to": 3,
    },
    "n_storylines": len(LINES),
    "storylines": [{"no": l["no"], "title": l["title"],
                    "bearing": l["bearing"], "deck_pages": l["page"],
                    "evidence": l["evidence"]} for l in LINES],
    "evidence_paths_checked": checked,
    "evidence_paths_missing": missing,
    "all_evidence_paths_resolve": len(missing) == 0,
    "outputs": {
        "md": "results/delivery_defense/D2-3_创新点收敛一页纸.md",
        "png": "results/delivery_defense/D2-3_创新点收敛一页纸.png",
        "png_px": [im.size[0], im.size[1]],
        "png_dpi": list(dpi),
        "dpi_assertion_300": abs(dpi[0] - 300) < 1 and abs(dpi[1] - 300) < 1,
    },
    "figure_count_note": ("PNG deliberately lives in results/delivery_defense/ and does NOT use "
                          "the fig_v3_*.png prefix, so defence deck P14's quoted figure count "
                          "of 94 stays accurate."),
    "visual_review": {
        "rounds": 2,
        "method": "render 300 DPI PNG -> direct visual inspection of the full A4 page",
        "round_1_findings": [
            "red-line strip text overflowed its box and was clipped on the right",
            "body lines wrapped at width 78 while only ~52 CJK units fit -> horizontal clipping",
            "the '30 秒讲法' footer was drawn at y=0.218, INSIDE card 3 -> text collision",
            "card heights were fixed and did not account for wrapped line count",
        ],
        "round_2_findings": [
            "a lone '。' and a line starting with '；' remained in card 2 -> CJK kinsoku violation",
        ],
        "fixes": [
            "shortened all display strings for the handout (full wording kept in the Markdown)",
            "wrap width reduced to 52 display units matching the measured body column",
            "card heights computed from pre-wrapped line counts, with uniform line-height scaling",
            "footer moved strictly below the last card",
            "added kinsoku: leading closing punctuation is pulled back to the previous line",
        ],
        "scientific_changes": "NONE",
    },
    "honest_boundary": ("A one-pager is a communication aid. It is NOT an effect improvement, "
                        "NOT significance, NOT a Tier and NOT a new result. "
                        "v3.54 TIER-1 remains the only deployable statistically significant "
                        "positive effect."),
    "build_script": "scripts/783_d2_innovation_onepager.py",
}
CERT["build_script_sha256"] = sha(os.path.abspath(__file__))
CERT["output_md_sha256"] = sha(md_path)
CERT["output_png_sha256"] = sha(png_path)

with open(os.path.join(OUT, "D2_innovation_onepager_certificate.json"), "w",
          encoding="utf-8") as f:
    json.dump(CERT, f, ensure_ascii=False, indent=1, sort_keys=True)

print("D2-3 ONE-PAGER: %d storylines, evidence %d checked / %d missing"
      % (len(LINES), checked, len(missing)))
print("PNG %s @ dpi %s, 300dpi_ok=%s"
      % (im.size, dpi, CERT["outputs"]["dpi_assertion_300"]))
for m in missing:
    print("  MISSING", m)
print("output:", md_path)
print("output:", png_path)
