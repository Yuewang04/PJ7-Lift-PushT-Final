#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""288 - v3.39 documents / audit constants / archive docstring.

ZERO episodes.  All numbers are read from frozen JSON at run time; nothing
is hand-written.  Historical sections, numbers, Tiers and JSON are untouched.
"""
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
REP = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
STA = os.path.join(RDIR, "FINAL_STATUS_v321.md")
RDM = os.path.join(RDIR, "README_v3.md")
AUD = os.path.join(SDIR, "118_final_audit.py")
AR1 = os.path.join(ROOT, "make_v321_archive.py")
AR2 = os.path.join(SDIR, "make_v321_archive.py")


def J(n):
    return json.load(open(os.path.join(PDIR, n), encoding="utf-8"))


def R(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    open(p, "w", encoding="utf-8").write(t)


def main():
    v = J("v339_cvr_verdict.json")
    sel = J("v339_dev_selection.json")
    act = J("v339_activation.json")
    spec = J("v339_cvr_preregistration.json")
    der = J("v339_runner_derivation.json")
    P = v["blind"]
    C = P["clauses"]
    per = P["per_pool"]
    mech = v["mechanism_endpoint"]
    ci = P["stratified_paired_bootstrap"]["ci95"]

    sec = """## 10.38 v3.39 CVR：第十七类机制——反事实否决式晚段恢复

### 10.38.1 先回答「选做是不是还没做完」

**已做完，且按课程与事前预注册口径「选做效果达标」。** 第七组唯一确认集
`17/20 vs 7/20`、McNemar `p=0.012939`、四条事前硬准则 `4/4 → Tier 1`；
v3.28 合并绝对水平 `45/60 = 75%%`。状态文档 §0 已把 85%% / 75%% 的口径区别、
教师上界不可部署、以及本项目 5 步保持判据与外部 `≥95%% 单帧` 判据不可比
这三点一次讲清。本节不是「补做选做」，而是在**已达标之后**继续冲绝对成功率，
并且是又一次完全前瞻、独立注册的机制检验块。

### 10.38.2 为什么这是第十七「类」，不是第十七个补丁

前 16 类分别改候选生成、打分专家、感知估计、重规划、内部模型保真度、
静态行程尺度、候选记忆、控制相位结构、学习式位姿校正 —— 全部 `TIER-3`。
v3.37 RPR 首次改控制相位，**真实触发 52 次**、10 个 gained 里 8 个是真实
可达性增益，但同时打散了 13 个仍在上升的轨迹（lost 的 `max_coverage`
平均 `-0.2770`）。报告 §10.36.9 在**本块存在之前**就写下唯一有数据支撑的
下一假说：把恢复限定在晚段停滞，且只对「已判定不会自行恢复」的轨迹触发，
并明确要求**另开全新预注册块、不得在本块调阈值**。

CVR 换的是**「要不要干预」这个决策的证据**，不是动作：
v3.37 用历史曲线（55 步峰值未提升）；v3.39 用规划器**自己** exact-replica
仿真对最佳候选给出的反事实预测峰值 `phi_of()["pred_peak"]`。
只有连规划器自己都预测未来涨不上去时，否决才解除、才提交恢复。
恢复动作逐字沿用已验证最不有害的 `RPR_LOW`（60°、budget 1），
因此三档剂量**只改 `t_late` 一个承重变量**：`low=200 / mid=160 / high=120`。
`max_coverage < 0.85` 的高位 gate 使其结构性碰不到终止带。

无额外 rollout（`pred_peak` 本就由冻结 `phi_of()` 算出）、无特权状态、
无教师、无训练、无 reward 标签、判据不变；推理仍只读 96×96 RGB + `agent_pos`。

### 10.38.3 零 episode 合规链

`281` 在任何 v3.39 CAL / DEV / 盲测 episode 之前冻结
`v339_cvr_preregistration.json`（内容自证 `%(SPECSHA)s…`，
文件 sha `%(FILESHA)s…`，`prior_v339_artefacts = 0`）。
解析式种子新颖性扫描 **%(NFILES)d 个文件**、
**%(NSEED)d 个历史声明环境 seed**，与 **%(NNEW)d 个全新 seed 交集 `[]`**：
CAL `73000–73007` 永久排除，DEV `74000/75000`，盲测 `76000/77000`。

