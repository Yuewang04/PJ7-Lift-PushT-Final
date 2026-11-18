# v447 临界动作标定 alpha=0.9 示范 诚实阴性披露（append-only）

本文件**新增**，不改写任何既有披露或冻结裁决。

- 预注册 sha `7e9b50326ef8c16a87b98932027f3116f355f79eac3abea7c91b852bab6fa7e0`，DEV band 57000000..57000031，冻结于结果之前；源文件 SHA 全锁。
- 单一自由度：v439 成功即终止示范 → 临界区（达标前 12 步）动作幅度 ×0.9；
  共享 seed 前缀逐字节一致，ratio 守卫实测 0.9；
  差异 seed 见 results/v447/v447_collect_record.json。
- 0-episode：alpha=0.90 65/65 达标、mean_cov 0.9086、mean_ang 0.0686；
  目标是在 v439（alpha=1.0）与 v443（alpha=0.8）之间寻找甜点。
- DEV 192 episodes 排名见置顶稿第四十三节；冻结选 ANCHOR/replan32 → 官方 TEST 一次盲测
  **16/20**（失败 seed [10001, 10012, 10015, 10017]），独立复核 18/18 all_pass。
- 判定 **NO_IMPROVEMENT**；逐 seed 与 v439 比较：FAIL→OK 1 个 [(10005, 'FAIL→OK', 0.1038)]；OK→FAIL 3 个 [(10001, 'OK→FAIL', -0.0849), (10012, 'OK→FAIL', -0.051), (10015, 'OK→FAIL', -0.0279)]；mean_max_cov 净变化 -0.0080。NO_IMPROVEMENT：未超过 v439 18/20，未集成。该 seesaw 说明临界幅度只改变失败 seed 分布，未提高净数量。
- 当前最佳仍为 v439 18/20（若本轮正向则按 append-only 更新）。原始证据 results/v447/。
