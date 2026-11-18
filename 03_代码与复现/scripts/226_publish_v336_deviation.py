#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""226 - publish the v3.36 decision-path deviation, idempotently.

ZERO episodes.  Reads 06_pusht/v336_timeline_integrity.json (225) and
inserts an honest, timestamped disclosure into the report, status and
README, then extends the archive key list with the new evidence.  It does
NOT change any number, clause, statistic, Tier or historical section.
"""
import datetime
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
REPORT = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
STATUS = os.path.join(RDIR, "FINAL_STATUS_v321.md")
README = os.path.join(RDIR, "README_v3.md")
ARCH_R = os.path.join(ROOT, "make_v321_archive.py")
ARCH_S = os.path.join(ROOT, "scripts", "make_v321_archive.py")
TI = os.path.join(PDIR, "v336_timeline_integrity.json")
OUT = os.path.join(PDIR, "v336_deviation_disclosure.json")

FREEZE_NOTE = """### 10.35.11 一次未能成立的分析代码冻结尝试（如实记录）

本项目曾尝试把「预注册」从**规则**进一步扩展到**代码**：
`scripts/219c_v336_analysis_dryrun_freeze.py` 的目标是在**任何盲测结果文件出现之前**，
用 DEV 形状的输入把 `220 裁决 → 221 出图 → 222 收尾` 全链干跑一遍（写操作全部拦截），
再逐字节冻结分析脚本 hash，使「看到数字后改脚本」在证书层面不可能成立。

**这次尝试失败了，不包装成贡献。** 第一次严格执行的原始输出是
`REFUSE: FREEZE WINDOW CLOSED - 3 blind results exist: [...]`，退出码 1，
没有生成任何证书 —— 盲测在脚本上传期间已写出前三路结果。
随后把证书降级为「裁决产生前冻结」时，并行收尾链已经生成裁决、图与 §10.35，
第二次执行同样被脚本自己的门禁拒绝。因此：

- **不存在** `06_pusht/v336_analysis_code_freeze.json`，
  也不存在任何声称「结果前冻结」的证书；
- `219c` **从未成功执行**，只保留为一次失败的方法论尝试与可复核的门禁代码；
- 本块不据此提高任何前瞻性声明的强度，也不改任何历史数字。

真正生效的是 `225`：它不依赖「代码何时冻结」这一无法证成的声明，
而是直接从原始 episode JSON 复算每个决策，并检查决策链的 mtime 先后。

"""


def J(p):
    return json.load(open(p, encoding="utf-8"))


def read(p):
    return open(p, encoding="utf-8").read()


def write(p, t):
    open(p, "w", encoding="utf-8").write(t)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ti = J(TI)
    viol = ti["decision_dag"]["violations"]
    conc = ti["conclusion"]
    inserted = []

    # ---- report: two new subsections, inserted before section 11 -------
    t = read(REPORT)
    if "### 10.35.10" not in t:
        anchor = "## 11. 局限"
        assert anchor in t, "report section-11 anchor missing"
        assert ti["disclosure_markdown"].startswith("### 10.35.10")
        t = t.replace(anchor,
                      ti["disclosure_markdown"] + FREEZE_NOTE + anchor, 1)
        write(REPORT, t)
        inserted.append("05_report/PJ7_FINAL_REPORT_v321.md")
        print("report §10.35.10 + §10.35.11 inserted")

    # ---- status -------------------------------------------------------
    t = read(STATUS)
    if "### 14.1 决策链时序自审" not in t:
        t += """
### 14.1 决策链时序自审（新增，如实披露）

`225` **0 episode、不信任任何中间证书**：从 8 个原始 DEV JSON 复算选臂
（%d/%d 一致）、从 4 个原始盲测 JSON 复算裁决全部字段（%d/%d 一致），
再检查 %d 条 producer→consumer mtime 边，检出 **%d 条违规**：
选臂证书与 `v336_selected_arm.txt` 晚于盲测启动约 %.0f 秒。
成因是盲测结束后并行收尾链为修 schema 不兼容重新生成了选臂证书；
**选臂结论、seed、准则、数字逐值未变**，但「证书早于盲测」的前瞻时序被破坏。

> 这是真实的协议偏离，不用「数字一致」开脱。裁决本就是最低的
> `%s`（C1–C4 0/4、C5 亦失败）且整块事前封顶 TIER-2，
> 事后重写不可能抬高档次、改历史数字或回捞阳性结论。
> 证据：`06_pusht/v336_timeline_integrity.json`、`06_pusht/v336_deviation_disclosure.json`；
> 详见报告 §10.35.10 / §10.35.11。

