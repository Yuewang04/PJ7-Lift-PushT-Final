#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""768 - v3.59 report + append-only authoritative documents. ZERO episodes.

The wording is generated from the FROZEN verdict, so a negative result is
published verbatim rather than narrated into a gain. Historical bytes of
the three authoritative documents are never modified (binary UTF-8 append,
no CRLF normalisation - v3.57 lesson).
"""
import os
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "results")
V = os.path.join(RDIR, "v359")
os.makedirs(V, exist_ok=True)

DOC_REPORT = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
DOC_STATUS = os.path.join(RDIR, "FINAL_STATUS_v321.md")
DOC_README = os.path.join(RDIR, "README_v3.md")
DIAG_PATH = os.path.join(RDIR, "V359_CAB_ADMISSION_BUDGET_REPORT.md")
ROUND_PATH = os.path.join(V, "V359_轮次报告.md")
OUT_CERT = os.path.join(V, "v359_docs_certificate.json")


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


VD = J(os.path.join(PDIR, "v359_blind_verdict.json"))
PR = J(os.path.join(PDIR, "v359_preregistration.json"))
SC = J(os.path.join(PDIR, "v359_scope_preregistration.json"))
DV = J(os.path.join(PDIR, "v359_dev_screen.json"))
NV = J(os.path.join(PDIR, "v359_seed_novelty.json"))
SM = J(os.path.join(PDIR, "v359_smoke.json"))
FIG = J(os.path.join(V, "v359_figure_certificate.json"))
ATT358 = J(os.path.join(PDIR, "v358_failure_attribution.json"))
VD358 = J(os.path.join(PDIR, "v358_blind_verdict.json"))

P = VD["primary"]
CR = VD["criteria"]
TIER = CR["tier"]
POS = TIER.startswith("TIER-1") or TIER.startswith("TIER-2")
POOLS = P["per_pool"]
RES = CR["results"]
CI = P["delta_ci_95"]
ACT = VD["mechanism_activation"]

if TIER == "TIER-1":
    headline = (
        "本轮取得 **TIER-1**：在 1200 个全新独立配对 seed 的唯一预注册盲测上，"
        "「LDP 学习块 + 冻结采纳预算 B=3」相对冻结 v3.54 TIER-1 VABE-BR "
        "基线产生统计显著的正向净增量效应。")
    verdict_line = (
        "这是一次**可部署的净增量正向效应**，但按事前冻结的比较器口径，"
        "它确认的是 (LDP + CAB) 整个组合相对基线的效应，"
        "**不是** CAB 相对无 cap LDP 的纯效应，也不是新的绝对水平声明。")
elif TIER.startswith("TIER-2"):
    headline = ("本轮为 **TIER-2**（4/5 且 C2 通过），按冻结 Tier 规则"
                "未达 TIER-1，正负如实发布。")
    verdict_line = "TIER-2 不是 TIER-1；不补 seed、不改判据、不重跑。"
else:
    headline = (
        "本轮 **没有提分**：唯一预注册盲测裁决 `%s`。把学习块的采纳次数"
        "事前截断到 B=3，在全新独立 seed 池上仍没有产生可部署的统计显著"
        "正向效应；结果按冻结规则如实发布，不补救、不叙事。" % TIER)
    verdict_line = (
        "没有新的可部署提分。cap 成功执行、机制激活、H/DEV 描述性正向、"
        "审计全绿、归档 md5 一致、300 DPI 图和 PPT 补页，"
        "全部不能替代一个 C1–C5 5/5 的盲测结果。")

STRATA358 = "\n".join(
    "| %s | %d | %+.4f | %d | %d |"
    % (s["stratum"], s["n"], s["delta"], s["gained"], s["lost"])
    for s in ATT358["activation_strata"])

CRIT_ROWS = "\n".join(
    "| %s | %s | %s | %s |"
    % (c, CR["detail"][c], "PASS" if RES[c] else "FAIL",
       "通过" if RES[c] else "未通过")
    for c in ("C1", "C2", "C3", "C4", "C5"))

DIAG = f"""# v3.59 / CAB — 给学习块加事前冻结的「采纳预算」B=3

> **一句话结论**：{headline}

{verdict_line}

## 1. 这一轮到底改了什么

承重面是 `CANDIDATE_ADMISSION_POLICY`（候选准入策略），不是动作值、不是
状态估计、不是打分函数、不是策略类别、不是训练目标。

