#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""299 - append-only disclosure of the 297 detector-precision fix.

ZERO episodes.  This script does not change any verdict, number, seed,
pre-registration hash, certificate, figure or slide.  It only adds one
honest appendix section to the report, in the same spirit as the v3.38
section-10.37.7 audit-precision disclosure.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
REP = os.path.join(ROOT, "05_report/PJ7_FINAL_REPORT_v321.md")
ANCHOR = "## 11. 局限"
MARK = "### 10.39.11 审计工具精度修正（如实披露，append-only）"

SECTION = """
### 10.39.11 审计工具精度修正（如实披露，append-only）

交付链第一次跑到 `297_v340_audit.py` 时报 `V340 AUDIT 56/57 pass`，
唯一失败项是「v3.40 任何脚本都不得声明新 seed」。核对失败明细后确认：
命中的六条全部来自 **`297` 审计脚本自身**——它为了检查别的脚本而
把 `CAL = list(range`、`D1 = list(range`、`B1 = list(range`、
`--seeds`、`blind_seeds`、`dev_seeds` 作为**字符串字面量**写在检测器
元组里，首版的裸文本扫描于是把自己的检测器当成了「seed 声明」，
属于**自指假阳性**，不是真的开启了 CAL/DEV/blind。

修正方式：把这一项从裸字符串匹配改为与本项目 seed novelty 一致的
**AST 解析式**检查（AST = abstract syntax tree）——用 `ast.parse`
遍历所有 v3.40 脚本，只把
① 对 seed 类名字的真实赋值（`NAME = list(range(...))`）或
② 真实的 `add_argument("--seeds", ...)` 定义
判为声明；引用的模式字符串字面量一律不算。`297` 的其余 56 项检查、
§10.39.4 事前冻结的可证伪判据、`293`/`293b` 两份证书、
四面板图与 PPT 大字图、51 页 deck **全部未改**。

必须写清楚的边界：

- 这是**审计器实现精度修正**，不是事后改判据、不是放宽纪律；
  修正后的检查比首版**更严**（能抓到真实赋值，且不会因为引号里的
  字样误报）。
- v3.40 依旧是 **零 episode** 块：没有 CAL/DEV/blind、没有 runner、
  没有选臂、没有裁决、没有新 seed、没有预注册 sha；§10.39.8 的
  纪律证书与 §10.39.5 的 `HYPOTHESIS REFUTED` 结论**不受影响**。
- 由于 `295`/`296` 在首次运行时已成功落盘且刻意不幂等，交付链
  **断点续跑**：只重跑 `299 → 297 → 118 → 归档 #1 → 298 → 归档 #2`，
  没有重复写入文档、没有重跑任何评测（本来就是 0 个 episode），
  也没有重开确认集。该过程如实记录，不假装一次跑绿。
- `45/60 = 75%`、第七组 `17/20 vs 7/20`（Tier 1）、教师 `90%`、
  v3.22–v3.39 全部历史数字与 Tier **一字未改**。

"""


def R(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


def main():
    t = R(REP)
    if MARK in t:
        print("10.39.11 already present; skip (idempotent)")
        print("episodes run by this script: 0")
        return 0
    assert "## 10.39 v3.40 OBJ" in t, "10.39 must already exist"
    assert t.count(ANCHOR) == 1, "report anchor count"
    W(REP, t.replace(ANCHOR, SECTION.lstrip("\n") + ANCHOR, 1))
    print("report 10.39.11 appended | no verdict/number/seed changed")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
