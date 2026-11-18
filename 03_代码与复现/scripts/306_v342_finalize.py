#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""306 - v3.41 / v3.42 documentation finalizer.  ZERO episodes.

Inserts report 10.40 (chunk-internal family CLOSED + descriptive time-scale
diagnosis) and 10.41 (the NEW GitHub-sourced re-anchoring paradigm, its
novelty certificate, pre-frozen gate, clean refutation and transfer
mechanism), appends status 19, README bullets, append-only consistency
notes, and bumps EXPECTED_SLIDES 51 -> 53 and the archive docstring.

All historical numbers, Tiers and pre-registration hashes stay untouched.
This script is deliberately NOT idempotent (it asserts sections absent), so
a resumed delivery chain must skip it rather than re-run it.
"""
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
PDIR = os.path.join(ROOT, "06_pusht")

O = json.load(open(os.path.join(PDIR, "v341_orthogonality_certificate.json"),
                   encoding="utf-8"))
C = json.load(open(os.path.join(PDIR, "v341_chunk_gap_diagnosis.json"),
                   encoding="utf-8"))
S = json.load(open(os.path.join(PDIR, "v341_scale_mismatch.json"),
                   encoding="utf-8"))
N = json.load(open(os.path.join(PDIR, "v342_horizon_novelty_certificate.json"),
                   encoding="utf-8"))
G = json.load(open(os.path.join(PDIR, "v342_reanchor_gate.json"),
                   encoding="utf-8"))
R = json.load(open(os.path.join(PDIR, "v342_pre_frozen_rule.json"),
                   encoding="utf-8"))
for d in (O, C, S, N, G):
    assert d["episodes_run"] == 0


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    open(p, "w", encoding="utf-8").write(t)


r = C["pre_frozen_falsification_rule"]
rc = R["constants"]
ext = N["external_evidence"]["primary"]
eb = ext["experiment_B_locked_20_seed"]
adj = N["adjudication"]
f_all, s_all = G["failure_all_blocks"], G["success_all_blocks"]

section = f"""

## 10.40 v3.41 CHUNK：「块内动态修正」假设族零 episode 反证 + 时间尺度错配元诊断

> **定性先行**：本节**没有跑任何 episode**，不是第十八类机制实验，也没有
> 新增预注册盲测。它执行的是 §10.39.9 写下的第一条候选（DCDP）——
> 先做正交性证书，再在读任何曲线之前冻结可证伪判据，最后用已发布的
> 冻结轨迹检验。**结论是干净反证**，因此按事前条款不开 CAL / DEV / blind。
> `45/60 = 75%`、第七组 `17/20 vs 7/20`（`p=0.012939`，`4/4 → Tier 1`）、
> 教师 `90%`、v3.22–v3.40 的任何数字、判据、预注册 sha 或 Tier
> **一字未改**。

### 10.40.1 外部证据与承重变量（边界逐字记录）

`arXiv:2603.01953`（DCDP，ICRA 2026）报告：开环 `88.4`、
naive 每步完整重规划 `84.6`（动作不连续反而掉点）、DCDP 块内动态修正
`92.5`；随机扰动下 `71.9` vs `52.8`。**DCDP 本身是学习式方法**
（自监督动态特征编码器 + cross-attention + 非对称 VAE），本项目
**不声称复现 DCDP**，只检验它的**承重变量**：「已提交开环动作块内部，
按实时观测逐步修正动作」。§10.39.9 已注明 v3.31 PPRS 只改过
「重规划触发条件」，从未改过 chunk 内部。

### 10.40.2 `300` AST 正交性证书（静态，零 episode）

`scripts/300_v341_orthogonality.py` 用 `ast.parse` **结构式**扫描
{O['n_scripts_scanned']} 个脚本，识别 {O['n_open_loop_chunk_runners']} 个开环块 runner、
其中 {O['n_deployable_mechanism_runners_checked']} 个属于 17 类可部署机制 ledger。
首版扫描得到 7 条原始命中（6 条 `queue[i]` 写入、1 条 `act` 改写），
**逐条保留并裁定**：`72_pusht_acg.py` 里的 `q = st.copy(); q[2] += dp`
是位姿状态的有限差分梯度，`71_pusht_sfc_bacs.py` 里的
`act = Vec2d(float(action[0]), ...)` 是 pymunk 类型转换；两者都是
v3.7 时代**离线特权教师**脚本，不是可部署机制 runner。
裁定后真实块内改写 **0**，没有靠缩小变量名集合把结果跑绿。

