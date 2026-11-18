# checkpoint 归档说明（最终提交包口径）

## 1. 必做 Lift 权重（`03_代码与复现/scripts/`）

| 文件 | 用途 | 对应结果 |
|---|---|---|
| `act_call_n50_seed1111.pt` | v3-c 对照（标定未修正） | 16/20（80%） |
| **`act_v450_cal3_n50_seed1111_s4000.pt`** | **v450 最终权威权重（标定修正）** | **18/20（90%）** |

- 权威评测 JSON：`05_关键证据/eval_v450_blind_test.json`
- 开发集筛选：`05_关键证据/eval_v450_dev_screen.json`（seed 9140–9171，32 局）
- 标定拟合记录：`05_关键证据/v449_cal_fit.json`（只用训练侧 seed 5000–5199，5 折交叉验证）
- 预注册：`05_关键证据/v450_frozen_preregistration.json`

复现命令（在远端工作区根目录）：

```bash
.venv/bin/python scripts/v450_make_demos.py          # 用修正标定重算示范特征
.venv/bin/python scripts/v450_eval.py --configs <cfg.json> --out v450_reproduce.json
```

## 2. 选做 PushT 权重（`03_代码与复现/single_env_rebuild/`）

| 文件 | 用途 | 对应结果 |
|---|---|---|
| `act_pusht_n20_seed1111.pt` | 20 条示范、4000 步基线 | 原发布基线 |
| `act_pusht_n50_seed1111.pt` | 50 条示范、4000 步基线 | 原发布基线对照 |
| `act_pusht_n50_s12000.pt` | v430 涨分 checkpoint | 7/20（35%） |
| `act_pusht_n60_s24000.pt` | v431 涨分 checkpoint | 13/20（65%） |
| `act_pusht_v439_term120_48k.pt` | v439 | 18/20（90%） |
| **`act_pusht_v448_temp2_48k_h2.pt`** | **v448 最终权威 checkpoint（时序 RGB，H=2）** | **19/20（95%）** |

- 权威评测 JSON：`eval_pusht_single_v448.json`（与 `05_关键证据/` 中的 v448 盲测记录一致）

## 3. 最终评测口径

- Lift：`v450` 权重 + 判据「抬升 ≥ 0.10 m、夹爪距 cube ≤ 0.10 m、连续保持 10 步、250 步上限」，
  固定初态 seed 9000–9019 → **18/20（90%）**。
- PushT：`v448` 权重 + 判据「coverage ≥ 0.85、dist ≤ 0.025 m、ang ≤ 0.25 rad、连续保持 10 步」，
  固定初态 seed 10000–10019 → **19/20（95%）**。
- 两个任务共用同一套 robosuite 1.5.2 + MuJoCo 3.3.7、同一 Panda、同一 agentview 相机、
  同一 OSC_POSE 控制器。

## 4. 复现准则

1. Lift 只用 `03_代码与复现/scripts/` 的脚本与权重；PushT 只用 `single_env_rebuild/` 的脚本与权重。
2. 两项任务都以「固定测试集、一次性评测」为准，不做测试集调参；开发集 band 与测试集不相交。
3. 不混用旧 gym-pusht 的 `eval_pusht.json` 与 17/20 结果。

> 对应说明：[`00_提交说明_按老师要求.md`](../00_提交说明_按老师要求.md) ·
> [`单一环境重做说明.md`](单一环境重做说明.md) ·
> [`V450_标定修正涨分披露.md`](V450_标定修正涨分披露.md) ·
> [`V449P_时间聚合诚实阴性披露.md`](V449P_时间聚合诚实阴性披露.md)
