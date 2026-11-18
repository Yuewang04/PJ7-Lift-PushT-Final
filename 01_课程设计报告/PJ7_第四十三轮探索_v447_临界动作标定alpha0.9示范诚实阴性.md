# PJ7 第四十三轮探索：v447 临界动作标定 alpha=0.9 示范 诚实阴性

## 结论

本轮测试 v439（alpha=1.0）与 v443（alpha=0.8）之间的临界动作甜点 alpha=0.9。
DEV 192 episodes 冻结选 **ANCHOR/replan32**，官方 TEST 一次盲测 **16/20**
（失败 seed [10001, 10012, 10015, 10017]），独立复核 18/18 all_pass。
判定 **NO_IMPROVEMENT**；逐 seed 与 v439 比较：FAIL→OK 1 个 [(10005, 'FAIL→OK', 0.1038)]；OK→FAIL 3 个 [(10001, 'OK→FAIL', -0.0849), (10012, 'OK→FAIL', -0.051), (10015, 'OK→FAIL', -0.0279)]；mean_max_cov 净变化 -0.0080。NO_IMPROVEMENT：未超过 v439 18/20，未集成。该 seesaw 说明临界幅度只改变失败 seed 分布，未提高净数量。

## 方法与单一自由度

| 项 | v439 | v447 |
|---|---|---|
| 示范数 | 120 | 120 |
| 临界区动作 | 原样 | ×0.9 |
| 临界区之前前缀 | — | 逐字节一致 |
| 状态-动作一致性 | 原轨迹 | 重放缩放后真实采集 |
| 教师/环境/判据/seed/训练 | 冻结 | 不变 |

## DEV 排名

| arm / replan | DEV / 32 | mean max cov |
|---|---:|---:|
| ANCHOR / r32 | 26/32 | 0.9154 |
| CAL90_48K / r1 | 25/32 | 0.8877 |
| CAL90_24K / r1 | 24/32 | 0.9023 |
| CAL90_48K / r32 | 24/32 | 0.8876 |
| ANCHOR / r1 | 23/32 | 0.9018 |
| CAL90_24K / r32 | 22/32 | 0.8844 |

## TEST seesaw（v439 → v447）

逐 seed 与 v439 比较：FAIL→OK 1 个 [(10005, 'FAIL→OK', 0.1038)]；OK→FAIL 3 个 [(10001, 'OK→FAIL', -0.0849), (10012, 'OK→FAIL', -0.051), (10015, 'OK→FAIL', -0.0279)]；mean_max_cov 净变化 -0.0080。

## 口径

DEV→TEST 分离、一次盲测、无 test-set 调参、无 best-of-N、capability_claim=False。
原始证据 results/v447/。
