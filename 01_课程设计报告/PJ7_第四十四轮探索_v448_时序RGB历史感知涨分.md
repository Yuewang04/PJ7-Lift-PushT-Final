# PJ7 第四十四轮探索：v448 时序 RGB 历史感知 涨分

## 结论

本轮把 v439 单帧观测扩展为同一相机最近 H 帧堆叠，作为感知层单自由度实验。
DEV 256 episodes 冻结选 **TEMP2_48K/H2/replan1**，官方 TEST 一次盲测 **19/20**
（失败 seed [10005]），独立复核 19/19 all_pass。
判定 **IMPROVEMENT_OBSERVED**；逐 seed 与 v439 比较：FAIL→OK 1 个 [(10017, 'FAIL→OK', 0.125)]；OK→FAIL 0 个 []；mean_max_cov 净变化 +0.0165。IMPROVEMENT_OBSERVED：超过 v439 18/20，按 append-only 规则集成。

## 方法与单一自由度

| 项 | v439 锚 | v448 |
|---|---|---|
| 示范池 | 120 条成功即终止 | 完全相同（SHA 锁定） |
| RGB 输入 | 当前帧（H=1） | H=2 / H=4 帧栈 |
| 相机/环境/状态/判据 | 冻结 | 不变 |
| 训练 steps | 48K | 24K / 48K |
| TEST | 10000..10019 | 同一集合，一次盲测 |

## DEV 排名

| arm / replan | DEV / 32 | mean max cov |
|---|---:|---:|
| TEMP2_48K / r1 | 29/32 | 0.9146 |
| ANCHOR / r1 | 29/32 | 0.9096 |
| TEMP2_24K / r1 | 27/32 | 0.9205 |
| TEMP4_48K / r1 | 27/32 | 0.9193 |
| TEMP2_48K / r32 | 25/32 | 0.8947 |
| ANCHOR / r32 | 24/32 | 0.9051 |
| TEMP4_48K / r32 | 22/32 | 0.8959 |
| TEMP2_24K / r32 | 18/32 | 0.8755 |

## TEST seesaw（v439 → v448）

逐 seed 与 v439 比较：FAIL→OK 1 个 [(10017, 'FAIL→OK', 0.125)]；OK→FAIL 0 个 []；mean_max_cov 净变化 +0.0165。

## 口径

DEV→TEST 分离、一次盲测、无 test-set 调参、无 best-of-N、capability_claim=False。
原始证据 results/v448/。