> 诚实边界：这是**静态结构证书**，不是对所有可能代码的形式化证明。
> v3.31 PPRS 与冻结 `110` 的 `mp` 标志确实动过 chunk，但只是
> `queue = []` **整体放弃**（重规划触发），HEDGE 也只用预测-实测误差
> 更新**专家权重**，从未改写任何已排队动作。

### 10.40.3 `301` 事前冻结的可证伪判据（读任何曲线之前）

证书 `06_pusht/v341_chunk_gap_diagnosis.json` 在读曲线前写死：

```
H_supported = (fail_actionable >= 0.40)            # T1
          AND (fail_actionable - succ >= 0.10)     # T2
          AND (succ_actionable <= 0.30)            # T3
```

`actionable` = 深回撤（≥0.20）在**单个 {r['max_chunk_steps']} 步提交块内**
完成、持续 ≥{r['min_reaction_window']} 步、且峰后前
{r['early_steps_inspected']} 步内有 ≥{r['early_consecutive_drops_min']} 次连续
下降（单步 ≥{r['single_step_drop_eps']}）。`MAX_CHUNK` 直接取冻结
`EXEC=16`，**不是调出来的**。若 False：「发布反证，
**不得开启任何 v3.41 CAL / DEV / blind episode 块**」。

### 10.40.4 零 episode 实测：干净反证

数据源是已发布冻结的 `v335–v339` 各块 `OFF_110` 基线
（{C['n_files']} 个文件、按 `(seed, 起点, 长度, 峰值)` 去重），
共 {C['n_unique_episodes']} 个独立 episode（成功 {C['n_success']} / 失败 {C['n_failure']}）。

| 事前条款 | 阈值 | 实测 | 判定 |
| --- | --- | --- | --- |
| T1 失败可修正率 | ≥ 0.40 | `{C['failure_actionable_rate']:.4f}` | **失败** |
| T2 失败 − 成功 gap | ≥ 0.10 | `{C['actionable_rate_gap']:+.4f}` | **失败（反号）** |
| T3 成功误伤率 | ≤ 0.30 | `{C['success_actionable_rate']:.4f}` | 通过（「不误伤」条款不构成支持证据） |

失败轨迹出现深回撤的比例 `{C['failure_deep_drawdown_rate']:.4f}`，
成功 `{C['success_deep_drawdown_rate']:.4f}`；但深回撤中位持续
**{C['median_deep_duration_failure']} 步**（成功 {C['median_deep_duration_success']} 步），
远长于一个 16 步块，块尺度事件占比仅
`{C['failure_chunk_scale_rate']:.4f}`。另外必须如实写：预测-执行一致性
`gain_prediction` 的 Pearson r 中位 `{C['gain_prediction_pearson_r']['median']:.4f}`
（n={C['gain_prediction_pearson_r']['n']}）——**不能**把外部的
「仿真 vs 执行分歧」故事夸大套到本项目；本诊断检验的是**块内时间尺度**，
段峰值一致性高并不覆盖它。

**裁决：`HYPOTHESIS REFUTED`。** 按 §10.40.3 的事前条款，
**不开 v3.41 的任何 episode 块**，不放宽阈值、不换成另一个故事。

### 10.40.5 `302` 时间尺度错配元诊断（探索性描述，明确不重开判据）

`scripts/302_v341_scale_mismatch.py` 在同一批冻结曲线上做
**事后、描述性**分层，证书 `status = EXPLORATORY_DESCRIPTIVE_ONLY`，
父证书 sha256 逐字记录，`301` 证书保持字节不变，
代码里 `assert diag["hypothesis_supported"] is False` 防止被拿来翻案：

| 量（中位数） | 失败 | 成功 |
| --- | --- | --- |
| 覆盖度峰值时刻 | {S['failure_peak_time_median']} 步 | {S['success_peak_time_median']} 步 |
| episode 长度 / 终止时刻 | {S['failure_episode_length_median']} 步（跑满） | {S['success_termination_time_median']} 步 |
| 最后一次 ≥0.80 | {S['failure_last_above_080_median']} 步 | — |
| 深回撤持续 | **{S['median_deep_drawdown_duration_failure']} 步** | {S['median_deep_drawdown_duration_success']} 步 |

