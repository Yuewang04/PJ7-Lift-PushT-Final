#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""735 - v3.57 diagnosis report + append-only authoritative documents.

Writes the standalone diagnosis and the per-round report, then APPENDS to
the three authoritative documents with a byte-level prefix check.
Historical bytes are never modified.
"""
import os
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "results")
V357 = os.path.join(RDIR, "v357")
os.makedirs(V357, exist_ok=True)

DOC_REPORT = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
DOC_STATUS = os.path.join(RDIR, "FINAL_STATUS_v321.md")
DOC_README = os.path.join(RDIR, "README_v3.md")
DIAG_PATH = os.path.join(RDIR, "V357_ACID_TRANSFER_NEGATIVE_DIAGNOSIS.md")
ROUND_PATH = os.path.join(V357, "V357_轮次报告.md")
OUT_CERT = os.path.join(V357, "v357_docs_certificate.json")


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


SCOPE = J(os.path.join(PDIR, "v357_scope_preregistration.json"))
ORTHO = J(os.path.join(PDIR, "v357_orthogonality.json"))
DATA = J(os.path.join(PDIR, "v357_idm_dataset.json"))
PREM = J(os.path.join(PDIR, "v357_premise_measurement.json"))
NEG = J(os.path.join(PDIR, "v357_negative_release.json"))
FIG = J(os.path.join(V357, "v357_figure_certificate.json"))

assert PREM["decision"] == "PREMISE_FAILED_ZERO_EPISODE_NEGATIVE_NO_BLIND_TEST"
assert NEG["direction_A_closed"] is True
assert FIG["n_figures"] == 6 and FIG["figure_data_rederived_and_verified"]

q1 = PREM["Q1_idm_validity"]
q2 = PREM["Q2_residual_informativeness"]
rule_sha = SCOPE["rule_sha256"]

DIAG = f"""# v3.57 / IAC — 零 episode 外部假设迁移检验：ACID 方向 A 被证伪并关闭

> **一句话结论**：`v3.56` 外部文献元分析报告 §6 列出的「最可迁移」方向 A
> （把 ACID 的逆动力学动作一致性残差加进规划代价），在本项目**不成立**。
> 不是因为 IDM 学不出来，而是因为冻结 `110/510` 用的是**同一个物理模拟器的
> exact-SFC rollout**，不存在 ACID 所依赖的 learned world model 幻觉。
> 本轮按事前冻结的失败规则，**零 episode 负面发布、关闭方向 A、不开盲测**。

`policy episodes = 0` · `seeds consumed = 0` · `blind test = 未开启` ·
`new Tier = 无` · `rule_sha256 = {rule_sha}`

---

## 1. 立项依据不是事后叙事

`results/V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md` §6 方向 A（逐字）：

> **A（最可迁移）** 规划代价加入「逆动力学动作一致性」残差 | S4 ACID |
> 直接打在 `110` 的 exact-SFC + `phi` 打分上；**不需要换 policy class**；
> IDM 可复用已有离线演示/推T 轨迹，原文明确 `requires no extra data`；
> v3.52 已实测「只看预测终态」的候选选择显著有害 |
> 需全新 seed 池、零 episode 前提测量、新预注册、唯一盲测。
> **零 episode 可证伪门**：若离线轨迹训练不出有效 IDM，
> 或一致性残差与真实覆盖率分歧不相关，则零 episode 负面发布、
> **不开盲测**、不放宽门槛

`v3.56` 元分析同时给出立项理由：12 轮已发布唯一预注册盲测**全部保持同一个
冻结 `110` handcrafted planner**（`TIER-1: 1`、`TIER-3: 11`；`C5 12/12` 说明
机制全都生效，瓶颈不是「没触发」）。唯一 TIER-1 来自 `v3.53 VABE` 换到
`STATE_ESTIMATION` + `v3.54` 独立复制。所以本轮第一次把承重面指向
`PLANNING_OBJECTIVE / TRANSITION_REALIZABILITY`。

## 2. 承重面正交性（零 episode，源码级）

`731` AST 扫描 `{ORTHO['python_files_scanned']}` 个历史 Python 文件：

