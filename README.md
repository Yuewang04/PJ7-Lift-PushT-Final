# PJ7：机器人模仿学习：Lift 与推 T

整个项目都在同一套 `robosuite 1.5.2 + MuJoCo 3.3.7` 仿真环境下完成，主要用 ACT（Action Chunking with Transformers）及其改进版本来做机械臂抓取（Lift）和推 T 形块（PushT）两个任务。

除了必做和选做的主任务之外，我们还围绕示范数量、纯视觉颜色泛化、不同策略网络对比、形状迁移、干扰物消歧、双臂接力、抗扰动和模态容错等方向做了一批拓展实验。各实验的详细参数、统计检验和阴性结果都整理在 [EXPERIMENTS_OVERVIEW.md](EXPERIMENTS_OVERVIEW.md) 和 [05_关键证据/README.md](05_关键证据/README.md) 里，这里主要说明项目结构、环境配置、数据准备、训练与测试流程，以及小组成员分工。

---

## 一、成员名单与分工


| 成员 | 主要分工内容 |
| :---: | :--- |
| 成员 1 | 搭建统一的 `robosuite + MuJoCo` 仿真环境与示范采集流程；实现 Lift、PushT、四色泛化、多架构对比及 RGB-D / 双臂等核心模型与评测脚本，运行并归档主线与拓展实验记录；整理基础复现入口、离线测试、实验图表、演示视频及初版汇报材料 |
| 成员 2 |基于已有 ACT 模型开展 Lift 抓取实验的独立复现与验证，分析动作分块、时序集成、几何校准及双视角输入机制；开展 CoordConv、颜色增强与跨形状泛化的补充验证及性能分析|
| 成员 3 |基于已有任务代码开展 PushT 实验复现与参数验证，分析示范优化、时序输入及视觉刹车机制；开展双臂三维定位、动态跟踪与几何控制的独立验证，整理失败案例及改进建议|
| 成员 4 |基于已有模型开展不同模仿学习策略及视觉编码器的性能复核与对照分析；针对 RGB-D 输入拼接、分支编码、模态屏蔽及特征层融合开展补充消融实验与特征表达分析；负责最终答辩 PPT 的内容整合、实验数据核查、汇报逻辑优化、版式统一及逐页答辩讲稿的撰写与完善。|
| 成员 5 |基于已有融合模型开展双路独立动作预测、动态权重及故障切换机制的独立验证；针对环境扰动、噪声、冻帧及双路失效开展补充测试，分析跨任务融合效果与容错性能|

---

## 二、目录结构说明

```text
第15组_期末pj/（eLearning 终交压缩包五目录结构）
├── 00_提交包说明_README.md            # 提交包总览与目录导航
├── 01_代码与README/                   # 本目录（解压后请在本目录下执行复现命令）
│   ├── README.md                      # 本说明文件
│   ├── EXPERIMENTS_OVERVIEW.md        # 全部主线与拓展实验的详细记录和结果汇总
│   ├── reproduce.py                   # 统一运行入口（支持审计、冒烟测试、评测等）
│   ├── reproduce.sh / reproduce.bat   # Linux/macOS 与 Windows 的快捷脚本
│   ├── requirements.txt               # pip 依赖清单
│   ├── environment.yml                # Conda 环境配置
│   ├── MANIFEST.sha256                # 本目录文件 SHA256 校验清单
│   ├── tests/                         # 47 项离线单元测试（无需 MuJoCo 即可跑）
│   ├── 03_代码与复现/
│   │   ├── pj7/                       # 核心代码（环境、模型、视觉处理、采集、训练、评测）
│   │   ├── 02_demos/                  # 单视角 Lift 示范数据（用于 20 vs 50 示范数量对照）
│   │   ├── reference_experiments/     # 拓展与消融实验脚本
│   │   └── tools/                     # 图表、视频、离线控制台与提交打包脚本
│   ├── 04_合规说明/                   # 成员分工、AI 使用说明、参考文献和负结果记录
│   └── 05_关键证据/                   # 各实验的原始 JSON 评测日志与索引（供直接离线审计）
├── 02_模型权重/                       # 4 个核心冻结权重（约 91 MB；pj7/config.py 自动从此同级目录读取）
├── 03_成员报告/                       # 5 位成员独立期末报告 PDF
├── 04_实验结果与可视化/               # 关键证据 JSON、29 幅 450 DPI 图表、19 支 1440×880 MP4 与离线控制台 HTML
└── 05_Pre材料/                        # 最终答辩 PPTX（16 页，含逐页讲稿备注）
```

