#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""295 - v3.40 documentation / audit-constant / archive-docstring finalizer.

ZERO episodes.  Insert report 10.39, status 18, README bullet, append-only
consistency note, bump EXPECTED_SLIDES 50 -> 51 and the archive docstring.
All historical numbers, Tiers and pre-registration hashes stay untouched.
"""
import glob
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
REP = os.path.join(ROOT, "05_report/PJ7_FINAL_REPORT_v321.md")
STA = os.path.join(ROOT, "05_report/FINAL_STATUS_v321.md")
RDM = os.path.join(ROOT, "05_report/README_v3.md")
CON = os.path.join(ROOT, "05_report/CONTRIBUTION.md")
CHK = os.path.join(ROOT, "05_report/SUBMISSION_CHECKLIST.md")
AUD = os.path.join(ROOT, "scripts/118_final_audit.py")
ARCHS = [os.path.join(ROOT, "make_v321_archive.py"),
         os.path.join(ROOT, "scripts/make_v321_archive.py")]
D = json.load(open(os.path.join(ROOT, "06_pusht/v340_objective_gap_diagnosis.json"),
                   encoding="utf-8"))
T = json.load(open(os.path.join(ROOT, "06_pusht/v340_failure_topology.json"),
                   encoding="utf-8"))


def R(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    open(p, "w", encoding="utf-8").write(t)


s_dd = D["succ_drawdown_rate"]
f_dd = D["fail_drawdown_rate"]
gap = D["drawdown_rate_gap"]
s_pre = D["prefix_succ_drawdown_rate"]
f_pre = D["prefix_fail_drawdown_rate"]
rec = D["succ_recovered_after_drawdown_rate"]
med_s = D["median_max_drawdown_success"]
med_f = D["median_max_drawdown_failure"]
st = D["static_structure"]
ex = st["worked_example"]
n_ep = D["n_unique_episodes"]
n_s = D["n_success"]
n_f = D["n_failure"]
n_files = D["n_files"]

section = f"""

## 10.39 v3.40 OBJ：外部证据驱动的「规划器目标函数」假设族零 episode 反证

> **定性先行**：本节**不是第十八类机制实验**，**没有跑任何 episode**，
> 也没有新增预注册盲测。它是一次「先查外部新方法 → 提出可证伪假说 →
> 用已发布的冻结轨迹做零 episode 检验 → 得到干净反证 → 按事前规则停手」
> 的完整记录。因此本节**不改变** `45/60 = 75%`、第七组 `17/20 vs 7/20`
> （McNemar `p=0.012939`，`4/4 → Tier 1`）、教师 `18/20 = 90%`、
> v3.22–v3.39 的任何数字、判据、预注册 sha 或 Tier。

### 10.39.1 这一轮为什么不是「再插第 18 个模块」

v3.22–v3.39 共 17 类推理侧机制全部 `TIER-3`（负向或封顶）。报告 §10.36.9
在本轮存在之前就写下「瓶颈更可能在整个控制范式，而不是任何可插拔组件」；
外部独立团队 `github.com/GuanyaShi/heuristic-control` 把启发式 / CEM /
精确 replica MPC 迭代 120 次也落进同一统计带。继续在冻结 `110` 外面挂
第 18 个组件没有证据支持。本轮改为**检验承重变量本身**：候选评分
`sc = W · phi` 的**目标函数**是不是错的。这是 17 轮里唯一没有被干预过的层。

### 10.39.2 外部证据（本轮新查，逐字记录以便复核）

Yicheng Pan，2026-10-05，*Prediction, Action Ranking, and Closed-Loop
Control: A Replay-Verified Audit of Visual World Models in PushT*
（Hugging Face 数据集 `KineJIng/research-notes`）。在**固定动作库、固定
forecaster、固定 CEM 搜索参数、固定 per-decision rollout 预算**的前提下，
只把规划目标从「预测覆盖度」换成**终态位姿代价**

```
d(p_hat, th_hat) = ||p_hat - p_goal||_2 + 20 * |wrap(th_hat - th_goal)|
```

（系数单位为 pixel/radian，是固定启发式，并非由任务最优值推导；
coverage 仅作次要 tie-breaker），得到：