- **不改**：冻结 `510_pusht_vabe.py` 的 VABE-BR 估计器、KNN 示范候选、
  exact-SFC verifier、9 维 `phi` 打分、专家权重、`v358_ldp_ckpt.pt`。
- **只改**：在派生 runner `521_pusht_cab.py` 里，统计 verifier 已经选中
  LDP 学习块的次数；达到事前冻结的 `B=3` 后，后续重规划**不再注入**
  新的 LDP 候选（`m=6`），其余候选生成与打分逐字不变。
- `--cab` 关闭时是字面 no-op；`OFF520 == OFF521` 的 `cov_curve` 逐位一致。

代码锚点（来自冻结 `520_pusht_ldp.py` 的 7 处精确替换）：

```text
if LDP_ON:
    if (not CAB_ON) or picks.count("LDP") < CAB_BUDGET:
        ... inject m learned chunk candidates ...
        cab_admitted += 1
    else:
        cab_blocked += 1
    ldp_replan_idx += 1
```

## 2. 假设从哪来，以及它的弱点（事前已披露）

`v3.58 / LDP` 的唯一盲测是 `TIER-3 NEGATIVE (1/5)`
（delta `{VD358['primary']['delta']:+.4f}`，p `{VD358['primary']['mcnemar_exact_two_sided_p']:.8g}`）。
其**零 episode 事后归因** `753_v358_attribution.py` 发现剂量–反应：

| 采纳次数分层 | n | delta | gained | lost |
|---|---:|---:|---:|---:|
{STRATA358}

激活–结局 Pearson `r = {ATT358['activation_outcome_pearson_r']:+.4f}`，
指向 verifier exploitation / open-loop drift 的可能机制。

**必须说清楚**：这是按 post-treatment 变量分层得到的假设，不是已建立的
因果关系；高采纳可能只是「这一局本来就难」的代理变量。因此本轮在
`760_v359_freeze_scope.py` 里事前把它标注为「可能假因果」，用**完全独立**
的新 seed 池检验，不用盲测结果反推 B、N、判据、Tier 或检查点。

## 3. 事前冻结链（全部零 episode）

| 脚本 | 内容 | 结果 |
|---|---|---|
| `760` | 范围、承重面、B=3、N=1200、失败规则、红线 | `rule_sha256 = {SC['rule_sha256']}` |
| `761` | 1280 个新 seed 与 {NV['historical_seed_count']} 个历史 seed 集合级互不相交；扫描 {NV['orthogonality']['scripts_scanned']} 个历史脚本确认准入预算从未被实现 | overlap 0，hits 0 |
| `762` | 由冻结 `520` 经 7 个精确锚点派生 `521` | derived sha `d7f70b402f848b73…` |
| `763` | H 池 8 个开发 episode smoke | `OFF520 == OFF521` 逐位一致；`ON520` picks `{SM['on520_ldp_picks']}` → `ON521` picks `{SM['on521_ldp_picks']}`；blocked `{SM['on521_cab_blocked']}`；cap True |
| `764` | 唯一前瞻预注册（跑第一个盲测 episode 之前） | `rule_sha256 = {PR['rule_sha256']}` |

事前功效披露：以 v3.58 的结构方差 `p_d≈0.197` 做 McNemar 近似，
N=1200 对 `delta≈0.025` 的功效约 `~50%`；若真实 `p_d≈0.10` 则约 `~78%`。
这一功效在看到任何结果之前写入 scope，结果之后**不追加 seed、不改 N**。

## 4. 唯一一次盲测

全部分片一次性提交：`256 shards / 2560 真实 policy episode`，
`H / DEV / B1 / B2` 同批、无中途查看、无条件分支，因此 H/DEV
物理上不可能影响盲测。主终点为 `B1+B2` 的 `N=1200` 配对 seed。

| 项目 | 值 |
|---|---|
| OFF510（冻结 v3.54 TIER-1 VABE-BR） | `{P['off_success']} / {P['N']}` |
| ON（LDP + CAB, B=3） | `{P['on_success']} / {P['N']}` |
| delta | `{P['delta']:+.4f}` |
| McNemar exact two-sided p | `{P['mcnemar_exact_two_sided_p']:.8g}` |
| 95% CI | `[{CI[0]:.6f}, {CI[1]:.6f}]` |
| gained / lost | `{P['gained']} / {P['lost']}` |
| policy changed pairs | `{P['policy_changed_pairs']}` |
| B1 delta / B2 delta | `{POOLS['B1']['delta']:+.4f} / {POOLS['B2']['delta']:+.4f}` |
| C1–C5 | `{CR['n_pass']} / 5` |
| **Tier** | **`{TIER}`** |