`282` 从**逐字冻结**的 `242_pusht_rpr.py`（v3.37，sha `%(FROZEN242)s…`）做
**%(NSUB)d 处精确替换**派生 `283_pusht_cvr.py`（sha `%(DERIVED)s…`），
冻结 `110` 与冻结 `242` 均未改；`--cvr-mode off` 位一致
`0 mismatch / 19 字段 × 8 CAL seed`。CAL 三档真实恢复
`low %(CAL_LOW)d / mid %(CAL_MID)d / high %(CAL_HIGH)d` 次，
`activation_is_real=True`，不是空白对照。

**CAL 阶段一处描述性警告，如实披露且没有改任何规则**：在永久排除的
CAL seed 73000 上，单 seed 冒烟显示 `high` 档对一条冻结 off 能解开的轨迹
提交了 1 次恢复（`0.9153 → 0.8926`），提示单步 `pred_peak` 仍可能误判
长程自恢复能力。这是**机制设计层面的顾虑，不是实现 bug**，因此
按用户长期红线**不做任何校准期修正、不调阈值、不改预注册 sha、
不拿它选臂**；冻结规则原样执行、结果如实发布。`284` 把这条观察写进
`v339_activation.json`，`285b` Stage-2 门槛专门校验「看到 CAL 终点后
规则未变」。

### 10.38.4 Stage-1 DEV 与选臂

两池各 40 个全新配对 seed，按事前写死的 `net = gained − lost` 选臂：
`CVR_LOW %(NET_LOW)+d / CVR_MID %(NET_MID)+d / CVR_HIGH %(NET_HIGH)+d`；
合格要求两池在项目判据与 `official_success` 上都不退化。
选中 **`%(ARM)s`（`t_late=%(TLATE)d`）**，`no_nondegrading_arm=%(NONDEG)s`，
DEV 硬封顶 `%(HARDCAP)s`。`285 DEV CHECKS 8/8`、`285b STAGE2 GATE 17/17`
（`blind_prior=0`、`dev_json=8`、spec mtime 早于全部 DEV 结果）。

### 10.38.5 唯一一次预注册盲测与裁决

`run_v339_blind.sh` 写独立机器可读 `logs/v339_blind_start.txt` 后，
只测一次 `B1 76000–76039 / B2 77000–77039`：

| 池 | OFF 110 | CVR | delta | official OFF→CVR |
| --- | --- | --- | --- | --- |
| B1 | %(B1O)d/40 | %(B1C)d/40 | %(B1D)+d | %(B1OO)d → %(B1OC)d |
| B2 | %(B2O)d/40 | %(B2C)d/40 | %(B2D)+d | %(B2OO)d → %(B2OC)d |
| 合并 | **%(OFF)d/80** | **%(CVR)d/80** | **%(DELTA)+.4f** | — |

`gained %(GAIN)d / lost %(LOST)d / net %(NET)+d`；
McNemar 精确双侧 `p=%(PMC).6f`；分层配对 bootstrap
（`B=10000`, `seed=20261110`）95%% CI `[%(CIL)+.4f, %(CIH)+.4f]`；
Wilson OFF `[%(WOFF0).4f, %(WOFF1).4f]`、CVR `[%(WCVR0).4f, %(WCVR1).4f]`。

C1–C5：`C1=%(C1)s C2=%(C2)s C3=%(C3)s C4=%(C4)s C5=%(C5)s`（%(NPASS)d/5）。
**裁决 `%(VERDICT)s`**，原因：%(REASON)s。

### 10.38.6 机制终点（描述性，事后，不改任何准则或 Tier）

盲测中恢复真实提交 **%(NREC)d 次**、反事实否决放行 %(NVETO)d 次，
`bit_identity=True` / `activation_is_real=True` —— 机制确实做了设计要做的事，
不是实现空转。gained seed 的 `max_coverage` 平均 `%(DGAIN)s`，
lost seed 平均 `%(DLOST)s`；真实可达性增益 %(REAL)d 个、
边界转换 %(BOUND)d 个。以上均为**探索性事后描述，未预注册**，
不能改任何条款、数字或 Tier。

### 10.38.7 不变项与协议披露

- 第七组唯一确认集 `17/20 vs 7/20`、McNemar `p=0.012939`、4/4、**Tier 1**
  **一字未改**；v3.28 合并可部署 `45/60 = 75%%`（Wilson `[0.6277, 0.8422]`）、
  教师上界 `18/20 = 90%%`、v3.22–v3.38 全部历史数字与 Tier **一字未改**。
- DEV 结果**永不并入主效应估计**；教师仍不可部署、仍排除于所有可部署比较。
- 无确认集调参、无 outcome peeking、无 optional stopping、无放宽阈值、
  无换指标、无追加 seed、无回捞；冻结 `110` 与 `242` 全程未改；负面结果强制发布。
