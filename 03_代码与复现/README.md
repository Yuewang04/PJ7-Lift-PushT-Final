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
> **特别说明**：本文件第 6 节已重组为「6.1 最终口径成绩链 + 6.2 v321 时代早期历史数据」；
> 6.2 原表仅作历史记录（对应成绩链最前两环：base ACT 5%、VGE-3D 25%），未删改；
> 下方 v439 覆盖块中「oracle 17/20」为更早旧 PushT 时代的数字，均非最终口径
> （最终脚本 oracle 20/20 仅作特权上界参考，最终策略成绩见 6.1 与上方最新口径）。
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

# PJ7 · Lift ACT + 推 T（可复现实验包）

目录：`/personal/wy/13_PJ7_Lift_ACT`（远端）；本地副本见 `pj7_remote/results/`。

## 1. 环境版本

| 项 | 版本 |
|---|---|
| Python | 3.11 (miniforge3 `dl` 环境的 system-site-packages venv) |
| torch | 2.11 + cu128 |
| robosuite | 1.5.2 |
| MuJoCo | 3.3.7 |
| gym-pusht | 0.1.8（独立 `.venv_pusht`，避免污染主环境） |
| 渲染 | `MUJOCO_GL=egl`、`MUJOCO_EGL_DEVICE_ID=1`、`SDL_VIDEODRIVER=dummy` |
| GPU | 仅 `CUDA_VISIBLE_DEVICES=1`（卡 0 被其他任务占用） |

主 venv：`$D/.venv`；推 T venv：`$D/.venv_pusht`。二者均 `--system-site-packages`，只额外装了必要包，不改共享 `dl` 环境。

## 2. 目录

```
01_env_check/   环境验证截图、相机标定探针、视觉分割可视化
02_demos/       60 条 Lift 示范 HDF5（含 state / state_aug / state_vis / state_vis3d）
04_eval/        闭环评测 JSON/CSV、干预实验、baseline_v1 备份、seeds/ 多种子
05_report/      RESULT.md / PJ7_FULL_REPORT.md / 全部图表 / stats.json
06_pusht/       LeRobot 官方示范转换结果、推 T checkpoints 与评测
scripts/        00–13 全部可运行脚本
```

> **每一个脚本的作用**见 [`CODE_INDEX.md`](CODE_INDEX.md)：覆盖最终提交包 559 个脚本，
> 并与远端工作区 1324 个脚本逐名对齐；索引还记录了本次 AI 套话/可解释性审查的结论。

## 3. 数据来源

- **Lift**：自采脚本策略示范 60 条（非公开数据集、非遥操作），seed 5000–5059。
- **推 T**：公开数据集 `lerobot/pusht` v3（HF 镜像 hf-mirror.com），206 条人类遥操作示范；parquet + mp4 逐帧对齐后转成 HDF5。

## 4. 评测口径

见 `RESULT.md` 第 1 节 / `scripts/common.py`。判据、保持时长、20 个测试初态均在评测前写死；测试集不参与调参。

## 5. 方法

基线 ACT → 失败轨迹归因 → 原创 VGE 纯视觉目标定位（V1 像素 / V2 单目 3D）→ 消融与可控干预 → 进阶选做推 T。详见 `PJ7_FULL_REPORT.md` 第 3 节。

## 6. 结果速览

### 6.1 最终口径（2026-11-19 · v456/v458/v459）

**Lift（必做）成绩链**——同一套 robosuite / MuJoCo 环境，固定 TEST 9000–9019，均为一次盲测观察值（n=20，非总体显著性声明）：

| 阶段 | 方法要点 | TEST 成功/总数 | 成功率 |
|---|---|---|---|
| 起点 | base ACT（纯 RGB + 本体状态，50 条示范） | 1/20 | 5% |
| 涨分① | + VGE-3D 纯视觉单目目标定位（原创） | 5/20 | 25% |
| 涨分② | v3-c 锁存 | 16/20 | 80% |
| 涨分③ | v450 标定修正 | 18/20 | 90% |
| **最终** | **v456：agentview + 腕部双相机 6ch、训练 16000 步** | **20/20** | **100%** |

