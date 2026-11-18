#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""232 - publish the 231 exploratory mechanism-failure attribution.

ZERO episodes, idempotent.  Inserts report §10.35.13, FINAL_STATUS §14.3
and one README line.  The section is explicitly labelled POST-HOC and
cannot change any clause, statistic, Tier or verdict.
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
SRC = os.path.join(PDIR, "v336_mechanism_attribution.json")
OUT = os.path.join(PDIR, "v336_attribution_disclosure.json")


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
    a = J(SRC)
    H = a["hypotheses"]
    touched = []

    t = read(REPORT)
    if "### 10.35.13" not in t:
        anchor = "## 11. 局限"
        assert anchor in t
        assert a["disclosure_markdown"].startswith("### 10.35.13")
        t = t.replace(anchor, a["disclosure_markdown"] + anchor, 1)
        write(REPORT, t)
        touched.append("05_report/PJ7_FINAL_REPORT_v321.md")
        print("report §10.35.13 inserted")

    t = read(STATUS)
    if "### 14.3 负面结果的机制归因" not in t:
        t += """
### 14.3 负面结果的机制归因（**事后探索性，不改任何结论**）

`231` **0 episode、只读、未预注册**，把 8 个 gained / 11 个 lost seed 按 OFF 基线状态分类。
%d 个 lost（%.0f%%）本来 OFF 已满足项目判据 —— 跨重规划记忆主要破坏
**已经能保持 5 步的轨迹**，而不是去救从未到达 0.90 的失败（H-A 描述性支持 `%s`）。
B1 net %+d、B2 net %+d，OFF 基线更高的 B2 退化更重（H-B 描述性支持 `%s`，
**仅两个池，是描述不是推断**）。

> 这一节不上调任何数字、不回捞、不改 Tier，也不构成新机制立项依据；
> 裁决 `%s` 一字未改。详见报告 §10.35.13 与
> `06_pusht/v336_mechanism_attribution.json`。

""" % (H["H_A"]["n_lost_from_off_project_success"],
       100.0 * H["H_A"]["fraction"],
       H["H_A"]["descriptive_support"],
       H["H_B"]["B1"]["net"], H["H_B"]["B2"]["net"],
       H["H_B"]["descriptive_support"], a["verdict_unchanged"])
        write(STATUS, t)
        touched.append("05_report/FINAL_STATUS_v321.md")
        print("FINAL_STATUS §14.3 inserted")

    t = read(README)
    if "负面结果的机制归因" not in t:
        t += """- v3.36 补充（**事后探索性、未预注册、0 episode**）：`231` 把 gained/lost seed
  按 OFF 基线分类，%d/%d 个 lost 本来 OFF 已成功 —— 记忆主要破坏已进入保持带的轨迹。
  **不改任何准则、数字、Tier 或裁决 `%s`**，详见报告 §10.35.13。

""" % (H["H_A"]["n_lost_from_off_project_success"],
       H["H_A"]["n_lost_total"], a["verdict_unchanged"])
        write(README, t)
        touched.append("05_report/README_v3.md")
        print("README attribution line appended")

    cert = dict(
        kind="v3.36 EXPLORATORY ATTRIBUTION DISCLOSURE",
        script="scripts/232_publish_v336_attribution.py",
        generated_at=datetime.datetime.now().isoformat(),
        episodes_run_by_this_script=0,
        source_certificate="06_pusht/v336_mechanism_attribution.json",
        source_sha256=sha(SRC),
        exploratory_post_hoc=True,
        not_pre_registered=True,
        cannot_change_any_clause_statistic_or_tier=True,
        verdict_unchanged=a["verdict_unchanged"],
        H_A_descriptive_support=H["H_A"]["descriptive_support"],
        H_B_descriptive_support=H["H_B"]["descriptive_support"],
        numbers_or_tiers_changed=0,
        inserted_into=touched,
        note="Localises WHERE the negative result came from; it is not a "
             "confirmatory test and is published regardless of sign.")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
