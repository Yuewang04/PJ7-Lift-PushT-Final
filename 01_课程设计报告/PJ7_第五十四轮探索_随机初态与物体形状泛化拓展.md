# 第五十四轮探索：随机初态鲁棒性与物体形状泛化（老师鼓励的拓展方向）

> 本轮回应老师 2026-11-21 群澄清中"鼓励进一步探索随机初始化物体位置、其他形状、多个物体、
> 双臂接力搬运……拓展不必全部完成，重点是有清楚的实验问题和结果分析"。
> 本组选择其中两条**不需要改动权威判据、可在统一设施上严格对照**的拓展轴完成：
> **① 全新随机初态鲁棒性**；**② Lift 物体形状泛化（zero-shot）**。
> 权威成绩口径不变：Lift 20/20（v456）、PushT 19/20（v448），拓展结果为附加证据，不覆盖权威口径。

---

## 一、实验问题与设计

### 1.1 为什么选这两条轴

老师鼓励的四类拓展里，多物体与双臂接力需要新环境、新示范、新判据，工作量大且难在 Pre 上
与既有主线形成干净对照；随机初态与物体形状则可以用**现成权威权重、现成判据、同一仿真栈**，
仅改变初态分布 / 物体几何，做严格的单自由度拓展评测，实验问题清楚、结果可分析。

### 1.2 纪律

- 所有拓展评测使用**已冻结的权威权重**（Lift v456 `act_lift_v456_cam16k_s1111.pt`、PushT v448
  `act_pusht_v448_temp2_48k_h2.pt`），不重训、不调参、不改判据。
- 拓展 seed 段与训练/DEV/TEST 全部不相交：Lift 随机初态 70000–70199，PushT 71000–71299，
  形状对照 72000–72059。
- 形状轴：三种几何体用**同一批 seed、同一权重、同一判据**，只换物体几何（cube / cylinder / rect），
  构成严格对照。
- 判据、replan、视觉标定、步数上限全部沿用 v456 / v448 权威评测器，未作任何放宽。

---

## 二、轴一：全新随机初态鲁棒性

### 2.1 Lift（v456，200 个未见随机初态，seed 70000–70199）

| 指标 | 数值 |
|---|---|
| 成功率 | **198/200 = 99.0%** |
| 完成步数（成功回合） | 均值 44.6，中位数 43，范围 40–121 |
| 失败 | 2 局（seed 70153 未抬起、70162 抓空/未抓取） |
| 平均最大抬升 | 0.2088 m |

**结论**：v456 在两倍于固定测试集规模、完全未见的随机初态上仍保持 99%，与固定集 20/20 一致，
说明 Lift 满分不是对 20 个固定 seed 的过拟合，策略对立方体初始位置扰动鲁棒。

### 2.2 PushT（v448，300 个未见随机初态，seed 71000–71299）

| 指标 | 数值 |
|---|---|
| 成功率 | **262/300 = 87.3%** |
| 完成步数（成功回合） | 均值 65.8，中位数 62，范围 39–175 |
| 失败 | 38 局 |
| 平均最大覆盖率 | 见证据 JSON `mean_max_cov` |

失败机理分解（38 局）：

- **38/38 全部 hold=0 且跑满 250 步超时**；
- **24/38 曾在过程中达到 cov ≥ 0.85（最高 0.911）但最终没保持住**，平均 final_cov 0.811；
- 这与固定测试集唯一失败 seed 10005（曾达 0.9001、最终 0.8335、hold=0）**机理完全一致**。

**结论**：PushT 在更宽的初态分布上成功率从固定集 95% 降到 87.3%，暴露出鲁棒性短板；
但失败不是"推不到位"，而是"到位后稳不住"——大样本统计为此前 v471/v475/v478 的机制诊断
提供了独立佐证：这是该物理设定 + 判据下的能力边界，而非初态覆盖不足。这也解释了为什么
20+ 轮推理侧/数据侧干预都无法把固定集 19/20 推到 20/20。

---

## 三、轴二：Lift 物体形状泛化（zero-shot）

