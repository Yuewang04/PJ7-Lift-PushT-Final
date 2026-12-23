# 03 · 代码结构与端到端复现说明

本目录包含 **完全自包含、全仓零服务器硬编码路径** 的机器人模仿学习代码包、四个权威冻结权重、`E5–E17 & E8d` 扩展对照脚本，以及图表/旧版答辩 PPT/离线控制台构建工具和最终提交打包脚本。

## 目录结构

```text
03_代码与复现/
├── pj7/                          # 核心可运行 Python 包（全部相对路径，零硬编码）
│   ├── config.py                 # 固定判据、测试种子带与权重路径配置
│   ├── envs.py                   # Lift、PushTSingleEnv（同栈）与 ZeroOracleEnvProxy 防火墙
│   ├── ext_envs.py               # E6 ShapeLiftEnv、E7 ClutterLiftEnv (+连通域消歧)、E8 TwoArmHandover 封装
│   ├── vision.py                 # VGE-Cal3 标定定位、84×84 CoordConv 网格与朗伯换色增广
│   ├── models.py                 # ACT (3/6/8ch) 与 VisPushTNet（零外部预训练，零警告前向）
│   ├── policies.py               # ScriptedLift / ScriptedPushT 示范采集脚本教师
│   ├── collect_demos.py          # 示范采集 CLI（Lift / PushT）
│   ├── train.py                  # 从头训练 CLI（ACT / CoordConv-ACT / PushT Temporal）
│   ├── eval_lift.py              # 真实 MuJoCo 闭环评测：Lift v456 (20/20) 与四色 CoordConv-ACT v3
│   ├── eval_pusht.py             # 真实 MuJoCo 闭环评测：PushT v448 (19/20) 与 VisPushTNet 视觉刹车
│   ├── verify_audit.py           # E1–E17 & E8d（25 项校验）归档证据链、权重完整性与全仓 Python 代码自检
│   ├── rebuild_manifest.py       # 跨平台 LF 归一 SHA256 清单校验/重建
│   └── assets/                   # PushT 刚体 XML 与 v449_cal_fit.json 静态标定参数
├── 02_demos/                     # 60 条 Lift 单视角专家示范 HDF5（供必做③ E2 20 vs 50 示范数量对照直接复现）
├── checkpoints/                  # 4 个核心冻结权重（共约 91 MB / 87 MiB）
│   ├── lift_v456_dualcam_16k.pt          # Lift 固定测试集 20/20 (100%)
│   ├── lift_coordconv_v3_s1111_12k.pt    # 纯视觉零分割四色 CoordConv-ACT v3 (90.5%)
│   ├── pusht_v448_temporal_h2_48k.pt     # PushT 固定测试集 19/20 (95%)
│   └── pusht_vis_brake_net.pt            # PushT 单回合零重置视觉刹车 (89%)
├── reference_experiments/        # E5–E17 & E8d 扩展对照与强创新参考脚本（全量可导入、零硬编码）
└── tools/                        # 图表、闭环动画、旧版答辩 PPT、离线控制台与提交打包工具
    ├── render_rollout_media.py   # 2× Retina 高清闭环动画 (MP4/GIF/Poster) 与 1250px 场景图
    ├── render_innovations.py     # XAI 显著性注意力归因、突发扰动恢复与 450 DPI 连续帧图谱
    ├── compose_e13_e14_e8d_videos.py / compose_e15_e16_e17_videos.py  # 强创新 1440×880 MP4/WebP 合成器
    ├── build_figures.py          # 从 05_关键证据/*.json 生成 29 幅 450 DPI 期刊级组图 (fig0–fig26)
    ├── build_slides.py           # [旧版，已停用] 旧 32 页答辩 PPTX/PDF 生成器（仅留档；最终版为 02_Pre汇报/PJ7_期末答辩汇报.pptx，16 页）
    ├── build_interactive_console.py # 生成 02_Pre汇报/PJ7_交互式实验与答辩控制台.html（离线交互控制台）
    └── pack_submission.py        # 一键预检并打包符合 eLearning 500 MB 可视化上限的 `第15组_期末pj.zip`
```

## 快速复现命令（仓库根目录执行）

```bash
# 1. 环境安装（推荐 Python 3.11 / 3.12，已锁定 mujoco==3.3.7；Windows 下项目目录与虚拟环境请勿包含中文路径）
pip install -r requirements.txt

# 2. 静态证据审计 + 4 个权重真实 PyTorch 前向推理 + E11 纯 CPU 压缩实测（无需 MuJoCo）
python reproduce.py --mode audit
python reproduce.py --mode e11-smoke

# 2b. 47 项离线单元测试（无需 MuJoCo，约 10 秒；覆盖闭环时序集成、Soft-TE、滞回共识、E11 压缩、E12–E17 核心模块与证据、2,840 局账本与打包校验）
python -m pytest tests -q

# 3. 真实 MuJoCo 核心环境冒烟测试（Lift + PushTSingleEnv + ZeroOracleEnvProxy 防火墙）
python reproduce.py --mode smoke

# 4. 真实 MuJoCo 拓展环境冒烟测试（E6 多形状 + E7 同色连通域消歧 + E8 双臂零特权隔离）
python reproduce.py --mode ext-smoke

# 5. 真实 MuJoCo 闭环复现主任务成绩（Lift 20/20 + PushT 19/20；Windows 建议 --workers 1）
python reproduce.py --mode eval-main --workers 1 --device cpu

# 6. 真实 MuJoCo 闭环复现纯视觉四色 CoordConv-ACT v3（零颜色分割）
python reproduce.py --mode eval-color --color-n 10 --workers 1 --device cpu

# 7. 端到端「采集示范 -> 从头训练 -> 闭环推理」冒烟测试
python reproduce.py --mode train-smoke --device cpu

# 8. eLearning 500 MB 可视化合规预检与 `第15组_期末pj.zip` 一键打包（输出于仓库外）
python reproduce.py --mode pack-dry
```