失败峰值在 150 步之后的比例 `{S['failure_peak_after_step_150_rate']:.4f}`，
60 步之前仅 `{S['failure_peak_before_step_60_rate']:.4f}`。
`{S['median_deep_drawdown_duration_failure']} 步 = {S['deep_drawdown_duration_over_one_chunk']} × 16 步提交块`：
**造成损害的动态发生在约 6 个提交块的尺度上，而 17 类盲测机制全部
作用在块边界、单帧或 55 步晚段窗口内**。这解释了为什么连续 17 轮
推理侧叠加都没有触及失败质量。`302` 还扫了
{S['blind_verdict_files_scanned']} 份裁决文件、harvest 到
{S['paired_net_values_harvested']} 个配对 net（负 {S['nets_negative']} / 非负
{S['nets_nonnegative']}）；**这些来自异构 schema，只作背景，
绝不 pooled 成统计估计**（证书 `honesty_boundary` 逐字写明）。

### 10.40.6 假设族关闭声明与纪律证书

「**开环块内部逐步动态修正**」作为可插拔假设族，在本项目
**以零 episode 反证关闭**，与 §10.37（感知精度）、§10.39
（规划器目标函数）并列。本节不上调任何可部署效果估计、
不回捞 DEV 阳性、不重开确认集。

| 项 | 值 |
| --- | --- |
| 本轮新增 episode | **`0`**（`300` / `301` / `302` 均写 `episodes_run = 0`） |
| v3.41 CAL / DEV / blind JSON | **不存在** |
| 新 runner / 位一致证书 / 选臂 / 裁决 | **不存在**（没有机制实验，不伪造） |
| 新 seed 声明 / 预注册 sha | **不存在** |
| 历史数字与 Tier | **一字未改** |

## 10.41 v3.42 RAP：外部 GitHub 范式「固定前缀重锚」的零 episode 反证

> **定性先行**：本节同样**没有跑任何 episode**。它是本轮**新查到的
> 第四条外部证据**（对 §10.39.9 三条候选的增补，不是事后挑方向），
> 完整链路：查真实 GitHub 仓库 → 定义承重变量 → AST 新颖性证书 →
> **规则先独立落盘再读曲线** → 四条判据只过一条 → 干净反证 →
> 解释「为什么不迁移」→ 按事前条款停手。**效果没有提升**，
> 历史数字与 Tier 一字未改。

### 10.41.1 本轮新查的外部证据（逐字记录以便复核）

`github.com/hank1224/imagine-act-correct`（PushT 演示），控制器契约：

```
OBSERVE → IMAGINE → ACT → RE-ANCHOR → REPLAN
Plan H steps → execute a shorter prefix K < H → observe → re-anchor
             → discard the stale future → predict again
```

其**锁定 20 seed** 的受控实验 B（**成功判据 0.95 覆盖度**）：

| 条件 | 控制器 | 成功 | 平均最大覆盖度 | 平均终态距离 |
| --- | --- | --- | --- | --- |
| nominal 1.0× | 单次初始规划 | 0/20 | 0.1177 | 119.57 px |
| nominal 1.0× | 带反馈的 learned MPC | **14/20** | 0.9284 | 4.02 px |
| OOD 1.5× 惯量 | 单次初始规划 | 0/20 | 0.1138 | 127.12 px |
| OOD 1.5× 惯量 | 带反馈的 learned MPC | **15/20** | 0.9444 | 2.87 px |

实验 A（8 个场景）Reactive `0/8` → Full-Commit WM `4/8`、
Receding WM `4/8`，成功 episode 里 Receding 平均早 41.5 步结束。

**作者的诚实边界必须一起读**：实验 A 是「descriptive sanity check,
NOT a statistical benchmark」；`20` seed 表里的 `0/20` 行作者明确写
「small supporting baselines」「**NOT a matched fixed execute-8-vs-execute-4
comparison**」，且「because it also fails under nominal dynamics, the
single-plan outcome **CANNOT** be attributed to the inertia shift」。
外部判据 `0.95` 与本项目冻结 `0.90×5 / 300 步` 不同，
`14/20`、`15/20` **绝不是**「本项目也应该提分」的承诺。

### 10.41.2 同时记录的反证据（不挑证据）