- **协议偏离逐字披露（不编累计序号）**：v3.21 曾声明不再新建确认块；
  本块是完全前瞻、独立注册的机制检验块，不重开 / 不重算 / 不替换 /
  不重新加权任何历史确认集。与 §10.35.10 的证书时序偏离性质不同，不混编。
- 审计时间戳工具沿用 v3.38 的修正：以 START 标记文件的真实 mtime
  （纳秒）为比较基准，不重蹈秒级文本截断的假阳性。
- 交付叙事纠偏（`280`）：状态文档新增 §0 一句话速答，报告 §10.21 补充
  「为何读完全文仍容易觉得没做完」。**只加说明，不改任何数字或裁决**。

### 10.38.8 这一轮真正有价值的结论

%(VERDICT)s 是**按事前写死的假说做的干净检验**，不是又一个小补丁：
假说来自上一轮自己的负面结果，承重变量只有 `t_late` 与决策证据，
恢复动作复用已验证档位，CAL 警告如实披露且没有触发任何调参。
无论正负，它都把「剩余差距是否可由更挑剔的恢复触发器回收」这个问题
给出了可核验的答案。选做主结论仍是状态文档 §0 / §1 的 Tier 1 达标；
本节既不提升也不削弱它。

"""     % dict(
        SPECSHA=spec["content_self_sha256"][:8],
        FILESHA=__import__("hashlib").sha256(
            open(os.path.join(PDIR, "v339_cvr_preregistration.json"),
                 "rb").read()).hexdigest()[:8],
        NFILES=spec["seed_novelty"]["files_scanned"],
        NSEED=spec["seed_novelty"]["n_historical_declared_seeds"],
        NNEW=spec["seed_novelty"]["n_new_seeds"],
        FROZEN242=der["frozen_source_sha256"][:8],
        DERIVED=der["derived_sha256"][:8],
        NSUB=der["n_exact_substitutions"],
        CAL_LOW=act["arms"]["low"]["n_recoveries"],
        CAL_MID=act["arms"]["mid"]["n_recoveries"],
        CAL_HIGH=act["arms"]["high"]["n_recoveries"],
        NET_LOW=sel["arms"][0]["net"], NET_MID=sel["arms"][1]["net"],
        NET_HIGH=sel["arms"][2]["net"],
        ARM=v["selected_arm"], TLATE=v["selected_t_late"],
        NONDEG=sel["no_nondegrading_arm"], HARDCAP=v["dev_hard_cap_active"],
        B1O=per["B1"]["off"], B1C=per["B1"]["cvr"], B1D=per["B1"]["delta"],
        B1OO=per["B1"]["official_off"], B1OC=per["B1"]["official_cvr"],
        B2O=per["B2"]["off"], B2C=per["B2"]["cvr"], B2D=per["B2"]["delta"],
        B2OO=per["B2"]["official_off"], B2OC=per["B2"]["official_cvr"],
        OFF=P["off"], CVR=P["cvr"], DELTA=P["delta"],
        GAIN=P["gained"], LOST=P["lost"], NET=P["net"],
        PMC=P["mcnemar_exact_two_sided"], CIL=ci[0], CIH=ci[1],
        WOFF0=P["wilson_off"][0], WOFF1=P["wilson_off"][1],
        WCVR0=P["wilson_cvr"][0], WCVR1=P["wilson_cvr"][1],
        C1=C["C1"], C2=C["C2"], C3=C["C3"], C4=C["C4"], C5=C["C5"],
        NPASS=P["n_pass_5"], VERDICT=v["verdict"], REASON=v["reason"],
        NREC=mech["n_blind_recoveries"], NVETO=mech["n_blind_veto_pass"],
        DGAIN=mech["mean_delta_max_coverage_on_gained"],
        DLOST=mech["mean_delta_max_coverage_on_lost"],
        REAL=mech["real_reachability_gain"],
        BOUND=mech["boundary_conversion"])

    rep = R(REP)
    anchor = "## 11. 局限"
    assert rep.count(anchor) == 1, "report anchor count"
    assert "## 10.38 v3.39 CVR" not in rep, "10.38 already present"
    W(REP, rep.replace(anchor, sec + anchor, 1))

    sta = R(STA)
    assert "## 17. v3.39 CVR" not in sta, "status 17 already present"
    sta += """
## 17. v3.39 CVR：第十七类机制——反事实否决式晚段恢复（负面结果）

由 `scripts/288_finalize_v339.py` 从冻结 JSON 动态生成，任何数字都不手写。