---

## 三、环境配置

建议使用 **Python 3.11**（或 3.12）新建一个虚拟环境来跑，避免和本地其他包冲突。核心仿真依赖锁定为 `robosuite==1.5.2` 和 `mujoco==3.3.7`。

### 方式 1：使用 pip 安装

解压提交的压缩包后，在终端中进入项目根目录，运行：

```bash
python -m pip install -r requirements.txt
```

### 方式 2：使用 Conda 创建环境

```bash
conda env create -f environment.yml
conda activate pj7_env
```

### 跑之前的注意事项
1. **Windows 路径问题**：项目文件夹和 Python 虚拟环境的路径**不要包含中文**，否则 MuJoCo 加载模型 STL 文件时会报错。
2. **渲染后端**：`--device cpu` 或 `cuda:0` 只决定 PyTorch 在哪个设备上计算。Linux 服务器无显示器离屏渲染通常需要设置 `export MUJOCO_GL=egl`；macOS 如果遇到离屏渲染问题需要单独配置渲染后端。
3. **测试工具**：如果想跑完整离线测试，确认环境里装有 `pytest`（`requirements.txt` 已包含）。

---

## 四、数据准备

为了控制提交包体积，压缩包里没有放原始数据集，只保留了必要的数据和权重：

1. **直接使用压缩包内自带的示范数据与权重**
   - `03_代码与复现/02_demos/` 下有两份单视角 Lift 示范数据：`lift_demos.hdf5` 和 `lift_demos_cal.hdf5`，专门用来复现 20 条 vs 50 条示范数量对照实验。
   - 同级目录 `../02_模型权重/`（GitHub 仓中位于 `03_代码与复现/checkpoints/`）自带 4 个训练好的核心权重（`lift_v456_dualcam_16k.pt`、`lift_coordconv_v3_s1111_12k.pt`、`pusht_v448_temporal_h2_48k.pt`、`pusht_vis_brake_net.pt`），总大小约 91 MB；`pj7/config.py` 已内置自动路径回退，解压后在 `01_代码与README/` 下可直接运行评测，无需手动移动权重文件。
   - **注意**：`lift_coordconv` 需要双目相机数据，不能直接拿 `02_demos/` 里的单视角文件去训，需要按下面第 2 步重新采集双目数据。

2. **重新采集示范数据**
   进入 `03_代码与复现` 目录（或者在根目录加上 `PYTHONPATH=03_代码与复现`），调用内置的脚本教师自动采集：

```bash
cd "03_代码与复现"

# 采集 50 条双目 Lift 示范（供 CoordConv-ACT 训练）
python -m pj7.collect_demos --task lift --n 50 --seed0 5000 --out ../demos/lift_50.hdf5

# 采集 50 条 PushT 示范
python -m pj7.collect_demos --task pusht --n 50 --seed0 5000 --out ../demos/pusht_50.hdf5
```

---

## 五、训练步骤

核心与拓展训练均从头开始，不加载外部预训练权重（仅迁移学习与单目深度对照实验在代码中显式声明并引入预训练模型）。如果有 NVIDIA 显卡，可以把命令里的 `--device cpu` 改成 `--device cuda:0` 加快速度。

### 1. 先跑一下最小训练流程（检查代码是否畅通）
在项目根目录运行：
```bash
python reproduce.py --mode train-smoke --device cpu
```
这步会临时采 2 条示范、训 30 步并跑一次闭环推理，只用来验证流程没报错，不代表正式成绩。

### 2. 必做③：单视角示范数量对照（20 条 vs 50 条）
在 `03_代码与复现` 目录下运行：
```bash
# 训练 20 条示范
python -m pj7.train --task lift_v456 --demos 02_demos/lift_demos_cal.hdf5 --state-key obs/state_call --img-aug --n-demos 20 --steps 16000 --seed 1111 --device cpu --out ../runs/lift_call20_s1111.pt

# 训练 50 条示范
python -m pj7.train --task lift_v456 --demos 02_demos/lift_demos_cal.hdf5 --state-key obs/state_call --img-aug --n-demos 50 --steps 16000 --seed 1111 --device cpu --out ../runs/lift_call50_s1111.pt
```