| 来源 | 事实 | 作用 |
| --- | --- | --- |
| `arXiv:2603.01953` DCDP | naive 每步完整重规划把静态 PushT 从 `88.4` 拉到 `84.6`（动作不连续） | 缩短提交视野**不必然有益**，可能破坏时序一致性 |
| 工程博客 selective-MPPI + BC | 最高 `46/50 = 92%` | 作者说明该数来自 **aggressive protocol**（retries + 概率激活 + 逐 seed 调参），**不可比**，只作背景 |

因此 §10.41.4 的 gate 必须在**投入任何 episode 之前**判断是否存在
结构性机会，而不是先跑再看。

### 10.41.3 承重变量与 `303` 新颖性证书（如实披露历史）

**必须先说清楚**：「缩短执行长度」在本项目**不是新概念**。
`scripts/81_pusht_cap.py` / `86_pusht_bcp.py` 用过 `EXEC=24`，
`91_pusht_bcp_plus.py` 用 `EXEC=16` 并明写
「`SHORT exec=16 instead of 24` … `Falsifiable via --exec`」。
`logs/` 里没有 `--exec` 调用记录，但**没有日志不等于没试过**。
本节的窄声明只有一条：

> 在冻结 v3.21 部署契约（预测 H=16、全部 16 步提交、只在
> `queue` 空或 abort 条件触发时重规划）上，**从未**有 runner
> 「固定只提交前缀 K<16、每 K 步用最新实测强制重锚、同时保持
> H=16 候选评分窗口不变」。

`scripts/303_v342_horizon_novelty.py` 结构式扫描
{N['n_scripts_scanned']} 个脚本：14 个可部署机制 runner 的
`EXEC` 默认**全部为 16**；固定短前缀切片 **0**；
`raw_queue_clear_hits_total = {N['raw_queue_clear_hits_total']}`，
裁定为 {len(adj['initialization_clears_before_loop'])} 处**循环前初始化**
（每个 chunk runner 恰好 1 处）、
{len(adj['conditional_abort_clears_inside_loop'])} 处**循环内 IF 保护的条件 abort**、
**{len(adj['periodic_unconditional_clears_inside_loop'])} 处周期性无条件清空**。
首版证书曾报 `26` 处「无条件清空」并判定 `NOT ORTHOGONAL`；
逐条检查后确认首版把 `While` 循环误当成 IF 保护（这个 bug 反而会
**隐藏**真正的周期清空），修正为把「IF 保护」与「是否在循环内」
分开判定，26 条原始命中**一条未删**、全部留在证书的
`adjudication` 里。这是工具精度修正，不是改判据。

**与 v3.41 正交**：`301` 反证的是「改写已提交动作」，本节只改
**提交长度**，不改写任何已排队动作。

### 10.41.4 `304` 事前 gate（规则独立落盘，再读曲线）

`scripts/304_v342_reanchor_gate.py` 在读取任何曲线之前，先把规则写到
**独立文件** `06_pusht/v342_pre_frozen_rule.json`
（sha256 `{G['pre_frozen_rule']['sha256'][:16]}…`，全文记在证书里），
然后才读 {G['n_files']} 个冻结 `OFF_110` 文件、
{G['n_unique_episodes']} 个去重 episode。按冻结 `EXEC=16`
把每条覆盖度曲线切成不重叠块，量测**后半块（第 8–16 步）净损失**：

```
H_supported = (fail_bad_tail_rate >= 0.30)                       # T1
          AND (fail_mean_tail_loss - succ_mean_tail_loss >= 0.02) # T2
          AND (succ_bad_tail_rate <= 0.25)                       # T3
          AND (first-4-block gap >= 0)                          # T4 长度混杂控制
```

`K_PREFIX = 8 = H/2` 对齐外部仓库的 predict-8 / execute-4；
`BAD_TAIL = 0.05` 取 §10.39 的 `0.10` 回撤定义的一半，是结构常数、
**不是调出来的**。证书 `status = GATE_ONLY_NOT_AN_EFFECT_ESTIMATE`
并写明：冻结曲线是 `EXEC=16` 下产生的，**不能**代表 `K=8` 的轨迹；
gate 只能判断结构性机会，即便 PROCEED，唯一有效证据仍是全新的
预注册单次盲测。

### 10.41.5 零 episode 实测：四条只过一条

