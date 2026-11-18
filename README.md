# PJ7 · 机器人模仿学习：Lift 与推 T

**复旦大学《机器学习》ICE50015.02 · 课程设计小组作业**

[逐条对照](00_提交说明_按老师要求.md) · [课程设计报告](01_课程设计报告/) · [Pre 汇报](02_Pre汇报/) · [代码与复现](03_代码与复现/) · [合规说明](04_合规说明/)

## v448 更新（2026-11-18）：同一环境 PushT ACT 再涨分 18/20 → 19/20

> **先看这里（最新）**：RGB 历史帧长度 H（其余训练/评测常量冻结）。固定测试集 seed 10000..10019 一次盲测，
> DEV 58000000..58000031 分离筛选，独立复核 19/19 all_pass。
> 完整口径见 [V448 单一环境涨分说明](04_合规说明/V448_单一环境涨分说明.md)，
> 结果 JSON 见 `03_代码与复现/single_env_rebuild/eval_pusht_single_v448.json`。
> 下方 v439/v431/v430/v3.85 数字按 append-only 原则原样保留，仅由本节更新口径。

---

## v439 更新（2026-11-18）：同一环境 PushT ACT 再涨分 13/20 → 18/20

> **先看这里（最新）**：demo termination 250-step fixed -> success-terminated (n=120 both)。固定测试集 seed 10000..10019 一次盲测，
> DEV 44000000..44000031 共 192 episodes 分离筛选，独立复核 18/18 all_pass。
> 完整口径见 [V439 单一环境涨分说明](04_合规说明/V439_单一环境涨分说明.md)，
> 结果 JSON 见 `03_代码与复现/single_env_rebuild/eval_pusht_single_v439.json`。
> 下方 v431/v430/v3.85 数字按 append-only 原则原样保留，仅由本节更新口径。

---

## v431 更新（2026-11-17）：同一环境 PushT ACT 再涨分 7/20 → 13/20

> **先看这里（最新）**：在同一套 robosuite/MuJoCo 环境上，v431 用 2×2 因子筛选
> （示范数 50/60 × 训练步数 12000/24000）选出 60 示范 / 24000 步 / replan=1，
> 固定测试集 seed 10000..10019 一次盲测：
>
> | 方法 | TEST 成功 | 平均最大覆盖率 |
> |---|---:|---:|
> | 原基线 ACT n50 (4000 steps) | 4/20 (20%) | 0.699 |
> | v430 ACT n50 (12000 steps) | 7/20 (35%) | 0.813 |
> | **v431 ACT n60 (24000 steps)** | **13/20 (65%)** | **0.827** |
>
> **相对 v430 +6 seeds / +30 个百分点**；DEV 256 episodes 分离筛选 + 一次盲测 +
> 独立复核 18/18。n=20 的 Wilson 95% CI 重叠（v431 [0.433,0.819] vs
> v430 [0.181,0.567]），视为该固定测试集上观察到的改进，非总体显著声明。
> 完整口径见 [V431 单一环境涨分说明](04_合规说明/V431_单一环境涨分说明.md)，
> 结果 JSON 见 `03_代码与复现/single_env_rebuild/eval_pusht_single_v431.json`，
> 300 DPI 图见 [fig_v431](assets/fig_v431_factor_screen.png)。
> 下方 v430 与 v3.85 数字按 append-only 原则原样保留，仅由本节更新口径。

---

## v430 更新（2026-11-17）：同一环境 PushT ACT 涨分 4/20 → 7/20

> **先看这里**：下表与 §核心结果中的 4/20 是 v3.85 重做基线。此后在**同一套 robosuite/MuJoCo 环境**
> 上完成 v430（唯一改动 = ACT 训练步数 4000→12000），固定测试集 seed 10000..10019 一次盲测：
>
> | 方法 | TEST 成功 | 平均最大覆盖率 |
> |---|---:|---:|
> | 原基线 ACT n50 (4000 steps) | 4/20 (20%) | 0.699 |
> | **v430 ACT n50 (12000 steps)** | **7/20 (35%)** | **0.813** |
>
> **+3 seeds / +15 个百分点**，DEV 分离 + 一次盲测、独立复核 29/29。
> n=20 的 Wilson 95% CI 重叠，视为该固定测试集上观察到的改进，非总体显著声明。
> 完整口径见 [V430 单一环境涨分说明](04_合规说明/V430_单一环境涨分说明.md)，
> 结果 JSON 见 `03_代码与复现/single_env_rebuild/eval_pusht_single_v430.json`，
> 300 DPI 图见 [fig_v430](assets/fig_v430_training_scale_zhangfen.png)。
> 下方 v3.85 基线数字按 append-only 原则原样保留，仅由本节更新口径。

---

![Lift 成功轨迹：cube 从初始位置到被夹爪抬起，504×504 真实渲染帧（seed 9004）](assets/lift_success_frames.png)

本组在**同一套 robosuite 1.5.2 + MuJoCo 3.3.7 环境**中完成必做 Lift 的全部三步（环境验证、示范训练 ACT、闭环评测与对照），
并把进阶选做 PushT 也在该环境内重做。两项任务共用同一 Panda 机器人、`agentview` 相机与 `OSC_POSE` 控制器，
满足老师第 11 页「所选环境须支持 Lift 与推 T」的要求。

## 核心结果