""" % (sum(1 for x in ti["independent_arm_recomputation"]["checks"]
           if x["ok"]),
       len(ti["independent_arm_recomputation"]["checks"]),
       sum(1 for x in ti["independent_verdict_recomputation"]["checks"]
           if x["ok"]),
       len(ti["independent_verdict_recomputation"]["checks"]),
       ti["decision_dag"]["n_edges"], len(viol),
       max([x["lateness_s"] for x in viol] or [0.0]),
       ti["independent_verdict_recomputation"]["shipped_verdict"])
        write(STATUS, t)
        inserted.append("05_report/FINAL_STATUS_v321.md")
        print("FINAL_STATUS §14.1 inserted")

    # ---- README -------------------------------------------------------
    t = read(README)
    if "决策链时序自审" not in t:
        t += """- v3.36 补充（如实披露）：`225` 决策链时序自审从原始 episode JSON 独立复算
  选臂与裁决（全部一致），但检出 %d 条 mtime 违规 —— 选臂证书在盲测结束后被重新生成。
  这是一次真实的协议偏离，已写入报告 §10.35.10 / §10.35.11 与状态 §14.1；
  另一次「结果前冻结分析代码」的尝试失败且未生成证书，同样如实记录，未包装成贡献。
  裁决 `%s`、全部数字与历史 Tier 一字未改。

""" % (len(viol),
       ti["independent_verdict_recomputation"]["shipped_verdict"])
        write(README, t)
        inserted.append("05_report/README_v3.md")
        print("README disclosure appended")

    # ---- archive key list: add the new evidence ------------------------
    t = read(ARCH_R)
    if "V336_EXTRA_KEYS" not in t:
        anchor = "KEYS += V336_KEYS"
        assert anchor in t, "archive KEYS anchor missing"
        block = """# v3.36 decision-path self-audit and its disclosure (added by 226)
V336_EXTRA_KEYS = [
    "06_pusht/v336_timeline_integrity.json",
    "06_pusht/v336_deviation_disclosure.json",
    "scripts/219c_v336_analysis_dryrun_freeze.py",
    "scripts/225_v336_decision_path_integrity.py",
    "scripts/226_publish_v336_deviation.py",
]
for _f in V336_EXTRA_KEYS:
    if _f not in V336_KEYS:
        V336_KEYS.append(_f)
"""
        t = t.replace(anchor, block + anchor, 1)
        write(ARCH_R, t)
        write(ARCH_S, t)
        assert read(ARCH_R) == read(ARCH_S)
        inserted.append("make_v321_archive.py")
        print("archive V336_EXTRA_KEYS added (root == scripts)")

    cert = dict(
        kind="v3.36 PROTOCOL-DEVIATION DISCLOSURE CERTIFICATE",
        script="scripts/226_publish_v336_deviation.py",
        generated_at=datetime.datetime.now().isoformat(),
        episodes_run_by_this_script=0,
        source_certificate="06_pusht/v336_timeline_integrity.json",
        source_sha256=sha(TI),
        violations_published=[
            dict(edge=x["edge"],
                 producer=x["producer"],
                 producer_time=x["producer_time"],
                 consumer=x["consumer"],
                 consumer_time=x["consumer_time"],
                 lateness_s=x["lateness_s"])
            for x in viol],
        n_violations=len(viol),
        timing_ordering_valid=conc[
            "prospective_certificate_temporal_ordering_valid"],
        all_decisions_reproducible=conc[
            "no_numeric_conclusion_can_have_changed"],
        numbers_or_tiers_changed=0,
        clauses_or_statistics_changed=0,
        strict_pre_result_code_freeze=dict(
            attempted_with="scripts/219c_v336_analysis_dryrun_freeze.py",
            succeeded=False,
            certificate_exists=False,
            reason="blind episode files appeared while the driver was "
                   "being uploaded; the driver's own gate refused both "
                   "the strict run and the later downgraded run",
            not_presented_as_a_contribution=True),
        inserted_into=inserted,
        file_hashes_after={p: sha(os.path.join(ROOT, p))
                           for p in inserted if os.path.isfile(
                               os.path.join(ROOT, p))},
        note="Zero episodes.  No historical number, clause, Tier, "
             "pre-registration file or prior section was modified.")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print("published %d violations; decisions reproducible=%s; "
          "timing valid=%s"
          % (len(viol), conc["no_numeric_conclusion_can_have_changed"],
             conc["prospective_certificate_temporal_ordering_valid"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