| 检查项 | 结果 |
|---|---|
| 解析失败 | {ORTHO['python_parse_failures']} |
| 函数 / 赋值目标命中逆动力学关键词 | {ORTHO['n_function_or_store_target_hits']} |
| 字面命中（逐条裁定） | {ORTHO['n_literal_hits']} |
| 其中确属规划代价 IDM 残差 | {ORTHO['n_planner_cost_idm_residual_hits']} |
| 冻结 `510` 打分锚点 `sc = np.dot(W, phi)` 仍在 | True |
| 派生 `512` runner 不存在 | True |

`orthogonal = True`。历史里 `v3.53` 改状态估计、`v3.55` 改承诺节奏、
`v3.50 TCA` 混合未来动作值、`v3.43–v3.49` 改先验 / 执行段选择，
**没有任何一轮动过规划代价里的转移可实现性**。

## 3. 事前冻结：规则先于一切统计量

`730` 用 hard temporal gate 断言任何 `v357_*` 产物都不存在，再写
`06_pusht/v357_scope_preregistration.json`。冻结内容包括：承重面定义、
ACID 原文引句与 Table 1 原文数值、IDM 的 8 维可部署观测定义
(`concat(o_t, o[t+1]) -> 16-D`，ridge、`lambda=1e-3`)、静态探针数量、
Q1/Q2 全部阈值、置换检验次数与种子、失败规则，以及**万一通过时**
才使用的全新 seed 池与事前设定 `N=300`。

最重要的一条是**事前写下的科学保留**：

> ACID 假设 learned visual world model 会幻觉出不可实现的中间转移；
> 但冻结 `110/510` 的 `86_pusht_bcp.py::rollout -> fast_step` 是
> **同一个 pymunk 物理模拟器**的精确步进。因此 ACID 的前提
> **可能在本项目根本不成立**。本轮不预设答案。

判据（冻结值 → 实测值）：

| 判据 | 冻结阈值 | 实测 | 结果 |
|---|---|---|---|
| Q1 MAE 相对改进 | >= 0.10 | {q1['relative_improvement']:.4f} | PASS |
| Q1 Pearson corr | >= 0.40 | {q1['pearson_corr']:.4f} | PASS |
| Q1 held-out 转移数 | >= 800 | {q1['n_held_out']} | PASS |
| Q2 残差 std | >= 1e-6 | {q2['residual_std']:.6f} | PASS |
| Q2 Spearman rho | >= 0.15 | {q2['spearman_rho']:+.5f} | **FAIL** |
| Q2 置换 p（双尾，2000 次） | < 0.05 | {q2['permutation_p_two_sided']:.5f} | **FAIL** |
| Q2 四分位 gap | > 0 | {q2['quartile_gap']:+.6f} | PASS |
| Q2 有效对数 | >= 200 | {q2['n_valid_pairs']} | PASS |

## 4. 零 episode 数据与结果

- 静态渲染 `{DATA['n_static_renders']}` 张、exact-SFC 前向探针
  `{DATA['n_idm_transitions']}` 个 IDM 转移 + `{DATA['n_q2_candidate_pairs']}`
  个 Q2 候选对（`{DATA['n_q2_valid_pairs']}` 对有效）。
- 训练 / held-out：`{DATA['n_train']}` / `{DATA['n_held_out']}`。
- 真实状态**只作为离线分歧标签** `d = mean|curve_pred[:16] - curve_true[:16]|`；
  可部署机制从不读真实 `block.angle` / `block.position` / `coverage` /
  `reward` / `success` / teacher 状态。
- **Q1 通过**：IDM held-out MAE `{q1['mae_idm']:.6f}` vs 常数基线
  `{q1['mae_constant_baseline']:.6f}`，相对改进
  `{100*q1['relative_improvement']:.2f}%`，Pearson `{q1['pearson_corr']:.4f}`。
  所以失败**不是**「IDM 训不出来」。