| 事前条款 | 阈值 | 实测 | 判定 |
| --- | --- | --- | --- |
| T1 失败块坏尾率 | ≥ 0.30 | `{f_all['bad_tail_rate']:.4f}` | **失败** |
| T2 尾损均值差（失败−成功） | ≥ 0.02 | `{G['mean_tail_loss_gap_failure_minus_success']:+.4f}` | **失败** |
| T3 成功块坏尾率 | ≤ 0.25 | `{s_all['bad_tail_rate']:.4f}` | 通过 |
| T4 前 4 块差（不反号） | ≥ 0 | `{G['first4_blocks_gap']:+.4f}` | **失败（反号）** |

失败 / 成功块的平均尾损 `{f_all['mean_tail_loss']:.4f}` /
`{s_all['mean_tail_loss']:.4f}`，差仅
`{G['mean_tail_loss_gap_failure_minus_success']:+.4f}`；把每条曲线截到
前 4 个块后差还**反号**。也就是说：**16 步块的后半段并不存在
失败独有的、系统性可挽回的覆盖度损失**，更早重锚没有结构性机会。

**裁决：`HYPOTHESIS REFUTED`。** 按 §10.41.4 的事前条款，
**不开 v3.42 的 CAL / DEV / blind episode 块**，正式关闭
「固定前缀 / 周期性重锚」假设族。

### 10.41.6 为什么不迁移（机理，不是托辞）

| | 外部仓库 | 本项目 |
| --- | --- | --- |
| 模型与现实 | 冻结世界模型 vs 执行动力学**失配**（OOD 惯量 1.5×，模型不收 OOD 指示、不在线微调） | `exact-replica` 分支 rollout，`301` 实测预测-执行一致性 r 中位 `{C['gain_prediction_pearson_r']['median']:.4f}` |
| 基线 | **单次初始规划**，全程无反馈（`0/20`，且 nominal 下也失败） | 每 16 步 queue 空就重规划，另有 `mp` 条件 abort、hedge 在线更新 |
| 重锚收益来源 | 用实测状态**丢弃过期预测**带来的新信息 | 没有可重锚的失配；每步虽读 `obs["pixels"]`，但 `queue` 非空时 `act = queue.pop(0)` 直接丢掉观测 |

`301` 的高一致性与 `304` 的近零尾损差**互相印证**：外部 `0/20→14/20`
靠的是「模型错 + 不反馈」，这两个前提在本项目都不成立；
而 DCDP 的 `88.4→84.6` 提示缩短视野反而可能破坏动作连续性。
这是**外部证据驱动、可用数据检验的迁移机理解释**，
不是「跑了没效果」之后编的借口。

### 10.41.7 纪律证书与效果事实

| 项 | 值 |
| --- | --- |
| 本轮新增 episode | **`0`**（`303` / `304` / `305` 均写 `episodes_run = 0`） |
| v3.42 CAL / DEV / blind JSON | **不存在** |
| 新 runner / 预注册 / 选臂 / 裁决 / 新 seed | **不存在**（gate 未通过，按事前规则不开块） |
| 事前规则 | **独立文件 + sha256**，先落盘再读曲线 |
| 历史数字与 Tier | **一字未改** |

必须直说：**本轮没有提分，效果仍然不好。**
可部署 `45/60 = 75%`、第七组唯一确认集 `17/20 vs 7/20`
（McNemar `p=0.012939`，`4/4 → Tier 1`）、教师 `90%`（不可部署上界），
v3.22–v3.40 全部数字与 Tier 一字未改。加上 §10.37、§10.39、
§10.40、本节，**四个可插拔假设族已用零 episode 证据关闭**，
而 17 类推理侧机制全部 `TIER-3`；`302` 的尺度错配说明
**继续在冻结 `110` 外面挂第 N 个补丁，已没有证据支持**。

若还要继续冲效果，剩下的路只有**范式级**且必须全新预注册：
改训练目标 / 示范数据分布 / 可部署教师蒸馏（要真训练，不是补丁），
或改部署契约本身并接受动作连续性代价。这些**都不是**在
确认集上调参，也**不能**承诺提分；任何一条都要
「新 seed + 事前冻结判据 + DEV 不并入主效应 + 唯一一次盲测 +
无论正负强制发布」。本节不预注册、不承诺、不开块。