| 判据 | 冻结定义 | 结果 | 判定 |
|---|---|---|---|
{CRIT_ROWS}

Tier 规则逐字沿用 v3.53：`{CR['tier_rule']}`。

H / DEV 是**描述性 ONLY**，不是 stopping rule，不并入主效应：
H `delta {DV['pools']['H']['delta']:+.4f}`（N=40），
DEV `delta {DV['pools']['DEV']['delta']:+.4f}`（N=40）。

## 5. cap 到底执行了没有（机制激活 ≠ 提分）

| 指标 | 值 |
|---|---|
| 有 LDP 采纳的 ON episode | `{ACT['on_episodes_with_LDP_picks']} / 1200` |
| LDP 总采纳次数 | `{ACT['total_LDP_picks']}` |
| 单 episode 最大采纳次数 | `{ACT['max_LDP_picks_per_episode']}`（B=3） |
| cap 从未被突破 | `{ACT['cap_never_exceeded']}` |
| 被拦截的重规划数 | `{ACT['total_cab_blocked_replans']}` |
| 允许注入的重规划数 | `{ACT['total_cab_admitted_replans']}` |

冻结规则被正确执行。但这**只证明派生 runner 没错**，不证明有效。
`C5 {RES['C5']}` 与机制激活、拦截次数、审计全绿、归档 md5 一致、
300 DPI 图、PPT 补页，全部不是可部署提分。

## 6. 比较器口径的局限（事前冻结，如实披露）

OFF 是**冻结 v3.54 TIER-1 VABE-BR arm（完全没有学习块）**，
ON 是 **v3.58 LDP 学习块 + CAB 采纳预算**。因此这唯一一次配对检验测的是
`(LDP + CAB)` 相对冻结基线的**净增量效应**。

它**不能**隔离 CAB 相对「无 cap 的 LDP」的纯效应。要回答那个问题，
需要在**另一次独立预注册**里直接比较 `520` 与 `521`；本轮没有跑第三个
arm，没有复用 seed，没有把任何事后子群提升为主终点，也不声称这个效应。

同理，本轮**没有反驳 Diffusion Policy 本身**，只检验了
「在冻结 exact-SFC verifier 上注入学习块 + 限制采纳预算」这个注入点。

## 7. 红线与历史不变

- `CAL` 永久排除；`DEV` 描述性，不并入主效应。
- 唯一一次盲测；不补 seed、不重跑、不改 N / B / 判据 / Tier。
- 不用已发布盲测结果反推参数、检查点或架构。
- `delta > 0` 只是数值方向；`p < 0.05` 且 `delta < 0` 是**统计显著变差**。
- teacher gain、机制激活、cap 执行、训练损失、H/DEV 正向、审计全绿、
  归档 md5、预测命中、300 DPI 图、deck 补页，**都不是**可部署提分。
- 历史 v3.22–v3.58 的每一条 delta / p / CI / Tier / seed 一字未改；
  主冻结结论 `17/20 vs 7/20, p=0.012939, Tier 1, 45/60=75%` 不变。

研究分离：v3.53 `TIER-3 NEGATIVE (4/5)`、v3.54 `TIER-1`、
v3.55 `TIER-3 NEGATIVE (4/5)`、v3.58 `TIER-3 NEGATIVE (1/5)`、
v3.59 `{TIER}`，各自独立 seed 池，**不合并 p、不合并 delta、不回填 Tier**。

## 8. 交付物

- `results/fig_v3_v359_*.png` / `ppt_v359_*.png`：{FIG['n_figures']} 张 300 DPI 图，
  数值全部由 256 个原始分片独立重算并与裁决断言一致。
- `results/V359_CAB_ADMISSION_BUDGET_REPORT.md`（本文件）、
  `results/v359/V359_轮次报告.md`。
- 报告 §10.58、状态 §36、README v3.59，二进制 append-only 追加。
- `PJ7_v3_Pre_CAC_v359_83p.pptx`：Pre 81 → 83 页，历史 slide XML 字节一致。
- 独立审计 / final gate / 归档 packed verify，
  `archived_code_equals_executed_code` 与 md5 全量一致。

> 完整结论以 `06_pusht/v359_blind_verdict.json` 为唯一权威来源。
"""

with open(DIAG_PATH, "w", encoding="utf-8") as f:
    f.write(DIAG)

rep_append = f"""

## 10.58 v3.59 / CAB — 学习块采纳预算 B=3 的唯一预注册盲测

