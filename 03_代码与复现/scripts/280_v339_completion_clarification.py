#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""280 - ZERO-EPISODE delivery-narrative correction (task #125).

Facts only, read from the already frozen report / status text.  No number,
seed, criterion, verdict, Tier or JSON is changed.  The point is that the
Tier-1 completion verdict has been buried under 17 rounds of DEV-only
negative mechanism tests, so a reader (and the user) reasonably asks
"is the optional task still unfinished?".  We answer it at the TOP.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
STA = os.path.join(ROOT, "05_report", "FINAL_STATUS_v321.md")
REP = os.path.join(ROOT, "05_report", "PJ7_FINAL_REPORT_v321.md")

STA_ANCHOR = "# PJ7 v3.21 最终状态\n"
STA_NOTE = """
## 0. 一句话速答：选做做完了吗（先读这一节）

**做完了，而且按课程与事前预注册口径是「选做效果达标」。** 本组在任何确认集
episode 之前写死并冻结的四条硬准则，在第七组唯一一次预注册盲测上
**4/4 全部通过 → Tier 1**：

| 事前写死的准则 | 实测 |
| --- | --- |
| 成功率 ≥ 13/20 | `LBX_FROZEN 17/20 (85%)` |
| 严格高于同组上代 | `17/20` vs `OCVC_10_DRBH 7/20 (35%)` |
| McNemar 精确双侧 p < 0.05 | `p = 0.012939` |
| 配对 bootstrap 95% CI 下界 > 0 | `Δ = +0.3162`, CI `[+0.1389, +0.4957]` |

全新独立初态、只测一次、零挑种子、无 optional stopping、无确认集调参。

**v3.28 CPE** 的两阶段前瞻精度扩展把绝对水平估计扩到 60 seed：可部署
`45/60 = 75%`（Wilson `[0.6277, 0.8422]`，区间宽收窄 30.4%），教师特权上界
`54/60 = 90%`，该扩展块自身裁决 `PARTIAL (3/4)`。**75% 不是「选做没做完」**，
它是跨块合并的保守绝对水平估计；**85% 也不是被 75% 取代**，它是唯一确认集上
的主效应点估计。两者口径不同，从不互相覆盖、从不合并推断。

三个最容易误读的地方：

1. v3.22–v3.38 的 17 轮后续机制探索全部是 **DEV-only 过程记录**，悉数
   `TIER-3`。它们**不改变、不削弱、不重新解释**上面的 Tier 1 达标结论；
   完整保留它们是为了可信负面结果与可证伪性，不是因为主结论不成立。
   评价「是否完成」请只看本节与 §1，不要被后续负面章节的篇幅带偏。
2. 教师 `90%` 读 live 特权真值、依赖仿真状态，**不可部署**，只作上界，
   从不参与任何可部署方法比较，也不能当成「我们本该达到的分数」。
3. 外部论文常报 `≥95% 单帧最大覆盖度`；本项目主判据是
   `coverage ≥ 0.90 连续 5 步（300 步内）`。**两者不可直接比较**，
   外部数字从不作为本项目分数、也从不用于替换任何裁决。

> 因此若觉得「效果太差」，那是对标教师上界或外部 SOTA 的**主观期望差**，
> 不是课程选做未达标。若仍要冲绝对成功率，唯一有冻结数据支撑的剩余空间
> 见报告 §10.36.1（13 个可追回失败里 10 个是全局搜索局部极小）与
> §10.36.9，且必须另开全新预注册块，不得在本节调阈值或回捞。

"""

REP_ANCHOR = ("**回答「选做做完了么」必须按上一表第二行回答**，不能用第一行代替。")
REP_NOTE = ("""

> **补：为什么读完全文仍容易觉得「没做完」。** 本表之后的 §10.22 起是
> 17 轮 DEV-only 机制探索，篇幅远大于本节，且每轮都以 `TIER-3` 收尾；
> 但它们是在**已经达标之后**继续追求更高绝对成功率的探索性记录，
> 既不重开、也不削弱本节第二行的达标判定。状态文档 §0 用一张表把
> 4/4 准则、85% 与 75% 的口径差别、教师上界不可部署、以及主判据与
> 外部论文判据不可比这四点一次讲清；提交与答辩请以该节为准。
""")


def main():
    s = open(STA, encoding="utf-8").read()
    assert s.count(STA_ANCHOR) == 1, "status anchor count"
    assert "## 0. 一句话速答" not in s, "already appended to status"
    open(STA, "w", encoding="utf-8").write(
        s.replace(STA_ANCHOR, STA_ANCHOR + STA_NOTE, 1))

    r = open(REP, encoding="utf-8").read()
    assert r.count(REP_ANCHOR) == 1, "report anchor count"
    assert "补：为什么读完全文仍容易觉得" not in r, "already appended to report"
    open(REP, "w", encoding="utf-8").write(
        r.replace(REP_ANCHOR, REP_ANCHOR + REP_NOTE, 1))

    print("status chars", len(open(STA, encoding="utf-8").read()))
    print("report chars", len(open(REP, encoding="utf-8").read()))
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