> v456 细节：预注册 SHA `dc2d7941…`，DEV 9220–9251 选臂 31/32，TEST 一次盲测 20/20，独立复核 all_pass；
> 见 [`../04_合规说明/V456_Lift腕部相机长步数涨分披露.md`](../04_合规说明/V456_Lift腕部相机长步数涨分披露.md)。

**PushT（选做）成绩链**——同一套 robosuite / MuJoCo 环境，固定 TEST 10000–10019，均为一次盲测观察值（n=20，非总体显著性声明）：

| 阶段 | 方法要点 | TEST 成功/总数 | 成功率 |
|---|---|---|---|
| 起点 | 原发布基线（50 条示范 / 4000 步） | 4/20 | 20% |
| 涨分① | v430：训练 12000 步 | 7/20 | 35% |
| 涨分② | v431：60 条示范 / 24000 步 | 13/20 | 65% |
| 涨分③ | v439：示范 success-terminated 终止方式修正 | 18/20 | 90% |
| **最终** | **v448：时序 RGB（H=2）TEMP2_48K** | **19/20** | **95%，选做达标** |

> v457（双相机+时序 12ch，7/20）/ v458（跨 checkpoint 集成 TIE，19/20 持平）/ v459（细化 α 网格，TEST 零消耗）
> 三轮诚实阴性，**集成轴已闭合**；TEST 带（10000–10019）盲测保持 4 次未新增，多重比较已披露；
> 见 [`../01_课程设计报告/PJ7_第五十二轮探索_v458v459_跨checkpoint动作集成闭合.md`](../01_课程设计报告/PJ7_第五十二轮探索_v458v459_跨checkpoint动作集成闭合.md)。

### 6.2 历史版本（v321 时代早期数据，仅供追溯，不与最终口径混用）

| 方法 | 示范条数 | 重规划间隔 | 成功/总数 | 成功率 | Wilson 95% CI | 成功步数 均值/中位 | 平均最大抬升 (m) | 官方判据触发率 |
|---|---|---|---|---|---|---|---|---|
| 脚本策略 oracle（上界参考） | — | — | 20/20 | 100.0% | [83.9%, 100.0%] | 57.5 / 58.0 | 0.212 | 100.0% |
| ACT + 特权相对向量（上界参考） / 50 条示范 / 每 1 步重规划 | 50 | 1 | 15/20 | 75.0% | [53.1%, 88.8%] | 82.2 / 64.0 | 0.164 | 75.0% |
| ACT + 特权相对向量（上界参考） / 50 条示范 / 每 32 步重规划 | 50 | 32 | 14/20 | 70.0% | [48.1%, 85.5%] | 57.7 / 57.5 | 0.149 | 70.0% |
| ACT 基线（纯 RGB + 本体状态） / 20 条示范 / 每 1 步重规划 | 20 | 1 | 0/20 | 0.0% | [0.0%, 16.1%] | — | 0.000 | 0.0% |
| ACT 基线（纯 RGB + 本体状态） / 20 条示范 / 每 32 步重规划 | 20 | 32 | 0/20 | 0.0% | [0.0%, 16.1%] | — | 0.000 | 0.0% |
| ACT 基线（纯 RGB + 本体状态） / 50 条示范 / 每 1 步重规划 | 50 | 1 | 1/20 | 5.0% | [0.9%, 23.6%] | 137.0 / 137.0 | 0.011 | 5.0% |
| ACT 基线（纯 RGB + 本体状态） / 50 条示范 / 每 32 步重规划 | 50 | 32 | 0/20 | 0.0% | [0.0%, 16.1%] | — | 0.000 | 0.0% |
| ACT + VGE-3D 纯视觉单目目标定位（原创） / 20 条示范 / 每 1 步重规划 | 20 | 1 | 0/20 | 0.0% | [0.0%, 16.1%] | — | 0.000 | 0.0% |
| ACT + VGE-3D 纯视觉单目目标定位（原创） / 20 条示范 / 每 32 步重规划 | 20 | 32 | 0/20 | 0.0% | [0.0%, 16.1%] | — | 0.000 | 0.0% |
| ACT + VGE-3D 纯视觉单目目标定位（原创） / 50 条示范 / 每 1 步重规划 | 50 | 1 | 5/20 | 25.0% | [11.2%, 46.9%] | 60.6 / 46.0 | 0.054 | 25.0% |
| ACT + VGE-3D 纯视觉单目目标定位（原创） / 50 条示范 / 每 32 步重规划 | 50 | 32 | 0/20 | 0.0% | [0.0%, 16.1%] | — | 0.000 | 0.0% |
| VGE-3D 特征打乱消融 / 50 条示范 / 每 1 步重规划 | 50 | 1 | 0/20 | 0.0% | [0.0%, 16.1%] | — | 0.000 | 0.0% |
| VGE-3D 特征打乱消融 / 50 条示范 / 每 32 步重规划 | 50 | 32 | 0/20 | 0.0% | [0.0%, 16.1%] | — | 0.000 | 0.0% |
| ACT + VGE-pix 像素目标误差（第一版） / 50 条示范 / 每 1 步重规划 | 50 | 1 | 0/20 | 0.0% | [0.0%, 16.1%] | — | 0.000 | 0.0% |
| ACT + VGE-pix 像素目标误差（第一版） / 50 条示范 / 每 32 步重规划 | 50 | 32 | 0/20 | 0.0% | [0.0%, 16.1%] | — | 0.000 | 0.0% |