### 10.41.8 可复现文件清单

`scripts/300_v341_orthogonality.py`、`301_v341_chunk_gap.py`、
`302_v341_scale_mismatch.py`、`303_v342_horizon_novelty.py`、
`304_v342_reanchor_gate.py`、`305_v342_figure.py`、
`306_v342_finalize.py`、`307_v342_archive.py`、
`308_v342_audit.py`、`309_v342_final_gate.py`；
`06_pusht/v341_orthogonality_certificate.json`、
`v341_chunk_gap_diagnosis.json`、`v341_scale_mismatch.json`、
`v342_horizon_novelty_certificate.json`、`v342_pre_frozen_rule.json`、
`v342_reanchor_gate.json`；
四张真实 300 DPI PNG：`05_report/fig_v3_v341_chunk.png`、
`fig_v3_v342_reanchor.png`、`ppt_v341.png`、`ppt_v342.png`
（已放大人工复核，修正过 A 面板轴标签/说明文字重叠与 C 面板
虚线标注压柱标签两处真实排版缺陷）。

"""


def main():
    rep = T(REP)
    assert "## 10.40 v3.41 CHUNK" not in rep, "10.40 already inserted"
    assert "## 10.41 v3.42 RAP" not in rep, "10.41 already inserted"
    anchor = "## 11. 局限"
    assert rep.count(anchor) == 1, "report anchor count"
    W(REP, rep.replace(anchor, section.lstrip("\n") + anchor, 1))

    sta = T(STA)
    assert "## 19. v3.41" not in sta, "status 19 already appended"
    sta += f"""

## 19. v3.41 / v3.42：两个假设族的零 episode 关闭（**没有跑 episode，没有提分**）

- **v3.41 CHUNK**：执行 §10.39.9 的 DCDP 候选。`300` AST 证书扫描
  {O['n_scripts_scanned']} 脚本、{O['n_deployable_mechanism_runners_checked']} 个可部署机制 runner，
  7 条原始命中逐条裁定，真实块内改写 `0`；`301` 事前判据实测
  失败可修正率 `{C['failure_actionable_rate']:.4f}`（要求 ≥0.40）、
  gap `{C['actionable_rate_gap']:+.4f}` → **`HYPOTHESIS REFUTED`**，
  不开 v3.41 任何 episode 块。`302` 描述性元诊断：深回撤中位
  {S['median_deep_drawdown_duration_failure']} 步 =
  {S['deep_drawdown_duration_over_one_chunk']} × 16 步块，
  失败峰值中位 {S['failure_peak_time_median']} 步并跑满 300 步，
  成功 {S['success_peak_time_median']} / {S['success_termination_time_median']} 步终止
  → **17 轮机制的作用尺度与真实失败尺度错配**。`302` 明确不重开 `301` 判据。
- **v3.42 RAP**：本轮新查真实 GitHub 仓库 `imagine-act-correct`
  （反馈式重锚 MPC，20 seed 锁定：nominal `0/20→14/20`、
  OOD 1.5× `0/20→15/20`；作者自己声明**不是** matched execute-8-vs-4 对比、
  0/20 在 nominal 也失败、判据 0.95 与本项目 0.90×5 不可比）。
  `303` 如实披露早期 `81/86` 用过 `EXEC=24`、`91` 写过 SHORT 组件，
  只把窄契约「固定前缀 K<16 + 每 K 步强制重锚」判为未探索；
  首版 26 处误报逐条裁定并把 AST bug 写进证书。`304` 把规则
  **先独立落盘**（sha256 `{G['pre_frozen_rule']['sha256'][:16]}…`）再读曲线，
  实测 T1 `{f_all['bad_tail_rate']:.4f}` / T2
  `{G['mean_tail_loss_gap_failure_minus_success']:+.4f}` / T3
  `{s_all['bad_tail_rate']:.4f}` / T4 `{G['first4_blocks_gap']:+.4f}`
  → 四条只过一条，**`HYPOTHESIS REFUTED`**，按事前条款不开 v3.42 盲测。
- **不迁移的机理**：外部靠「模型-现实失配 + 单次规划无反馈」，
  本项目是 exact-replica（r 中位 `{C['gain_prediction_pearson_r']['median']:.4f}`）
  且 queue 空就重规划；DCDP 还给出缩短视野 `88.4→84.6` 的反证据。
