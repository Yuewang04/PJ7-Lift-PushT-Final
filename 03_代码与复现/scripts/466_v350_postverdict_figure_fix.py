#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.50 POST-VERDICT rendering-only figure fix. ZERO episodes.

After the ONE pre-registered blind verdict had already been computed and
written, a manual visual review of ppt_v350b.png found a LAYOUT defect:
the original ppt_page() rhythm (y -= 0.055*nlines + 0.055) placed the 6th
line (the continuity honest-boundary sentence) at y = 0.055, i.e. RED text
drawn on the RED footer band -> invisible.

FIX (rendering only, in 460_v350_figure.py):
  start y = 0.68, decrement 0.048*nlines + 0.035, and ASSERT every line
  stays strictly above y = 0.075 so an honest disclaimer can never again
  be hidden by the footer. All four figures were regenerated at 300 DPI.

WHAT THIS DOES NOT DO
  - does NOT re-run, top up, reseed or re-score the unique blind test;
  - does NOT change the verdict, meta-analysis, C1-C5, Tier, p, CI, Delta,
    preregistration, prediction, seed pools, constants or any raw shard;
  - does NOT change any number in any figure, only text visibility/layout.

An all-green audit is NOT an effect improvement.
"""
import datetime
import hashlib
import io
import json
import os
import zipfile

from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
OUT = os.path.join(P, "v350_postverdict_figure_fix.json")
REPORT = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")

sha = lambda b: hashlib.sha256(b).hexdigest()
VPC = os.path.join(P, "v350_verdict.json")
assert os.path.isfile(VPC), "unique blind verdict must already exist"
V = json.load(open(VPC, encoding="utf-8"))
verdict_sha = sha(open(VPC, "rb").read())

FIGS = ["fig_v3_v350_tca.png", "fig_v3_v350_meta.png",
        "ppt_v350a.png", "ppt_v350b.png"]
figinfo = {}
for f in FIGS:
    path = os.path.join(RDIR, f)
    b = open(path, "rb").read()
    im = Image.open(io.BytesIO(b))
    dpi = float(im.info.get("dpi", (0, 0))[0])
    assert abs(dpi - 300.0) < 0.5, (f, dpi)
    assert im.size[0] >= 2000, (f, im.size)
    figinfo[f] = dict(sha256=sha(b), size=list(im.size),
                      dpi=round(dpi, 3), bytes=len(b))

# the fixed figure script must contain the guard, proving archived == executed
figsrc = open(os.path.join(ROOT, "scripts", "460_v350_figure.py"),
              "rb").read()
assert b"would collide with footer" in figsrc
assert b"y = 0.68" in figsrc

doc = dict(
    certificate="V350 POST-VERDICT RENDERING-ONLY FIGURE FIX",
    version="v3.50",
    script="scripts/466_v350_postverdict_figure_fix.py",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    episodes_run=0,
    episodes_run_by_this_script=0,
    timing="AFTER the unique pre-registered blind verdict was computed; "
           "disclosed before final audit/archive",
    defect=(
        "Manual visual review: in ppt_v350b.png the 6th line (continuity "
        "honest-boundary sentence) was red text placed at y=0.055, on top "
        "of the red footer band, and was therefore invisible."),
    fix=(
        "460_v350_figure.py ppt_page(): y starts 0.68, decrement changed "
        "to 0.048*nlines+0.035, plus an explicit assert that every line "
        "stays above y=0.075. All four figures regenerated at 300 DPI."),
    verdict_unchanged=dict(
        sha256=verdict_sha,
        delta=V["primary"]["delta"],
        p=V["primary"]["mcnemar_exact_two_sided_p"],
        c1_c5=V["criteria"]["n_pass"],
        tier=V["criteria"]["tier"],
        read_only_here=True,
        note="sha256 recorded so any later modification is detectable"),
    figures=figinfo,
    unchanged=[
        "unique blind test (no rerun, no top-up, no reseeding)",
        "v350_verdict.json / v350_meta_final.json (read-only)",
        "C1-C5, Tier rule, alpha, statistics",
        "preregistration, prediction, meta rule, seed pools, constants",
        "40 raw shard files (read-only)",
        "all numeric values shown in the figures",
    ],
    honest_boundary=(
        "A visible disclaimer is a disclosure improvement, NOT an effect "
        "improvement. This round is TIER-3 NEGATIVE with a statistically "
        "significant WORSENING. p<0.05 with Delta<0 is significant HARM, "
        "never an improvement. An all-green audit and archive md5 "
        "consistency are NOT effect improvements."),
)
json.dump(doc, open(OUT, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, sort_keys=True)

# Append-only honest note in the report (no numbers changed).
note = (
    "\n### 10.49.6 图版修订披露（渲染层，非结果层）\n\n"
    "唯一盲测裁决已冻结并写入后，人工复核 `ppt_v350b.png` 发现一处**版式缺陷**："
    "`ppt_page()` 的原行距把第 6 行「连续性改善 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升」"
    "压到 y=0.055 的红色页脚上，红字红底导致该诚实边界不可见。修复仅调整 "
    "`460_v350_figure.py` 的行距并加入「不得与页脚重叠」断言，四张图重新以 "
    "300 DPI 生成；**未重跑盲测、未改裁决 / 元分析 / 判据 / Tier / 任何数字 / "
    "任何 raw shard**。该披露见 `06_pusht/v350_postverdict_figure_fix.json`。"
    "可见性修复不是效果提升；本轮仍是统计显著的变差。\n")
note_pre = (
    "\n### 10.49.7 预裁决代码修复披露（纯结构性）\n\n"
    "在 16 个唯一盲测 shard 已落盘、但**任何裁决 / 元分析 / 描述性汇总都尚未计算或读取**"
    "之前，复核发现 8 处从未执行过的交付脚本存在纯结构性缺陷：冻结标志的嵌套键读取"
    "（4 处 `KeyError`）、`CONTRIBUTION.md` / `SUBMISSION_CHECKLIST.md` 路径、"
    "哈希清单的列表-字典类型保护、幂等归档补丁与日志截断。已在 "
    "`06_pusht/v350_preverdict_fix_incident.json` 中于裁决之前披露并逐文件记录 "
    "修复前后 sha256。修复**未改**判据、统计量、seed 池、冻结常数、Tier 规则、"
    "预注册、预测、`454_pusht_tca.py` 及 40 个 raw shard；未补 seed、未重跑盲测。"
    "修复可执行脚本不等于效果提升；本轮仍是统计显著的变差。\n")

t = open(REPORT, encoding="utf-8").read()
add = ""
if "### 10.49.6 图版修订披露" not in t:
    add += note
if "### 10.49.7 预裁决代码修复披露" not in t:
    add += note_pre
if add:
    open(REPORT, "w", encoding="utf-8", newline="\n").write(
        t.rstrip("\n") + "\n" + add)
    report_action = "appended"
else:
    report_action = "already"
doc["report_note"] = report_action
doc["discloses_preverdict_incident_in_report"] = True
json.dump(doc, open(OUT, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, sort_keys=True)

print("=== V350 POST-VERDICT FIGURE FIX (rendering only) ===")
print("verdict sha", verdict_sha[:16], "| delta",
      V["primary"]["delta"], "|", V["criteria"]["tier"])
print("4 figures 300 DPI regenerated and verified")
print("report note", report_action, "| episodes_run 0")
print("->", OUT)