## 7. 图表清单

`fig_success_rate.png`（成功率 + Wilson CI）、`fig_lift_and_steps.png`（抬升/步数）、
`fig_failures.png`（失败分类）、`fig_train_loss.png`（训练曲线）、
`fig_intervention.png`（可控干预）、`fig_pusht.png`（推 T）、
`01_env_check/vis_segmentation.png`（视觉分割可视化）。

## 8. 统计口径

Wilson 95% 区间 + McNemar 精确配对检验，明细见 `stats.json` 与 `RESULT.md` 第 6 节。

## 9. 复现命令

```bash
D=/personal/wy/13_PJ7_Lift_ACT
cd $D
export CUDA_VISIBLE_DEVICES=1 MUJOCO_GL=egl MUJOCO_EGL_DEVICE_ID=1 SDL_VIDEODRIVER=dummy
PY=$D/.venv/bin/python

# ① 环境验证 / 相机标定 / 单目定位可行性
$PY scripts/00_env_check.py
$PY scripts/05_vis_probe.py

# ② 采集示范 + 生成纯视觉派生状态
$PY scripts/01_collect_demos.py --n 60 --max-attempts 90 --out 02_demos/lift_demos.hdf5
$PY scripts/06_make_vis_states.py
$PY scripts/06b_make_vis3d.py

# ③ 训练（基线 / 特权上界 / VGE-pix / VGE-3D / 打乱消融）
$PY scripts/02_train_act.py --n 20 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --n 50 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --aug --n 20 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --aug --n 50 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --vis --n 50 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --vis3d --n 20 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --vis3d --n 50 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --shuffle-vis3d --n 50 --steps 4000 --seed 1111

# ④ 完整闭环评测（含 oracle 上界与 32/1 步执行长度对照）
$PY scripts/03_eval_act.py --replan-list 32 1 --save-example-frames

# ⑤ 可控干预 + 统计检验
$PY scripts/07_intervention.py --replan 1
$PY scripts/08_stats.py

# ⑥ 进阶选做：推 T（数据转换 → 训练 → 评测）
$PY scripts/11_pusht_build.py            # 需 .venv_pusht 的 pyarrow/cv2
$PY scripts/12_pusht_train.py --n 20
$PY scripts/12_pusht_train.py --n 50
$D/.venv_pusht/bin/python scripts/13_pusht_eval.py

# ⑦ 汇总报告与图表
$PY scripts/09_make_report_v2.py
```

## 10. 已知局限

见 `RESULT.md` 第 9 节。最关键：特权向量/oracle 只是上界参考；VGE 依赖颜色可分割与静态相机标定；单目平面先验在抬升阶段有系统性偏差；未使用预训练视觉骨干。

## 11. AI 辅助说明与成员贡献

AI 辅助：见 `RESULT.md` 第 11 节。成员贡献（5 人按角色，与 v3 报告口径一致）：① 环境与示范数据；② 模型实现与训练；③ 视觉特征与 VGE；④ 评测、统计与消融；⑤ 报告、图表与 Pre。具体人名由组内确认后填写（可编辑表格见 `CONTRIBUTION.md`）。
