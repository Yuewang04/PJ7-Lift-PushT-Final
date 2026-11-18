# 图表索引

本目录共 156 张 300 DPI 图，均由实验脚本从结果 JSON 生成，非 AI 配图。文件名前缀说明：

| 前缀 | 含义 |
|---|---|
| `fig_*.png` | 必做 Lift 主线图：成功率、步数、损失曲线、失败案例、方法示意 |
| `fig_v3_*.png` | v3.x 各轮实验图：预注册盲测、机制消融、置信区间、阈值敏感性等 |
| `ppt_*.png` | 答辩 PPT 用的配图，按机制缩写命名（如 `ppt_lbx_blind`、`ppt_final_verdict`） |

## 常被引用

| 文件 | 内容 |
|---|---|
| `fig_lift_and_steps.png` | Lift 成功率与所用步数（含箱线图） |
| `fig_success_rate.png` | 各方法成功率对照 |
| `fig_v3_sample_cards.png` | 同一初态、不同种子的样本卡 |
| `fig_v3_pusht_trajectory.png` | 一次成功 PushT 轨迹（**早期 gym-pusht 环境，历史留档**） |
| `fig_v3_final_verdict.png` | 第七组盲测裁决（**早期环境，历史留档**） |

> 注：标注"历史留档"的 PushT 图来自旧的 gym-pusht 环境。最终口径的 PushT 结果见
> [`../../03_代码与复现/single_env_rebuild/eval_pusht_single.json`](../../03_代码与复现/single_env_rebuild/eval_pusht_single.json)
> 与仓库首页的两张学术结果图。

每张图的生成脚本可在 [`../../03_代码与复现/CODE_INDEX.md`](../../03_代码与复现/CODE_INDEX.md) 中按机制名检索。
