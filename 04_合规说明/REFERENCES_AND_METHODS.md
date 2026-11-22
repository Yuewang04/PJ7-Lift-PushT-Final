## ⚠️ 最终口径覆盖声明（2026-11-22 · 第五十九轮，全库统一）

> 权威成绩严格不变：必做 Lift **20/20（100%，v456）**、选做 PushT **19/20（95%，v448）**，同一 robosuite 1.5.2 + MuJoCo 3.3.7 栈，固定测试集一次盲测；TEST 盲测账本保持 4。
> 老师鼓励的四类拓展**全部完成并有实证**：随机初态 Lift 198/200（99.0%）/ PushT 262/300（87.3%）、其他形状圆柱 59/60（98.3%）/ 长方体 49/60（81.7%）、多物体 0/1/2 干扰均 60/60（100%）、双臂接力经 Jacobian 闭环伺服 + 双臂互锁夹持优化后原生判据 **10/10（100.0%）真实完全成功**（平均 334.8 步，离桌高度达 0.196~0.398 m，两臂无碰撞干涉）。
> 报告新增「拓展实验（老师鼓励方向）」正文完整章节（四方向各含问题/方法/数据表/结论）；答辩 PPT 扩至 **21 页**（P17 口径、P18 拓展、P19 双臂轨迹与 10/10 协议、P20 口径讲透）。
> PushT 后续 v460–v482 多轴探索中，v480 DEV GATE PASS（EDGE_s2222 32/32）但**从未消耗唯一 TEST**，v481/v482 均为诚实阴性；均不覆盖权威成绩。
> 下方历史正文 / 表格按 append-only 原样保留，旧数字仅作历史记录，以本声明为准。

---

## ⚠️ 最终口径覆盖声明（2026-11-19 · v456/v458/v459 更新）

> 本文件原有「2026-11-18 · v439」覆盖块，其口径已再次过时（当时 Lift 尚在 v3-c 80% 时代）。**最新口径**：
>
> - **必做 Lift：20/20（100%，v456）**——agentview + 腕部相机 6ch、训练 16000 步（预注册 SHA `dc2d7941…`），
>   固定 TEST 9000–9019 一次盲测 20/20，独立复核 all_pass；
> - **选做 PushT：19/20（95%，v448）达标不变**；
> - v457（12ch）/ v458（跨 checkpoint 集成 TIE）/ v459（细化 α 网格门槛阴性）三轮诚实阴性，**集成轴已闭合**；
>   TEST 带（10000–10019）盲测保持 4 次未新增，多重比较已披露；
> - 成绩链：base ACT 5% → VGE-3D 25% → v3-c 锁存 80% → v450 标定修正 90% → **v456 100%**；
>   PushT 4/20 → 7/20 → 13/20 → 18/20 → **19/20**（固定测试集观察值，非总体显著性声明）。
>
> 权威文件：[../00_提交说明_按老师要求.md](../00_提交说明_按老师要求.md) · [V456_Lift腕部相机长步数涨分披露.md](V456_Lift腕部相机长步数涨分披露.md) · [../01_课程设计报告/PJ7_第五十二轮探索_v458v459_跨checkpoint动作集成闭合.md](../01_课程设计报告/PJ7_第五十二轮探索_v458v459_跨checkpoint动作集成闭合.md)。
>
> 本文件全文（含下方 2026-11-18 覆盖块与正文）按 append-only 原则保留，仅供追溯，不予改写。

---

> ## ⚠️ 最终口径覆盖声明（2026-11-18 · v439 更新）
>
> 本文件为**历史版本 / 历史探索记录**。老师第 11 页要求「所选环境须支持 Lift 与推 T 任务」，
> 旧 PushT 方案使用 gym-pusht + LeRobot，与 Lift 的 robosuite + MuJoCo 不是同一环境；
> 旧文中的 **17/20、Tier 1、选做达标** 等结论**已全部撤回**，不得作为最终答辩口径。
>
> **最终口径**：Lift 与 PushT 已在**同一套 robosuite / MuJoCo** 中重做；
> 脚本 oracle 17/20 只是特权上界；同一环境 PushT ACT 经 v430→v431→v439→v448 逐级涨分，最终 **19/20（95%）**，**选做达标**（固定测试集观察值，n=20 CI 重叠，非总体显著性声明）。权威口径见 V448 单一环境涨分说明。
> 权威说明见 [`04_合规说明/单一环境重做说明.md`](../04_合规说明/单一环境重做说明.md)，
> 逐条对照见 [`00_提交说明_按老师要求.md`](../00_提交说明_按老师要求.md)。
>
> 下方原文按 append-only 原则保留，仅供追溯，不予改写。

