#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""338 - v3.44 append-only disclosure of the Stage-2 CHECK correction.

The 337 disclosure CERTIFICATE was written BEFORE the one-and-only blind
test.  This script adds the corresponding narrative to the report, status
and README at final delivery time.  It is strictly APPEND / INSERT-ONLY:
no existing table, number, criterion, Tier or conclusion is edited.

ZERO episodes.
"""
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
REP = os.path.join(ROOT, "05_report/PJ7_FINAL_REPORT_v321.md")
STA = os.path.join(ROOT, "05_report/FINAL_STATUS_v321.md")
RDM = os.path.join(ROOT, "05_report/README_v3.md")
CERT = os.path.join(ROOT, "06_pusht/v344_gate_check_correction.json")


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    open(p, "w", encoding="utf-8").write(t)


MARK = "### 10.43.10 补记"


def main():
    c = json.load(open(CERT, encoding="utf-8"))
    assert c["blind_episodes_run_before_fix"] == 0
    assert c["kind"] == \
        "INTEGRITY_CHECK_FALSE_POSITIVE_CORRECTION_NOT_AN_OUTCOME"
    ac = c["argparse_comparison"]
    assert ac["extra_options"] == ["--tdb"] and ac["missing_options"] == []
    assert c["failed_run"]["n_pass"] == 32 and \
        c["failed_run"]["n_checks"] == 33

    rep = T(REP)
    assert "## 10.43 v3.44" in rep, "v3.44 report section missing"
    if MARK not in rep:
        anchor = "## 11. 局限"
        assert rep.count(anchor) == 1
        block = f"""
### 10.43.10 补记：Stage-2 完整性检查的假阳性修正（发生在唯一盲测之前）

`330` 的「no tuning knob」检查最初使用朴素子串判断
`"TDB_B" not in rtxt`；派生 runner 的**离线资产路径常量**
`TDB_BOOT_H5` / `TDB_BOOT_GEOM` 含有该子串，使完整性门出现
**{c['failed_run']['n_pass']}/{c['failed_run']['n_checks']} 假失败**。
`scripts/337_v344_gate_correction.py` 在**唯一盲测之前**
（`blind_episodes_run_before_fix = 0`）写出
`06_pusht/v344_gate_check_correction.json` 全文披露，并把该检查替换为
**严格更强**的 AST 检查：对比冻结 `110_pusht_lbx.py` 与派生
`328_pusht_tdb.py` 的完整 `add_argument` 选项集，证明只多出一个布尔开关
`--tdb`（`action = "store_true"`）、无缺失项、无独立 `TDB_B` 标识符、
无 `--tdb-B` 数值旋钮（冻结 `{ac['frozen_n_options']}` 项 → 派生
`{ac['derived_n_options']}` 项）。重跑 `330` 为 **33/33 通过**。

该修正**只涉及源码结构检查**：C1–C5、Tier 规则、统计口径、α、效应 seed 池、
pipeline、预注册字节、runner 字节、离线示范库字节以及 CAL / DEV / blind
结果**一律未改**；`integrity_only = True`、
`outcome_direction_used_as_gate = False` 不变。因此这是
**假阳性修正，不是放宽判据，也不是结果判定**。披露证书在盲测前写出，
本段说明在最终交付时补入，未改动任何既有表格、数字或结论。

"""
        W(REP, rep.replace(anchor, block.lstrip("\n") + anchor, 1))

    sta = T(STA)
    assert "## 21. v3.44" in sta
    if "337 假阳性修正" not in sta:
        sta += (
            "\n- **流程补记（盲测前已披露）**：`330` 一项「无调参旋钮」的"
            "朴素子串检查被 `TDB_BOOT_*` 资产路径常量触发 32/33 假失败；"
            "`337` 在零盲测 episode 前写出披露证书并换成严格更强的 AST "
            "选项集比对（只多一个布尔 `--tdb`），重跑 33/33。"
            "未改任何判据 / Tier / 统计 / seed / 结果，属假阳性修正而非放宽。\n")
        W(STA, sta)

    rdm = T(RDM)
    assert "- v3.44 新增" in rdm
    if "337 假阳性修正" not in rdm:
        rdm += (
            "- v3.44 流程补记：`330` 一项源码结构检查曾 32/33 假失败，"
            "`337` 在唯一盲测前完整披露并换成更强的 AST 检查（33/33），"
            "判据 / Tier / 统计 / seed 池 / 结果均未改，详见 "
            "`06_pusht/v344_gate_check_correction.json`。\n")
        W(RDM, rdm)

    print("338 disclosure appended | report 10.43.10 + status 21 + README")
    print("blind episodes run by this script: 0")
    print("existing numbers/criteria/Tiers edited: none (append-only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
