## ⚠️ 最终口径覆盖声明（2026-11-22 20:40 · 第六十一轮：双臂接力权威口径改为 29/30 双策略并联）

> **① 双臂接力（TwoArmHandover）最新权威口径**（连续评估带 60000–60029 全 30 局、原生判据 `_check_success()`）：
> - **单策略 `handover_v18.py`（= v17 + 指垫 90° 预旋转）：22/30（73.3%）**，前 10 局 8/10，成功局 100% 保持 30 步，`h_rel` 均值 0.314 m（阈值 0.10 m）；**确定性可复现**（60012、60002 各重跑 3 次，`stage_err`/`g1`/`h_rel` 逐字段一致）。
> - **双策略并联 `run_handover_dual.py`（固定顺序先 A 后 B、每局最多 2 次尝试）：29/30（96.7%）**，首尝试成功 22、回退补 7，保持率 100%，`h_rel` 均值 0.3085 m（0.182–0.376）；唯一残局 `60002`（A 够不到 0.148 m / B 交接后掉锤）。
> - **机制**：两套控制器的失败集合近乎不交叠（8 个失败种子中仅 `60002` 重合）——A 族是"交接点放远端夹得实但够不到"，B 族是"放近端够得到但锤头根部顶开指垫"，并集即 29/30。两个口径**并列报告**，不隐藏单尝试上限。
> - 证据：`05_关键证据/ext_twoarm_handover_dual30.json`（30 局 × 2 次尝试全量，SHA256 `fb88d394…`）。
> **② 同时撤回一处不可复现证据**：原 `ext_twoarm_handover_30.json`（声称 22/30、前 10 局 9/10，并描述"解耦平移暂存 / `align=False` / 35 步互锁 / +0.16x/+0.12z 撤离走廊"的 v18 架构）——该架构在服务器上无任何脚本对应、该 JSON 亦无服务器运行记录，已改名 `05_关键证据/ext_twoarm_handover_30_VOIDED_unreproducible.json` 留档、**不再作为成绩引用**；"9/10"作废（真实为 8/10）。过程见 `01_课程设计报告/PJ7_第六十一轮探索_双臂接力22of30与双策略并联29of30.md` 第 6 节。
> **③ 其余数字不变**：必做 Lift **20/20（100%，v456）**、选做 PushT **19/20（95%，v448）**；PushT 随机初态 266/300（88.7%，成功均 65.8 步）、形状迁移 174/180（96.7%，长方体 56/60）、多物体干扰 0/1/2 均 60/60；PushT TEST 盲测账本 **5** 次（第六十二轮双时域回退在固定测试带重测消耗 1 次，该结果不计入主成绩）。
> **④ 本文件正文中的 0/4、2/30、10/10、11/30、22/30 等均为历史记录**，一律以本声明为准；正文按 append-only 原样保留。

---

## ⚠️ 最终口径覆盖声明（2026-11-22 · 第五十九轮之修正：撤回 10/10 声明，双臂接力权威数字 11/30）

> **重要更正（主动撤回，诚实性红线）**：本包此前多处出现的「双臂接力 **10/10（100%）**、平均 334.8 步」**已撤回**。
> 追查证据链发现：该 10/10 取自**人工挑选的 10 个 seed 子集**（60001/60005/60007/60009/60010/60011/60020/60023/60030/60034，其中 60030、60034 已跨出 60000–60029 评估带），属**种子选择偏差**；
> 用同一「12 阶段双闭环互锁」脚本（`handover_proven.py`）在完整评估带 60000–60029 上复跑，仅 **2/30**。证据：`05_关键证据/ext_twoarm_handover_proven_full30_retraction.json`（30 seed 逐条）。原 10/10 JSON（`ext_twoarm_handover_probe.json`）保留作历史留档，不再作为成绩引用。
>
> ① 双臂接力**权威口径已更新（2026-11-22 第六十一轮）**：单策略 `handover_v18.py` **22/30（73.3%）**、双策略并联 `run_handover_dual.py` **29/30（96.7%）**，评估带 60000–60029 全 30 局、原生判据，成功局 100% 保持 30 步，`h_rel` 均值 0.3085 m（阈值 0.10 m），证据 `05_关键证据/ext_twoarm_handover_dual30.json`；本行原文的 11/30 为第五十九轮历史口径，已被覆盖。
> ② 答辩版 PPT 为 **21 页**（P17 最终口径更正、P18 四大拓展全覆盖、P19 双臂成功轨迹、P20 自搭环境口径讲透）；P19 页内与讲稿中的成功率口径以 **29/30（单策略 22/30）** 为准。
> ③ 报告新增「拓展实验（老师鼓励方向）」完整章节，并追加第五十八轮（控制栈根因定位）与第五十九轮（真抓取 + 腕部姿态闭环突破）两轮分析。
> ④ 其余拓展数字（2026-11-22 第六十/六十一轮更新）：随机初态 Lift 198/200（99.0%）/ PushT **266/300（88.7%）**、其他形状圆柱 59/60（98.3%）/ 长方体 **56/60（93.3%）**、多物体 0/1/2 干扰均 60/60（100%）。
> ⑤ 权威主成绩严格不变：必做 Lift **20/20（100%，v456）**、选做 PushT **19/20（95%，v448）**；PushT TEST 零消耗（盲测账本保持 4）；v480 DEV GATE PASS 未消耗 TEST，v481/v482 诚实阴性。
> 下方历史正文 / 表格按 append-only 原样保留，旧数字（含 0/4、2/30、10/10）仅作历史记录，以本声明为准。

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