| 对照 | 结果 |
| --- | --- |
| 探索性（复用开发场景） | coverage-first shooting `1/8`、coverage-first CEM `1/8` → terminal-pose CEM `6/8`；配对峰覆盖度 `+0.21182`，CI `[0.12826, 0.27928]`，gained 5 / lost 0，McNemar `p=0.0625`（作者自己声明未达 0.05） |
| **冻结本地确认（50 scenes × 5 arms = 250 episodes）** | coverage-objective CEM `11/50` → terminal-pose CEM `33/50`，精确双侧 McNemar `p = 1.04904e-5`，配对峰覆盖度 `+0.18187`，CI `[0.14816, 0.21329]` |

作者给出的机理是：在接触丰富的推动里，**有用的中间动作可能暂时降低
与目标的 overlap**，所以最大化预测覆盖度会系统性地避开这些动作。
同一方向另有旁证：`arXiv:2609.33030` 用归一化终态位姿距离
`d_pose = ||p_T-p_goal||/131.3 + angdist(θ_T,θ_goal)/1.409` 作为规划查询；
`arXiv:2505.01059` 指出 PushT 的 CEM 成本应是位置 + 朝向误差之和。

**迁移风险必须同时读**：该外部控制器使用 contact-model forecaster、
每决策 192 条 20 步 rollout、执行 5 个动作、官方 `95%` 覆盖度判据；
本项目是 exact-replica 分支 rollout、16 步执行、冻结判据
`reward >= 0.90` 连续 5 步 / 300 步。成功率**不可直接比较**，外部
`11→33` 绝不是「本项目也应该提分」的承诺。

### 10.39.3 冻结 `110` 的结构性缺陷（静态可证，零 episode）

`scripts/293_v340_objective_gap.py` 只把 `scripts/110_pusht_lbx.py` 当文本读，
从 `baseline()` 逐位置解析出评分系数向量：

```
B = [0.35, 0.15, k_pose, k_rot, k_ang, 0.30, 0.80, 0.60, 0.35]
                                              ^^^^
phi[6] = -max(0.0, c_now - mn - 0.10)     # 覆盖度回撤惩罚
k_pose = 0.12 + 0.60*g,  g ∈ [0,1]
pose_err(st) = ||GOAL-c||/256 + 1.2*|wrap(GOAL_TH-th)|/pi
```

`B[6] = {st['phi6_drawdown_penalty_coefficient']:.2f}` 是**全向量最大的系数**，
专门惩罚「执行窗口内覆盖度比当前低超过 0.10」的候选。以回撤 `0.20`、
位姿改善 `0.05` 为例：回撤惩罚得分 `{ex['drawdown_penalty_score']:.3f}`，
而位姿收益在 stall 拉满时最多 `{ex['pose_gain_score_at_stall1']:.3f}`，
惩罚是收益的 `{ex['penalty_over_max_pose_gain']:.2f}` 倍；stall 低时差距更大。
更关键的是 `lb_B = {st['lb_B_first_layer_candidates_for_depth2']}`：depth-2
lookahead **只对第一层排名前 2 的候选**展开。源码注释声称 depth-2
「能表示先放弃覆盖度再恢复的两步轨迹」，但第一层的大权重回撤惩罚会先把
这类候选挤出 top-2，使其**结构上永远进不了第二层**。

> 诚实边界：`phi[2] = err_drop` 说明**终态位姿误差本来就作为 9 维特征之一
> 参与评分**，且 §10.32 JCAP 已把评测判据编译进候选可行性约束、在线
> hedge 会调制专家权重。因此本节**不声称**「位姿从未进入规划器」或
> 「目标函数从未被调过」，只声称：**覆盖度回撤惩罚这一承重系数、
> 以及「终态位姿代价为主目标」这件事，17 轮里从未被替换过**。

### 10.39.4 事前冻结的可证伪判据（读任何曲线之前）

`293` 在读取任何 `cov_curve` 之前把判据写死进证书
`06_pusht/v340_objective_gap_diagnosis.json`：

```
H_supported = (succ_dd - fail_dd >= +0.05)
          AND (succ_dd >= 0.30)
          AND (recovered_after_dd >= 0.20)
          AND (prefix_succ_dd - prefix_fail_dd >= 0)
```

`dd` = 轨迹中出现相对运行峰值下降 `>= 0.10` 的段（与 `B[6]` 触发门槛一致）。
最后一条是**长度混杂控制**：失败 episode 步数更多、天然更有机会出现回撤，
故把每条曲线截断到前 60 步后，gap 的符号不得反转。
证书同时写死：「若 `H_supported` 为 False，则发布反证结论，
**不得开启任何 v3.40 CAL / DEV / blind episode 块**」。

