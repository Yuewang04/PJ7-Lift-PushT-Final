#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zero-episode packaging fix: collect the PCD checkpoint in the archive.

The builder's PATS had 06_pusht/*.json|csv|npz but no .pt pattern, so the
hard-required key 06_pusht/v338_pose_net.pt was never in `files` and the
archive completeness assertion correctly refused to build.  Add the ONE
exact path (NOT a *.pt wildcard: four unrelated 29 MB ACT weights exist).
Both byte-identical copies are patched together.  A short honest disclosure
is appended to report §10.37.7.  No JSON/seed/criterion/verdict is touched.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
A = os.path.join(ROOT, "make_v321_archive.py")
B = os.path.join(ROOT, "scripts", "make_v321_archive.py")
P = os.path.join(ROOT, "05_report", "PJ7_FINAL_REPORT_v321.md")

OLD = '    "06_pusht/*.json", "06_pusht/*.csv", "06_pusht/*.npz",\n'
NEW = ('    "06_pusht/*.json", "06_pusht/*.csv", "06_pusht/*.npz",\n'
       '    "06_pusht/v338_pose_net.pt",  # PCD checkpoint (exact, not *.pt)\n')

ANCHOR = "  盲测仍只测一次。"
NOTE = """
- **归档打包器漏收权重文件，零 episode 修正并如实披露**：`make_v321_archive.py`
  的 `PATS` 只收集 `06_pusht/*.json|csv|npz`，没有 `.pt`，因此硬必需键
  `06_pusht/v338_pose_net.pt`（PCD checkpoint，4.6 MB）从未进入 `files`，
  打包器的完整性断言**正确拒绝**了归档 #1，进而使 `274` 终局门槛如实报出
  4 项失败（12 个关键产物未追踪 / 未打包、deck 仍是 v3.37 的 48 页、
  v338 证据计数 0）。修正为在 `PATS` 中显式加入这一条精确路径
  （**不使用 `*.pt` 通配**，避免把 4 个各 29 MB 的 ACT 训练权重拖进交付包），
  root 与 `scripts/` 两份打包脚本同步修改并保持逐字节一致；随后按
  `273 → 118 → 归档#1 → 274 → 归档#2` 重跑。该修正只改打包清单，
  **不触碰任何 JSON、seed、判据、C1–C5、盲测结果、裁决、Tier 或历史数字**。
"""


def main():
    ta = open(A, encoding="utf-8").read()
    tb = open(B, encoding="utf-8").read()
    assert ta == tb, "archive copies differ BEFORE the fix"
    assert ta.count(OLD) == 1, "PATS anchor count %d" % ta.count(OLD)
    assert '"06_pusht/v338_pose_net.pt",  # PCD' not in ta, "already fixed"
    fixed = ta.replace(OLD, NEW, 1)
    open(A, "w", encoding="utf-8").write(fixed)
    open(B, "w", encoding="utf-8").write(fixed)
    assert open(A, encoding="utf-8").read() \
        == open(B, encoding="utf-8").read(), "copies differ AFTER fix"

    t = open(P, encoding="utf-8").read()
    assert t.count(ANCHOR) == 1, "report anchor count %d" % t.count(ANCHOR)
    assert "归档打包器漏收权重文件" not in t, "note already appended"
    open(P, "w", encoding="utf-8").write(
        t.replace(ANCHOR, ANCHOR + NOTE, 1))
    print("archive PATS fixed on both copies; report chars",
          len(open(P, encoding="utf-8").read()))
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