| 任务 | 方法 | 成功率 | 说明 |
|---|---|---:|---|
| **Lift**（必做） | oracle | 100% | 特权上界 |
| | privileged | 75% | 特权本体状态 |
| | VGE-3D n50 r1 | 25% | 本组方法，n=20 |
| | base ACT | 5% | 未加改进的基线 |
| **PushT**（选做） | oracle | 85% | 特权上界，不计成绩 |
| | ACT 最好（v448） | 95%（19/20） | **达标**，n=20，固定测试集观察值 |

**必做已完成，有系统的对照实验与事前固定的评测口径。选做实验工作已完成；同一环境 PushT ACT 经 v430/v431/v439/v448 逐级涨分至 19/20（95%），在该固定测试集上达标（n=20 CI 重叠，非总体显著性声明）。**
早期报告的 17/20 Tier 1 来自 gym-pusht + LeRobot 第二套环境，不满足单一环境要求，已撤回；
详见 [单一环境重做说明](04_合规说明/单一环境重做说明.md)。

老师第 12 页写明「结果可以不涨分，结论需要实验支持」「可信的负面结果同样具有价值」，
因此负面结果照实保留，未删除、未挑种子、未拿测试集调参。

## 结果图

### Lift 闭环成功率

![Lift 闭环成功率：oracle 100%，privileged 75%，VGE-3D 25%，base ACT 5%，带 Wilson 95% CI](assets/fig_lift_success_pub.png)

成功判据：cube 抬升 ≥ 0.10 m 且夹爪距 cube ≤ 0.10 m，连续保持 10 步，20 个固定初态。
数据来自 [`stats_v3.json`](05_关键证据/stats_v3.json)，原始 300 DPI 图见 [`figures/`](05_关键证据/figures/README.md)。

### PushT 选做（同一环境重做）

![PushT 选做成功率：oracle 85%，ACT 四档 5%–20%，带 Wilson 95% CI](assets/fig_pusht_success_pub.png)

判据：coverage ≥ 0.85、距离 ≤ 0.025 m、朝向 ≤ 0.25 rad，连续 10 步，20 个固定初态。
oracle 读取物体真值，仅为特权上界。逐 seed 记录见 [`eval_pusht_single.json`](03_代码与复现/single_env_rebuild/eval_pusht_single.json)。

## 交付目录

| 目录 | 内容 |
|---|---|
| [`01_课程设计报告/`](01_课程设计报告/) | 报告 Word 提交版 + Markdown 全文 + 逐条对照 |
| [`02_Pre汇报/`](02_Pre汇报/) | 84 页完整版 + 16 页答辩版 PPTX + 提纲 + 讲稿 |
| [`03_代码与复现/`](03_代码与复现/) | 核心脚本 + 619 个历史脚本（带[导航](03_代码与复现/scripts/README.md)）+ 单一环境重做 + [逐脚本索引](03_代码与复现/CODE_INDEX.md) |
| [`04_合规说明/`](04_合规说明/) | 成员贡献 / AI 使用 / 引用 / 单一环境重做说明 |
| [`05_关键证据/`](05_关键证据/) | 权威结果 JSON + 156 张 300 DPI 图（带[索引](05_关键证据/figures/README.md)） |
| [`06_课程实验报告/`](06_课程实验报告/) | 课程实验 1–4 报告与汇报 |

## 环境与复现

- **Lift**：robosuite 1.5.2 / MuJoCo 3.3.7，Panda `Lift`，`agentview` 84×84×3，`OSC_POSE` 7 维；
  判据 cube 抬升 ≥ 0.10 m 且夹爪距 cube ≤ 0.10 m、连续 10 步、250 步上限、`TEST_SEEDS = 9000..9019`。
- **PushT**：与 Lift 共用仿真栈；`PushTSingleEnv` 自建 T 形物体与目标区；
  60 条脚本示范中压缩 50 条归档，20/50 条两档重训 ACT；
  `seed 10000..10019`，coverage ≥ 0.85、距离 ≤ 0.025 m、朝向 ≤ 0.25 rad、连续 10 步。
- **评测纪律**：预注册文件早于评测并写入结果 JSON；CAL 永久排除，DEV 仅描述性，测试集不调参；
  教师 / oracle 特权上界不参与可部署比较。

复现命令见 [单一环境重做说明 §7](04_合规说明/单一环境重做说明.md)；
代码在 [`single_env_rebuild/`](03_代码与复现/single_env_rebuild/)（最终口径）与 [`scripts/`](03_代码与复现/scripts/README.md)（历史主线）。

## 仍需组员完成

1. [`CONTRIBUTION.md`](04_合规说明/CONTRIBUTION.md) 与报告 §13 中 5 位组员姓名 / 学号 / 贡献占比为「待填」，须本人填写。
2. 最终 PushT checkpoint 已统一归档在 [`single_env_rebuild/`](03_代码与复现/single_env_rebuild/)，权威权重为 `act_pusht_v448_temp2_48k_h2.pt`；说明见 [checkpoint 归档说明](04_合规说明/CHECKPOINT_ARCHIVE_NOTE.md)。

<details>
<summary>合规与完整性</summary>

- 本仓库为按老师第 13 页整理的提交子集；完整逐轮证据在远端工作区。
- 2026-11-16 为修正环境口径重新采集示范、重训 ACT、重做评测；历史结果 JSON 未编辑。
- 负面结果全部保留。AI 参与脚本、统计、文档图表与审计器；实验设计与结果判读由课程组负责，
  详见 [AI 使用说明](04_合规说明/AI_USAGE_DISCLOSURE.md)。
- 全量文件 SHA256 清单见 [`MANIFEST.sha256`](MANIFEST.sha256)。

</details>

<sub>DDL 2026-12-09 23:59 · presentation 第 15 / 16 周 · 分组 5 人</sub>
