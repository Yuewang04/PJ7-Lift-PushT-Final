## ⚠️ 最终口径覆盖声明（2026-11-22 · 第五十九轮，全库统一）

> 权威成绩严格不变：必做 Lift **20/20（100%，v456）**、选做 PushT **19/20（95%，v448）**，同一 robosuite 1.5.2 + MuJoCo 3.3.7 栈，固定测试集一次盲测；TEST 盲测账本保持 4。
> 老师鼓励的四类拓展**全部完成并有实证**：随机初态 Lift 198/200（99.0%）/ PushT 262/300（87.3%）、其他形状圆柱 59/60（98.3%）/ 长方体 49/60（81.7%）、多物体 0/1/2 干扰均 60/60（100%）、双臂接力经 Jacobian 闭环伺服 + 双臂互锁夹持优化后原生判据 **10/10（100.0%）真实完全成功**（平均 334.8 步，离桌高度达 0.196~0.398 m，两臂无碰撞干涉）。
> 报告新增「拓展实验（老师鼓励方向）」正文完整章节（四方向各含问题/方法/数据表/结论）；答辩 PPT 扩至 **21 页**（P17 口径、P18 拓展、P19 双臂轨迹与 10/10 协议、P20 口径讲透）。
> PushT 后续 v460–v482 多轴探索中，v480 DEV GATE PASS（EDGE_s2222 32/32）但**从未消耗唯一 TEST**，v481/v482 均为诚实阴性；均不覆盖权威成绩。
> 下方历史正文 / 表格按 append-only 原样保留，旧数字仅作历史记录，以本声明为准。

---

# v3.57 / IAC — stage-1 plan (written BEFORE any v3.57 statistic)

代号：`v3.57 / IAC (Inverse-dynamics Action Consistency)`。
类型：`ZERO-EPISODE EXTERNAL-HYPOTHESIS TRANSFER TEST`，**首先是一个前提检验，不是一个盲测**。

## 1. 立项依据（唯一来源，不是事后叙事）

`results/V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md` §6 方向 A（逐字）：

> 「**A（最可迁移）** 规划代价加入「逆动力学动作一致性」残差 | S4 ACID |
> 直接打在 `110` 的 exact-SFC + `phi` 打分上；**不需要换 policy class**；
> IDM 可复用已有离线演示/推T 轨迹，原文明确 `requires no extra data`；
> v3.52 已实测「只看预测终态」的候选选择显著有害 |
> 需全新 seed 池、零 episode 前提测量、新预注册、唯一盲测。
> **零 episode 可证伪门**：若离线轨迹训练不出有效 IDM，
> 或一致性残差与真实覆盖率分歧不相关，则零 episode 负面发布、
> **不开盲测**、不放宽门槛」

同一报告 §2.3 引用 ACID 原文：

> "However, the standard planning cost judges a candidate solely by how close
> its predicted terminal state lies to the goal, leaving the realizability of
> the intermediate transitions unchecked--a predicted trajectory can look
> convincing while the environment rollout drifts away from it."

承重面：`PLANNING_OBJECTIVE / TRANSITION_REALIZABILITY`。
这是 v3.56 元分析指出的、PJ7 12 轮从未真正换过的那一层
（12 轮全部保持同一个冻结 `110` handcrafted planner）。

## 2. 必须事前声明的科学保留（本轮最重要的部分）

ACID 的前提是 **learned visual world model 会幻觉出不可实现的中间转移**。
但冻结 `110/510` 的候选打分用 `86_pusht_bcp.py::rollout` → `fast_step`，
是**同一个 pymunk 物理模拟器的精确步进**（exact-SFC branch rollout），
不是 learned world model。

因此 ACID 的「转移可实现性」前提**可能在本项目根本不成立**：
在精确物理 rollout 里从 (o_t, a_t, o_{t+1}) 反推动作会平凡地复原 a_t，
一致性残差可能与真实预测-实绩分歧**结构性解耦**。

本轮不预设答案。Q1 / Q2 的判据、阈值、样本量、失败规则全部在 730
看到任何统计量之前冻结。结果由数据决定，正面负面都如实发布。

## 3. 本轮做什么 / 不做什么

做：
1. `730` 范围 + 可证伪门冻结（hard temporal gate，任何 v357 产物之前）。
2. `731` 源码级承重面正交性 AST 扫描（历史 runner 是否出现过 IDM /
   action-consistency / inverse-dynamics 代码）+ 离线 IDM 数据集构造。
3. `732` 零 episode 前提测量：Q1（IDM 有效性）、Q2（残差是否携带
   真实覆盖率分歧信息），全部基于静态渲染 + exact-SFC 前向探针。
4. 按事前冻结的 `decision_rule` 分支：
   - PASS → `733` 全新 seed 池集合级新颖性 + `734` 唯一前瞻预注册 +
     `735` runner 派生 + 真实唯一盲测 + 零 episode 裁决。
   - FAIL → `736` 零 episode 负面发布证书，明确关闭方向 A。
5. 完整交付链（图 / 文档 / deck / 审计 / final gate / 归档 / 同步 / 日志）。

不做：
- 零 policy episode 前提测量阶段**不派生 runner、不写盲测预注册、不消耗任何 seed**。
- 前提 FAIL 时**绝不开盲测**，不放宽门槛、不换信号、不补探针、不事后改阈值。
- 不改任何历史 Tier / Δ / p / CI / seed / 预注册 sha。
- 不拿 CAL 调参；DEV 只描述、不是 stopping rule；teacher gain 是特权上界。
- 不把前提通过、机制激活、正交性证书、审计全绿、300 DPI 图、PPT 补页
  或元分析结论包装成可部署提分。

## 4. 冻结红线（逐条沿用）

`Δ > 0` 只代表数值方向，绝不等于显著性 / Tier-1/2 / 效果提升；
`p < 0.05` 且 `Δ < 0` 是统计显著变差，也绝不等于效果提升；
`CAL` 永久排除；`DEV` 描述性、不并入主效应；
唯一一次盲测、全新独立 seed、不追加种子、不合并 p 值、不重跑、
不事后改判据或 Tier；正负如实发布。

## 5. 预期交付

`v357_scope_preregistration.json`、`v357_orthogonality.json`、
`v357_idm_dataset.json`、`v357_premise_measurement.json`、
（PASS 分支）`v357_seed_novelty.json` / `v357_preregistration.json` /
`v357_runner_derivation.json` / `v357_off_equivalence.json` /
`v357_mechanism.json` / `v357_blind_verdict.json`、
（FAIL 分支）`v357_negative_release.json`、
6 张 300 DPI 图、诊断报告、报告 §10.56 / 状态 §34 / README v3.57、
deck 追加页、独立审计、final gate、packed verify、evidence/closure 归档、
md5 全量一致、`archived_code_equals_executed_code`、工作日志。