### 10.39.5 零 episode 实测：干净反证

数据源是**已发布、已冻结**的 `v335–v339` 各块 `OFF_110` 基线 JSON
（`{n_files}` 个文件，每个文件记 sha256，按 `(seed, 起点, 长度, 峰值)` 去重），
共 `{n_ep}` 个独立 episode（成功 `{n_s}` / 失败 `{n_f}`）。

| 事前条款 | 阈值 | 实测 | 判定 |
| --- | --- | --- | --- |
| 成功组回撤率 `succ_dd` | ≥ 0.30 | `{s_dd:.4f}` | 通过 |
| 失败组回撤率 `fail_dd` | — | `{f_dd:.4f}` | — |
| **全长 gap `succ_dd − fail_dd`** | **≥ +0.05** | **`{gap:+.4f}`** | **失败（反号）** |
| 回撤后恢复比例 | ≥ 0.20 | `{rec:.4f}` | 通过（但这是成功定义的必然结果，不构成支持证据） |
| 60 步前缀 gap 不反向 | ≥ 0 | `{s_pre - f_pre:+.4f}` | 通过 |

中位最大回撤：成功 `{med_s:.4f}`、失败 `{med_f:.4f}`。

**裁决：`HYPOTHESIS REFUTED`。** 回撤在本项目里**不是**「有用的中间动作」，
而是**失败信号**：失败轨迹 `{f_dd*100:.2f}%` 出现显著回撤，比成功轨迹的
`{s_dd*100:.2f}%` 还高 `{abs(gap)*100:.2f}` 个百分点，且回撤更深。
因此 `B[6] = 0.80` 惩罚回撤在本项目是**合理设计而非缺陷**；外部论文
`11/50 → 33/50` 赖以成立的核心机理，在 exact-replica + 16 步执行 +
`0.90×5` 冻结判据下**不迁移**。按 §10.39.4 的事前条款，
**本轮不开启 v3.40 的 480 个 episode（CAL + DEV 网格 + 唯一盲测）**，
不偷偷换成另一个故事、不放宽判据、不事后改结论。

### 10.39.6 假设族关闭声明

「**规划器目标函数（coverage → terminal pose）**」作为可插拔假设族，
在本项目**以零 episode 反证关闭**。这是与 §10.37 末尾「感知精度（角度 +
位置）作为可插拔假设族关闭」并列的一次方法论收口：两者都不是靠再跑一个
负面盲测，而是靠**模型/轨迹层面的证据在投入评测之前**把假说证伪。
本节**不上调**任何可部署效果估计，**不回捞**任何 DEV 阳性，
**不重开**任何确认集。

### 10.39.7 分层失败拓扑（探索性描述，明确不推翻反证）

`scripts/293b_v340_failure_topology.py` 在同一 `{n_ep}` 条冻结曲线上做
**事后、描述性**分层（证书 `06_pusht/v340_failure_topology.json`，
`status = EXPLORATORY_DESCRIPTIVE_ONLY`，父证书 sha256 逐字记录，
`293` 证书保持字节不变）：

| 深回撤 `>= 0.20` | 成功 | 失败 | 差 |
| --- | --- | --- | --- |
| 早期（< 60 步）出现 | `{T['success']['rate_deep_in_early']:.4f}` | `{T['failure']['rate_deep_in_early']:.4f}` | `{T['descriptive_contrast']['early_deep_rate_gap_success_minus_failure']:+.4f}` |
| **晚段（>= 60 步）出现** | `{T['success']['rate_deep_in_late']:.4f}` | **`{T['failure']['rate_deep_in_late']:.4f}`** | **`{T['descriptive_contrast']['late_deep_rate_gap_failure_minus_success']:+.4f}`** |

失败质量集中在**晚段深回撤且无法恢复**。这一点很重要：v3.37 RPR 与
v3.39 CVR 打的正是「晚段事后恢复」，两轮都是 `TIER-3 NEGATIVE (0/4)`；
现在有了独立的轨迹证据，说明**事后恢复这条路线已被两轮盲测 + 一层
拓扑诊断共同排除**。早期窗口里成功组略多的小幅回撤
（`{T['descriptive_contrast']['early_deep_rate_gap_success_minus_failure']:+.4f}`）
**只是描述性观察**，量级远小于全长反证，不得用于重开 §10.39.5 的判据、
不得包装成被救回的阳性结果、不得据此调 `B[6]`。

