#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Append an honest zero-episode disclosure of the 273 timestamp-instrument fix.

No JSON, seed, criterion, verdict, pre-registration or historical number touched.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "05_report", "PJ7_FINAL_REPORT_v321.md")

ANCHOR = ("  新的统一累计序号，避免把不同性质的偏离合并计次造成不实表述。")

NOTE = """
- **审计工具的时间戳精度修正（零 episode，判据语义未变，如实披露）**：
  `273` 初版把 `logs/v338_blind_start.txt` 中 `date -Is` 的秒级文本
  （`2026-11-08T17:13:50+08:00`，解析为 `.000`）直接当作盲测 START 时刻；
  而该标记文件真实创建于 `17:13:50.558`，最后一份上游证书
  `v338_stage2_gate.json` 写于 `17:13:50.537`（`run_v338_blind.sh` 在写
  START 之前又做了一次 Stage-2 复核），DEV 选臂与选臂文件写于
  `17:13:50.429`。纳秒级 mtime 复核显示 **11 份生产者证书全部严格早于
  START 标记 0.021–0.129 秒**，不存在「证书晚于盲测」的真实时序偏离；
  初版审计相对被截断到秒的文本产生了假阳性告警。现修正为按 START 文件的
  真实创建时刻（mtime）比较，**判据语义未变**（仍要求严格早于，且新增
  「文本与文件时刻一致在 1 秒内」「证书不得落在 START 前 0.01 秒内」两条
  更严检查），没有放宽任何一条门槛。此修正只改审计工具的时间基准，
  **不触碰预注册、C1–C5、seed、4 份盲测 JSON、裁决、Tier 或任何历史数字**；
  盲测仍只测一次。"""


def main():
    t = open(P, encoding="utf-8").read()
    assert t.count(ANCHOR) == 1, "anchor count %d" % t.count(ANCHOR)
    assert "审计工具的时间戳精度修正" not in t, "note already appended"
    open(P, "w", encoding="utf-8").write(
        t.replace(ANCHOR, ANCHOR + NOTE, 1))
    print("report chars", len(open(P, encoding="utf-8").read()))
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
