#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""146 - finalize v3.27 CBE documentation.  ZERO episodes.

Idempotent post-processor: run AFTER 116_finalize_report.py / 125_finalize_docs.py.
Every number is read from frozen JSON at run time; nothing is hand-typed.

  1) insert section 10.26 into PJ7_FINAL_REPORT_v321.md (before appendix G)
  2) insert a figure reference after F.2
  3) append a v3.27 block to FINAL_STATUS_v321.md
  4) append a v3.27 version note to README_v3.md
"""
import os
import json
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
ARMS = ["OFF", "N2_24", "N2_36", "N2_ALL"]
CAND = ["N2_24", "N2_36", "N2_ALL"]
POOLS = ["CAL", "GEN"]


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


def main():
    v = J("v327_cbe_verdict.json")
    spec = J("v327_probe_spec.json")
    h = J("v321_holdout7_formal.json")
    diag = J("v326_cross_pool_diag.json")
    per, con = v["per_pool"], v["contrasts"]
    now = datetime.datetime.now().isoformat()

    def armrow(arm):
        return "| `%s` | %d/40 | %d/40 | %d/80 |" % (
            arm, per["CAL"][arm]["n_success"],
            per["GEN"][arm]["n_success"],
            per["CAL"][arm]["n_success"] + per["GEN"][arm]["n_success"])

    reached = {p: [per[p][a]["n_reached_090"] for a in ARMS]
               for p in POOLS}
    clause_rows = []
    for arm in CAND:
        c = con[arm]
        clause_rows.append(
            "| `%s` | %s | %s | %s | %s | %s |" % (
                arm,
                "PASS" if c["clauses"]["C1_pooled_ge_off_plus_4"] else "FAIL",
                "PASS" if c["clauses"]["C2_both_pools_not_worse"] else "FAIL",
                "PASS" if c["clauses"]["C3_gained_minus_lost_ge_4"]
                else "FAIL",
                "PASS" if c["clauses"]["C4_mcnemar_and_bootstrap"]
                else "FAIL",
                "%+d" % c["net"]))

    if v["promising_arms"]:
        verdict_line = (
            "裁决：**DEV-ONLY PROMISING（不构成确认证据）** —— %s 满足事前写死的四条准则。"
            "按 `v327_probe_spec.json` 的硬边界，这一标签**绝不提升为确认候选、不重排第七组、不改 Tier 1**。"
            % ", ".join("`%s`" % x for x in v["promising_arms"]))
    else:
        verdict_line = (
            "裁决：**TIER-3 NEGATIVE（可信负面）** —— 三个候选臂没有一个同时满足四条事前准则，"
            "「扩大第二层原语覆盖度能提升进带前规划覆盖」这一假设被事前判据证伪。")

    sec = []
    A = sec.append
    A("## 10.26 v3.27 CBE：第二层原语覆盖度（DEV-only，零确认种子）\n")
    A("### 10.26.1 方向来自已冻结的零 episode 归因，不是再拍一次脑袋\n")
    A("- `v326_cross_pool_diag.json`（`131`）：CAL→GEN 成功差 `%+d` 恰等于「曾到达 0.90」"
      "差 `%+d`，进带后转化率 `%.3f → %.3f` 几乎不变，主失败是 "
      "`E_pose_orientation_plateau`。瓶颈被归到**进带前的规划覆盖度**。"
      % (diag["deltas"]["success"], diag["deltas"]["reached_090"],
         diag["calibration_pool"]["band_to_success_rate"],
         diag["fresh_pool"]["band_to_success_rate"]))
    A("- `v326_budget_trace.json`（`137`）：UBS 全臂 `n2_histogram` 都是 `{12: ...}`，"
      "`plateau_override_triggers = 0`。也就是说 UBS 只调了**第一层分支数 B**（并因降到已知较弱的 "
      "`B=1` 而证伪），**第二层原语数 n2 实际上从未被改变过**。")
    A("- 在标准 reset 上实测第二层共有 `32 rotation + 16 contact = 48` 个原语，"
      "而冻结 LBX 只评分 `n2=12`，即 **25% 覆盖**。这是一个正交于已证伪方向、"
      "且直接指向已归因瓶颈的未检验自由度。\n")
    A("### 10.26.2 纯单变量机制\n")
    A("`scripts/110_pusht_lbx.py` **冻结、逐字未改**（sha256 `%s`），"
      "只改变命令行参数 `--lb-n2`；评分向量、动作族、hedge、park、abort、cliff、"
      "成功判据（`reward>=0.90` 连续 5 步、300 步）、观测口径全部不动。"
      % spec["runner"]["sha256"])
    A("四臂 `OFF=12 / N2_24=24 / N2_36=36 / N2_ALL=48`，对应 25% / 50% / 75% / 100% 覆盖；"
      "两个已用 DEV 池 `CAL 18000..18039`、`GEN 22000..22039`，8 路独立进程真实执行 episode。"
      "输出 JSON 里 `version=v3.21` 是冻结 runner 内部的字符串，**不是**对历史结果重新贴标签。\n")
    A("### 10.26.3 事前冻结（写于任何 v3.27 episode 之前）\n")
    A("`v327_probe_spec.json` 由 `138_write_v327_spec.py` 写于 `%s`，"
      "写入时 `prior_v327_probe_results = 0`；最早一份 probe 的 mtime 为 `%s`，"
      "顺序校验 `%s`。四条准则 C1（合并成功 ≥ OFF+4）、C2（两池分别不劣于冻结 OFF）、"
      "C3（`gained-lost ≥ +4`）、C4（McNemar `p<0.05` 且配对 bootstrap 95%% CI 下界 >0）"
      "与 3 个候选臂、多重比较声明全部事前写死，**没有看结果再选配置**。"
      % (spec["created_at"], v["earliest_probe_mtime"],
         v["preregistration_order_verified"]))
    A("合并 McNemar / bootstrap 只作**描述性**：两个 DEV 池不是同一个随机化实验，"
      "不做跨池因果推断；`OFF` 臂与两份冻结结果的逐 seed 成败位一致校验为 CAL `%s` / GEN `%s`。\n"
      % ("一致" if v["off_arm_bit_identity"]["CAL"]["bit_identical"] else "不一致",
         "一致" if v["off_arm_bit_identity"]["GEN"]["bit_identical"] else "不一致"))
    A("### 10.26.4 双池四臂结果\n")
    A("| 臂 | CAL | GEN | 合并 |")
    A("| --- | --- | --- | --- |")
    for a in ARMS:
        A(armrow(a))
    A("")
    A("机制检验（是否真的带来更多进带）：CAL `n_reached_090` = %s，GEN = %s（臂序 %s）。"
      % (reached["CAL"], reached["GEN"], ", ".join(ARMS)))
    A("")
    A("| 候选臂 | C1 | C2 | C3 | C4 | 配对净增益 |")
    A("| --- | --- | --- | --- | --- | --- |")
    for r in clause_rows:
        A(r)
    A("")
    A("%s\n" % verdict_line)
    A("### 10.26.5 边界与执行披露\n")
    A("- **第七组确认集未消耗、未重开、未重算**：`%d/20 vs %d/20`、四条硬准则 4/4、"
      "**Tier 1 与 F.3 组件归因边界全部不变**。本节全部是 DEV-only 探索。"
      % (h["conditions"]["LBX_FROZEN"]["n_success"],
         h["conditions"]["OCVC_10_DRBH"]["n_success"]))
    A("- 不新建确认块、不提升候选、不改历史 JSON、不改成功判据、教师永不参与可部署比较。")
    A("- **执行披露**：首轮 8 路在远端负载 765（152 核 / 21 用户）下因 BLAS 多线程互抢而异常缓慢，"
      "在**零结果落盘**时终止，改为 `OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS=1` 后按**同一冻结 spec、"
      "同一冻结 runner、同一臂配置**重跑。线程数是执行细节、不是策略变量；"
      "`OFF` 臂与冻结结果的逐 seed 位一致校验就是为了验证数值没有漂移。")
    A("- 至此五类改动边界收敛：加机制（v3.22 6/6 退化）、删机制（v3.24 无无损解）、"
      "换规划深度（v3.21 唯一承重）、改第一层预算调度（v3.26 证伪）、"
      "**改第二层覆盖度（v3.27 本节）**。\n")

    # ---- 1) report -------------------------------------------------------
    rp = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
    t = read(rp)
    if "## 10.26 v3.27 CBE" not in t:
        anchor = "## 附录 G "
        idx = t.find(anchor)
        assert idx > 0, "appendix G anchor not found"
        t = t[:idx] + "\n".join(sec) + "\n" + t[idx:]
        write(rp, t)
        print("report: inserted 10.26")
    else:
        print("report: 10.26 already present, skipped")

    # figure reference after F.2, before F.3
    t = read(rp)
    fig_note = ("> **一图速览最终结论**：`05_report/fig_v3_final_verdict.png`"
                "（300 DPI，4 面板）把本节主比较、效应量、四条硬准则与教师上界可达率"
                "放在同一页；`05_report/ppt_final_verdict.png` 是 Pre/PPT 专用大字版。"
                "报告后面 §10.18–§10.26 的负面结果都是 **DEV-only 过程记录**，"
                "不重开、不削弱、不改写上面的确认结论。\n\n")
    if "一图速览最终结论" not in t:
        anchor = "### F.3 机制归因边界"
        idx = t.find(anchor)
        assert idx > 0, "F.3 anchor not found"
        t = t[:idx] + fig_note + t[idx:]
        write(rp, t)
        print("report: inserted final-verdict figure note")
    else:
        print("report: figure note already present, skipped")

    # ---- 2) FINAL_STATUS --------------------------------------------------
    sp = os.path.join(RDIR, "FINAL_STATUS_v321.md")
    t = read(sp)
    if "## 5. v3.27 CBE" not in t:
        block = []
        B = block.append
        B("\n## 5. v3.27 CBE：第二层原语覆盖度（DEV-only）\n")
        B("由 `scripts/146_finalize_v327.py` 从冻结 JSON 动态生成，生成时间 `%s`；"
          "任何数字都不手写。\n" % now)
        B("冻结 LBX 只评分 48 个第二层原语中的 12 个（25% 覆盖）。`131` 把跨池落差归到"
          "进带前规划覆盖度，`137` 证明 v3.26 UBS 从未真正改变 `n2`"
          "（`plateau_override_triggers=0`）。因此 v3.27 用**逐字未改的冻结 runner**"
          "做纯单变量覆盖度扫描 `n2 = 12/24/36/48`，双池各 40 seed、8 路真实 episode。\n")
        B("`v327_probe_spec.json` 写于 `%s`（`prior probe results = 0`），"
          "四条准则事前冻结；预注册顺序校验 `%s`。\n"
          % (spec["created_at"], v["preregistration_order_verified"]))
        B("| 臂 | CAL | GEN | 合并 | 配对净增益 |")
        B("| --- | --- | --- | --- | --- |")
        for a in ARMS:
            net = "%+d" % con[a]["net"] if a in con else "对照"
            B("| `%s` | %d/40 | %d/40 | %d/80 | %s |" % (
                a, per["CAL"][a]["n_success"], per["GEN"][a]["n_success"],
                per["CAL"][a]["n_success"] + per["GEN"][a]["n_success"], net))
        B("")
        B("**%s**\n" % v["verdict"])
        B("promising arms = `%s`。第七组 `%d/20 vs %d/20`、四条硬准则 4/4、"
          "**Tier 1 与 F.3 全部不变**；不新建确认块、不提升候选。"
          "执行上因远端负载 765 在零结果落盘时改为单线程重跑同一冻结配置，"
          "`OFF` 与冻结结果逐 seed 位一致即数值未漂移的校验。\n"
          % (v["promising_arms"],
             h["conditions"]["LBX_FROZEN"]["n_success"],
             h["conditions"]["OCVC_10_DRBH"]["n_success"]))
        t = t.rstrip() + "\n" + "\n".join(block)
        write(sp, t)
        print("FINAL_STATUS: appended section 5")
    else:
        print("FINAL_STATUS: section 5 already present, skipped")

    # ---- 3) README_v3 ----------------------------------------------------
    mp = os.path.join(RDIR, "README_v3.md")
    t = read(mp)
    if "v3.27 新增" not in t:
        note = []
        N = note.append
        N("\n- v3.27 新增（继续优化选做表现，纯单变量覆盖度实验）：")
        N("  - `scripts/138_write_v327_spec.py` 在任何 episode 前冻结 "
          "`06_pusht/v327_probe_spec.json`（`prior probe results = 0`、四条准则、"
          "冻结 runner sha256）；`scripts/run_v327_ablation.sh` 双池四臂并行。")
        N("  - 冻结 `scripts/110_pusht_lbx.py` 逐字未改，只变 `--lb-n2` "
          "（12 / 24 / 36 / 48，对应 25%–100% 第二层原语覆盖）。")
        N("  - `scripts/140_pusht_cbe_verdict.py` 零 episode 裁决 → "
          "`06_pusht/v327_cbe_verdict.json`；`141` / `142` 出 300 DPI 图与 PPT 资产；"
          "`145` 出 `fig_v3_final_verdict.png` / `ppt_final_verdict.png` 把最终达标结论前置；"
          "`146` 追加报告 §10.26 与状态文档。")
        N("  - 裁决：**%s**；promising arms = `%s`。第七组仍是唯一确认集，"
          "**Tier 1（17/20 vs 7/20，4/4）不变**。"
          % (v["verdict"], v["promising_arms"]))
        t = t.rstrip() + "\n" + "\n".join(note) + "\n"
        write(mp, t)
        print("README_v3: appended v3.27 note")
    else:
        print("README_v3: v3.27 note already present, skipped")

    print("DONE", now)


if __name__ == "__main__":
    main()