---

# PJ7 课程设计：方法与工具引用清单

> 说明：本清单列出本项目**实际使用/直接依据**的方法、环境与工具。
> 课程论文中的正式参考文献表应以课程模板要求为准，由组员核定后统稿；
> 本文件不编造页码、DOI 或未核实的书目细节。

## 1. 任务环境与基线

- **PushT / gym-pusht**：`gym_pusht/PushT-v0`，
  `obs_type="pixels_agent_pos"`，96×96 RGB + `agent_pos`。
  环境源码 `gym_pusht/pusht.py` 中
  `reward = clip(coverage / success_threshold, 0, 1)`、
  `terminated = is_success = coverage > 0.95`（阈值 0.95）。
  本项目的**冻结判据**与之不同：`coverage >= 0.90` 连续 5 步、
  300 步内完成；二者不可直接比较，已在
  `CRITERION_LINEAGE_DISCLOSURE.md` 中显式披露。
- **ACT / ALOHA 系模仿学习基线**、**Diffusion Policy** 等为本项目
  选做实验对照时引用的公开策略范式；具体实现以本项目 `scripts/`
  中冻结的 runner 为准。
- 课程任务书：`2026202701-ICE50015.02-机器学习.doc`（工作区根目录）。

## 2. 统计方法（本项目所有裁决均基于预注册冻结的口径）

- **McNemar 精确双尾检验**：配对二分类结果比较；
  实现为 `scipy.stats.binomtest(min(n01,n10), n01+n10, 0.5,
  alternative="two-sided")`。
- **Holm 逐步校正**：每个池内单一族，`m` 在预注册中冻结
  （v3.92 为 m=8/池）；仅描述性、不提名 Tier。
- **Wilson score 95% 置信区间**：比例估计；
  不同轮次裁决器冻结的 z 常数不同（v3.89 用 1.96，
  v3.93 用 1.959963984540054），该差异已由
  `1239d` 与 `1242` 的诊断/复核显式登记，未改写任何数字。
- **分层配对 bootstrap**：`B=10000`、固定 seed、
  仅给描述性 CI，**不计算 bootstrap p 值**。
- **floor guard / 低功效门**：discordant 对不足时判为
  `INCONCLUSIVE_LOW_POWER`，只可收紧、不可放宽；
  低功效不是「无效应」的证据。
- **种子新颖性**：解析式扫描历史 JSON 的 seed / seed 数组 /
  `range(a,b)` / `--seeds`，浮点数与 bootstrap seed 不算冲突。

## 3. 软件与计算环境

- Python 3.11（远端 `.venv`、` .venv_pusht` 两个虚拟环境）。
- `numpy`、`scipy`、`matplotlib`、`Pillow`（300 DPI 图与渲染复核）。
- `gymnasium` / `gym_pusht`（PushT 环境）。
- 远端路径 `/personal/wy/13_PJ7_Lift_ACT/`，
  本地扁平镜像 `D:/机器学习/pj7_remote/results/`。
- 图统一 300 DPI，pHYs 实测 dpi 约 `[300, 300]`，
  并有独立的人工看图登记（`V393_VISUAL_REVIEW_REGISTRATION.md`）。

## 4. 本项目自产的、需在论文中自引的内部材料

以下均位于 `results/`，撰写论文时按章节自引即可：

- 冻结主效应与确认集说明、各轮预注册与 verdict JSON。
- `V386_V393_MECHANISM_SYNTHESIS.md`（机制综合报告）。
- `V392_CRITERION_LINEAGE_CONCORDANCE.md`、
  `V392_CRITERION_SOURCE_ATTRIBUTION.md`（判据谱系与源码归因）。
- `V393_OBSERVATION_WINDOW_TRUNCATION.md`、
  `V393_BOUNDARY_DIAGNOSIS.md`（前瞻反事实与边界诊断）。
- `CROSS_SURFACE_VERDICT_AUDIT.md`、
  `POWER_MDE_DISCLOSURE.md`、`CRITERION_LINEAGE_DISCLOSURE.md`、
  `METADATA_DRIFT_DISCLOSURE.md` 等审计披露。
- `DELIVERY_COMPLIANCE_CHECKLIST_V393.md`、
  `AI_USAGE_DISCLOSURE.md`、`FULL_DELIVERY_MD5_V393.json`。

## 5. 待组员核定

- 正式参考文献的排版格式（课程模板要求）。
- 是否需要补充外部 GitHub / 论文调研的完整书目信息；
  本清单只登记**已在本项目代码与报告中实际出现**的条目。
