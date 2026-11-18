# PushT checkpoint 归档说明（最终提交包口径）

## 1. 最终权重清单

全部模型权重统一位于 `03_代码与复现/single_env_rebuild/`：

| 文件 | 用途 | 对应结果 |
|---|---|---|
| `act_pusht_n20_seed1111.pt` | 20 条示范、4000 步基线 | 原发布基线 |
| `act_pusht_n50_seed1111.pt` | 50 条示范、4000 步基线 | 原发布基线对照 |
| `act_pusht_n50_s12000.pt` | v430 涨分 checkpoint | 7/20（35%） |
| `act_pusht_n60_s24000.pt` | v431 涨分 checkpoint | 13/20（65%） |
| **`act_pusht_v439_term120_48k.pt`** | **v439 最终权威 checkpoint** | **18/20（90%）** |

## 2. 最终评测口径

- 权威 checkpoint：`act_pusht_v439_term120_48k.pt`
- 权威评测 JSON：`eval_pusht_single_v439.json`
- 最终结果：18/20（90%），逐 seed 结果、覆盖率与独立复核均记录在该 JSON 中。

## 3. 复现准则

1. 复现最终 PushT 实验时，只使用 `03_代码与复现/single_env_rebuild/` 中的脚本、权重和评测 JSON。
2. 最终口径使用 `act_pusht_v439_term120_48k.pt` 与 `eval_pusht_single_v439.json`。
3. 不混用旧 gym-pusht 的 `eval_pusht.json` 与 17/20 结果。

> 对应说明：[`00_提交说明_按老师要求.md`](../00_提交说明_按老师要求.md) ·
> [`单一环境重做说明.md`](单一环境重做说明.md) ·
> [`V439_单一环境涨分说明.md`](V439_单一环境涨分说明.md)