### 3.1 方法

用 monkey-patch 把 robosuite 官方 `Lift._load_model` 里的红色方块（`BoxObject`, name="cube"）
替换为同色几何体：圆柱 `CylinderObject(size=[0.021, 0.021])` 与长方体 `BoxObject(size=[0.015,0.030,0.020])`。
物体 name 保持 "cube"，因此 `cube_pos` / `gripper_to_cube_pos` 观测键、cal3 视觉定位接口、
成功判据全部原样不变。arena / robot / controller / camera / placement 全部官方默认。
权重仍是方块训练的 v456，不做任何形状相关重训或参数调整。

### 3.2 结果（同一批 seed 72000–72059，各 60 局）

| 物体形状 | 成功率 | 成功回合均步数 | 失败构成 |
|---|---:|---:|---|
| 立方体 cube（对照） | **59/60 = 98.3%** | 43.6 | 抓空/未抓取 1 |
| 圆柱 cylinder | **59/60 = 98.3%** | 43.6 | 未抬起 1 |
| 长方体 rect（细长） | **49/60 = 81.7%** | 55.1 | 抓空 4、抬升不足 1、未抬起 6 |

**结论**：

- 同色圆柱可 zero-shot 迁移，成功率与方块对照**完全持平**（59/60 vs 59/60）——cal3 的红色分割
  只取质心 (u,v)，对投影面积变化不敏感，圆柱的圆形轮廓不影响抓取策略。这支持老师"抓取其他形状
  可作为拓展"的方向，且表明本方法对常见同色几何体有真实泛化能力。
- 细长长方体明显下降（81.7%），失败以"抓空/未抬起"为主——夹爪开合与接近策略是按 0.02 m 方块
  尺度训练的，对 0.030 m 长的细长物体抓取点估计失配。这是有清楚机理的阴性结果，如实记录。

---

## 四、与既有结论的一致性

1. Lift 随机初态 99% + 圆柱 98.3%：说明必做满分稳健，不是固定集偶然。
2. PushT 随机初态 87.3% 且失败机理与固定集 10005 一致：独立佐证"到位稳不住是能力边界"，
   与 v478 数据层结论、v471/v475 推理侧结论三方互证。
3. 本轮不改任何权威口径，拓展证据以 append-only 方式补充，符合全部预注册与盲测纪律。

---

## 五、复现命令（远端工作区根目录 `/personal/wy/13_PJ7_Lift_ACT`）

```bash
# 轴一：随机初态
.venv/bin/python scripts_v454/eval_lift_wrist.py \
  --ckpt final_submission/03_代码与复现/single_env_rebuild/act_lift_v456_cam16k_s1111.pt \
  --seeds $(python3 -c 'print(",".join(str(s) for s in range(70000,70200)))') \
  --device cuda:0 --workers 8 --out results/ext/lift_randinit_200.json
.venv/bin/python scripts_v454/eval_pusht_avtemp.py \
  --ckpt final_submission/03_代码与复现/single_env_rebuild/act_pusht_v448_temp2_48k_h2.pt \
  --seeds $(python3 -c 'print(",".join(str(s) for s in range(71000,71300)))') \
  --device cuda:1 --workers 8 --out results/ext/pusht_randinit_300.json

# 轴二：形状 zero-shot（同一批 seed，只换 --shape）
for sh in cube cylinder rect; do
  .venv/bin/python scripts_v454/eval_lift_shape.py \
    --ckpt final_submission/03_代码与复现/single_env_rebuild/act_lift_v456_cam16k_s1111.pt \
    --shape $sh --seed0 72000 --n 60 --device cuda:0 --workers 8 \
    --out results/ext/shape_${sh}_60.json
done
```

证据：`05_关键证据/ext_lift_randinit_200.json`、`ext_pusht_randinit_300.json`、
`ext_shape_cube_60.json`、`ext_shape_cylinder_60.json`、`ext_shape_rect_60.json`。
脚本：`03_代码与复现/scripts_v4xx/ext_lift_shape_env.py`、`ext_eval_lift_shape.py`。
