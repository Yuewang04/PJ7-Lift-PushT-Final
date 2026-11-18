#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""249 - v3.37 documentation / audit-constant / archive-docstring closure.

Zero episodes.  Only appends honest disclosure and keeps every historical
number, clause, Tier and pre-registration untouched.
"""
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


def main():
    v = json.load(open(os.path.join(PDIR, "v337_rpr_verdict.json"),
                       encoding="utf-8"))
    b = v["blind"]
    pp = b["per_pool"]
    m = v["mechanism_endpoint"]
    h = m["hypothesis"]
    # Guard against documentation drifting away from the frozen certificate.
    assert b["off"] == 59 and b["rpr"] == 56
    assert b["gained"] == 10 and b["lost"] == 13 and b["net"] == -3
    assert abs(b["mcnemar_exact_two_sided"] - 0.677639) < 1e-6
    assert abs(b["stratified_paired_bootstrap"]["ci95"][0] + 0.1500) < 1e-6
    assert all(not x for x in b["clauses"].values())
    assert v["verdict"] == "TIER-3 NEGATIVE (0/4)"
    assert m["n_blind_resets"] == 52
    assert abs(h["mean_delta_max_coverage_on_gained"] - 0.1602) < 1e-6

    # ------------------------------------------------------------ report --
    rp = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
    t = T(rp)
    anchor = "\n## 11. 局限\n"
    assert t.count(anchor) == 1
    sec = """
## 10.36 v3.37 RPR：第十五类机制——承诺式物理接触配置重置（先诊断、后创新，如实负面）

### 10.36.1 先把靶子找准：60 seed 失败拓扑（零 episode，只读）

在开第 15 类机制之前，`240` 只读冻结的 `v321_holdout7_formal.json` 与
`v328_cpe_formal.json`，把可部署 `45/60 = 75%` 与教师 `54/60 = 90%`
逐 seed 对齐：

| 教师 / 学生 | 数量 | 含义 |
|---|---|---|
| 都成功 | 41 | 已有能力 |
| **教师成 / 学生败** | **13** | **理论可追回** |
| 学生成 / 教师败 | 4 | 边界转换，不可当增益 |
| 都失败 | 2 | 教师上界之外 |

13 个可追回失败里 **`10/13` 是全局搜索 / 局部极小**：
`max_coverage` 均值 `0.6765`（成功组 `0.9360`）、`n_plans 18.0`（`10.24`）、
`n_escapes 2.46`（`0.85`）、`steps 272.5`（`151.8`，几乎跑满 300 步）；
只有 3 个是「到达 0.90 但没保持住」的边界/dwell 问题。
**v3.29–v3.36 八轮机制全在打那 3 个，真正在丢分的 10 个一直没人碰。**
这是用冻结历史结果做的**事后动机分析，不是前瞻证据**，不能抬任何 Tier。

### 10.36.2 外部依据与真正正交的承重变量

`arXiv:2608.18227`（Xie, Chen & Goldberg, 2026，已在 §10.31.2 引用）的
四相状态机 `plan / approach / push / retreat` 用 **recovery push** 把物体
推离「可用接触面被挡住」的构型，200 seed 上平均覆盖度 `96.8%`；
LeRobot Diffusion Policy 只有 `87.4%`，差距正是「很接近却跨不过阈值」。
本报告 §10.31.2 当时已写下「瓶颈可能在整个控制范式，而不在任何一个可插拔组件」。

前 14 类机制分别改了候选生成、打分专家、感知、重规划、模型保真度、
静态行程尺度和候选生成记忆 —— **没有一类改过动作执行的相位结构**。
v3.37 改的正是这个：停滞时**强制提交**一段贪心 CEM 打分器永远不会选的
「先撤退、再沿偏离目标方向推过物体」动作，即控制状态机本身。

### 10.36.3 机制：有界、高位门控、可证伪

`241` 从逐字冻结的 `110_pusht_lbx.py`（sha `d7db4a55…`）做 12 处精确替换派生
`242_pusht_rpr.py`。冻结 `110` 未改。三档 `low/mid/high` 只改
偏离角 `60°/90°/120°` 与预算 `1/2/3`。

