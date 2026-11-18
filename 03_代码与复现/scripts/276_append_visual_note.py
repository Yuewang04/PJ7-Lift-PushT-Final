#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Append an honest zero-episode visual-QA note to report §10.37.7.

No JSON, seed, criterion, verdict or historical number is touched.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "05_report", "PJ7_FINAL_REPORT_v321.md")

ANCHOR = ("  续跑 `270 → 271 → 272`，"
          "**没有重跑盲测、没有重跑选臂、没有重开确认集**。")

NOTE = """
- **纯视觉复核后的两处零 episode 修正，如实记录**：人工查看 300 DPI 图时发现
  `ppt_pcd.png` 的中文被 `figure_style` 的 DejaVu Sans 渲染成缺字方框，且第 ④ 条
  标签与正文有轻微重叠。改为本机已注册的全 CJK 字体 `Noto Sans CJK JP`、
  缩短标签并把正文右移后重出图，复核确认 **0 条缺字警告**、六条要点与底部结论
  均无重叠 / 截断；四面板报告图 `4867×2676`、PPT 大字图 `3283×1548`，
  均为 300 DPI 真实 PNG。这几次都只改 `270` 的可视化代码与两张 PNG，
  **没有触碰任何 JSON、seed、判据、裁决或历史数字**。"""


def main():
    t = open(P, encoding="utf-8").read()
    assert t.count(ANCHOR) == 1, "anchor count %d" % t.count(ANCHOR)
    assert "纯视觉复核后的两处" not in t, "note already appended"
    open(P, "w", encoding="utf-8").write(
        t.replace(ANCHOR, ANCHOR + NOTE, 1))
    print("report chars", len(open(P, encoding="utf-8").read()))
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