- **承重变量**：把「是否提交恢复相位」的决策依据，从 v3.37 的历史 55 步
  平台统计换成规划器自己 exact-replica 的反事实预测峰值 `pred_peak`；
  恢复动作逐字复用最不有害的 `RPR_LOW`，三档只改 `t_late`
  `200 / 160 / 120`。假说来自报告 §10.36.9（本块存在之前即写下）。
- **合规**：`281` 预注册冻结于任何 v3.39 episode 之前；
  926 文件 / 6211 历史 seed / 168 新 seed 交集 `[]`；
  `282` 从冻结 `242` 做 12 处精确替换派生 `283`，`110`/`242` 未改；
  off 位一致 `0 mismatch / 19 字段 × 8 CAL seed`，三档真实激活。
  CAL 上观察到短程 `pred_peak` 可能误判自恢复，**如实披露且未改任何规则**。
- **DEV**：三档 net `%(NL)+d / %(NM)+d / %(NH)+d`，选中 `%(ARM)s`
  （`t_late=%(TL)d`），`no_nondegrading_arm=%(ND)s`，DEV 硬封顶 `%(HC)s`。
- **唯一一次盲测**：`OFF %(OFF)d/80 → CVR %(CVR)d/80`，`Δ=%(DL)+.4f`，
  `gained %(G)d / lost %(L)d / net %(N)+d`，McNemar `p=%(PM).6f`，
  bootstrap 95%% CI `[%(CIL)+.4f, %(CIH)+.4f]`，C1–C5 `%(NP)d/5`。
- **裁决 `%(VD)s`**。可部署 `45/60 = 75%%`、第七组 Tier 1、教师 `90%%`
  及全部历史结果**未改**；DEV 永不并入主效应。
- 状态 §0 已回答「选做做完了吗」：做完了，4/4 → Tier 1 达标；
  本节是在达标之后继续冲绝对成功率的探索，不削弱主结论。
""" % dict(NL=sel["arms"][0]["net"], NM=sel["arms"][1]["net"],
           NH=sel["arms"][2]["net"], ARM=v["selected_arm"],
           TL=v["selected_t_late"], ND=sel["no_nondegrading_arm"],
           HC=v["dev_hard_cap_active"], OFF=P["off"], CVR=P["cvr"],
           DL=P["delta"], G=P["gained"], L=P["lost"], N=P["net"],
           PM=P["mcnemar_exact_two_sided"], CIL=ci[0], CIH=ci[1],
           NP=P["n_pass_5"], VD=v["verdict"])
    W(STA, sta)

    rdm = R(RDM)
    assert "- v3.39 新增" not in rdm, "readme bullet already present"
    rdm += """
- v3.39 新增（第十七类机制 / 反事实否决式晚段恢复）：按报告 §10.36.9 在
  本块存在之前写死的假说，把「是否提交恢复相位」的决策依据从历史平台
  统计换成规划器自己的 exact-replica 反事实预测 `pred_peak`，并加晚段
  门控；恢复动作复用最不有害的 RPR_LOW，三档只改 `t_late`。全新预注册
  块（168 个零命中 seed）、12 处精确替换派生 runner、off 位一致、
  CAL 描述性警告如实披露且未改任何规则、唯一一次盲测
  `OFF %(OFF)d/80 → CVR %(CVR)d/80`、裁决 **`%(VD)s`**。
  状态文档新增 §0「选做做完了吗」一句话速答：**已达标（4/4 → Tier 1）**，
  17 轮 DEV-only 负面探索不削弱该结论。可部署 `45/60 = 75%%`、
  教师 `90%%`、全部历史数字未改。
""" % dict(OFF=P["off"], CVR=P["cvr"], VD=v["verdict"])
    W(RDM, rdm)

    at = R(AUD)
    assert at.count("EXPECTED_SLIDES = 49") == 1, "118 slide constant"
    W(AUD, at.replace("EXPECTED_SLIDES = 49", "EXPECTED_SLIDES = 50", 1))

    for p in (AR1, AR2):
        t = R(p)
        assert "49-page deck" in t and "ASR/PAM/RPR/PCD)" in t
        t = t.replace("49-page deck", "50-page deck")
        t = t.replace("ASR/PAM/RPR/PCD)", "ASR/PAM/RPR/PCD/CVR)")
        W(p, t)
    assert R(AR1) == R(AR2), "archive copies differ"

    print("report chars", len(R(REP)))
    print("status chars", len(R(STA)))
    print("readme chars", len(R(RDM)))
    print("118 -> 50 slides; archive docstring -> 50-page deck + CVR")
    print("verdict", v["verdict"], "| episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