- **高位 gate**：只有 `max_coverage < 0.85` 才可能触发，**结构性不碰终止带** ——
  这是 v3.36 PAM「记忆污染 11/11 已成功 seed」的直接教训。
- **停滞判据**：只用观测到的标量 reward 曲线；峰值 `RPR_EPS=0.02` 在
  `RPR_WINDOW=55` 步内没有提升即视为停滞，`RPR_COOLDOWN=60`。
- **零训练、无特权状态、无新观测通道、reward 不作训练标签、判据不变**；
  `--rpr-mode off` 控制路径逐字不变。

**可证伪预测（事前写死）**：若剩余损失真由终止边界主导，RPR 必须无效或有害；
只有同时看到 recovered seed 的 `max_coverage` 抬升，才谈得上「逃离局部极小」。

### 10.36.4 校准期实现修正（如实披露，发生在任何 DEV/盲测之前）

第一版触发器误用了冻结 `110` 的 `stall` 计数器：`t_best` 会被每一次
`>0.01` 的渐进覆盖度改善刷新，导致 300 步卡死 episode 的 `n_escapes`
仍为 0。**`243` 在 8 个永久排除的 CAL seed 上发现三档 `n_rpr` 全为 0，
即机制是空白对照（placebo）**。随后在**零个 DEV/盲测 episode 存在时**
把触发器改为滑动峰值平台检测并重派生 runner
（`297b25a4…` → `1786195b…`），`245` 生成
`v337_calibration_deviation.json` 全文披露。

修正**只由激活计数驱动**，不由成功率驱动；预注册 `sha 627d625c…` 一字未改，
臂、gate、seed 池、C1–C5、统计口径、裁决规则全部未改；
CAL seed 永久排除，从不用于选臂。修正后 `243` 复验：
`off` 位一致 `0 mismatch / 19 字段 × 8 seed`，三档真实重置 `3 / 5 / 7` 次。

### 10.36.5 两阶段前瞻预注册与解析式种子新颖性

`244` 在**任何 v3.37 episode 之前**冻结 `v337_rpr_preregistration.json`
（内容自证 `7502aebe…`，文件 sha `627d625c…`）：
解析式重建 775 个文件里的 5825 个历史环境 seed 声明
（JSON `seed`/数组、`range(a,b)`、`--seeds`），与
168 个新 seed 交集 `[]`。CAL `62000–62007` 永久排除；
DEV `63000–63039 / 64000–64039`；盲测 `65000–65039 / 66000–66039`，只测一次。
沿用 C5 双判据 Pareto，本块事前最高裁决写死
`TIER-2 PROSPECTIVE SUPPORT (5/5)`，**永不替代第七组 Tier 1**。
`246b` Stage-2 门槛额外校验「spec mtime 早于全部 8 个 DEV 结果」，
专门规避 §10.35.10 那次时序偏离。

### 10.36.6 Stage-1 DEV 与唯一一次预注册盲测

DEV 三档配对比 OFF 的净增益分别是 **`RPR_LOW -4 / RPR_MID -18 / RPR_HIGH -22`**，
**没有任何一档不退化** → `no_nondegrading_arm=True`，DEV 硬封顶激活。
按冻结规则仍选 net 最大的 `RPR_LOW low`（不是回捞，是事前写死的规则）。
`246 DEV CHECKS 8/8`、`246b STAGE2 GATE 15/15 pass`（`blind_prior=0`）。

唯一一次盲测（`logs/v337_blind_done.txt`，`rc=0 files=4`）：

| 池 | OFF | RPR | delta |
|---|---|---|---|
| B1 | 27/40 | 31/40 | +4 |
| B2 | 32/40 | 25/40 | **−7** |
| 合并 | **59/80** | **56/80** | **−3** |

### 10.36.7 裁决与双判据