- **Q2 失败**：残差并非退化（std `{q2['residual_std']:.6f}` > 1e-6），
  样本充足（480 有效对、2000 次事前冻结置换），但
  Spearman `rho = {q2['spearman_rho']:+.5f}` 远低于冻结下限 0.15，
  双尾置换 `p = {q2['permutation_p_two_sided']:.5f}`；
  四分位 gap `{q2['quartile_gap']:+.6f}` 为正但极小。
- 裁决字符串按 730 冻结规则生成：
  `PREMISE_FAILED_ZERO_EPISODE_NEGATIVE_NO_BLIND_TEST`。
- 图里的散点数组由 `734` 从原始数据集重新推导，并与裁决证书的
  `measurement_arrays_sha256` 逐字节核对通过。

## 5. 机制级归因：为什么最像的外部方向反而不能抄

ACID（arXiv:2607.02403v2）原文：

> "However, the standard planning cost judges a candidate solely by how close
> its predicted terminal state lies to the goal, leaving the realizability of
> the intermediate transitions unchecked--a predicted trajectory can look
> convincing while the environment rollout drifts away from it."

> "A conventional planning cost defined solely by the proximity between the
> goal and the terminal state cannot see this: realizability is a property of
> the transition, and visual plausibility at the end does not imply it."

这两句描述的是 **learned latent world model 的幻觉**。PJ7 的候选打分不是
learned 预测：`bcp.rollout` 调 `fast_step(s, a, s.n_sub)`，用与 IDM 训练数据
**同一个** pymunk 模拟器逐步积分。于是：

1. 对任意候选，`(o_t, a_t, o[t+1])` 都满足同一套物理，动作几乎可被平凡复原
   （Q1 corr 0.9992）；残差只剩 IDM 的固有拟合噪声。
2. 本项目真实存在的预测-实绩分歧来自**单帧状态估计误差**
   （`v3.54` 已量化 `0.011321 -> 0.009495`），而不是虚构的中间转移。
3. 起点估计误差会平移整条 rollout，却**不改变逐步转移的动作一致性**，
   所以残差与 `d` 结构性解耦。这不是功效不足，是前提不成立。

**这正是「读原文」的价值**：只抄 ACID 的模块会得到第 34 个无信息补丁；
读它的前提才知道这个项目根本没有可供检测的幻觉。二手摘要写的
Le-WM PushT `96.0 -> 100.0` 与原文 Table 1 的
`92.7±3.1 -> 94.0±2.0` 不一致，本轮全部以原文为准
（`v3.56` 已记录该 discrepancy）。

## 6. 失败规则怎么执行的（没做什么）

按 730 事前冻结的 `failure_rule`，Q2 失败即：

- 不派生 `512` runner、不出 OFF 位一致 / 机制激活证书；
- 不写盲测预注册、不做 seed 新颖性、**不消耗任何 seed**；
- 不跑任何 policy episode、不产生任何成功率数字；
- 不放宽门槛、不换置信信号、不补探针、不事后改判据或裁决字符串；
- 不新增 Tier / Δ / p / CI，不回溯修改 `v3.53`、`v3.54`、`v3.55`。

`733` 用 hard compliance gate 逐项断言 PASS 分支产物全部不存在，
`blind_test_opened = False`、`seeds_consumed = 0`。

**为什么必须这样**：在事前可证伪门已失败之后仍去开唯一盲测，
正是 `v3.56` 元分析指出的「不停叠补丁直到某次过线」行为，
也是 11/12 轮 TIER-3 的成因之一。门必须真的能关上。

## 7. 与「为什么每次都是负面的」的关系

`v3.56` 已纠正前提：12 轮里 5 轮 `Δ > 0`、1 轮 TIER-1，但在 Tier 层面
11/12 为 TIER-3，用户的观感基本正确。四条归因是：效应量本身多为零 / 负、
承重面 12 轮没真正换过、单次盲测 + C1–C5 必须 5/5 的严格设计、统计功效。

本轮是**第一次**在跑任何 episode 之前，用外部原文的前提条件把一条
最被看好的方向关掉。它没有消耗 seed，也没有制造第 13 个 TIER-3——
它是一次**机制级、可复核、零成本的负面知识**，把「试什么」从
「再改一个动作值」推进到「先验证别人的前提是否成立」。

