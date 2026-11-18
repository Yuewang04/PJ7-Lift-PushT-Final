# 脚本导航

本目录保留完整实验时间线，共 619 个脚本，按文件名前缀编号递增。完整的作用索引见 [`../CODE_INDEX.md`](../CODE_INDEX.md)。

## 先看这几个

复现与核对只需要下面这些文件，其余均为历史探索记录：

| 文件 | 作用 |
|---|---|
| `00_env_check.py` | 必做①：环境、相机、控制、reset 验证 |
| `01_collect_demos.py` | 必做②：采集 Lift 成功示范 |
| `02_train_act.py` | 必做②：训练 ACT（PushT 重做也用它） |
| `03_eval_act.py` | 必做③：Lift 闭环评测 |
| `08_stats.py` | 统计：Wilson CI / McNemar / bootstrap |
| `common.py` / `act_model.py` / `stats_utils.py` | 公共配置、ACT 模型、统计工具 |

**PushT 单一环境重做**的代码不在本目录，见 [`../single_env_rebuild/`](../single_env_rebuild/)，这是最终口径。

## 其余脚本怎么读

文件名前缀就是实验推进顺序：

| 前缀 | 含义 |
|---|---|
| `00`–`09` | 必做主线：环境、示范、训练、评测、统计、可视化 |
| `10`–`119` | PushT 选做早期：环境搭建、ACT 基线、失败诊断、突破方法 |
| `120`–`299` | v3.2x 机制验证：预注册盲测、冻结判定、各类消融 |
| `300`–`599` | v3.3x–v3.5x 后续探索：多为阴性结果，如实保留 |
| `6xx`–`15xx` | v3.4x–v4.2x 后续机制探索与交付整理 |
| `run_v*.sh` | 对应版本的批量运行脚本 |
| `*_verdict.py` / `*_figure.py` | 某轮裁决与配图生成 |
| `build_*` / `finish_*` / `update_footer_*` | 报告与 PPT 生成、页脚更新等交付工具 |

这些脚本记录了大量阴性结果和方法迭代，按 append-only 保留，供追溯；**不要按它们复现最终 PushT 结果**。

## 谁在用这些脚本

- 报告 §12 的复现命令指向 `00`–`08` 主线脚本。
- `single_env_rebuild/02_eval_pusht_single.py` 通过 `sys.path` 引用本目录的 `common.py` 与 `act_model.py`，故本目录位置不能改动。
- 历史结果的原始 JSON 见 [`../../05_关键证据/`](../../05_关键证据/)。

逐脚本作用（含每个 `run_v*.sh` 与一次性排障脚本）见 [`../CODE_INDEX.md`](../CODE_INDEX.md)。