- **纪律**：两轮 `episodes_run = 0`；没有 CAL / DEV / blind、runner、
  选臂、裁决、新 seed 或预注册 sha（gate 未通过，不伪造机制实验）。
  四张新增 300 DPI 图，53 页 Pre。
- **效果没有提升**：`45/60 = 75%`、第七组 `17/20 vs 7/20`（Tier 1）、
  教师 `90%`、v3.22–v3.40 全部数字与 Tier **一字未改**。
  至此 §10.37 / §10.39 / §10.40 / §10.41 四个假设族已零 episode 关闭；
  继续在冻结 `110` 上叠加第 N 个补丁没有证据支持。
- 状态 §0 仍是「选做做完了，4/4 → Tier 1 达标」；本节不削弱该结论，
  也不把「流程全绿」包装成效果提升。
"""
    W(STA, sta)

    rdm = T(RDM)
    assert "- v3.41 / v3.42 新增" not in rdm, "README bullet already appended"
    rdm += f"""
- v3.41 / v3.42 新增（**两轮零 episode 反证，不是机制实验，没有提分**）：
  v3.41 用 `300` AST 正交性证书 + `301` 事前判据检验 DCDP
  「chunk 内动态修正」承重变量，实测失败可修正率
  `{C['failure_actionable_rate']:.4f}` / gap `{C['actionable_rate_gap']:+.4f}`
  → `HYPOTHESIS REFUTED`；`302` 描述性元诊断给出
  {S['median_deep_drawdown_duration_failure']} 步 =
  {S['deep_drawdown_duration_over_one_chunk']} 个提交块的时间尺度错配。
  v3.42 新查 `github.com/hank1224/imagine-act-correct` 反馈式重锚范式
  （nominal `0/20→14/20`、OOD `0/20→15/20`，作者自述边界已逐字记录），
  `303` 新颖性证书如实披露早期 `EXEC=24` / `91` SHORT 组件、
  首版 26 处误报逐条裁定；`304` 规则先独立落盘再读曲线，
  四条 gate 只过一条 → `HYPOTHESIS REFUTED`，不开盲测。
  两族关闭，`episodes_run=0`，新增 4 张真实 300 DPI 图、
  Pre 扩到 53 页。**可部署 `45/60 = 75%`、第七组 Tier 1、
  教师 `90%` 与全部历史数字一字未改；本轮没有提分。**
"""
    W(RDM, rdm)

    note = """

## 版本一致性说明（v3.41 / v3.42 追加，append-only）

历史交付文档中出现过的「34 页 PPT / 21 张图」属于 **v3.13 时期**口径，
以及 v3.40 说明里的「51 页」，按「不回填历史数字」原则**保留原文不改**。
当前版本以 `v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为
**53 页**，v3.41 / v3.42 共新增 4 张 300 DPI PNG
（`fig_v3_v341_chunk.png`、`fig_v3_v342_reanchor.png`、
`ppt_v341.png`、`ppt_v342.png`）。本节只做追加说明，
不修改任何既有表格、数字或结论。
"""
    for p in (CON, CHK):
        if os.path.isfile(p):
            t = T(p)
            if "## 版本一致性说明（v3.41 / v3.42 追加" not in t:
                W(p, t + note)

    at = T(AUD)
    assert at.count("EXPECTED_SLIDES = 51") == 1, "118 slide constant"
    W(AUD, at.replace("EXPECTED_SLIDES = 51",
                      "EXPECTED_SLIDES = 53", 1))

    for p in ARCHS:
        t = T(p)
        assert t.count("the 51-page deck") == 1, "archive deck docstring " + p
        assert t.count("ASR/PAM/RPR/PCD/CVR/OBJ)") == 1, \
            "archive mechanism docstring " + p
        t = t.replace("the 51-page deck", "the 53-page deck", 1)
        t = t.replace("ASR/PAM/RPR/PCD/CVR/OBJ)",
                      "ASR/PAM/RPR/PCD/CVR/OBJ/CHUNK/RAP)", 1)
        W(p, t)
    assert T(ARCHS[0]) == T(ARCHS[1]), "archive copies must stay identical"

    print("report 10.40 + 10.41 | status 19 | README bullet | "
          "consistency notes | 118 -> 53 | archive docstring -> 53/CHUNK/RAP")
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
