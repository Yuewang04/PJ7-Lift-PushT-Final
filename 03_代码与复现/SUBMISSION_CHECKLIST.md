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
> 权威文件：[../00_提交说明_按老师要求.md](../00_提交说明_按老师要求.md) · [../04_合规说明/V456_Lift腕部相机长步数涨分披露.md](../04_合规说明/V456_Lift腕部相机长步数涨分披露.md) · [../01_课程设计报告/PJ7_第五十二轮探索_v458v459_跨checkpoint动作集成闭合.md](../01_课程设计报告/PJ7_第五十二轮探索_v458v459_跨checkpoint动作集成闭合.md)。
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

## 单一环境重做自查（2026-11-16，优先级高于下方历史 28/28）

| 编号 | 核查项 | 结论 | 证据 |
|---|---|---|---|
| S1 | Lift 与 PushT 是否在同一仿真栈 | ✅ robosuite 1.5.2 + MuJoCo 3.3.7，共用 Panda / agentview / OSC_POSE | `single_env_rebuild/pusht_single_env.py`、`00_smoke_test.py` |
| S2 | PushT 示范是否重新采集 | ✅ 60 条成功示范，压缩 50 条归档 | `single_env_rebuild/pusht_demos_meta.json`、`pusht_demos_50_compact.hdf5` |
| S3 | ACT 是否重新训练 | ✅ 20 / 50 两档，4000 步，checkpoint 已归档 | `single_env_rebuild/act_pusht_n20_seed1111.pt`、`act_pusht_n50_seed1111.pt`、`train_pusht_*.json` |
| S4 | 测试初态与判据是否事前固定 | ✅ seed 10000..10019；coverage ≥ 0.85、距离 ≤ 0.025、朝向 ≤ 0.25、连续 10 步、250 步上限 | `single_env_rebuild/eval_pusht_single.json::protocol` |
| S5 | 旧 17/20 Tier 1 是否撤回 | ✅ README、提交说明、报告/PPT 顶部更正页、合规说明均已标注撤回 | `04_合规说明/单一环境重做说明.md` |
| S6 | 新结论是否如实发布 | ✅ oracle 17/20 仅特权上界；ACT 经 v439/v448 涨分至 19/20（95%），选做达标 | 同上 §5 |
| S7 | 5 人姓名 / 学号 / 占比 | ❌ 待组员本人填写（不虚构） | `04_合规说明/CONTRIBUTION.md` |

---

# PJ7 提交物自查清单（历史版本，由 `31_submission_audit.py` 自动生成）

> 核查结论：**28/28 项通过**，全部通过。
> 本清单只读核对文件、章节、引用与占位，不重跑实验、不改写任何结果数字。