### 3. 训练双目 Lift（CoordConv-ACT）与 PushT
使用上一步自己采集的 `./demos/` 数据在 `03_代码与复现` 目录下训练：
```bash
# 训练四色泛化用的 8 通道 CoordConv-ACT（12000 步）
python -m pj7.train --task lift_coordconv --demos ../demos/lift_50.hdf5 --n-demos 50 --steps 12000 --seed 1111 --device cpu --out ../runs/lift_coordconv.pt

# 训练 PushT 时序模型（48000 步）
python -m pj7.train --task pusht_h2 --demos ../demos/pusht_50.hdf5 --n-demos 50 --steps 48000 --seed 1111 --device cpu --out ../runs/pusht_h2.pt
```

---

## 六、测试与复现步骤

### 1. 离线检查（不需要启动 MuJoCo 渲染）
在项目根目录运行：
```bash
# 核对归档 JSON 记录、代码语法及 4 个核心权重的前向传播
python reproduce.py --mode audit

# 检查模型裁剪与 FP16 轻量化压缩逻辑
python reproduce.py --mode e11-smoke

# 运行离线单元测试
python -m pytest tests -q
```

### 2. 仿真环境冒烟测试
确认 MuJoCo 渲染正常后，在根目录检查主环境与拓展环境能否正常重置和步进：
```bash
python reproduce.py --mode smoke
python reproduce.py --mode ext-smoke
```

### 3. 使用自带权重评测主任务与四色泛化
在项目根目录运行（Windows 下建议保持 `--workers 1`）：
```bash
# 复现 Lift 固定集（20 局）和 PushT 固定集（20 局）
python reproduce.py --mode eval-main --workers 1 --device cpu

# 复现四色泛化测试（每种颜色先测 10 个未见初态）
python reproduce.py --mode eval-color --color-n 10 --workers 1 --device cpu
```

### 4. 评测自己训练的模型或视觉刹车分支
在 `03_代码与复现` 目录下运行：
```bash
# 评测刚才训练的 20 条 vs 50 条示范模型
python -m pj7.eval_lift --mode call --ckpt ../runs/lift_call20_s1111.pt --seed0 9500 --n 20 --workers 1 --device cpu --out ../runs/lift_call20_eval.json
python -m pj7.eval_lift --mode call --ckpt ../runs/lift_call50_s1111.pt --seed0 9500 --n 20 --workers 1 --device cpu --out ../runs/lift_call50_eval.json

# 单独评测 PushT 视觉刹车（200 个未见初态）
python -m pj7.eval_pusht --mode vis_brake --seed0 71300 --n 200 --workers 1 --device cpu --out ../runs/pusht_vis_brake_200.json
```

---

## 七、主要实验结果速览

| 实验模块 | 内容 | 归档结果 |
| :--- | :--- | :--- |
| **Lift 必做抓取** | 固定 20 局闭环测试 | **20/20 (100.0%)**，成功回合平均 43.9 步 |
| **示范数量对照** | 单视角 20 vs 50 条示范（3 种子） | 纯视觉成功率从 **53.3% 提升到 76.7%**（+23.3 个百分点） |
| **PushT 选做推 T** | 固定 20 局 / 200 局未见初态闭环 | 固定集 **19/20 (95.0%)**；单回合零重置视觉刹车 **178/200 (89.0%)** |
| **纯视觉四色泛化** | CoordConv-ACT（3 种子 × 4 色） | 合计 **552/600 (92.0%)** |
| **拓展与消融实验** | 7 类架构对比、形状迁移、同色干扰消歧、双臂接力、抗扰动、CPU 压缩、RGB-D 双流容错、静默故障路由、世界模型与迁移分析 | 详细设置、图表、原始记录及阴性结果分析见 [EXPERIMENTS_OVERVIEW.md](EXPERIMENTS_OVERVIEW.md) |

---

## 八、其他说明

- **合规与透明说明**：AI 辅助编程的使用情况、参考文献以及实验中遇到的失败/阴性结果都单独整理在 `04_合规说明/` 目录下（包括 `AI_USAGE_DISCLOSURE.md`、`REFERENCES_AND_METHODS.md`、`INTEGRITY_AND_NEGATIVE_RESULTS.md`）。
- **演示材料**：答辩 PPT（16 页，含逐页备注）位于同级 `../05_Pre材料/PJ7_期末答辩汇报.pptx`；19 支 `1440×880` 闭环演示视频、29 幅 450 DPI 图表以及可直接双击在浏览器打开的交互式实验控制台 `PJ7_交互式实验与答辩控制台.html` 位于同级 `../04_实验结果与可视化/`。