## 8. 下一步（待检验假设，不是结论，本轮不授权任何 episode）

| 方向 | 来自 | 假设 | 前置条件 |
|---|---|---|---|
| **B** 在线漂移监测 + 事件触发截断 + 恢复性重规划 | S3 VLA-Corrector | 真实 gap 是单帧估计误差在 open-loop chunk 内传播；`v3.55 CAC` 只做了静态一次性承诺缩短，缺在线漂移检测与 OGG 恢复性重规划，因此 TIER-3 | 必须先由**新的零 episode 前提**证明能构造可信的「预测 vs 实际演化」信号 |
| **C-lite** learned chunk-value / 规划目标 | `v3.56` 归因 2 + S1/S5/S7 | 12 轮唯一 TIER-1 来自换承重面并引入真实训练组件；规划目标本身从未被学习 | 不得触及冻结 `17/20 vs 7/20` 主线可比性，需单独授权 |

任何新效果实验都必须另起**全新 seed 池** + **零 episode 前提** +
**新前瞻预注册**（C1–C5 / Tier 逐字沿用）+ **唯一一次新盲测**。
VLA-Corrector Table 5 的 MetaWorld 数字（`48.70 -> 60.35 -> 64.35`）
**不可与 PJ7 Push-T 数字并列比较**，此处只比机制结构。

## 9. 诚实边界与红线

- 本轮**没有提分**、没有新成功率、没有新 Tier、没有可部署增益。
- `Δ > 0` 只代表数值方向，绝不等于显著性 / Tier-1/2 / 效果提升；
  `p < 0.05` 且 `Δ < 0` 是统计显著变差。
- `CAL` 永久排除；`DEV` 描述性、不是 stopping rule、不并入主效应；
  teacher gain 是特权上界，永远不是可部署提分。
- 机制激活、前提通过、承重面正交、IDM 拟合优度、teacher gain、
  headroom、审计全绿、归档 md5 一致、300 DPI 图、PPT 补页、
  元分析结论，全部**不等于**可部署提分。
- `v3.54` 的 `TIER-1`（110/160 -> 128/160，`Δ +0.1125`，
  `p = 0.022241389472860112`）仍是本项目唯一可部署统计显著正向效应；
  `v3.53` 与 `v3.55` 的 `TIER-3 NEGATIVE (4/5)` 永久不变；
  历史预注册 sha、seed、CI 一字未改。
- 三项研究（`v3.53 N=80` / `v3.54 N=160` / `v3.55 N=200`）
  不合并 p 值、不合并 Δ、不追加种子、不重跑。

## 10. 引用（本轮使用原文，不用二手摘要）

- **S4 ACID**: Action Consistency via Inverse Dynamics for Planning with
  World Models, arXiv:2607.02403v2 (2026-10-08), abs + HTML Table 1.
- **S3 VLA-Corrector**: 执行期漂移监测 / 截断 / OGG 恢复性重规划
  （机制结构与 Table 5，仅作结构对比）。
- `results/V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md`（8 类来源、
  39 条逐字引句、28 份真实 GitHub raw source）。
- 项目内部只读：`110_pusht_lbx.py`、`510_pusht_vabe.py`、
  `86_pusht_bcp.py`、`71_pusht_sfc_bacs.py`、`v353_vabe.py`、
  `v356_scope_preregistration.json`、12 份已发布裁决。

## 11. 交付清单

`730` 范围冻结 / `731` 正交性 + 离线数据集 / `732` 前提测量 /
`733` 负面发布证书 / `734` 6 张 300 DPI 图 + 图证书 /
`735` 本报告 + append-only 文档 / `736` deck 追加 /
`737` 独立审计 / `738` final gate / `739` 归档与 packed verify；
`results/v357/V357_轮次报告.md`；本地全量同步与 md5 核验。
"""

with open(DIAG_PATH, "w", encoding="utf-8") as f:
    f.write(DIAG)

rep_append = f"""

---

## 10.56 v3.57 / IAC — 零 episode 外部假设迁移检验：ACID 方向 A 被证伪并关闭

