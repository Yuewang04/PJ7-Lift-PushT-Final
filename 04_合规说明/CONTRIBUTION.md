# 成员贡献与 AI 使用说明（可编辑模板）

> 与报告第 13 节、PJ6 课程设计报告口径一致：**按角色记录 5 人分工，具体人名由组内确认后填写**。
> 本文件不包含任何虚构姓名；填好「姓名 / 学号」两列即可直接随报告提交。
> 分工内容按本项目真实产物编写，每行都给出可核验的文件位置，便于答辩核对。

## 5 人分工表

| 序号 | 姓名（组内填写） | 学号（组内填写） | 角色 | 具体承担的工作 | 可核验产物 |
|---|---|---|---|---|---|
| ① | （待填） | （待填） | 环境与示范数据 | robosuite / MuJoCo 与 GPU/EGL 环境验证；60 条脚本示范采集；HDF5 状态生成；固定测试初态的 `env.rng` / `placement_initializer.rng` / sampler `rng` 全同步 | `01_env_check/`、`02_demos/`、`scripts/00*`–`01*`、`env_check.json`、`demos_meta.json` |
| ② | （待填） | （待填） | 模型实现与训练 | ACT 精简实现（图像 CNN + 本体状态 + Transformer、32 步 action chunk）；推理 `predict()` 的 HWC→CHW 修正；多种子训练与 CAC 训练目标 | `act_model.py`、`scripts/02_train_act.py`、`scripts/29_train_cac.py`、`03_act/` |
| ③ | （待填） | （待填） | 感知表示与定标创新 | VGE-pix / VGE-3D / VGE-Cal；`cal` / `cals` / `call` 三种状态；Grasp-Latched 纯视觉估计器与夹爪 held-band 判据；只用训练示范拟合定标常量 | `scripts/17*`–`19b*`、`common.py`、`cal_meta.json`、`cal_variants_meta.json` |
| ④ | （待填） | （待填） | 评测、统计与可复现性 | 固定阈值/时长/初态的公平闭环评测；Wilson / McNemar / 配对 bootstrap / Fisher；预注册文件；消融、干预、锁存审计与种子失效归因 | `scripts/03*`、`07*`、`20*`–`28*`、`30*`、`04_eval/`、`stats_v3.json` |
| ⑤ | （待填） | （待填） | 报告、图表、Pre 与答辩 | 全套 Markdown 报告与 README、21 张 300 DPI 图、504×504 真实帧与 680×680 推 T 原生渲染帧、rollout GIF、34 页可编辑 PPT、复现清单与提交物自查 | `scripts/24*`、`25*`、`31*`–`84*`、`05_report/` |

## 贡献占比（组内确认后填写，合计 100%）

| ① | ② | ③ | ④ | ⑤ |
|---|---|---|---|---|
| （待填） | （待填） | （待填） | （待填） | （待填） |

## AI 使用说明

- **AI 辅助范围**：实验方案设计、全部 `scripts/*.py` 代码、定标与统计脚本、报告/图表生成、PPT 版式。
- **人工把关**：关键代码（评测口径 `common.py`、估计器 `_CalLatchTracker`、训练与评测主循环、
  `29_train_cac.py` 的接触感知采样与加权损失、统计检验）均可由组员逐行说明与修改；
  预注册判定、阈值来源、负面结果的去留与口径变更由人工复核；**AI 不直接决定实验结论**。
- **真实性**：所有实验在远端服务器真实执行，报告数字由 `24_make_report_v3.py` 从
  `04_eval/*.json` 与 `stats_v3.json` 读取生成，未手工填写或由模型生成结论性数字。

## 引用来源

见报告第 13 节：robosuite (Zhu et al., 2020)、MuJoCo (Todorov et al., 2012)、
ACT/ALOHA (Zhao et al., 2023)、LeRobot `lerobot/pusht` 与 `gym-pusht`、
Wilson (1927) / McNemar (1947) / Fisher (1922) / Efron & Tibshirani (1993)，
以及课程 `Final_PJ.pptx` 第 11–13 页。**未使用任何预训练模型权重。**

## 版本一致性说明（v3.39 追加，不改上表历史口径）

上表是 v3.13 交付快照的分工记录，其中「21 张 300 DPI 图 / 34 页可编辑 PPT」是
**当时**的真实状态；按 append-only 原则原样保留、不回填、不改写。当前提交包的
真实状态（全部可由归档内文件直接核验）为：

- 可编辑 Pre：`05_report/PJ7_v3_Pre_CAC.pptx`，**50 页**，全 deck 零 `.svg`
  占位，页脚统一 `/50`，slide49 嵌入真实 300 DPI 栅格 PNG。
- 300 DPI 图：`05_report/fig_v3_*.png` 共 **40 张**（含本轮
  `fig_v3_v339_cvr.png`），全部由 `scripts/figure_style.py` 统一输出 `dpi=300`。
- 机制检验：v3.22–v3.39 共 **17 类**，全部发生在选做达标之后，均为完全前瞻、
  独立预注册的过程记录；负面结果逐轮如实发布，未改任何历史数字或 Tier。
- 归档：`pj7_v321_final.tgz` + `06_pusht/v321_archive_manifest.json`，
  逐文件 md5 可校验；本地扁平镜像与打包字节一致性由
  `scripts/verify_packed_v339.py` 复核。

成员姓名、学号与贡献占比仍为 `（待填）`，须由本人填写；助手不代填人事信息。
本报告只补一致性说明，**不改上表任何分工内容或历史数量**。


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
