#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""448 - append-only disclosure of the v3.49 correction rounds.  ZERO episodes.

The four 300 DPI figures and the finalize certificate went through disclosed
correction rounds AFTER 441 first wrote the documents.  This script appends
a short subsection so the delivered report/status are self-describing.  It
does NOT rewrite any historical section, number, Tier, criterion, seed or
certificate, and does NOT modify v349_finalize.json (whose document_sha256
is a truthful snapshot at its creation time, now superseded by this
append-only note).

Correction rounds (all ZERO episodes, all archived, all read-only w.r.t. the
published verdict):
  445  figure rev1  - conditional prediction / harm wording
  446  figure rev2  - panel B count-label bar overlap
  447  finalize p   - python name shadowing in 441 rev0
  441  deck pages   - pre-execution python-pptx -> stdlib zipfile
"""
import os
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
REP = os.path.join(ROOT, "05_report/PJ7_FINAL_REPORT_v321.md")
STA = os.path.join(ROOT, "05_report/FINAL_STATUS_v321.md")
OUT = os.path.join(PDIR, "v349_corrections_note.json")
CERTS = ["v349_figure_correction.json", "v349_figure_revision2.json",
         "v349_finalize_correction.json", "v349_finalize_rev0.json"]


def main():
    assert not os.path.isfile(OUT), "corrections note already appended"
    for c in CERTS:
        assert os.path.isfile(os.path.join(PDIR, c)), "missing " + c
    V = json.load(open(os.path.join(PDIR, "v349_verdict.json"),
                       encoding="utf-8"))
    pr, cr = V["primary"], V["criteria"]

    rep_append = """

### 10.48.13 本轮修正披露（零 episode，append-only）

| 编号 | 修正对象 | 发现方式 | 性质 |
| --- | --- | --- | --- |
| 441 首次执行前 | deck 页数读取改用标准库 `zipfile`（两个 venv 均无 python-pptx） | 执行前静态复核 | 工程依赖修正，同 v3.48 `415`/`416` 口径 |
| `445` 图 rev1 | 「预测错了如实发布」「p<0.05 且 Δ<0」两句通用边界改为按本轮裁决条件化输出 | 人工复核 300 DPI 图 | 措辞澄清，防止被误读为本轮裁决 |
| `446` 图 rev2 | 面板 B `26 轮` 计数被灰条覆盖，缩短条宽并给计数加白底 | 人工放大复核 | 排版修正 |
| `447` 证书字段 | `441` rev0 的 `for p in (CON, SUB)` 遮蔽数值 p，导致 `v349_finalize.json` 的 `p` 写成文件路径 | 读取真实脚本输出 | 证书字段修正；rev0 逐字存档为 `v349_finalize_rev0.json` |

四轮修正**均为零 episode**：未重跑 / 追加 / 回捞任何盲测，未改 C1–C5、
Tier 规则、判据、常数、seed、预注册、统计口径或已发布裁决；
`OFF {off}/80 → ON {on}/80`、Δ `{d:+.4f}`、p `{p:.8f}`、
`{tier}` 一字未改。修正证书全部入档，图已重新生成并人工复核为 300 DPI。
**图面 / 证书修正不等于结果变好**；本轮仍是 TIER-3 负面裁决，
Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升。
""".format(off=pr["off_success"], on=pr["on_success"],
           d=pr["delta"], p=pr["mcnemar_exact_two_sided_p"],
           tier=cr["tier"])

    sta_append = (
        "\n- 修正披露（零 episode，append-only）：`441` 执行前 deck 读取改 "
        "`zipfile`；`445` 图措辞条件化；`446` 面板 B 计数遮挡；"
        "`447` 修正 `v349_finalize.json` 被变量遮蔽的 `p` 字段"
        "（rev0 逐字存档）。四轮均未重跑盲测、未改判据 / Tier / 常数；"
        "图与证书修正不等于结果变好。见报告 §10.48.13。\n")

    for path, marker, block in ((REP, "### 10.48.13", rep_append),
                                (STA, "§10.48.13", sta_append)):
        t = open(path, encoding="utf-8").read()
        if marker not in t:
            with open(path, "w", encoding="utf-8") as f:
                f.write(t.rstrip("\n") + "\n" + block)

    doc = dict(
        certificate="v3.49 correction rounds append-only disclosure",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0, episodes_run_by_this_script=0,
        rounds_disclosed=["441 pre-exec deck reader", "445 figure rev1",
                          "446 figure rev2", "447 finalize p field"],
        certificates_referenced=CERTS,
        documents_rewritten=False,
        sections_appended_only=["10.48.13", "status §26 bullet"],
        finalize_certificate_modified=False,
        finalize_document_sha_is_creation_time_snapshot=True,
        published_verdict_read_only=dict(
            off_success=pr["off_success"], on_success=pr["on_success"],
            delta=pr["delta"], p=pr["mcnemar_exact_two_sided_p"],
            criteria=cr["results"], n_pass=cr["n_pass"], tier=cr["tier"]),
        document_sha256_after_append=dict(
            report=hashlib.sha256(open(REP, "rb").read()).hexdigest(),
            status=hashlib.sha256(open(STA, "rb").read()).hexdigest()),
        honest_boundary=(
            "修正 ≠ 效果提升。Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升；"
            "本轮 Δ 为负、C2 未通过，仍为 TIER-3 负面裁决。"),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 CORRECTIONS NOTE APPENDED ===")
    print("4 disclosed correction rounds | append-only | verdict", cr["tier"],
          "| Δ %+.4f | p %.8f" % (pr["delta"],
                                  pr["mcnemar_exact_two_sided_p"]))
    print("no episode / no blind re-run / no Tier change | ->", OUT)


if __name__ == "__main__":
    main()
