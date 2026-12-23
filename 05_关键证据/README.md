# 05 · 关键证据索引台账（E1–E17 & E8d）

本目录收录 PJ7 全部原始逐局仿真评测日志、预注册元数据与统计检验结果。为保持目录清晰，**顶层仅保留 `E1–E17` & `E8d` 权威一级证据 JSON（44 个）**，其余开发期中间轮次（DEV 探针、消融草稿、已撤回口径历史留档）统一归档于 [`archive_rounds/`](archive_rounds/)。

> **自动核验入口**：仓库根目录执行 `python reproduce.py --mode audit` 会逐字段校验以下核心 JSON 与论文/报告/PPT 口径完全一致。

---

## 一、核心实验一级证据清单（顶层目录）

| 模块 | 文件名 | 评测种子带与样本量 | 核心指标与结论 |
|:---:|:---|:---|:---|
| **环境与标定** | `demos_meta.json` / `cal_meta.json` / `cal_variants_meta.json` / `v449_cal_fit.json` / `alignment_probe.json` | 训练带 `5000–5199` | 60 条示范元数据与 VGE-Cal3 五折 0.66 cm 标定残差 |
| **E1 · Lift 主线** | `v456_blind_test.json` | 固定 TEST `9000–9019` (`n=20`) | **20/20 (100.0%, Wilson 95% CI [83.9%, 100.0%], 均 43.9 步)** |
| **E1 · 稳定性审计** | `ext_v456_3seed_stability.json` | 3 种子 × 未见 100 局 (`n=300`) | 均值 **80.0% ± 20.1%**（DEV 胜出种子 `s1111` 达 `99/100`）；纯双目 RGB-ACT `88.0%` |
| **E2 · 示范对照** | `ext_democount_20v50.json` / `democount_prereg.json` | 未见带 `9500–9519` (`11 组, n=220`) | 纯视觉 `state_call` 20→50：**53.3% → 76.7% (+23.3 pp, `s1111` p=0.039)**；特权 20 条达 `97.5%` |
| **E3 · PushT 主线** | `eval_pusht_single_v448.json` | 固定 TEST `10000–10019` (`n=20`) | **19/20 (95.0%, CI [76.4%, 99.1%], 均 60.7 步)**；记录 `seed 10005` 达到 `max_cov=0.9001` 后回落 |
| **E3 · 零重置分析** | `ext_pusht_zero_reset_vis_recovery_200.json` / `ext_pusht_online_adaptive_200.json` | 未见 `71300–71499` (`n=200`) + 新带 `71500–71599` (`n=100`) | 严格零重置 **176/200 → 178/200 (89.0%, `VisPushTNet`)**；新带 3 种子集成 `87/100`；与多回合重试并集 (`196/200`) 分开报告 |
| **E3 · 阴性扫掠** | `ext_pusht_infer_sweep_71500_71699.json` | 新带 `71500–71699` (`n=200`) | R82 六配置扫掠最高 `174/200`（锚点 `165/200`），McNemar `p=0.163/0.211 > 0.05` → 拒绝采用 |
| **E4 · 四色不变性** | `ext_lift_color_v3_coord_3seed.json` / `ext_lift_color_v2_3seed.json` | 未见 `9600–9649` (`3 种子 × 4 色, n=600`) | **CoordConv-ACT v3**：红/蓝/绿均 `91.3%`、黄 `94.0%`，总均 **92.0% (552/600, std ≤ 3.5%)** |
| **E5 · 七类架构横评** | `ext_lift_arch_benchmark_7models.json` | 未见 `9600–9649` (`7 模型 × 200, n=1,400`) | **CoordConv-ACT 90.5%** > ResNet18 86.5% > Flow 84.5% > Diff 65.5% > MLP 49.5% > ViT 38.5% > LSTM 27.5% |
| **E5 · 3D 探针 & PushT** | `ext_lift_representation_probe_7models.json` / `ext_pusht_arch_compare_100.json` | 400 帧探针 (`9650–9669`) + PushT `71300–71399` (`n=100`) | OOD 3D 探针误差与成功率相关性 **`r = −0.7368` (`ρ = −0.7857, p=0.036`)**；PushT **ACT 91% > Flow 60% > Diff 34%** |
| **E6 · 随机初态与形状** | `ext_lift_randinit_200.json` / `ext_v482_shape_generality_paired.json` / `ext_v485_shape_incremental.json` | 随机 `n=200`；三形状配对 `n=270`；反证 `72600` (`n=90`) | 随机初态 **198/200 (99.0%)**；三形状配对 **268/270 (99.3%)**（分形状口径）；`v485` 反证 Cube/Rect 双向竞争 |
| **E7 · 多物体干扰** | `ext_v483_multi_hard.json` / `ext_v486_red_disambig.json` / `ext_v487_v488_near_honest_negative.json` | 配对 `74100–74159` (`5×60`) + 新带 `74200–74259` (`n=60`) | 远距 `60/60`、贴近 5cm **`48/60`**（抹绿新带证伪 `p=1.0`）；同色 `0/60` → 连通域消歧 **`58/60 (96.7%)`** |
| **E8 / E8b / E8c · 双臂接力** | `ext_twoarm_handover_dual30_e2e.json` / `ext_twoarm_handover_dual30_newband_60100.json` / `ext_twoarm_zero_oracle_vis_ml.json` / `ext_twoarm_active_zoom.json` / `ext_e8b_twoarm_zero_oracle_servo.json` / `ext_e8c_twoarm_eyeinhand_servo.json` / `collect_unimodal_meta.json` | 原带 `60000` (`n=30`) + 新带 `60100` (`n=30`) | 特权控制栈新带 **28/30 (93.3%, 58/60)**；`ZeroOracle` 纯像素 `0/30` → `VisKin-Dual` `23/60` → **E8b CrossServo 1-Att 翻倍 `5→10/30`, Dual `25/60 (41.7%, p=0.727)`**；E8c 腕部伺服 `19/60 (31.7%, 阴性)` |
| **E9 / E9+ / E9c++** | `ext_e9_robustness_and_ensemble.json` / `ext_e9_plus_soft_te_and_medoid.json` / `ext_e9c_locked_consensus.json` | DEV `9650–9669`；TEST `9600–9649` (`n=50` / `30` / `200`) | `Soft-TE` 1.5cm `96.7%` & 4.2cm `60.0% (+46.7 pp, p=1.2e-4)`；暗光/强噪 `83.3%–86.7%`；**Hyst-Medoid 滞回共识 `186/200 (93.0%, AUROC=0.709, Top80%=96.3%)`** |
| **E3+/E5c+ · PushT 缩放** | `ext_e3_plus_pusht_sota.json` | `240` 示范 · `48K` 步；固定 `20` + 未见 `71300–71499` (`n=200/100`) | `ACT-v2` 固定 `18/20` · 未见 `172/200 (86.0%)`；**Flow Matching `exec4` 飙升至 `92/100 (92.0%, 0 远距失败, 64.1 Hz)`** > Diff `36–40/100` (`p<1e-6`) |
| **E10 · 全谱 DR + 3D RGB-D** | `ext_e10_sim2real_dr_rgbd.json` | 五重套件 `9600–9649` (`5×50=250`) | 发现并阻断 CVAE `KL=0.541` 捷径后：**`Frozen E4` `122/250 (48.8%)` → `DR-8ch` `147/250 (58.8%)` → `DR-RGBD-10ch` `183/250 (73.2%, p<1e-6)`**（未见桌面 `10%→50%, p=2e-6`） |
| **E11 · 边缘 CPU 压缩部署** | `ext_e11_edge_deployment.json` | 三任务配对 `n=60 × 7 档`（360 局实测 + 1/2/4 线程） | **`Strip+FP16` `13.03 MB (2.33×)` · `154.4 Hz` · `55/60 (91.7%, p=1.0)`**；`INT8` 4T 降速 `139.9 Hz` 且 PushT `19→15/20`；L1 剪枝 `20/35/50%` → `52/43/0`（`p=0.0018 / <1e-16`） |
| **E12 · 正交双流因果解耦** | `ext_e12_causal_rgbd.json` | 6 策略 × 7 套件 × 50 种子（`n=2,100` 局真实闭环） | **`E12c CMD-RGBD-ACT (6.92M)` 5 套件 `229/250 (91.6%, s3 96%, s5 88%, p<1e-16)`** · 断 RGB `s6` `47/50 (94%)` · 7 套件 `293/350 (83.7%)`；记录 `E12a` 断深度 `0/50` 与 `E12d/e` 强门控阴性边界 (`82–86/350`) |
| **E13 · 双向容错双专家** | `ext_e13_sym_cmd_rgbd.json` | 3 策略 × 7 套件 × 50 种子（`n=1,050` 局真实闭环） | **`E13c PR-CMD-RGBD-ACT (5.76M, -24.1%)` 5 套件 `244/250 (97.6%)` · 断 RGB `48/50 (96%)` · 断深度 `45/50 (90%)` · 7 套件 `337/350 (96.3% #1, p=1.1e-8 vs E12c)`**；记录 `E13a/b` 共享解码器劫持 (`a_geo=86.5%`, `s7 22–30%`) |
| **E14 · PushT 跨任务双专家** | `ext_e14_pusht_dualstream.json` | 4 策略 × 4 套件 × 50 种子（`n=800` 单局零重置） | **`E14b PR-Dual-ACT (4.38M)` `73→139/200 (69.5%, +33.0 pp, p=7.4e-12)`**（`p1 86% / p3 76% / p4 88%`）；`E14d PR-Dual-Flow` `66→68/200 (34.0%, p=0.871)` 低步数缩放边界 |
| **E8d · 双臂 3D RGB-D 接力** | `ext_e8d_twoarm_depth_servo.json` | 原带 `60000` + 新带 `60100`（`n=60` 零特权零权重） | **`1-Att` `31/60 (51.7%, 新带 15/30, p=0.0075 vs E8b)`**；**`Dual` `35/60 (58.3%, p=0.0169 vs E8, p=0.0309 vs E8b)`**；`done 11→1`, 空中 3D 激活 `50/60` |
| **E15 · 静默故障自认证** | `ext_e15_self_certifying_routing.json` | Lift `1,050` + PushT `400`（`n=1,450` 零故障标签/零重训） | **Lift 6 套件 `206→276/300 (92.0%, +23.3 pp, p=1.57e-16)`**（`f3 28→88%` · `f4 4→92%` · `f1 98%` 零掉点）；**双盲 `f7` Safe-Hold `100%` 盲动 `52.7→2.4cm (−95.5%)`**；PushT `77.5→84.5% (p=0.0288, pf2 52→88%)` |
| **E16 · 世界动作模型 WAM** | `ext_e16_world_action_model.json` | Track A Lift `20` 示范 `1,350` + Track B PushT `400`（`n=1,750` 零预训练） | **20 示范 9/9 套件全涨**：四色 `38.0→58.5% (+20.5 pp, p=2.3e-9)` · Sim2Real `32.8→44.0% (p=2.3e-4, s4 +18 pp)` · 全 9 套件 `35.1→50.4%`；静态 3D 探针 `10.63 vs 12.49mm`；Track B 界定 `65%` 仿射 DR 崩塌边界 (`36.5%/31.5%`) |
| **E17 · 迁移 BN 陷阱 & DAv2** | `ext_e17_transfer_and_depth_anything.json` | Part A 五路迁移 `1,500` + Part B DAv2 `800`（`n=2,300` 显式声明预训练源） | **Part A**：`evalBN 55.3%` vs `trainBN 28.0% (−27.3 pp, p=2.1e-20)`；`FullFT 94.0%` vs `Scratch 93.3% (p=0.815)`；**Part B**：`DAv2 74.5 Hz`（腕 `r=0.68` / 主视 `r=0.01`），零样本 `22%`→重训 `34.7%`→双流 `58.0%` < 纯 RGB `78.0%` / 硬件 `E13c 97.3%`（诚实证伪） |

---

## 二、`archive_rounds/` 归档目录说明

`archive_rounds/` 保留开发阶段按版本号（`v321`–`v488`）、形状锁定探针（`shape_locked_*`）、早期预注册探针以及已主动撤回的历史对照记录（含 `ext_twoarm_handover_30_VOIDED_unreproducible.json`、`ext_twoarm_handover_proven_full30_retraction.json` 等），仅作过程追溯留档，不参与当前主结论统计。