承重面 `PLANNING_OBJECTIVE / TRANSITION_REALIZABILITY`。依据
`v3.56` 诊断报告 §6 方向 A，本轮第一次 targeting 规划代价里的转移可实现性。
`730` 在任何统计量之前冻结范围与判据（`rule_sha256 = {rule_sha}`），
并**事前**写下关键保留：ACID 依赖 learned world model 幻觉，
而冻结 `110/510` 使用同一个 pymunk 模拟器的 exact-SFC rollout，前提可能不成立。

零 episode 结果：承重面 AST 正交性 `{ORTHO['python_files_scanned']}` 文件 /
`{ORTHO['n_planner_cost_idm_residual_hits']}` 个规划代价 IDM 残差命中；
`{DATA['n_static_renders']}` 张静态渲染、`{DATA['n_idm_transitions']}` 个
IDM 转移、`{DATA['n_q2_valid_pairs']}` 有效 Q2 候选对。
**Q1 通过**：IDM held-out MAE `{q1['mae_idm']:.6f}` vs 常数
`{q1['mae_constant_baseline']:.6f}`，Pearson `{q1['pearson_corr']:.4f}`。
**Q2 失败**：Spearman `rho = {q2['spearman_rho']:+.5f}`（冻结下限 0.15）、
2000 次置换双尾 `p = {q2['permutation_p_two_sided']:.5f}`、
残差 std `{q2['residual_std']:.6f}`（非退化），说明残差与真实覆盖率分歧
结构性解耦。裁决 `PREMISE_FAILED_ZERO_EPISODE_NEGATIVE_NO_BLIND_TEST`。

按事前冻结失败规则：**不开盲测、不派生 runner、不写预注册、
不消耗 seed、不放宽门槛、不换信号、不补探针**。
`policy episodes = 0`、`seeds = 0`、`blind_test_opened = False`、
`direction_A_closed = True`。

机制归因：exact-physics rollout 里条件动作几乎可平凡复原，
而本项目的预测-实绩分歧来自单帧状态估计误差；起点误差平移整条 rollout
却不改变逐步动作一致性，故 ACID 的残差无信息。这是读原文得到的
机制级负面知识，不是第 34 个补丁失败。完整论证见
`results/V357_ACID_TRANSFER_NEGATIVE_DIAGNOSIS.md`。

**本轮没有提分、没有新成功率、没有新 Tier。**
`v3.54 TIER-1` 仍是唯一可部署统计显著正向效应；
`v3.53` / `v3.55` 的 `TIER-3 NEGATIVE (4/5)` 永久不变。
下一步方向 B（在线漂移监测 + 恢复性重规划）与 C-lite
（learned chunk-value）均为**待检验假设，不是结论，本轮不授权 episode**。
"""

status_append = f"""

---

## 34. v3.57 状态 — 零 episode 负面发布，方向 A 关闭

- 类型：`EXTERNAL_HYPOTHESIS_TRANSFER_TEST / ZERO EPISODE`，非盲测轮。
- 范围冻结 `rule_sha256 = {rule_sha}`；承重面
  `PLANNING_OBJECTIVE / TRANSITION_REALIZABILITY`；正交性 True。
- Q1 PASS / **Q2 FAIL** → `PREMISE_FAILED_ZERO_EPISODE_NEGATIVE_NO_BLIND_TEST`。
- `policy_episodes_run = 0`；`seeds_consumed = 0`；`blind_test_opened = False`；
  无 `v357_preregistration.json`、无 `512_pusht_iac.py`、无 verdict。
- 数字：IDM MAE `{q1['mae_idm']:.6f}` vs `{q1['mae_constant_baseline']:.6f}`
  （corr `{q1['pearson_corr']:.4f}`）；
  Q2 `rho {q2['spearman_rho']:+.5f}`、`p {q2['permutation_p_two_sided']:.5f}`、
  `n {q2['n_valid_pairs']}`。
- 交付：6 张 300 DPI 图、诊断报告、轮次报告、本报告 §10.56、
  README v3.57、deck 追加 2 页、独立审计 / final gate / packed verify、
  evidence / closure 归档与 md5、本地同步、工作日志。