### 10.39.8 纪律证书（这一节本身就是交付物）

| 项 | 值 |
| --- | --- |
| 本轮新增 episode | **`0`**（`293` / `293b` / `294` 三份证书均写 `episodes_run = 0`） |
| v3.40 CAL / DEV / blind JSON | **不存在**（`297` 审计逐项检查） |
| 新 runner / 位一致证书 / 选臂 / 裁决 | **不存在**（没有机制实验，不伪造） |
| 新 seed 声明 / 预注册 sha | **不存在**（没有盲测，不需要预注册；不编造） |
| 读过的文件 | 仅 `scripts/110_pusht_lbx.py` 文本 + `v335–v339` 已发布冻结 JSON，全部记 sha256 |
| 历史数字与 Tier | **一字未改** |
| 协议偏离 | 无；本轮没有可偏离的评测协议 |

### 10.39.9 如果还要继续：下一步只有这三条有外部证据

以下**只是候选**，本轮**不执行**、**不预注册**、**不承诺提分**：

1. **DCDP（`arXiv:2603.01953`）**：在开环动作块**内部**用 history bank +
   帧差动态特征逐步修正，而不是缩短 horizon。关键证据：naive 每步完整
   重规划会把静态性能从 `88.4` 拉低到 `84.6`（动作不连续），DCDP 反而到
   `92.5`，随机扰动下 `71.9` vs `52.8`。本项目 v3.31 PPRS 只改过
   「重规划触发条件」，**从未改过 chunk 内部**。
2. **未来可行性反馈（`arXiv:2609.23439`）**：高层路径的接下来若干 subgoal
   要做 contact / motion feasibility 检查，失败的检查反馈回局部路径代价
   再重规划，执行时只提交第一个可行动作。本项目从未给候选打过
   「这一步之后还能不能继续走」的分。
3. **离散接触库 + 主导位姿误差分量选择（`arXiv:2608.18227`）**：
   face-normal 过质心的推 → 平移，offset 推 → 旋转；每步按主导误差分量选
   接触原语。v3.37 只移植了它的 retreat 相位，结果负面。

**任何一条要执行，必须是全新预注册块**：全新 seed、判据在任何曲线读取
之前冻结、DEV 永不并入主效应、唯一一次盲测、无论正负强制发布。
明确**不做**：不在本块放宽 `B[6]` 当阈值微调、不复用 v3.39 盲测 seed、
不重开任何历史裁决、不改 Tier、不把 DEV 合并进主效应。

### 10.39.10 可复现文件清单

`scripts/293_v340_objective_gap.py`（零 episode 诊断 + 事前判据）、
`scripts/293b_v340_failure_topology.py`（探索性分层）、
`scripts/294_v340_figure.py`（300 DPI 四面板图 + PPT 大字图）、
`scripts/295_v340_finalize.py`、`scripts/296_v340_archive.py`、
`scripts/297_v340_audit.py`、`scripts/298_v340_final_gate.py`；
`06_pusht/v340_objective_gap_diagnosis.json`、
`06_pusht/v340_failure_topology.json`、
`05_report/fig_v3_v340_objective.png`、`05_report/ppt_v340.png`。
两张 PNG 均为真实 `300 DPI`（`4668×2654` 与 `3246×1747`），
已人工放大复核无缺字、无重叠、无截断。

"""


def main():
    rep = R(REP)
    assert "## 10.39 v3.40 OBJ" not in rep, "report section already inserted"
    anchor = "## 11. 局限"
    assert rep.count(anchor) == 1, "report anchor count"
    W(REP, rep.replace(anchor, section.lstrip("\n") + anchor, 1))

    sta = R(STA)
    assert "## 18. v3.40" not in sta, "status section already appended"
    sta += f"""

## 18. v3.40 OBJ：外部证据驱动的假设族零 episode 反证（**没有跑 episode**）

- **一句话**：查到外部只改 CEM 目标就 `11/50→33/50`（p=1.049e-5）的前瞻证据，
  提出「冻结 110 的覆盖度回撤惩罚挡住了有用的中间动作」这一**可证伪**假说，
  用 {n_ep} 条已发布冻结轨迹做零 episode 检验，结果是**干净反证**，
  于是按事前规则**不开盲测、直接停手**。
