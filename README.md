# PJ7 · 机器人模仿学习：Lift 与推 T

**复旦大学《机器学习》ICE50015.02 · 课程设计小组作业**

[![CI](https://github.com/Yuewang04/PJ7-Lift-PushT-Final/actions/workflows/reproduce.yml/badge.svg)](https://github.com/Yuewang04/PJ7-Lift-PushT-Final/actions/workflows/reproduce.yml)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg)](requirements.txt)
[![robosuite 1.5.2](https://img.shields.io/badge/robosuite-1.5.2-brightgreen.svg)](https://robosuite.ai/)
[![MuJoCo 3.3.7](https://img.shields.io/badge/MuJoCo-3.3.7-orange.svg)](https://mujoco.org/)
[![Reproducibility](https://img.shields.io/badge/Reproducibility-100%25%20Verified-success.svg)](MANIFEST.sha256)

[逐条对照](00_提交说明_按老师要求.md) · [老师澄清对齐说明](00_老师澄清对齐说明_任务判据评价与复现.md) · [课程设计报告](01_课程设计报告/) · [Pre 汇报](02_Pre汇报/) · [代码与复现](03_代码与复现/) · [合规说明](04_合规说明/) · [环境配置](requirements.txt)

> **对照老师最新澄清**：成功判据实验前预注册冻结、各组一致；评价含成功率 + **完成步数（仅成功回合）+ 失败/超时单列**（Lift 20/20，成功回合均 43.9 步、0 超时；PushT 19/20，成功回合均 60.7 步，唯一失败 seed 10005 跑满 250 步超时单列）；Lift 与 PushT 已统一 robosuite/MuJoCo 同一栈（老师允许不统一，本组取更严格的同栈设置）；未使用任何公开/预训练权重。逐条细节见 [老师澄清对齐说明](00_老师澄清对齐说明_任务判据评价与复现.md)。

## v480 更新（2026-11-21）：拓展方向续 —— 多物体抓取 + 双臂接力可行性，口径不变

> 承接 v479，完成老师鼓励拓展的剩下两条：
> **③ 多物体（按颜色选目标）**：同 seed 74000–74059，0/1/2 个绿色干扰方块下 v456 **均 60/60（100%）**，红色目标视觉选择不受干扰影响；完成步数随干扰数 44.5→44.9→52.5 略升。
> **④ 双臂接力搬运**：robosuite 官方 `TwoArmHandover` + 脚本控制器（实测雅可比伪逆伺服），多数子阶段可达但原生交接判据 0/4（hammer 交接时坠落）——诚实阴性，不虚构成功率。
> 报告 [第五十五轮](01_课程设计报告/PJ7_第五十五轮探索_多物体与双臂接力拓展.md)；证据 `05_关键证据/ext_multi*.json`、`ext_twoarm_handover_probe.json`；脚本 `03_代码与复现/scripts_v4xx/ext_*`。权威口径不变。

## v479 更新（2026-11-21）：老师鼓励的拓展方向 —— 随机初态鲁棒性 + 物体形状泛化，口径不变

> 用现成权威权重、不改判据/不重训，完成老师鼓励的两类拓展：
> **① 全新随机初态**：Lift v456 在 200 个未见 seed 上 **198/200（99.0%）**，泛化稳健；PushT v448 在 300 个未见 seed 上 **262/300（87.3%）**，较固定集 95% 掉点，38 个失败全部 hold=0 且跑满 250 步超时、其中 24 个曾达 cov≥0.85——大样本独立佐证"到位稳不住是能力边界"。
> **② 物体形状 zero-shot**（同 seed 72000–72059 严格对照）：立方体 59/60、红色圆柱 **59/60（98.3%，与方块持平）**、细长长方体 49/60（81.7%）。同色圆柱可无损迁移，细长形状暴露夹取尺度失配。
> 报告 [第五十四轮](01_课程设计报告/PJ7_第五十四轮探索_随机初态与物体形状泛化拓展.md)；证据 `05_关键证据/ext_*.json`；脚本 `03_代码与复现/scripts_v4xx/ext_*`。拓展为附加证据，不改权威口径。

## v478 更新（2026-11-21）：闭环教师示范（数据/训练层轴）—— 训练侧诚实阴性闭合，口径不变

> 首次把探索从推理侧转到数据层：脚本教师原在入区后（cov≥0.85）动作范数 1.384（比进域前 1.270 还高，
> 开环猛推靠过冲落位），示范里没有"到位后稳住"的行为。v478 改成达标瞬间切低增益闭环伺服贴住，
> 重采 120 条示范、双 seed 各训 48K 步（预注册 SHA `78d4ac08…`，DEV 全新带 59600800–59600831）。
> 结果两个闭环臂 **18/32、19/32，大幅低于 v448 锚点 27/32**，未达盲测门槛 → **TEST 零消耗**。
> 机制：闭环臂失败局 11/14 的 max_cov≥0.9（推得比锚点更深）却 final_cov 掉到 0.70–0.84、hold=0 ——
> 这套 PushT 物理下方块到位后必须持续顶住，"进域即收力"压不住、方块滑走；与推理侧 v471/v475 的
> "cov 掉出阈值后永久回不去"互相印证，是能力边界而非调参可达。**必做 Lift 保持 20/20（100%，v456），
> 选做 PushT 保持 19/20（95%，v448）**；TEST 盲测账本保持 4 次。
> 见 [第五十三轮探索报告](01_课程设计报告/PJ7_第五十三轮探索_v478_闭环教师示范_训练侧闭合.md)、
> [V478 披露](04_合规说明/V478_闭环教师示范_训练侧诚实阴性披露.md)、`05_关键证据/v478_summary.json`。
> 下方各节成绩数字按 append-only 原则原样保留。

---

## v458/v459 更新（2026-11-19）：跨 checkpoint 动作集成轴两轮闭合 —— TIE + 门槛阴性，口径不变

> **v458**：不改权重、不加数据，只在推理动作层融合 v448（时序单目）与 v455（双相机）两个权威
> checkpoint（α=0.75，预注册 SHA `c147accb…`）。DEV 新带 59600096–59600127 选臂 ENS_a075/rp1（30/32），
> 固定 TEST 10000–10019 一次盲测 **19/20（95%）**，独立复核 all_pass。相对 v448 修复 [10005, 10011]，
> 但 10004 以 max_cov 0.8490 差 0.001 失手，判定 **NO_REGRESSION_TIE**。
> **v459**：细化 α 网格（0.60–0.90）在全新 DEV 带 59600128–59600159 上无臂达到预注册盲测门槛
> （≥31/32 且严格超过两个纯模型锚点），**TEST 零消耗**，集成轴第 2 轮阴性闭合。
> **必做 Lift 保持 20/20（100%，v456），选做 PushT 保持 19/20（95%，v448）**；
> PushT TEST 带历史盲测次数保持 4 次（v448/v455/v457/v458），v459 未新增。
> 见 [第五十二轮探索报告](01_课程设计报告/PJ7_第五十二轮探索_v458v459_跨checkpoint动作集成闭合.md)、
> [V458 披露](04_合规说明/V458_跨checkpoint动作集成TIE_诚实阴性披露.md)、
> [V459 披露](04_合规说明/V459_集成细化a网格门槛阴性闭合披露.md)、`05_关键证据/v458_final_verdict.json`。
> 下方各节成绩数字按 append-only 原则原样保留。

---

## v457 更新（2026-11-19）：PushT 双相机 + 时序 12ch 组合 —— 诚实阴性

> 把 v455 修复 10005 的腕部相机与 v448 修复顽固 seed 的时序 H=2 首次组合为 12ch 输入，
> 预注册 SHA `2b4224b1…`。DEV 新带 59600064–59600095 选中 `CAMH2_s2222/rp1`（11/32；
> 四臂 8–11/32，明显低于锚点 v448 的 26/32），固定 TEST 10000–10019 一次盲测
> **7/20（35%）**，独立复核 all_pass。10005/10011 被修复，但相对 v448 新增 13 个失败，
> 判定 `NEGATIVE`。**选做 PushT 保持 19/20（95%，v448）**，v457 权重仅作阴性证据归档。
> 见 [第五十一轮探索报告](01_课程设计报告/PJ7_第五十一轮探索_v456v457_双相机突破.md)、
> [V457 诚实阴性披露](04_合规说明/V457_PushT双相机时序12ch_诚实阴性披露.md)、
> `05_关键证据/v457_final_verdict.json`。

---

## v456 更新（2026-11-19）：必做 Lift 双相机 + 长步数，18/20 → 20/20（满分）

> **先看这里（Lift 最新）**：在 v454 的 agentview + 腕部相机 6ch 输入上，只把训练步数从
> 4000 提升到 16000（单自由度，预注册 SHA `dc2d7941…`）。DEV 新带 9220–9251 选臂，
> winner `CAM16K_s1111/rp1` 得 **31/32**；固定测试集 seed 9000–9019 一次盲测
> **20/20（100%）**，原失败 seed 9003 / 9010 均被修复，独立复核 20/20 逐 seed 通过。
> 首帧动作诊断显示 16K 训练后 6ch backbone 真正收敛（v454 4K 时 grip≈-0.06，v456 为 -0.93），
> 说明 v454 阴性来自步数不足而非腕部视角无效。
>
> **必做口径更新：18/20（90%，v450）→ 20/20（100%，v456）**。这是该固定测试集上的观察值，
> n=20 的 Wilson 95% 上界仍为 1，不作总体显著性声明；未做测试集调参、best-of-N 或盲测后重训。
> 选做 PushT 仍保持 19/20（v448）：随后 v457 的双相机 + 时序 12ch 组合按预注册盲测为 7/20 阴性，详见顶部 v457 节。
> 见 [V456 涨分披露](04_合规说明/V456_Lift腕部相机长步数涨分披露.md)、
> `05_关键证据/v456_final_verdict.json`、`05_关键证据/v456_blind_test.json`。
> 下方各节成绩数字按 append-only 原则原样保留，仅由本节更新 Lift 口径。

---

## v454/v455 更新（2026-11-19）：腕部相机双视角探索 —— 诚实阴性，门面成绩不变

> **本轮尝试历史上未接入的感知轴**（`robot0_eye_in_hand` 腕部相机，与 agentview 拼成 6ch），
> 按预注册冻结 → DEV 选臂 → 固定测试集一次盲测的完整纪律执行，两任务结果均为诚实阴性：
> - **必做 Lift**：6ch 在 4000 步 / 50 示范下未收敛，DEV 0–1/32，测试集零消耗 → **保持 18/20（90%，v450）**。
> - **选做 PushT**：48K 步学成，盲测 18/20；机制上**修复了目标区遮挡失败 seed 10005**（验证根因），
>   但新增 10004/10011 两个失败（seesaw），净成绩未超 v448 → **保持 19/20（95%，v448）**。
>
> 两个任务门面成绩均不变。完整报告见 [第五十轮探索](01_课程设计报告/PJ7_第五十轮探索_v454v455_腕部相机双视角诚实阴性.md)，
> 披露见 [V454](04_合规说明/V454_Lift腕部相机诚实阴性披露.md) / [V455](04_合规说明/V455_PushT腕部相机诚实阴性披露.md)。
> 下方各节成绩数字按 append-only 原则原样保留。

---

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
| | v3-c 抓取锁存 | 80%（16/20） | 标定未修正的上一版可部署策略 |
| | VGE-Cal v450（标定修正） | 90%（18/20） | 历史最佳（11-18） |
| | **VGE-Cal v456（双相机 + 16K）** | **100%（20/20）** | **当前最佳**，n=20，固定测试集一次盲测观察值 |
| | base ACT | 5% | 未加改进的基线 |
| **PushT**（选做） | oracle | 85% | 特权上界，不计成绩 |
| | ACT 最好（v448） | 95%（19/20） | **达标**，n=20，固定测试集观察值 |

**必做已完成，有系统的对照实验与事前固定的评测口径；必做 Lift 的成功率由 16/20 提升到 18/20（90%），再由 v456 双相机 + 长步数提升到 20/20（100%）（DEV 选臂、测试集只盲测一次）。选做实验工作已完成；同一环境 PushT ACT 经 v430/v431/v439/v448 逐级涨分至 19/20（95%），在该固定测试集上达标（n=20 CI 重叠，非总体显著性声明）。**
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

### 快速开始与一键核验 (Quick Verification)

1. **环境准备**：
   ```bash
   conda create -n pj7 python=3.11 -y && conda activate pj7
   pip install -r requirements.txt
   # 或使用 conda: conda env create -f environment.yml && conda activate pj7_env
   ```

2. **数据与代码完整性校验 (100% SHA256 审计)**：
   ```bash
   python -c "
   import hashlib, os, sys
   bad = 0
   with open('MANIFEST.sha256', 'r', encoding='utf-8') as f:
       for line in f:
           p = line.strip().split(None, 1)
           if len(p) == 2 and not line.startswith('#'):
               sha, raw = p[0], p[1].lstrip('*')
               if raw.startswith('./'): raw = raw[2:]
               fp = raw.replace('/', os.sep)
               if not os.path.exists(fp) or hashlib.sha256(open(fp, 'rb').read()).hexdigest().lower() != sha.lower():
                   bad += 1
   print('Integrity status:', 'ALL PASS' if bad == 0 else f'{bad} mismatches')
   "
   ```

3. **权威成绩一键复算 (Lift 20/20 + PushT 19/20)**：
   ```bash
   python -c "
   import json, statistics as st
   d=json.load(open('05_关键证据/v456_blind_test.json',encoding='utf8'))
   ok=[r for r in d['rollouts'] if r['success']]
   print('Lift ok',len(ok),'/',len(d['rollouts']),'mean_steps',round(st.mean(r['steps'] for r in ok),1))
   p=json.load(open('03_代码与复现/single_env_rebuild/eval_pusht_single_v448.json',encoding='utf8'))['results']['act_pusht_v448_temp2_48k_h2']
   rows=p['rows']; ok=[r for r in rows if r['success']]
   print('PushT ok',len(ok),'/',len(rows),'mean_steps',round(st.mean(r['steps'] for r in ok),1))
   "
   ```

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