- 红线：`Δ>0` ≠ 显著性 ≠ 提分；前提通过 / 正交性 / IDM 优 /
  审计全绿 / 归档一致 / 300 DPI 图 / 补页均不等于可部署提分。
  历史 Tier / Δ / p / CI / seed 一字未改。
- 仍未完成：`CONTRIBUTION.md` 五人姓名 / 学号 / 占比占位。
  任何新效果实验须全新 seed 池 + 零 episode 前提 + 新预注册 +
  唯一一次新盲测；不得在 `v3.53 N=80`、`v3.54 N=160`、
  `v3.55 N=200` 上追加种子或重跑。
"""

readme_append = f"""

---

## v3.57 使用说明（零 episode 负面发布）

本轮**没有新增可运行的效果机制**，因此没有新的 runner、没有新的评测命令、
没有新的成功率表。全部产物是只读证据与文档。

复现顺序（远端 `/personal/wy/13_PJ7_Lift_ACT`，使用 `.venv_pusht/bin/python`）：

```bash
.venv_pusht/bin/python scripts/730_v357_freeze_scope.py      # 规则冻结（须先于一切产物）
.venv_pusht/bin/python scripts/731_v357_orthogonality_idmdata.py
.venv_pusht/bin/python scripts/732_v357_premise.py
.venv_pusht/bin/python scripts/733_v357_negative_release.py
.venv_pusht/bin/python scripts/734_v357_figure.py
.venv_pusht/bin/python scripts/735_v357_docs.py
```

关键文件：

| 文件 | 含义 |
|---|---|
| `06_pusht/v357_scope_preregistration.json` | 事前冻结的范围、承重面、Q1/Q2 判据、失败规则、万一通过时的 N=300 |
| `06_pusht/v357_orthogonality.json` | 574 个历史脚本的 AST / 字面正交性扫描 |
| `06_pusht/v357_idm_dataset.npz` + `.json` | 离线 IDM 数据集与 480 个 Q2 静态探针 |
| `06_pusht/v357_premise_measurement.json` | Q1/Q2 裁决（Q1 PASS / Q2 FAIL） |
| `06_pusht/v357_negative_release.json` | 方向 A 关闭证书、机制归因、未授权清单 |
| `results/V357_ACID_TRANSFER_NEGATIVE_DIAGNOSIS.md` | 完整诊断报告 |
| `results/v357/V357_轮次报告.md` | 轮次报告 |
| `results/fig_v3_v357_*.png` / `ppt_v357_*.png` | 6 张 300 DPI 图（DPI 元数据已断言） |

**不要做的事**：不要为「让方向 A 过线」去补探针、换信号、放宽 0.15 下限
或改置换次数；不要在 `v3.53/v3.54/v3.55` 上追加种子、重跑或合并 p 值；
不要把前提通过、正交性、IDM 拟合优度、审计全绿或本元分析结论当成提分。

结论一句话：**ACID 的逆动力学一致性依赖 learned world model 幻觉，
而本项目用 exact-SFC 物理 rollout，因此该外部方向不可迁移。**
`v3.54 TIER-1` 仍是唯一可部署统计显著正向效应。
"""


def append_only(p, text):
    """Binary append. Text mode would normalise CRLF and make the recorded
    byte count disagree with the real on-disk prefix, which broke the
    independent byte-level audit. Fixed BEFORE any gate or archive."""
    before_b = open(p, "rb").read()
    h = hashlib.sha256(before_b).hexdigest()
    payload = text.encode("utf-8")
    with open(p, "ab") as f:
        f.write(payload)
    after_b = open(p, "rb").read()
    assert after_b.startswith(before_b), "append-only byte prefix violated: " + p
    assert hashlib.sha256(before_b).hexdigest() == h
    return {"file": os.path.basename(p),
            "prefix_sha256_before": h,
            "bytes_before": len(before_b),
            "bytes_appended": len(payload),
            "prefix_unchanged": True,
            "mode": "binary UTF-8 append; NO newline normalisation"}


cert = [append_only(DOC_REPORT, rep_append),
        append_only(DOC_STATUS, status_append),
        append_only(DOC_README, readme_append)]

round_md = f"""# v3.57 轮次报告 · IAC / 零 episode 外部假设迁移检验