{headline}

承重面 `CANDIDATE_ADMISSION_POLICY`：只限制 verifier 已采纳 LDP 学习块的
次数达到 `B=3` 后不再注入新候选，其余（VABE-BR 估计、KNN 示范候选、
exact-SFC verifier、9 维打分、DDPM ckpt）全部冻结。假设来自 v3.58 的
零 episode 事后分层（`>=4` 次采纳 `delta -0.4286`），事前已披露为
可能的假因果，并在全新独立 seed 池上检验。

- 事前冻结：scope `{SC['rule_sha256'][:16]}…`，唯一预注册 `{PR['rule_sha256'][:16]}…`
- 1280 个新 seed 与 {NV['historical_seed_count']} 个历史 seed 集合级交集 0
- 256 分片 / 2560 真实 episode 一次性提交，H/DEV/B1/B2 同批无中途查看
- 主终点 B1+B2：`OFF {P['off_success']}/{P['N']} → ON {P['on_success']}/{P['N']}`，
  `delta {P['delta']:+.4f}`，`p {P['mcnemar_exact_two_sided_p']:.8g}`，
  95% CI `[{CI[0]:.6f}, {CI[1]:.6f}]`，gained/lost `{P['gained']}/{P['lost']}`
- C1–C5 `{CR['n_pass']}/5` → **`{TIER}`**
- cap 执行：单 episode 最大采纳 `{ACT['max_LDP_picks_per_episode']}`，
  从未突破 `{ACT['cap_never_exceeded']}`；机制激活不是提分
- H/DEV 描述性 ONLY，不并入主效应；CAL 永久排除

{verdict_line}

比较器局限（事前冻结并如实披露）：OFF 是冻结 v3.54 TIER-1 VABE-BR，
ON 是 LDP+CAB，本轮测的是组合相对基线的净增量，**不隔离** CAB 相对
无 cap LDP 的纯效应。完整论证：`results/V359_CAB_ADMISSION_BUDGET_REPORT.md`。
"""

status_append = f"""

### §36 v3.59 / CAB 状态

- 承重面：`CANDIDATE_ADMISSION_POLICY`；机制：采纳预算 `B=3`
- 唯一预注册 `rule_sha256 = {PR['rule_sha256']}`
- 256 分片 / 2560 真实 episode / 主终点 `N=1200` 配对 seed
- 裁决：**`{TIER}`**（C1–C5 `{CR['n_pass']}/5`），
  `delta {P['delta']:+.4f}`，`p {P['mcnemar_exact_two_sided_p']:.8g}`
- `OFF {P['off_success']}/{P['N']} → ON {P['on_success']}/{P['N']}`
- cap 从未突破；机制激活、审计全绿、归档 md5、300 DPI 图都不是提分
- 结果按冻结规则原样发布；不补 seed、不重跑、不改判据/Tier
- 历史 v3.22–v3.58 所有 delta / p / CI / Tier / seed 一字未改
"""

readme_append = f"""

## v3.59 / CAB — Capped Admission Budget（B=3）

一句话：{headline}

- 承重面 `CANDIDATE_ADMISSION_POLICY`：达到 `B=3` 次 LDP 采纳后不再注入学习块候选。
- 事前冻结：`v359_scope_preregistration.json`（`{SC['rule_sha256'][:16]}…`）、
  `v359_preregistration.json`（`{PR['rule_sha256'][:16]}…`）。
- seed 新颖性：1280 个新 seed 与 {NV['historical_seed_count']} 个历史 seed 交集 0；
  扫描 {NV['orthogonality']['scripts_scanned']} 个历史脚本，准入预算实现命中 0。
- runner：`521_pusht_cab.py` 由冻结 `520_pusht_ldp.py` 经 7 个精确锚点派生；
  `--cab` 关闭字面 no-op；H 池 smoke 证明 `OFF520 == OFF521` 逐位一致。
- 唯一盲测：256 分片 / 2560 真实 episode 一次性提交；
  主终点 B1+B2 `N=1200`：
  `OFF {P['off_success']}/{P['N']} → ON {P['on_success']}/{P['N']}`，
  `delta {P['delta']:+.4f}`，`p {P['mcnemar_exact_two_sided_p']:.8g}`，
  95% CI `[{CI[0]:.6f}, {CI[1]:.6f}]`，`{CR['n_pass']}/5 → {TIER}`。
