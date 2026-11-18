#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""229 - publish the 228 project-wide meta-audit.  ZERO episodes.

Idempotent.  Inserts report §10.35.12, FINAL_STATUS §14.2, a README line
and the new archive keys.  Changes NO number, clause, Tier or prior text.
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
META = os.path.join(PDIR, "v336_meta_timeline_audit.json")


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
    m = J(META)
    c = m["conclusion"]
    touched = []

    t = read(REPORT)
    if "### 10.35.12" not in t:
        anchor = "## 11. 局限"
        assert anchor in t
        assert m["disclosure_markdown"].startswith("### 10.35.12")
        t = t.replace(anchor, m["disclosure_markdown"] + anchor, 1)
        write(REPORT, t)
        touched.append("05_report/PJ7_FINAL_REPORT_v321.md")
        print("report §10.35.12 inserted")

    t = read(STATUS)
    if "### 14.2 全项目时序元审计" not in t:
        t += """
### 14.2 全项目时序元审计（新增）

`228` 把 `225` 的时序检查推广到 v3.28–v3.36 共 %d 个前瞻块（0 episode、只读）。
%d 块元数据齐全，%d 个历史块全部通过；唯一违规是 **v3.36 本块**。
因此 §10.35.10 的偏离是**局部收尾链冲突**，不是系统性的事后改选臂；
但本块违规仍照实保留，不因元审计而撤销。
证据：`06_pusht/v336_meta_timeline_audit.json`，详见报告 §10.35.12。

""" % (c["n_blocks_examined"], c["n_blocks_with_complete_metadata"],
       len(c["historical_complete_blocks_clean"]))
        write(STATUS, t)
        touched.append("05_report/FINAL_STATUS_v321.md")
        print("FINAL_STATUS §14.2 inserted")

    t = read(README)
    if "全项目时序元审计" not in t:
        t += """- v3.36 补充：`228` 对 v3.28–v3.36 做全项目前瞻时序元审计（0 episode），
  %d 个历史块选臂证书均早于各自盲测结果，唯一违规是 v3.36 本块 ——
  §10.35.10 的偏离是局部的，仍如实保留。详见报告 §10.35.12。

""" % len(c["historical_complete_blocks_clean"])
        write(README, t)
        touched.append("05_report/README_v3.md")
        print("README meta-audit line appended")

    t = read(ARCH_R)
    if "V336_META_KEYS" not in t:
        anchor = "KEYS += V336_KEYS"
        assert anchor in t
        block = """# v3.36 project-wide prospective-timing meta-audit (added by 229)
V336_META_KEYS = [
    "06_pusht/v336_meta_timeline_audit.json",
    "scripts/228_v336_meta_timeline_audit.py",
    "scripts/229_publish_v336_meta_audit.py",
]
for _f in V336_META_KEYS:
    if _f not in V336_KEYS:
        V336_KEYS.append(_f)
"""
        t = t.replace(anchor, block + anchor, 1)
        write(ARCH_R, t)
        write(ARCH_S, t)
        assert read(ARCH_R) == read(ARCH_S)
        touched.append("make_v321_archive.py")
        print("archive V336_META_KEYS added (root == scripts)")

    cert = dict(
        kind="v3.36 PROJECT-WIDE META-AUDIT DISCLOSURE",
        script="scripts/229_publish_v336_meta_audit.py",
        generated_at=datetime.datetime.now().isoformat(),
        episodes_run_by_this_script=0,
        source_certificate="06_pusht/v336_meta_timeline_audit.json",
        source_sha256=sha(META),
        violating_blocks=c["violating_blocks"],
        violation_is_local_to_v336=c["violation_is_local_to_v336"],
        systematic_post_hoc_arm_editing=c[
            "systematic_post_hoc_arm_editing"],
        historical_blocks_clean=c["historical_complete_blocks_clean"],
        numbers_or_tiers_changed=0,
        clauses_or_statistics_changed=0,
        inserted_into=touched,
        note="The v3.36 deviation remains published; this meta-audit "
             "only bounds its scope, it does not remove or excuse it.")
    with open(os.path.join(PDIR, "v336_meta_disclosure.json"),
              "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=1)
    print("wrote 06_pusht/v336_meta_disclosure.json")
    print("violating blocks", c["violating_blocks"],
          "| local to v3.36?", c["violation_is_local_to_v336"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