`247` 零 episode 从原始 JSON 独立复算：
`Δ=-0.0375`，gained `10` / lost `13` / net `-3`；
McNemar exact two-sided `p=0.677639`；分层配对 bootstrap
（`B=10000`, `seed=20261108`）95% CI `[-0.1500, +0.0750]`；
C1–C5 **全部 FAIL（0/5）**；`official_success` B1 `3→1 (−2)`、B2 `0→0`；
DEV 硬封顶激活。主判据**没有提升**，因此 v3.35 式「指标博弈封顶」不适用 ——
这是双判据同时为负的普通负面结果，最终
**`TIER-3 NEGATIVE (0/4)`**。

### 10.36.8 描述性机制终点：机制确实做了它设计要做的事，但触发器不够挑剔

盲测里 RPR **真实触发 52 次**（B1 25 / B2 27），且
`bit_identity=True`、`activation_is_real=True` —— 不是实现级空白对照。
10 个 gained seed 中 `8` 个是真实可达性增益（`OFF max_coverage < 0.90`）、
`2` 个是边界转换；gained seed 的 `max_coverage` 平均 **+0.1602**，
lost seed 平均 **−0.2770**。

> **可证伪假说 H-A 得到了描述性支持**：承诺式物理重置确实把卡住的轨迹
> 推出了局部极小。但它同时把本来会成功的轨迹打散（13 个 lost）。
> **问题不在机制方向，而在触发器的选择性不足** —— 只要 `max_coverage < 0.85`
> 且 55 步无改善就触发，而很多最终会成功的轨迹在早期也满足这个条件。
> 这是**事后探索性描述，未预注册，不改任何准则、数字、Tier 或裁决**。

### 10.36.9 第 16 轮该做什么，以及本轮真正的结论

15 类机制（含本轮第一次改变**控制相位结构**、且有外部 SOTA 明确依据的
RPR）全部为负或封顶；连 `arXiv:2608.18227` 的 retreat 洞见移植到冻结
`110` 上也没有带来净增益。这与 §10.31.2 的判断一致：
**瓶颈更可能在整个控制范式，而不是任何可插拔组件**。
若继续，唯一有数据支撑的下一假说是：**把重置限定在晚段停滞**
（例如 `t > 150` 且峰值长期不升，且仅对已判定为「不会自行恢复」的轨迹触发），
避免打断正在上升的轨迹；这必须是全新预注册块，不能在本块上调阈值。

> **如实发布边界 / 负面结果**：`45/60 = 75%`（Wilson `[0.6277, 0.8422]`）、
> 第七组 `17/20 vs 7/20`（McNemar `p=0.012939`，Tier 1）、教师上界
> `18/20 = 90%`、v3.28–v3.36 全部历史数字与 Tier **一字未改**；
> 本节不上调任何可部署效果估计、不回捞、不重开盲测。

### 10.36.10 可复现文件清单

`240` 失败拓扑、`241` 派生、`242` runner、`243` 位一致/激活证书、
`244` 预注册、`245` 校准偏差披露、`246` 选臂、`246b` Stage-2 门槛、
`247` 裁决、`248` 300 DPI 图；
`06_pusht/v337_*.json`、`logs/v337_*`、`scripts/run_v337_{cal,dev,blind}.sh`、
`05_report/fig_v3_v337_rpr.png` 与 `ppt_rpr.png`。
"""
    t = t.replace(anchor, "\n" + sec.strip() + "\n" + anchor, 1)
    # keep the "which sections govern" pointer current
    t = t.replace("§10.18–§10.35 为准", "§10.18–§10.36 为准")
    W(rp, t)
    print("report", len(t.encode("utf-8")), "bytes")

    # ------------------------------------------------------ FINAL_STATUS --
    sp = os.path.join(RDIR, "FINAL_STATUS_v321.md")
    s = T(sp).rstrip() + """

## 15. v3.37 RPR：第十五类机制——承诺式物理接触配置重置（负面结果）

