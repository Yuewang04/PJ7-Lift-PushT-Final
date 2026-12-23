# PJ7 · 机器人模仿学习：Lift 与推 T

[![CI](https://github.com/Yuewang04/PJ7-Lift-PushT-Final/actions/workflows/reproduce.yml/badge.svg)](https://github.com/Yuewang04/PJ7-Lift-PushT-Final/actions/workflows/reproduce.yml)
![Stack](https://img.shields.io/badge/Sim-robosuite%201.5.2%20%2B%20MuJoCo%203.3.7-2C353D?style=flat-square)
![ZeroPretrain](https://img.shields.io/badge/Pretraining-E1--E16%20Zero%20%7C%20E17%20Declared-2A6B5C?style=flat-square)
![Experiments](https://img.shields.io/badge/Benchmarks-E1--E17%20%2B%20E8d-385670?style=flat-square)

复旦大学《机器学习》（ICE50015.02）期末课程设计 · **第 15 组 · 选题 07（PJ7，进阶 ★★★）**。  
全部实验均在同一套 `robosuite 1.5.2 + MuJoCo 3.3.7` 物理仿真栈下完成，**`E1–E16 & E8d` 全程零外部预训练**（`E17` 专项对照显式声明所用 `IMAGENET1K_V1` 与 `Depth-Anything-V2-Small`）、**零特权物理隔离（`ZeroOracleEnvProxy`）**，事前冻结判据并完整留档 **19 项诚实阴性结果**。

| 必做 Lift (`E1`) | 选做 PushT (`E3`) | 双向容错双专家 (`E13`) | 静默故障自认证 (`E15`) | 极小样本世界模型 (`E16`) |
| :---: | :---: | :---: | :---: | :---: |
| **20/20 (100%)**<br>均 43.9 步 | **19/20 (95%)**<br>零重置 89.0% | **337/350 (96.3%)**<br>5.76M 减参 24% | **92.0% (+23.3 pp)**<br>双盲安全悬停 100% | **20 示范 9/9 全涨**<br>四色 +20.5 pp |

**快速入口**：
[32 页答辩 PPTX](02_Pre汇报/PJ7_期末答辩汇报.pptx) ·
[32 书签 PDF](02_Pre汇报/PJ7_期末答辩汇报.pdf) ·
[8 分钟讲稿](02_Pre汇报/PJ7_答辩讲稿_8分钟.md) ·
[离线交互控制台](02_Pre汇报/PJ7_交互式实验与答辩控制台.html) ·
[完整实验明细 (E1–E17)](EXPERIMENTS_OVERVIEW.md) ·
[证据台账](05_关键证据/README.md) ·
[分工与合规](04_合规说明/CONTRIBUTION.md) ·
[诚信与负结果](04_合规说明/INTEGRITY_AND_NEGATIVE_RESULTS.md)

---

## 一、核心闭环演示（4 支精选 · 2× Retina `1440×880` 24-bit 实拍）

#### 1. E1 必做 Lift 三视角闭环（`20/20 = 100%`, 均 43.9 步） — [▶ 1440×880 Retina MP4](02_Pre汇报/demo_videos/rollout_lift_dualcam.mp4)
<p align="center"><img src="assets/rollouts/rollout_lift_dualcam.webp" width="100%" alt="E1 Lift 三视角闭环" /></p>

#### 2. E3 选做 PushT 过冲陷阱 vs 视觉刹车（零重置 `178/200 = 89.0%`） — [▶ 1440×880 Retina MP4](02_Pre汇报/demo_videos/rollout_pusht_overshoot_rescue.mp4)
<p align="center"><img src="assets/rollouts/rollout_pusht_overshoot_rescue.webp" width="100%" alt="E3 PushT 视觉刹车救援" /></p>

#### 3. E13 强创新：物理路由双专家 `PR-CMD-RGBD`（`5.76M` 断深度 `22%→90%` & 断 RGB `96%`） — [▶ 1440×880 Retina MP4](02_Pre汇报/demo_videos/rollout_e13_sym_fault_tolerant.mp4)
<p align="center"><img src="assets/rollouts/rollout_e13_sym_fault_tolerant.webp" width="100%" alt="E13 双向单传感器容错双幕实拍" /></p>

#### 4. E8d 强创新：双臂 14-DoF 零特权 3D RGB-D 空中木柄接力（零权重 `58.3%`） — [▶ 1440×880 Retina MP4](02_Pre汇报/demo_videos/rollout_e8d_twoarm_depth_servo.mp4)
<p align="center"><img src="assets/rollouts/rollout_e8d_twoarm_depth_servo.webp" width="100%" alt="E8d 双臂零特权 3D 接力" /></p>

<details>
<summary><b>📂 展开查看其余 6 支核心与课程拓展动画（E4 四色 · E6 三形状 · E7 同色消歧 · E8 控制栈 · E1/E3 对照）</b></summary>
<br/>

- **E4 纯视觉四色零分割闭环（`552/600 = 92.0%`）** — [▶ MP4](02_Pre汇报/demo_videos/rollout_color4_coordconv.mp4)
<p align="center"><img src="assets/rollouts/rollout_color4_coordconv.webp" width="100%" alt="E4 四色同步闭环" /></p>

- **E6 跨几何形状三联迁移（Cube / Cylinder / Rect，`268/270 = 99.3%`）** — [▶ MP4](02_Pre汇报/demo_videos/rollout_shape_transfer.mp4)
<p align="center"><img src="assets/rollouts/rollout_shape_transfer.webp" width="100%" alt="E6 跨几何形状迁移" /></p>

- **E7 同色红诱饵连通域消歧（`0/60 → 58/60 = 96.7%`）** — [▶ MP4](02_Pre汇报/demo_videos/rollout_clutter_disambig.mp4)
<p align="center"><img src="assets/rollouts/rollout_clutter_disambig.webp" width="100%" alt="E7 同色红诱饵消歧" /></p>

- **E8 双臂 14-DoF 控制栈接力（新带 `28/30 = 93.3%`）** — [▶ MP4](02_Pre汇报/demo_videos/rollout_twoarm_handover.mp4)
<p align="center"><img src="assets/rollouts/rollout_twoarm_handover.webp" width="100%" alt="E8 双臂控制栈接力" /></p>

- **E1 无腕部抓空 vs 双目 `v456` 精准抓取** — [▶ MP4](02_Pre汇报/demo_videos/rollout_lift_progression.mp4)
<p align="center"><img src="assets/rollouts/rollout_lift_progression.webp" width="100%" alt="E1 腕部消遮挡对照" /></p>

- **E3 PushT 斜视 + 4× 半透明正俯视双视角（`19/20 = 95%`）** — [▶ MP4](02_Pre汇报/demo_videos/rollout_pusht_visbrake.mp4)
<p align="center"><img src="assets/rollouts/rollout_pusht_visbrake.webp" width="100%" alt="E3 PushT 双视角闭环" /></p>

</details>

<details>
<summary><b>📂 展开查看其余 9 支机理与前沿强创新动画（E15 静默故障 · E16 世界模型 · E17 BN陷阱/DAv2 · E12/E14 · XAI · E9）</b></summary>
<br/>

- **E15 静默非零故障自认证路由与双盲安全悬停（`f4 4%→92%` · `f7 Safe-Hold 100%`）** — [▶ MP4](02_Pre汇报/demo_videos/rollout_e15_silent_fault_conformal.mp4)
<p align="center"><img src="assets/rollouts/rollout_e15_silent_fault_conformal.webp" width="100%" alt="E15 静默故障自认证与安全悬停" /></p>

- **E16 20 示范极小样本自监督世界动作模型 `WAM-ACT`（四色 `+20.5 pp`, 9/9 全涨）** — [▶ MP4](02_Pre汇报/demo_videos/rollout_e16_world_action_model.mp4)
<p align="center"><img src="assets/rollouts/rollout_e16_world_action_model.webp" width="100%" alt="E16 世界动作模型 WAM-ACT" /></p>

- **E17 12-09 课堂 BN 漂移陷阱实证（`28% vs 55.3%`）& `DAv2` 伪深度 vs 物理 RGB-D** — [▶ MP4](02_Pre汇报/demo_videos/rollout_e17_transfer_depth_anything.mp4)
<p align="center"><img src="assets/rollouts/rollout_e17_transfer_depth_anything.webp" width="100%" alt="E17 BN 漂移陷阱与 DAv2 对比" /></p>

- **E14 PushT 跨任务双流断深度零重置（`4.38M`, `40%→88%`, 总均 `+33.0 pp`）** — [▶ MP4](02_Pre汇报/demo_videos/rollout_e14_pusht_dualstream.mp4)
<p align="center"><img src="assets/rollouts/rollout_e14_pusht_dualstream.webp" width="100%" alt="E14 PushT 跨任务双流对比" /></p>

- **E12 正交双流 `CMD-RGBD-ACT` 五重极寒 (`10%→88%`) & 断 RGB (`22%→94%`)** — [▶ MP4](02_Pre汇报/demo_videos/rollout_e12_causal_rgbd.mp4)
<p align="center"><img src="assets/rollouts/rollout_e12_causal_rgbd.webp" width="100%" alt="E12 正交双流实拍" /></p>

- **XAI 跨色梯度显著性与 Transformer `(32×38)` 交叉注意力实时归因** — [▶ MP4](02_Pre汇报/demo_videos/rollout_neural_attention.mp4)
<p align="center"><img src="assets/rollouts/rollout_neural_attention.webp" width="100%" alt="XAI 注意力归因" /></p>

- **E9a+ `t=8` 突发 4.2 cm 外力推离闭环救援（`Soft-TE 60.0%` vs `TE12 13.3%`）** — [▶ MP4](02_Pre汇报/demo_videos/rollout_perturbation_recovery.mp4)
<p align="center"><img src="assets/rollouts/rollout_perturbation_recovery.webp" width="100%" alt="E9a+ 突发推离救援" /></p>

- **E9b Sim-to-Real 暗光 0.55× + 强噪 σ=15 压测（`v456 0/30` vs `CoordConv 86.7%`）** — [▶ MP4](02_Pre汇报/demo_videos/rollout_sim2real_degradation.mp4)
<p align="center"><img src="assets/rollouts/rollout_sim2real_degradation.webp" width="100%" alt="E9b Sim-to-Real 压测" /></p>

- **E4 8ch CoordConv 输入张量、朗伯光照换色与 32 步动作块拆解** — [▶ MP4](02_Pre汇报/demo_videos/rollout_lambertian_aug.mp4)
<p align="center"><img src="assets/rollouts/rollout_lambertian_aug.webp" width="100%" alt="E4 朗伯换色机理" /></p>

</details>

---

## 二、实验成绩总览（`E1–E17` & `E8d`）

> 下表仅列核心指标；超参数、置信区间、配对 McNemar 检验与原始日志见 [**`EXPERIMENTS_OVERVIEW.md`**](EXPERIMENTS_OVERVIEW.md) 和 [**`05_关键证据/README.md`**](05_关键证据/README.md)。

| 实验 | 主题 | 关键实测结果 | 核心发现 |
| :--- | :--- | :--- | :--- |
| **E1** | 必做 Lift 闭环 | 固定集 **20/20 (100%)** · 均 43.9 步 · 纯 RGB 88% | 腕部相机消除手爪遮挡，16K 步收敛 |
| **E2** | 示范数量 20 vs 50 | 纯视觉 **53.3% → 76.7% (+23.3 pp)** · 特权 20 条即 97.5% | 扩容收益取决于感知信息是否充分 |
| **E3** | 选做同栈 PushT | 固定集 **19/20 (95%)** · 零重置视觉刹车 **178/200 (89.0%)** | 成功即终止 + 时序 `H=2` 为核心增益 |
| **E4** | 纯视觉四色泛化 | 8ch `CoordConv-ACT` 零分割 **552/600 (92.0%, std ≤ 3.5%)** | 坐标通道 + 朗伯换色彻底解除颜色依赖 |
| **E5** | 七类架构与 3D 探针 | **Ours 90.5%** > ResNet 86.5% > Flow 84.5% > Diff 65.5% | 3D 探针误差主导闭环 (`r = −0.74, p = 0.036`) |
| **E6** | 随机初态与跨形状 | 随机 **198/200 (99.0%)** · 三形状配对 **268/270 (99.3%)** | 揭示圆柱面积 OOD 与 Cube/Rect 双向竞争 |
| **E7** | 多物体干扰与消歧 | 远距 **60/60** · 贴近 **48/60** · 同色 **0/60 → 58/60 (96.7%)** | 连通域消歧破除质心劫持，新带证伪抹绿 |
| **E8** | 双臂接力（控制栈/2D） | 控制栈新带 **28/30 (93.3%)** · `E8b` 2D 零特权 **25/60 (41.7%)** | 端到端纯像素 `0/30`；`E8c` 揭示 32D 本体捷径 |
| **E8d** | **双臂 3D RGB-D 零特权** | **零权重 `1-Att 31/60 (51.7%)` · `Dual 35/60 (58.3%, p=0.017)`** | 空中木柄 3D 追踪将伪抓超时 `11→1 (−91%)` |
| **E9** | 抗扰、退化与共识 | `Soft-TE` 4.2cm **60.0%** · 暗光噪 **86.7%** · 滞回共识 **93.0%** | 软遗忘破除平滑–抗扰权衡，AUROC 达 `0.709` |
| **E10** | PushT 缩放 & 全谱 RGB-D | 240d **Flow 92.0%** 反超 ACT · `DR-RGBD` **183/250 (73.2%)** | 阻断 CVAE `KL=0.541` 捷径后 3D 深度涨 5 倍 |
| **E11** | 边缘纯 CPU 零重训部署 | **`Strip+FP16` 13.03 MB (2.33×) · 154.4 Hz · 55/60 零掉点** | 揭示 INT8 降速/PushT 掉点与 L1 剪枝相变 |
| **E12** | 正交双流因果解耦 | `CMD-RGBD (6.92M)` 5 套件 **91.6%** · 断 RGB **94%** · 总 **83.7%** | 架构正交分离破除首层光度捷径 (`p < 1e-16`) |
| **E13** | **双向容错物理双专家** | **`5.76M (−24%)` · 5 套件 97.6% · 断 RGB 96% · 断深 90% · 总 96.3%** | 诊断共享解码器 `86.5%` 劫持，零参硬路由完胜 |
| **E14** | **PushT 跨任务双专家** | **`PR-Dual-ACT (4.38M)` 36.5% → 69.5% (+33.0 pp, p=7.4e-12)** | 跨任务普适有效；诚实界定 Flow 12K 步低区 |
| **E15** | **静默故障自认证路由** | **Lift `68.7%→92.0% (p=1.6e-16)` · 双盲 `Safe-Hold 100%` · PushT `+7 pp`** | 零故障标签/零重训攻克噪点与冻帧，盲动 `−95.5%` |
| **E16** | **潜空间世界动作模型** | **20 示范 9/9 全涨：四色 `38%→58.5% (p=2.3e-9)` · `s4 +18 pp`** | 3D 探针证伪静态定位，揭示动力学表征与强 DR 红线 |
| **E17** | **迁移 BN 陷阱 & DAv2** | **冻结 `.train()` 暴跌 `55.3%→28.0% (p=2.1e-20)` · `DAv2` `58% < RGB 78%`** | 实证课堂 BN 陷阱；证伪单目深度替代物理 RGB-D |

---

## 三、核心架构与突破图谱（450 DPI 大字版）

![系统总体架构与 CoordConv-ACT](assets/pub_figs/fig0_system_architecture.png)

![E13 物理路由双专家双向容错与注意力劫持机理](assets/pub_figs/fig21_e13_sym_cmd_rgbd.png)

<details>
<summary><b>📊 展开查看其余 27 幅 450 DPI 科研图表（按模块分组）</b></summary>
<br/>

**核心任务与泛化（Fig 1 – Fig 3, Fig 10 – Fig 11）**
![Fig 1](assets/pub_figs/fig1_lift_progression_and_democount.png)
![Fig 2](assets/pub_figs/fig2_pusht_progression_and_zero_reset.png)
![Fig 3](assets/pub_figs/fig3_color_invariance_v3.png)
![Fig 10](assets/pub_figs/fig10_calibration_and_lambertian.png)
![Fig 11](assets/pub_figs/fig11_rollout_distributions_and_margins.png)

**七架构横评、3D 探针与四项拓展（Fig 4 – Fig 9, Fig 12）**
![Fig 4](assets/pub_figs/fig4_arch_benchmark_7models.png)
![Fig 5](assets/pub_figs/fig5_mechanistic_probe_and_failures.png)
![Fig 6](assets/pub_figs/fig6_pusht_cross_paradigm.png)
![Fig 7](assets/pub_figs/fig7_shape_and_clutter.png)
![Fig 8](assets/pub_figs/fig8_twoarm_breakthrough.png)
![Fig 9](assets/pub_figs/fig9_training_dynamics_and_pareto.png)
![Fig 12](assets/pub_figs/fig12_per_color_probe_and_twoarm_funnel.png)

**机理可视化与前沿创新（Fig 13 – Fig 20, Fig 22 – Fig 26）**
![Fig 13](assets/pub_figs/fig13_neural_saliency_and_attention.png)
![Fig 14](assets/pub_figs/fig14_action_chunk_and_perturbation.png)
![Fig 15](assets/pub_figs/fig15_paired_mechanism_filmstrips.png)
![Fig 16](assets/pub_figs/fig16_adaptive_te_and_perturbation.png)
![Fig 17](assets/pub_figs/fig17_sim2real_degradation_and_ensemble.png)
![Fig 18](assets/pub_figs/fig18_pusht_sota_and_e10_dr_rgbd.png)
![Fig 19](assets/pub_figs/fig19_edge_deployment_compression.png)
![Fig 20](assets/pub_figs/fig20_causal_rgbd_decoupling.png)
![Fig 22](assets/pub_figs/fig22_e14_pusht_dualstream.png)
![Fig 23](assets/pub_figs/fig23_e8d_twoarm_depth_servo.png)
![Fig 24](assets/pub_figs/fig24_e15_silent_fault_conformal.png)
![Fig 25](assets/pub_figs/fig25_e16_world_action_model.png)
![Fig 26](assets/pub_figs/fig26_e17_transfer_depth_anything.png)

</details>

---

## 四、快速开始与一键复现

> 随仓附带 **60 条 E2 单视角示范**（`03_代码与复现/02_demos/`）与 **4 个冻结权重**（`03_代码与复现/checkpoints/`，约 91 MB），全仓零硬编码绝对路径。Windows 用户请将仓库与虚拟环境置于**纯英文路径**。

```bash
# 1. 克隆并安装依赖（推荐 Python 3.11 / 3.12，已锁定 mujoco==3.3.7）
git clone https://github.com/Yuewang04/PJ7-Lift-PushT-Final.git && cd PJ7-Lift-PushT-Final
pip install -r requirements.txt

# 2. 离线全量核验（25 项证据审计 + 4 权重前向 + E11 CPU 压缩 + 47 项单测，无需 MuJoCo）
python reproduce.py --mode audit && python reproduce.py --mode e11-smoke && python -m pytest tests -q

# 3. 真实 MuJoCo 闭环复现主成绩（Lift 20/20 & PushT 19/20）与 eLearning 打包预检
python reproduce.py --mode eval-main --device cpu
python reproduce.py --mode pack-dry
```

<details>
<summary><b>⚙️ 展开查看完整采集、从头训练、E2 对照与 eLearning 打包命令</b></summary>

```bash
# 示范采集与从头训练（零外部预训练）
PYTHONPATH=03_代码与复现 python -m pj7.collect_demos --task lift --n 50 --out ./demos/lift_50.hdf5
PYTHONPATH=03_代码与复现 python -m pj7.collect_demos --task pusht --n 50 --out ./demos/pusht_50.hdf5
PYTHONPATH=03_代码与复现 python -m pj7.train --task lift_coordconv --demos ./demos/lift_50.hdf5 --n-demos 50 --steps 12000 --out ./runs/coordconv.pt
PYTHONPATH=03_代码与复现 python -m pj7.train --task pusht_h2 --demos ./demos/pusht_50.hdf5 --n-demos 50 --steps 48000 --out ./runs/pusht_h2.pt

# 必做③ E2 单视角 20 vs 50 示范数量对照（直接使用随仓 02_demos）
PYTHONPATH=03_代码与复现 python -m pj7.train --task lift_v456 --demos 03_代码与复现/02_demos/lift_demos_cal.hdf5 --state-key obs/state_call --img-aug --n-demos 50 --steps 16000 --seed 1111 --out ./runs/act_call_n50_s1111.pt
PYTHONPATH=03_代码与复现 python -m pj7.eval_lift --mode call --ckpt ./runs/act_call_n50_s1111.pt --seed0 9500 --n 20 --workers 1 --device cpu

# 其余实机冒烟与四色闭环
python reproduce.py --mode smoke && python reproduce.py --mode ext-smoke
python reproduce.py --mode eval-color --color-n 10 --device cpu
python reproduce.py --mode train-smoke --device cpu

# 汇总 5 位成员独立报告（姓名_学号_期末报告.pdf）至仓库外目录后生成 eLearning 终交压缩包
python 03_代码与复现/tools/pack_submission.py --reports-dir ../5人期末报告 --out ../第15组_期末pj.zip
```

</details>

---

## 五、仓库结构、课程清单与合规说明

```text
PJ7_Final_Clean/
├── 02_Pre汇报/             # 32 页大字 PPTX/PDF、8 分钟讲稿、离线 HTML5 控制台、19 支 1440×880 Retina MP4
├── 03_代码与复现/          # pj7/ 自包含包、02_demos/、checkpoints/ (4 权重)、reference_experiments/、tools/
├── 04_合规说明/            # 成员分工模板、AI 使用披露、参考文献、诚实负结果与撤回台账
├── 05_关键证据/            # 顶层 44 份 E1–E17 & E8d 一级权威 JSON + README 索引
├── assets/                 # 29 幅高清科研图 (pub_figs/) 与 19 支 1440×880 24-bit 动图 (rollouts/)
├── tests/                  # 47 项离线单元测试（接入 GitHub Actions CI）
├── EXPERIMENTS_OVERVIEW.md # 全套实验参数、统计检验与复现明细
└── reproduce.py            # 统一一键复现入口（配 MANIFEST.sha256 全量校验）
```

<details>
<summary><b>📌 展开查看课程原题要求对照（Final_PJ.pptx）与 eLearning 终交清单（截止 2026-12-15 23:59）</b></summary>
<br/>

| 课程要求 | 本组完成情况 | 对应入口 |
| :--- | :--- | :--- |
| **统一环境**：`MuJoCo + robosuite` 同时支持 Lift 与推 T | 同栈构建 `Lift` + `PushTSingleEnv`（撤回旧 `gym-pusht`），`ZeroOracleEnvProxy` 隔离 | [`pj7/envs.py`](03_代码与复现/pj7/envs.py) |
| **必做 ①–③**：环境验证、Lift ACT 闭环、示范数量对照 | `smoke` 通过；Lift **20/20 (100%)**；`E2` 纯视觉 20→50 **+23.3 pp** | [`pj7/eval_lift.py`](03_代码与复现/pj7/eval_lift.py) |
| **进阶选做 ④**：PushT 闭环、覆盖率、持续成功率与失败剖析 | 固定集 **19/20 (95%)**（剖析 `seed 10005`），零重置 **178/200 (89.0%)** | [`pj7/eval_pusht.py`](03_代码与复现/pj7/eval_pusht.py) |
| **四项拓展 + 深度创新**：初态/形状/干扰/双臂 + E9–E17 & E8d | 全部完成并实测验证（双专家 **96.3%** · 静默故障 **92.0%** · WAM **+20.5 pp** · BN 陷阱 **p=2.1e-20**） | [`EXPERIMENTS_OVERVIEW.md`](EXPERIMENTS_OVERVIEW.md) |
| **统一学术规范**：零预训练、公平评测、AI 披露、阴性留档 | `E1–E16` 零外部权重，`E17` 显式声明预训练源，撤回 4 项旧口径，留档 **19 项诚实阴性结果** | [`04_合规说明/`](04_合规说明/) |

**eLearning 终交（`第15组_期末pj.zip`，系统截止 `2026-12-15 23:59`；Pre PPT 提交后锁定不改）仅余 2 项人工补全**：
1. 在 [`04_合规说明/CONTRIBUTION.md`](04_合规说明/CONTRIBUTION.md) 补填 5 位成员姓名、学号与贡献占比（合计 100%）。
2. 汇总 5 位成员各自独立的 `姓名_学号_期末报告.pdf`（不上传本共享仓库）至仓库外目录，执行 `pack_submission.py` 生成 5 目录压缩包（可视化部分实测 `50.6 MB / 500 MB` 上限）。

</details>

- **合规文件**：[成员分工](04_合规说明/CONTRIBUTION.md) · [AI 使用披露](04_合规说明/AI_USAGE_DISCLOSURE.md) · [引用来源](04_合规说明/REFERENCES_AND_METHODS.md) · [诚信与 19 项负结果](04_合规说明/INTEGRITY_AND_NEGATIVE_RESULTS.md)