| 编号 | 课程要求 / 核查项 | 结论 | 核查详情 | 证据位置 |
|---|---|---|---|---|
| R1 | PJ 报告覆盖任务、数据、方法、结果、分析、说明 | 通过 | 检出 13 个编号章节：[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]；1–13 齐全；含 §1.1 创新点索引 | PJ7_FULL_REPORT_v3.md / RESULT_v3.md |
| R2 | 说明含成员贡献（5 人）、AI 使用与引用来源 | 通过 | 报告 §13 三要素齐全；CONTRIBUTION.md 含可编辑 5 人分工表与引用来源；无残留分工占位文本 | PJ7_FULL_REPORT_v3.md §13 / CONTRIBUTION.md |
| R2b | 成员贡献为 5 个角色且各有可核验产物 | 通过 | 5 个角色齐全，姓名/学号/占比留空由组内确认（不虚构人名） | CONTRIBUTION.md |
| R3 | 可运行代码（含核心模块、00–80 编号脚本与 figure_style.py） | 通过 | 共 93 个 .py，其中编号脚本 89 个；核心模块 齐全 | scripts/ |
| R3b | README 含环境、运行步骤与复现命令 | 通过 | README_v3.md 含环境/一键复现；报告 §12 含逐条命令（含本自查脚本） | README_v3.md / PJ7_FULL_REPORT_v3.md §12 |
| R3c | 复现命令指向真实存在的脚本 | 通过 | 引用 68 个脚本，全部存在 | PJ7_FULL_REPORT_v3.md §12 / README_v3.md |
| R4 | 数据：来源、处理与训练/验证/测试划分 | 通过 | 示范 HDF5 / 元数据齐全；固定测试初态与 RNG 同步口径写入 common.py | `env_check.json`、`demos_meta.json`、`lift_demos.hdf5`、`cal_meta.json`、`cal_variants_meta.json`、`vis3d_meta.json` |
| R5 | 公平评测：固定成功阈值/时长/初态，同步全部 RNG | 通过 | common.py 同步 env.rng / placement_initializer / sampler.rng；报告 §2 固定判据；评测原始结果保留 | common.py / eval_summary.json / PJ7_FULL_REPORT_v3.md §2 |
| R6 | 基线 / 对比方案 / 消融 / 可控干预齐备 | 通过 | 9 组对照与干预结果文件全部存在 | `eval_v3_cal.json`、`eval_v3_variants.json`、`intervention.json`、`eval_v3_adaptive_call.json`、`eval_v3_adaptive_aar2.json`、`eval_v3_multiseed.json`、`eval_v3_holdout.json`、`eval_v3_imgaug.json`、`latch_audit.json` |
| R7 | 统计严谨性：Wilson / McNemar / bootstrap / Fisher，数字可追溯 | 通过 | stats_v3.json 含 paired_tests, multi_seed, svsr, cac；报告页脚列出 16 个来源 JSON，全部可定位 | stats_v3.json / summary_v3.csv / PJ7_FULL_REPORT_v3.md 页脚 |
| R7b | 报告数字由 JSON 驱动而非手写 | 通过 | 报告由 24_make_report_v3.py 从 04_eval/*.json 生成；含数据来源清单 | scripts/24_make_report_v3.py |
| R8 | 结果图表齐备、真实帧分辨率达标且引用一致 | 通过 | 05_report/ 下 21 张 fig_v3_*.png（含 12 张 v3.3/v3.5/v3.6/v3.7/v3.8/v3.9/v3.10/v3.11 新增）；报告引用 20 张全部存在；504×504 真实闭环帧 30 张 + 无标注纯帧 27 张；分辨率 达标 | 05_report/fig_v3_*.png / 04_eval/samples*/*.png |
| R9 | 成功 / 失败案例与 rollout 演示 | 通过 | 失败案例图、成功/失败 rollout GIF 与对照图齐备 | `fig_failures.png`、`rollout_v3_seed9004.gif`、`rollout_v3_comparison_seed9004.gif`、`rollout_v3_sheet_seed9004.png`、`rollout_baseline_fail.gif` |
| R10 | 创新点：预注册机制实验与训练侧创新，负面结果保留 | 通过 | 11 个预注册 / 梯度 / 权重校验 / CAC 五条件结果文件齐备 | `svsr_preregistration.json`、`cac_preregistration.json`、`seed_fail_diagnose.json`、`eval_v3_svsr.json`、`cac_gradient_probe.json`、`cacn_weight_check.json` 等 |
| R10b | v3.3 新增创新：样本级可视化 + 预注册跨种子方法 | 通过 | 样本卡 JSON、跨种子集成结果与评测前预注册文件齐备，含 8 个条件与 H1 机制检验 | `ensemble_preregistration.json`、`eval_v3_ensemble.json`、`sample_cards.json` |
| R10c | v3.5 新增创新：真实高清帧 + SCGR 预注册机制 + 口径审计 | 通过 | 504×504 真实渲染重放的物理状态偏差为 0；SCGR 5 条件 + 预注册判定 + 配对检验齐备；报告含 §1.2 创新总览 / §6.9 / §10.1 / §10.2 | `hires_frames.json`、`scgr_preregistration.json`、`eval_v3_scgr.json`、`expert_baseline.json` / PJ7_FULL_REPORT_v3.md |
| R11 | Pre 汇报材料：34 页可编辑 PPT + 提纲 | 通过 | PJ7_v3_Pre_CAC.pptx 检出 34 页；提纲存在；无残留占位文本 | PJ7_v3_Pre_CAC.pptx / PRE_OUTLINE_v3.md |
| R11b | Pre 材料含成员贡献与 AI 使用说明 | 通过 | P13 含 5 角色分工与 AI 辅助说明（引用来源指向报告 §13） | PJ7_v3_Pre_CAC.pptx P13 |
| R12 | 推 T 进阶选做：负面结果、专家基线与阈值口径审计 | 通过 | 0/20 全失败保留，附开环动作预测误差、常量基线、206 条官方示范专家基线、0.5–0.95 阈值敏感性扫描与完成度自评表 | `diagnose_v3.json`、`eval_pusht.json`、`pusht_meta.json`、`fig_v3_pusht.png`、`expert_baseline.json`、`fig_v3_pusht_expert.png` |
| R13 | 模型权重可复现、数量可核 | 通过 | 5 个最终 PushT 权重均在 `03_代码与复现/single_env_rebuild/`；权威 v439 权重为 `act_pusht_v439_term120_48k.pt` | `03_代码与复现/single_env_rebuild/*.pt`、`04_合规说明/CHECKPOINT_ARCHIVE_NOTE.md` |
| R14 | v3.6 推 T：预注册正面结果链 + 负面结果保留 + 真实帧证据 | 通过 | 评测前预注册 P1–P4/C1–C6 齐备；固定测试初态上 3 个新条件共 6 次非零成功，原 RGB-ACT 与 Mask-ACT 消融 0/20 保留；Wilson/McNemar 与 9 张实测 680×680 环境原生渲染帧齐备，报告中的尺寸表述与实测一致；报告含 §10.3/10.4/10.5 与 19 项创新索引 | `pusht_formal_preregistration.json`、`pusht_formal_summary.json`、`eval_pusht_vnn.json`、`eval_pusht_vse.json`、`mpc_teacher_formal.json`、`eval_pusht_mask.json`、`alignment_probe.json`、`replay_probe.json`、`fig_v3_pusht_breakthrough.png`、`fig_v3_pusht_trajectory.png`、`fig_v3_pusht_v37.png` / 06_pusht/pusht_frames/*.png / PJ7_FULL_REPORT_v3.md |
| R15 | v3.7 推 T：口径纠偏 + 可解性上限证伪链 + 诚实承认未突破 | 通过 | 10 组新配置全部只在训练初态开发且平均最大覆盖均 < 0.70（全组最高 0.6832 来自仅 3 个 episode 的 CEM_SEQ 小样本；≥10 episode 的条件中最高 0.6706）；视觉位姿 π/2 坐标系偏置被纠正、主口径终止悬崖有 1 个真实轨迹佐证；报告含 §10.6/§10.7 与 19 项创新索引；9 个 47–56 脚本齐备；明确声明未产生新的测试集成功率、未超过 v3.6 的 2/20 | `visual_pose_cal.json`、`termination_cliff_audit.json`、`pusht_v37_diagnostics.json`、`control_probe_follow.json`、`rhc_tune_B.json`、`cem_tune_A.json`、`geom_tune_A.json`、`ego_tune_A.json` / scripts/47–56 / PJ7_FULL_REPORT_v3.md |
| R16 | v3.8：SR-H 原创方法 + 预注册独立确认集 + 诚实泛化边界 | 通过 | 确认初态 11000..11019 从未使用过，预注册 mtime 2026-11-06T18:13:07.099290 早于评测开始 2026-11-06T18:14:48.080471（两者都写进结果 JSON）；SR-H40 在确认集 2/20 且连续指标 0.4151 高于单步检索与 VSE；报告明确写出 0.7269→0.4151 泛化落差、McNemar p=0.5 不显著、选做仍未达成，原测试集 10000..10019 数字原样保留、未重新评测；21 张 300 DPI 图由 figure_style.py 统一，改图走 --redraw-only/--figures-only、零 episode 重跑 | `srh_holdout2_preregistration.json`、`srh_holdout2_formal.json`、`srh_train_tune.json`、`srh_train_tune_largeH.json`、`srh_train_ablation_k4.json`、`srh_train_ablation_follow.json` / scripts/58,59,figure_style.py / fig_v3_srh.png / PJ7_FULL_REPORT_v3.md §10.8–10.10 |
| R17 | v3.9：三假设证伪 + DR/BH 控制律 + 第三组预注册盲测 + 诚实不显著结论 | 通过 | 全新 DEV 初态 7000..7039 上 DAR 0.2026 / CG 0.3767 均证伪、DR 0.5348 成立（基线 0.4984）；2×2 消融冻结 DR_BH；holdout-3 初态 12000..12019 预注册 mtime 2026-11-06T19:42:25.460454 早于评测开始 2026-11-06T19:42:41.538884；冻结条件 5/20、mmc 0.4061 vs 同组 SR-H40 3/20、0.353；但 McNemar p=0.6875、配对 bootstrap 95% CI [-0.1533, +0.2689] 跨 0，报告明确写出不显著、选做仍未达成，前两组初态结果原样保留、不合并；21 张 300 DPI 图、34 页可编辑 PPT、30 项创新索引 | 06_pusht/v39_holdout3_{preregistration,formal}.json / dar_cg_dev.json / bh_sr_dev.json / scripts/60–63 / fig_v3_v39.png / PJ7_FULL_REPORT_v3.md §10.11–10.12 |
| R18 | v3.10：专家示范可解性上限 + 三条路线两条证伪 + OCVC-SR + 第四组硬断言预注册盲测 + 诚实不显著结论 | 通过 | 零 rollout 审计 206 条专家示范：仅 10 条曾连续 5 步 r≥0.90、0 条触发官方 is_success（背景证据，不改口径）；DEV 8000..8039 上 GSBC 5 配置全 0/40、ELDR 最佳 3/40 均证伪，OCVC 倒 U 型成立（w=1.5 掉到 1/40）；holdout-4 硬断言 13000..13019 从未使用（冲突 0 个），15 候选按事前规则冻结 OCVC_10_DRBH；预注册 mtime 2026-11-06T20:18:20.004687 早于评测开始 2026-11-06T20:18:47.497525；同组 6/20、mmc 0.6289250000000001 优于全部前代对照；但 McNemar p=0.375、bootstrap 95% CI [-0.0450, +0.3614] 跨 0，报告如实写不显著、前三组不合并、禁止跨组比较、天花板不替换主口径；21 张 300 DPI 图、34 页可编辑 PPT、30 项创新索引 | 06_pusht/v310_demo_ceiling.json / v310_{gsbc,ocvc,eldr}_dev.json / v310_holdout4_{preregistration,formal}.json / scripts/64–69 / fig_v3_v310.png / PJ7_FULL_REPORT_v3.md §10.13–10.14 |
| R19 | v3.11：反事实分支状态保真根因 SFC + DCF 示范热启动 + 视觉状态可部署策略 + 教师/可部署严格分离 | 通过 | 分支预测 vs 真实 env.step reward 最大绝对误差 0.24379 → 0.0（只改 angle/CoG position 写入顺序）；离线 SE(2) 标定 240 个 DEV 状态把质心误差中位数 43.06 px → 5.46 px；DEV 15000..15039：FULL 19/40、NO_CEM 10/40、NO_SFC 15/40、NO_PARK 16/40，NO_BAND 与 FULL 持平作为可信负面结果保留；视觉状态版 DCF_V/DCF_VV 各 13/40，只读 RGB + agent_pos + 标量 reward，特权教师仅作背景上限；scripts/70–77 齐备、21 张 300 DPI 图 | 06_pusht/v311_{bacs_probe,visual_se2_cal,holdout5_*}.json / v311_dev_*.json / scripts/70–77 / fig_v3_v311.png / PJ7_FULL_REPORT_v3.md §10.15 |
| R20 | 第五组预注册盲测 + 诚实负面结论 + 初态方差量化 + 路由假设 DEV 证伪 + 零 episode 停止决策 | 通过 | 硬断言 14000..14019 从未使用（冲突 0 个，扫描 411 个 JSON seed 值）；预注册 mtime 2026-11-06T21:19:00.054181 早于评测 2026-11-06T21:19:20.314612；8 条件一次盲测，冻结 DCF_VV 5/20、0.583375 明显低于同组上代 OCVC 13/20、0.78398；McNemar p=0.076813、bootstrap 95% CI [-0.4265, +0.0312] 跨 0，按预注册判定新机制失败，教师上限不替换可部署分数；同一个 OCVC 在 holdout-4 6/20、holdout-5 13/20，量化 20-seed 块方差；8 条件全并集 18/20、两可部署代表并集 17/20；kNN 路由 DEV LOO 15/40 = 直接选 OCVC 15/40（增益 0），假设在 DEV 被证伪，80 落盘停止决策、不消耗第六组初态、冻结文件不改（该停止仅约束 kNN 路由器，见 §10.17 与 R21）；21 张 300 DPI 图、34 页可编辑 PPT、30 项创新索引 | 06_pusht/v311_holdout5_{preregistration,formal}.json / v312_router_{dev,frozen}.json / v312_router_stop_decision.json / scripts/78–80 / fig_v3_v311.png / PJ7_FULL_REPORT_v3.md §10.16 |
| R21 | v3.13：CAP 反事实动作组合 + 第六组预注册盲测 + 四条硬准则逐条判定 + 教师/可部署分离 | 通过 | DEV 16000..16039 与盲测 17000..17019 由同一评测器 82 实跑；冻结规则在 DEV 之前写死，赢家 CAP_REFINE；预测/真实带内停留 Pearson r=0.7924 （404 段）；硬断言新初态冲突 0 个、预注册 mtime 2026-11-06T22:48:25.890819 早于评测 2026-11-06T22:48:41.056033；冻结 CAP_FROZEN 7/20、0.652345 vs 同组 OCVC 7/20、0.568；McNemar p=1.0、bootstrap Δ=+0.0843 CI [-0.1032, +0.2714]；四条准则通过 0/4 -> 如实判负面，教师上限排除出比较，旧五组不重测不合并、不开第七组；scripts/81–84 齐备、21 张 300 DPI 图、34 页可编辑 PPT、30 项创新索引 | 06_pusht/v313_{dev_spec,dev_formal,holdout6_preregistration,holdout6_formal}.json / scripts/81–84 / fig_v3_v313.png / PJ7_FULL_REPORT_v3.md §10.17 |

## 一键复现自查

```bash
cd /personal/wy/13_PJ7_Lift_ACT
.venv/bin/python scripts/31_submission_audit.py
```

## 唯一需要人工填写的内容

报告 §13 与 `CONTRIBUTION.md` 中 **5 位组员的姓名、学号与贡献占比**由组内确认后填写，
本清单与所有实验文件均不含虚构人名；其余交付物已全部生成并核查。

> v3.21 更新：下方 28/28 是 **v3.13 的冻结自查结果，原样保留、不覆盖**。
> v3.21 的最终 additive 自查见 `06_pusht/v321_final_audit.json`
> （覆盖冻结 spec / 预注册哈希绑定、种子新颖性、四条硬准则逐字、
> 教师排除、协议偏离披露、v3.22 负面证据、v3.23 DEV-only 边界、
> 接口补丁可审计性）。最终报告 `05_report/PJ7_FINAL_REPORT_v321.md`。

## 追加项 R22 · v3.39 CVR（第十七类机制，负面结果如实发布）

| 项 | 判定 | 依据 |
| --- | --- | --- |
| 预注册先于一切 v3.39 episode | 通过 | `06_pusht/v339_cvr_preregistration.json`，`prior_v339_artefacts=0`，内容自证 sha `889abac7…` 未改；926 文件 / 6211 历史声明 seed / 168 新 seed 交集 `[]` |
| runner 谱系与位一致 | 通过 | `282` 从冻结 `242_pusht_rpr.py` 做 12 处精确替换派生 `283_pusht_cvr.py`；冻结 `110` / `242` 未改；off 位一致 `0 mismatch / 19 字段 × 8 CAL seed`；三档真实恢复 `4 / 4 / 6` 次 |
| 校准期纪律 | 通过 | CAL `73000..73007` 永久排除；短程 `pred_peak` 可能误判长程自恢复的顾虑**如实披露且未改任何规则、未拿它选臂** |
| DEV 与选臂 | 通过 | 两池各 40 全新配对 seed；三档 net `-5 / -1 / +0`；全部 `eligible=False` → `no_nondegrading_arm=True`、DEV 硬封顶激活；选中 `CVR_HIGH`（`t_late=120`）；`285 DEV CHECKS 8/8`、`285b STAGE2 GATE 17/17`，`blind_prior=0` |
| 唯一一次预注册盲测 | 通过 | `OFF 53/80 → CVR 48/80`；`gained 8 / lost 13 / net -5`；McNemar `p=0.383310`；bootstrap 95% CI `[-0.1750, +0.0500]`；C1–C5 `0/5` |
| 裁决与不变项 | 通过 | **`TIER-3 NEGATIVE (0/4)`**；`45/60 = 75%`、第七组 Tier 1、教师 `90%`、v3.22–v3.38 全部历史数字与 Tier 未改；DEV 永不并入主效应 |
| 交付一致性 | 通过 | 50 页可编辑 Pre（零 `.svg`、页脚 `/50`、slide49 真实 300 DPI PNG）、`fig_v3_v339_cvr.png` / `ppt_cvr.png`（均 300 DPI）、`290_v339_audit.py` / `291_v339_final_gate.py`、最终 tgz 全量 md5 |
| **自查总判定** | **通过（合规与一致性全绿；机制效果为负面，如实发布）** | **不以流程完成冒充效果提升**：本轮绝对成功率未提高，`TIER-3 NEGATIVE (0/4)` 即最终结论 |

> 说明：上表 R8 / R11 / R17 等历史行中的「21 张图 / 34 页 PPT」是对应版本
> 当时的真实状态，按 append-only 原样保留，不回填、不改写；当前状态见
> `CONTRIBUTION.md` 的「版本一致性说明（v3.39 追加）」。


## 版本一致性说明（v3.40 追加，append-only）

历史交付文档中出现过的「34 页 PPT / 21 张图」属于 **v3.13 时期**口径，
按「不回填历史数字」原则**保留原文不改**。当前版本以
`v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为 **51 页**，
v3.40 新增 2 张 300 DPI PNG（`fig_v3_v340_objective.png`、`ppt_v340.png`）。
本节只做追加说明，不修改任何既有表格、数字或结论。


## 版本一致性说明（v3.41 / v3.42 追加，append-only）

历史交付文档中出现过的「34 页 PPT / 21 张图」属于 **v3.13 时期**口径，
以及 v3.40 说明里的「51 页」，按「不回填历史数字」原则**保留原文不改**。
当前版本以 `v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为
**53 页**，v3.41 / v3.42 共新增 4 张 300 DPI PNG
（`fig_v3_v341_chunk.png`、`fig_v3_v342_reanchor.png`、
`ppt_v341.png`、`ppt_v342.png`）。本节只做追加说明，
不修改任何既有表格、数字或结论。


## 版本一致性说明（v3.43 追加，append-only）

历史交付文档中出现的「34 页 PPT / 21 张图」「51 页」「53 页」属于各自版本当时口径，
按「不回填历史数字」原则**保留原文不改**。当前版本以
`v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为 **55 页**，
v3.43 新增 4 张 300 DPI PNG
（`fig_v3_v343_pbma.png`、`fig_v3_v343_blind.png`、
`ppt_v343a.png`、`ppt_v343b.png`）。
本节只做追加说明，不修改任何既有表格、数字或结论。


## 版本一致性说明（v3.44 追加，append-only）

历史交付文档中出现的「34 页 PPT / 21 张图」「51 页」「53 页」「55 页」
属于各自版本当时口径，按「不回填历史数字」原则**保留原文不改**。当前版本以
`v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为 **57 页**，
v3.44 新增 4 张 300 DPI PNG
（`fig_v3_v344_tdb.png`、`fig_v3_v344_blind.png`、
`ppt_v344a.png`、`ppt_v344b.png`）。
本节只做追加说明，不修改任何既有表格、数字或结论。


## 版本一致性说明（v3.45 追加，append-only）

历史交付文档中出现的「34 页 PPT / 21 张图」「51 页」「53 页」「55 页」「57 页」
属于各自版本当时口径，按「不回填历史数字」原则**保留原文不改**。当前版本以
`v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为 **59 页**，
v3.45 新增 4 张 300 DPI PNG
（`fig_v3_v345_orb.png`、`fig_v3_v345_blind.png`、
`ppt_v345a.png`、`ppt_v345b.png`）。
本节只做追加说明，不修改任何既有表格、数字或结论。


## 版本一致性说明（v3.46 追加，append-only）

历史交付文档中出现的「34 页 PPT / 21 张图」「51 页」「53 页」「55 页」「57 页」
「59 页」属于各自版本当时口径，按「不回填历史数字」原则**保留原文不改**。
当前版本以 `v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为 **61 页**，
v3.46 新增 4 张 300 DPI PNG
（`fig_v3_v346_tbf.png`、`fig_v3_v346_blind.png`、
`ppt_v346a.png`、`ppt_v346b.png`）。本节只做追加说明，不修改任何既有表格、
数字或结论。


## 版本一致性说明（v3.47 追加，append-only）

历史交付文档中出现的「34 页 PPT / 21 张图」「51 页」「53 页」「55 页」「57 页」
「59 页」「61 页」属于各自版本当时口径，按「不回填历史数字」原则**保留原文不改**。
当前版本以 `v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为 **63 页**，
v3.47 新增 4 张 300 DPI PNG
（`fig_v3_v347_cep.png`、`fig_v3_v347_meta.png`、
`ppt_v347a.png`、`ppt_v347b.png`）。本节只做追加说明，不修改任何既有表格、
数字或结论；**Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升**。

[v3.49] 追加 IBC 归因实验证据链：4 张 300 DPI 图、报告 §10.48 / 状态 §26 / README、唯一盲测裁决、七轮元分析、独立审计与归档。本轮为负面/中性结果，如实发布；未拿 v3.48 结果调参。五人姓名/学号/占比仍为占位，未获授权不代填。

[v3.50] TCA 轮：外部源码调研 + 第四承重面 + 唯一预注册盲测 （TIER-3 NEGATIVE (2/5)，无提分）。详细见报告 §10.49 / 状态 §27。五人姓名 / 学号 / 占比仍需本人确认后填写，本轮未代填。
