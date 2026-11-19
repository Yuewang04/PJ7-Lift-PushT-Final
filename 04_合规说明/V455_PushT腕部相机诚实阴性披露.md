# v455 选做 PushT 腕部相机（双相机）探索 —— 诚实阴性披露

## 结论

冻结预注册（SHA 2a1911b2…）下，腕部相机 + agentview 通道拼接 6ch 重训 ACT，DEV 选出 CAM_s2222/rp1，固定测试集 10000–10019 一次性盲测 **18/20（90%）**，独立复核 all_pass。按预注册 decision 规则判定 NEGATIVE / NO_REGRESSION，对外选做保持 **19/20（95%，v448）**。

## 方向与方法

- 根因：v446/v448 定位 84×84 agentview 在目标区被遮挡，10005 进区但保持不住；腕部相机随末端近距离跟踪方块，是历史上未接入的感知轴。
- 可行性：20/20 TEST 初态腕部视图稳定可见方块（orange frac min 0.0326，约 agentview 2×）。
- 数据：`pusht_demos_term120_wrist_nc.hdf5`，确定性回放回填腕部帧，120/120 条 agentview 逐位一致（max diff 0）。
- 单自由度：agentview(3ch)+wrist(3ch)=6ch；其余 120 示范 / 48000 步 / batch32 / lr3e-4 / chunk32 / kl1e-2 冻结到 v448 单帧配方（不与时序叠加）。
- 两臂 seed 1111/2222；DEV 带 59600032–59600063（32 局，与 v453p/TEST 不相交）；replan {1,32}。

## DEV 选臂

| 组合 | n_ok/32 | mean_max_cov |
|---|---|---|
| CAM_s1111/rp1 | 19 | 0.8579 |
| CAM_s1111/rp32 | 16 | 0.8571 |
| CAM_s2222/rp1 | 25 | 0.9059 |
| CAM_s2222/rp32 | 22 | 0.8868 |

冻结选中 **CAM_s2222/rp1**（replan=1）。

## 盲测与失败案例

- TEST n_ok = 18/20，mean_max_cov = 0.9249，失败 seed：[10004, 10011]
- 逐 seed 明细见 `v455_blind_test.json`；独立复核对 hold/success 逐行重算 = 一致。

## 纪律

- TEST 只在 DEV 选出唯一 winner 后运行一次；未参与任何选择或调参。
- 无 best-of-N、无 TEST 后重训、capability_claim=False。
- n=20 固定测试集，Wilson 95% CI 宽；结论为该测试集观察值，非总体显著性声明。
- 阴性结果如实发布，对外选做保持 v448 19/20。

源文件 SHA / 池 SHA / DEV/TEST 带见 `v455_frozen_preregistration.json`。

## 关键发现：对因下药成功但出现 seesaw

逐 seed 与 v448 权威结果对比（脚本 `scripts_v454/analyze_v455.py`）：

- **10005 被修复**：这正是 v448 唯一失败、v446/v448 根因诊断锁定的"目标区遮挡"seed。
  双相机下 10005 成功（final_cov 0.8603、final_dist 0.0051、hold 10），
  **证明腕部相机确实补上了 agentview 在目标区缺失的定位信息**——本轮的核心假设得到验证。
- **新增 2 个失败 10004、10011**：两者 cov 都曾接近目标（max_cov 0.889 / 0.896）但保持不住，
  属于边缘对齐抖动，与 v443/v449p 等历史阴性同型。
- mean_max_cov 0.9249 ≈ v448 的 0.9274（基本持平）。

判读：腕部相机对症"目标区遮挡"这一具体根因（10005 修复是干净的机制证据），
但把失败点移动到了别的 seed，失败数量未减少（1 → 2）。这与项目十余轮结论一致——
在该框架下 19/20 已是结构性天花板，单纯换感知视角只改变哪些 seed 失败，不改变数量。
本轮因此如实判阴性，不外推到门面，选做保持 v448 19/20（95%）。