- 交付：`results/V359_CAB_ADMISSION_BUDGET_REPORT.md`、
  `results/v359/`、{FIG['n_figures']} 张 300 DPI 图、
  `PJ7_v3_Pre_CAC_v359_83p.pptx`（81 → 83 页）、审计 / gate / 归档 / md5。

红线：`CAL` 永久排除；`DEV` 描述性不并入主效应；不补 seed、不重跑、
不改 N/B/判据/Tier；`delta>0` 只是数值方向；机制激活、审计全绿、
归档 md5、PPT 补页都不是可部署提分。比较器局限：本轮测的是
(LDP+CAB) 相对冻结 VABE-BR 基线的净增量，不隔离 CAB 的纯效应。
"""


def append_only(p, text):
    """Binary append: text mode would normalise CRLF and break the
    independent byte-level prefix audit (v3.57 lesson)."""
    before_b = open(p, "rb").read()
    h = hashlib.sha256(before_b).hexdigest()
    payload = text.encode("utf-8")
    with open(p, "ab") as f:
        f.write(payload)
    after_b = open(p, "rb").read()
    assert after_b.startswith(before_b), "append-only byte prefix violated: " + p
    assert hashlib.sha256(before_b).hexdigest() == h
    return {"file": os.path.basename(p), "prefix_sha256_before": h,
            "bytes_before": len(before_b), "bytes_appended": len(payload),
            "prefix_unchanged": True,
            "mode": "binary UTF-8 append; NO newline normalisation"}


cert = [append_only(DOC_REPORT, rep_append),
        append_only(DOC_STATUS, status_append),
        append_only(DOC_README, readme_append)]

round_md = f"""# v3.59 轮次报告 · CAB / Capped Admission Budget

- 代号：`v3.59 / CAB`
- 类型：`PROSPECTIVE CANDIDATE_ADMISSION_POLICY EXPERIMENT WITH REAL EPISODES`
- 承重面：`CANDIDATE_ADMISSION_POLICY`（37 轮首次）
- scope `rule_sha256 = {SC['rule_sha256']}`
- 唯一预注册 `rule_sha256 = {PR['rule_sha256']}`
- 裁决：**{TIER}**（C1–C5 {CR['n_pass']}/5）

## 唯一盲测

| 项目 | 值 |
|---|---|
| OFF510 | {P['off_success']}/{P['N']} |
| ON | {P['on_success']}/{P['N']} |
| delta | {P['delta']:+.4f} |
| McNemar exact p | {P['mcnemar_exact_two_sided_p']:.8g} |
| 95% CI | [{CI[0]:.6f}, {CI[1]:.6f}] |
| gained / lost | {P['gained']} / {P['lost']} |
| Tier | {TIER} |

{headline}

{verdict_line}

## 机制与合规

`B=3` 在任何 episode 之前冻结；1280 个新 seed 与历史集合交集 0；
`OFF520 == OFF521` 逐位一致；256 分片 / 2560 episode 一次性提交、
无中途查看；H/DEV 描述性 ONLY；CAL 永久排除；cap 从未突破
（单 episode 最大采纳 {ACT['max_LDP_picks_per_episode']}）。

## 边界

机制激活、cap 执行、训练损失、审计全绿、归档 md5、300 DPI 图、
deck 补页均不等于可部署提分。历史 v3.22–v3.58 的 Tier、delta、
p、CI、seed 一字未改。本轮不隔离 CAB 相对无 cap LDP 的纯效应。

完整论证：`results/V359_CAB_ADMISSION_BUDGET_REPORT.md`。
"""
with open(ROUND_PATH, "w", encoding="utf-8") as f:
    f.write(round_md)

out = {
    "certificate": "V359 DOCS / APPEND-ONLY CERTIFICATE",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "report_bytes": len(DIAG.encode("utf-8")),
    "report_sha256": sha(DIAG_PATH),
    "round_report_sha256": sha(ROUND_PATH),
    "append_only": cert,
    "all_prefix_checks_passed": all(c["prefix_unchanged"] for c in cert),
    "verdict_tier": TIER,
    "verdict_published_verbatim": True,
    "wording_generated_from_frozen_verdict": True,
    "comparator_scope_disclosed": True,
    "chain_fix_disclosure": "NONE. Binary append from the first run "
                            "(v3.57 CRLF lesson applied pre-emptively).",
    "scientific_changes": "NONE",
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
}
with open(OUT_CERT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)
print("V359 DOCS report", out["report_bytes"], "bytes | tier", TIER)
for c in cert:
    print("  append", c["file"], "+%d bytes" % c["bytes_appended"],
          "prefix_ok", c["prefix_unchanged"])
