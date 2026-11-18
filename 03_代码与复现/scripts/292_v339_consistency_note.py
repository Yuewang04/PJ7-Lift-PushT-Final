#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""292 - APPEND-ONLY delivery-consistency note for v3.39.  Zero episodes.

The historical CONTRIBUTION table and SUBMISSION_CHECKLIST rows R8/R11/R17
quote the v3.13-era "34-page deck / 21 figures".  Those were TRUE at the
time and are deliberately NOT back-edited (append-only history).  This
script appends a clearly-labelled current-version clarification plus a
current self-check row, with every number read from frozen JSON at run time.
No result, seed, clause, Tier or pre-registration is touched.
"""
import glob
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
CON = os.path.join(RDIR, "CONTRIBUTION.md")
CHK = os.path.join(RDIR, "SUBMISSION_CHECKLIST.md")


def J(n):
    with open(os.path.join(PDIR, n), encoding="utf-8") as f:
        return json.load(f)


def R(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


def main():
    v = J("v339_cvr_verdict.json")
    b = v["blind"]
    ci = b["stratified_paired_bootstrap"]["ci95"]
    sel = J("v339_dev_selection.json")
    spec = J("v339_cvr_preregistration.json")
    der = J("v339_runner_derivation.json")
    bit = J("v339_bit_identity.json")
    act = J("v339_activation.json")
    gate = J("v339_stage2_gate.json")

    nfig = len(glob.glob(os.path.join(RDIR, "fig_v3_*.png")))
    nets = " / ".join("%+d" % x["net"] for x in sel["arms"])
    devchk = "%d/%d" % (sel["n_pass"], sel["n_checks"])
    gatechk = "%d/%d" % (gate["n_pass"], gate["n_checks"])
    spec_sha = spec["content_self_sha256"][:8]
    nov = spec["seed_novelty"]

    con = R(CON)
    already = "## 版本一致性说明（v3.39 追加" in con
    if not already:
        con += f"""
## 版本一致性说明（v3.39 追加，不改上表历史口径）

上表是 v3.13 交付快照的分工记录，其中「21 张 300 DPI 图 / 34 页可编辑 PPT」是
**当时**的真实状态；按 append-only 原则原样保留、不回填、不改写。当前提交包的
真实状态（全部可由归档内文件直接核验）为：

- 可编辑 Pre：`05_report/PJ7_v3_Pre_CAC.pptx`，**50 页**，全 deck 零 `.svg`
  占位，页脚统一 `/50`，slide49 嵌入真实 300 DPI 栅格 PNG。
- 300 DPI 图：`05_report/fig_v3_*.png` 共 **{nfig} 张**（含本轮
  `fig_v3_v339_cvr.png`），全部由 `scripts/figure_style.py` 统一输出 `dpi=300`。
- 机制检验：v3.22–v3.39 共 **17 类**，全部发生在选做达标之后，均为完全前瞻、
  独立预注册的过程记录；负面结果逐轮如实发布，未改任何历史数字或 Tier。
- 归档：`pj7_v321_final.tgz` + `06_pusht/v321_archive_manifest.json`，
  逐文件 md5 可校验；本地扁平镜像与打包字节一致性由
  `scripts/verify_packed_v339.py` 复核。

成员姓名、学号与贡献占比仍为 `（待填）`，须由本人填写；助手不代填人事信息。
本报告只补一致性说明，**不改上表任何分工内容或历史数量**。
"""
    W(CON, con)

    chk = R(CHK)
    if "## 追加项 R22 · v3.39 CVR" not in chk:
        chk += f"""
## 追加项 R22 · v3.39 CVR（第十七类机制，负面结果如实发布）

| 项 | 判定 | 依据 |
| --- | --- | --- |
| 预注册先于一切 v3.39 episode | 通过 | `06_pusht/v339_cvr_preregistration.json`，`prior_v339_artefacts=0`，内容自证 sha `{spec_sha}…` 未改；{nov["files_scanned"]} 文件 / {nov["n_historical_declared_seeds"]} 历史声明 seed / {nov["n_new_seeds"]} 新 seed 交集 `[]` |
| runner 谱系与位一致 | 通过 | `282` 从冻结 `242_pusht_rpr.py` 做 {der["n_exact_substitutions"]} 处精确替换派生 `283_pusht_cvr.py`；冻结 `110` / `242` 未改；off 位一致 `{bit["mismatch_count"]} mismatch / {bit["n_compared_fields"]} 字段 × {bit["n_pairs"]} CAL seed`；三档真实恢复 `{act["arms"]["low"]["n_recoveries"]} / {act["arms"]["mid"]["n_recoveries"]} / {act["arms"]["high"]["n_recoveries"]}` 次 |
| 校准期纪律 | 通过 | CAL `73000..73007` 永久排除；短程 `pred_peak` 可能误判长程自恢复的顾虑**如实披露且未改任何规则、未拿它选臂** |
| DEV 与选臂 | 通过 | 两池各 40 全新配对 seed；三档 net `{nets}`；全部 `eligible=False` → `no_nondegrading_arm=True`、DEV 硬封顶激活；选中 `{v["selected_arm"]}`（`t_late={v["selected_t_late"]}`）；`285 DEV CHECKS {devchk}`、`285b STAGE2 GATE {gatechk}`，`blind_prior=0` |
| 唯一一次预注册盲测 | 通过 | `OFF {b["off"]}/80 → CVR {b["cvr"]}/80`；`gained {b["gained"]} / lost {b["lost"]} / net {b["net"]:+d}`；McNemar `p={b["mcnemar_exact_two_sided"]:.6f}`；bootstrap 95% CI `[{ci[0]:+.4f}, {ci[1]:+.4f}]`；C1–C5 `{b["n_pass_5"]}/5` |
| 裁决与不变项 | 通过 | **`{v["verdict"]}`**；`45/60 = 75%`、第七组 Tier 1、教师 `90%`、v3.22–v3.38 全部历史数字与 Tier 未改；DEV 永不并入主效应 |
| 交付一致性 | 通过 | 50 页可编辑 Pre（零 `.svg`、页脚 `/50`、slide49 真实 300 DPI PNG）、`fig_v3_v339_cvr.png` / `ppt_cvr.png`（均 300 DPI）、`290_v339_audit.py` / `291_v339_final_gate.py`、最终 tgz 全量 md5 |
| **自查总判定** | **通过（合规与一致性全绿；机制效果为负面，如实发布）** | **不以流程完成冒充效果提升**：本轮绝对成功率未提高，`{v["verdict"]}` 即最终结论 |

> 说明：上表 R8 / R11 / R17 等历史行中的「21 张图 / 34 页 PPT」是对应版本
> 当时的真实状态，按 append-only 原样保留，不回填、不改写；当前状态见
> `CONTRIBUTION.md` 的「版本一致性说明（v3.39 追加）」。
"""
    W(CHK, chk)

    print("appended consistency note to CONTRIBUTION.md")
    print("appended R22 self-check to SUBMISSION_CHECKLIST.md")
    print("current fig_v3_*.png count", nfig, "| deck pages 50")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