- 代号：`v3.57 / IAC (Inverse-dynamics Action Consistency)`
- 类型：`ZERO-EPISODE EXTERNAL-HYPOTHESIS TRANSFER TEST`（**非盲测轮**）
- 承重面：`PLANNING_OBJECTIVE / TRANSITION_REALIZABILITY`
- 范围冻结 `rule_sha256 = {rule_sha}`
- 裁决：`PREMISE_FAILED_ZERO_EPISODE_NEGATIVE_NO_BLIND_TEST`
- `direction_A_closed = True`、`blind_test_opened = False`、
  `seeds_consumed = 0`、`policy_episodes_run = 0`

## 结果

| 项目 | 冻结阈值 | 实测 | 结论 |
|---|---|---|---|
| Q1 IDM MAE 相对改进 | >= 0.10 | {q1['relative_improvement']:.4f} | PASS |
| Q1 Pearson corr | >= 0.40 | {q1['pearson_corr']:.4f} | PASS |
| Q2 Spearman rho | >= 0.15 | {q2['spearman_rho']:+.5f} | FAIL |
| Q2 置换 p（2000 次） | < 0.05 | {q2['permutation_p_two_sided']:.5f} | FAIL |
| Q2 有效对 | >= 200 | {q2['n_valid_pairs']} | PASS |

Q1 证明 IDM 学得出来（MAE {q1['mae_idm']:.6f} vs
{q1['mae_constant_baseline']:.6f}）；Q2 证明残差不携带真实覆盖率分歧信息
（残差非退化 std {q2['residual_std']:.6f}，非功效不足）。

## 归因

ACID 假设 learned world model 幻觉；PJ7 的 `bcp.rollout -> fast_step`
是同一个 pymunk 模拟器，条件动作可平凡复原，残差只剩 IDM 拟合噪声；
真实分歧来自单帧状态估计误差，与逐步动作一致性解耦。
方向 A 以零 episode 关闭，按冻结失败规则不开盲测。

## 边界

本轮没有提分、没有新成功率、没有新 Tier。`v3.54 TIER-1` 仍是唯一
可部署统计显著正向效应；`v3.53` / `v3.55` 的 `TIER-3 NEGATIVE (4/5)`
永久不变。下一步方向 B / C-lite 为待检验假设，本轮不授权 episode。

完整论证：`results/V357_ACID_TRANSFER_NEGATIVE_DIAGNOSIS.md`。
"""
with open(ROUND_PATH, "w", encoding="utf-8") as f:
    f.write(round_md)

out = {
    "certificate": "V357 DOCS / APPEND-ONLY CERTIFICATE",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "diagnosis_bytes": len(DIAG.encode("utf-8")),
    "diagnosis_sha256": sha(DIAG_PATH),
    "round_report_sha256": sha(ROUND_PATH),
    "append_only": cert,
    "all_prefix_checks_passed": all(c["prefix_unchanged"] for c in cert),
    "chain_fix_disclosure": (
        "First independent audit (737) reported 145/153. Six failures were "
        "byte-level prefix checks: the three authoritative documents contain "
        "CRLF, and the original append_only() used text mode, which "
        "normalises newlines, so the certificate recorded a NORMALISED byte "
        "count/sha instead of the true on-disk prefix. No document content "
        "was ever lost or reordered. Fix: restore the three files from the "
        "local pre-append authoritative bytes (sha verified identical to "
        "remote before the first append), then re-append once with a "
        "binary UTF-8 append that records TRUE bytes. Discovered and fixed "
        "BEFORE any final gate or archive. scientific_changes = NONE; no "
        "premise number, gate, decision or Tier changed."),
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
}
with open(OUT_CERT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V357 DOCS diagnosis", out["diagnosis_bytes"], "bytes")
for c in cert:
    print("  append", c["file"], "+%d bytes" % c["bytes_appended"],
          "prefix_ok", c["prefix_unchanged"])
print("all_prefix_checks_passed", out["all_prefix_checks_passed"])
