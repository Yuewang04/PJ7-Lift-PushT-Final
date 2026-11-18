#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""310 - append-only disclosure of the v3.42 audit precision fix.

Zero episodes.  Idempotent: if the section already exists, it does nothing.
Never rewrites any historical number, Tier, pre-registration hash or verdict.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
REP = os.path.join(ROOT, "05_report/PJ7_FINAL_REPORT_v321.md")

NOTE = """
### 10.41.9 审计器精度修正（如实披露，append-only）

首次交付链在 `308` 报 **`V342 AUDIT 24 / 25`**，唯一失败项是
「独立重算 304 gate 数值与证书一致」。原因不是证据矛盾，而是
**舍入顺序**：`304` 证书先把失败 / 成功两组的平均尾损
各自 `round(·, 4)`（`0.0158` / `0.0134`）再相减得 `+0.0024`；
审计器首版用**未舍入**均值相减后一次 `round` 得 `+0.0025`，
差 `0.0001`，属于展示精度差异。四条判据的结论
（T2 `+0.0024 < 0.02`、T4 反号、`HYPOTHESIS REFUTED`）
**在两种口径下完全相同**。

修正方式：审计器改为**复现 `304` 的舍入顺序**，
但保持独立的代码路径与独立读取冻结曲线；修正后
`V342 AUDIT 25 / 25`。整个过程写进
`06_pusht/v342_audit.json` 的 `audit_precision_note` 字段。

明确**没有做**的事：没有改任何事前判据、阈值、证书、裁决或文档数字；
没有重跑任何 episode；没有把失败项从检查表里删掉；
没有放宽容差来「跑绿」（容差由 `< 0.0001` 收紧为 `< 1e-9`，
因为按同一口径后数值逐位相等）。`306` / `307` 刻意不幂等
（它们断言章节尚不存在），因此交付链用 `--skip-written`
**从审计阶段断点续跑**，文档没有被重写、评测没有被重开。
这与 §10.39.11 记录 v3.40 审计器自指假阳性修正的做法一致：
不假装一次跑绿，把工具缺陷和修法一并留档。

"""


def main():
    t = open(REP, encoding="utf-8").read()
    if "### 10.41.9 审计器精度修正" in t:
        print("precision note already present; nothing rewritten")
        return 0
    anchor = "## 11. 局限"
    assert t.count(anchor) == 1, "report anchor count"
    open(REP, "w", encoding="utf-8").write(
        t.replace(anchor, NOTE.lstrip("\n") + anchor, 1))
    print("appended 10.41.9 audit precision note (append-only)")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