- **先诊断再创新**：`240` 零 episode 把 60 seed 拆成
  `41 / 13 / 4 / 2`（都成 / 教师成学生败 / 学生成教师败 / 都败）。
  13 个可追回失败里 **10 个是全局搜索 / 局部极小**（`max_coverage 0.6765`、
  `n_plans 18.0`、`steps 272.5`），只有 3 个是边界/dwell ——
  v3.29–v3.36 八轮一直打错靶子。
- **承重变量首次改变控制相位结构**：受 `arXiv:2608.18227` 四相状态机
  `plan/approach/push/retreat` 启发，停滞时强制提交「撤退 + 偏离目标方向推过物体」；
  高位 gate `max_coverage < 0.85` 结构性不碰终止带（v3.36 PAM 的教训）。
- **校准期如实修正**：首版触发器不可达、机制是 placebo；
  `245` 在零个 DEV/盲测 episode 时披露并修正，预注册 sha 未改。
  复验 `off` 位一致 `0/19×8`、三档真实重置 `3/5/7`。
- DEV 净增益 `-4 / -18 / -22`，无一档不退化 → DEV 硬封顶；仍按冻结规则选 `RPR_LOW`。
  Stage-2 门槛 `15/15`（`blind_prior=0`，spec mtime 早于全部 DEV 结果）。
- **唯一一次盲测**：`OFF 59/80 → RPR 56/80`，gained 10 / lost 13 / net `-3`，
  McNemar `p=0.677639`，CI `[-0.1500, +0.0750]`，C1–C5 `0/5`，
  `official_success` B1 `3→1`。裁决 **`TIER-3 NEGATIVE (0/4)`**。
- 52 次真实重置、gained seed `max_coverage` 平均 `+0.1602`、lost 平均 `−0.2770`：
  机制方向对，但**触发器选择性不足**，打断正在上升的轨迹。
  这是事后探索性描述，不改任何 Tier。
- 可部署 `45/60 = 75%`、第七组 Tier 1、教师 `90%` 及全部历史结果**未改**。
  详见报告 §10.36。
"""
    W(sp, s)
    print("FINAL_STATUS", len(s.encode("utf-8")), "bytes")

    # ------------------------------------------------------------ README --
    rd = os.path.join(RDIR, "README_v3.md")
    r = T(rd).rstrip() + """

- v3.37 新增：**RPR 承诺式物理接触配置重置（第十五类机制）**，首次改变控制相位结构。
  `240` 零 episode 诊断先定位 `10/13` 可追回失败是全局搜索/局部极小，
  再依 `arXiv:2608.18227` 的 retreat 洞见设计机制；两阶段前瞻预注册
  （775 文件 / 5825 历史 seed，168 新 seed 交集为空）、唯一一次盲测。
  **结果如实为负**：`OFF 59/80 → RPR 56/80`，McNemar `p=0.677639`，
  C1–C5 `0/5`，裁决 `TIER-3 NEGATIVE (0/4)`。
  校准期发现首版触发器是 placebo 并**在零个 DEV/盲测 episode 时**如实修正披露。
  不改 `45/60 = 75%`、第七组 Tier 1 或任何历史数字，详见报告 §10.36。
"""
    W(rd, r)
    print("README", len(r.encode("utf-8")), "bytes")

    # ------------------------------------------------- 118 page constant --
    ap = os.path.join(SDIR, "118_final_audit.py")
    a = T(ap)
    assert a.count("EXPECTED_SLIDES = 47") == 1
    a = a.replace("EXPECTED_SLIDES = 47", "EXPECTED_SLIDES = 48", 1)
    W(ap, a)
    print("118 EXPECTED_SLIDES -> 48")

    # ------------------------------------------------ archive docstring --
    for p in (os.path.join(ROOT, "make_v321_archive.py"),
              os.path.join(SDIR, "make_v321_archive.py")):
        x = T(p)
        assert "RFC/ASR/PAM)" in x, p
        x = x.replace("RFC/ASR/PAM)", "RFC/ASR/PAM/RPR)", 1)
        assert "the 47-page deck" in x, p
        x = x.replace("the 47-page deck", "the 48-page deck", 1)
        W(p, x)
    print("archive docstring -> RPR / 48-page deck (root + scripts)")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