- **结构性发现**：`B[6]=0.80` 是全向量最大系数，`lb_B=2` 使 depth-2
  只看 top-2；回撤 0.20 的惩罚是位姿改善最大收益的
  {ex['penalty_over_max_pose_gain']:.2f} 倍 —— 但这一点**不是缺陷**。
- **反证**：成功组回撤率 `{s_dd:.4f}`、失败组 `{f_dd:.4f}`，
  全长 gap `{gap:+.4f}`（事前要求 ≥ `+0.05`）；失败中位最大回撤
  `{med_f:.4f}` vs 成功 `{med_s:.4f}`。回撤是**失败信号**，
  外部机理在本项目判据下**不迁移** → **规划器-目标函数假设族关闭**。
- **纪律**：`episodes_run = 0`；没有 v3.40 CAL/DEV/blind、没有 runner、
  没有选臂、没有裁决、没有新 seed 或预注册 sha。不伪造机制实验。
- **效果没有提升**：`45/60 = 75%`、第七组 `17/20 vs 7/20`（Tier 1）、
  教师 `90%`、v3.22–v3.39 全部数字与 Tier **一字未改**。
- 状态 §0 仍然是「选做做完了，4/4 → Tier 1 达标」；本节不削弱该结论。
- 下一块（若用户选择）只有三条有外部证据：DCDP chunk 内动态修正、
  未来可行性反馈、离散接触库主导误差选择；必须全新预注册，不承诺提分。
"""
    W(STA, sta)

    rdm = R(RDM)
    assert "- v3.40 新增" not in rdm, "README bullet already appended"
    rdm += f"""
- v3.40 新增（**零 episode 反证，不是机制实验**）：调研 Pan 2026
  「只把 CEM 目标从预测覆盖度换成终态位姿代价 `||p-p_goal||+20|Δθ|`
  → 冻结确认集 `11/50→33/50`，p=1.049e-5」，结合冻结 `110` 的
  `B[6]=0.80` 回撤惩罚与 `lb_B=2`，提出可证伪假说；用 {n_ep} 条
  已发布冻结 `OFF_110` 曲线在**读取曲线前**写死判据，实测成功
  `{s_dd:.4f}` / 失败 `{f_dd:.4f}`、gap `{gap:+.4f}` → **`HYPOTHESIS REFUTED`**，
  按事前规则不开 CAL/DEV/blind，正式关闭「规划器目标函数」假设族。
  探索性分层显示失败集中在晚段深回撤（{T['failure']['rate_deep_in_late']:.4f}），
  而晚段事后恢复已被 v3.37/v3.39 两轮盲测排除。新增
  `fig_v3_v340_objective.png` / `ppt_v340.png` 两张真实 300 DPI 图。
  `episodes_run=0`；可部署 `45/60 = 75%`、教师 `90%`、全部历史数字未改。
"""
    W(RDM, rdm)

    # append-only consistency note (never rewrite the v3.13-era numbers)
    note = f"""

## 版本一致性说明（v3.40 追加，append-only）

历史交付文档中出现过的「34 页 PPT / 21 张图」属于 **v3.13 时期**口径，
按「不回填历史数字」原则**保留原文不改**。当前版本以
`v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为 **51 页**，
v3.40 新增 2 张 300 DPI PNG（`fig_v3_v340_objective.png`、`ppt_v340.png`）。
本节只做追加说明，不修改任何既有表格、数字或结论。
"""
    for p, tag in ((CON, "v3.40"), (CHK, "v3.40")):
        if os.path.isfile(p):
            t = R(p)
            if "## 版本一致性说明（v3.40 追加" not in t:
                W(p, t + note)

    at = R(AUD)
    assert at.count("EXPECTED_SLIDES = 50") == 1, "118 slide constant"
    W(AUD, at.replace("EXPECTED_SLIDES = 50",
                      "EXPECTED_SLIDES = 51", 1))

    for p in ARCHS:
        t = R(p)
        assert "50-page deck" in t and "ASR/PAM/RPR/PCD/CVR)" in t, p
        t = t.replace("50-page deck", "51-page deck")
        t = t.replace("ASR/PAM/RPR/PCD/CVR)",
                      "ASR/PAM/RPR/PCD/CVR/OBJ)")
        W(p, t)
    assert R(ARCHS[0]) == R(ARCHS[1]), "archive copies must stay identical"

    print("report 10.39 inserted | status 18 | readme bullet | "
          "consistency notes | 118 -> 51 | archive docstring -> 51/OBJ")
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
