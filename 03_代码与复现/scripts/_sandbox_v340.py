#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Throwaway sandbox dry-run of 295 + 296 on a COPY of the real remote files.

Never touches the real project.  Catches anchor / f-string / formatting bugs
before the real delivery chain starts.
"""
import ast
import os
import shutil
import tempfile

SRC = "/personal/wy/13_PJ7_Lift_ACT"
SB = tempfile.mkdtemp(prefix="v340_sb_")
print("sandbox", SB)

for d in ("05_report", "06_pusht", "scripts"):
    os.makedirs(os.path.join(SB, d), exist_ok=True)

NEED = [
    "05_report/PJ7_FINAL_REPORT_v321.md",
    "05_report/FINAL_STATUS_v321.md",
    "05_report/README_v3.md",
    "05_report/CONTRIBUTION.md",
    "05_report/SUBMISSION_CHECKLIST.md",
    "scripts/118_final_audit.py",
    "make_v321_archive.py",
    "scripts/make_v321_archive.py",
    "06_pusht/v340_objective_gap_diagnosis.json",
    "06_pusht/v340_failure_topology.json",
]
for f in NEED:
    s = os.path.join(SRC, f)
    assert os.path.isfile(s), "missing source " + f
    shutil.copy2(s, os.path.join(SB, f))

for name in ("295_v340_finalize.py", "296_v340_archive.py"):
    src = open(os.path.join(SRC, "scripts", name), encoding="utf-8").read()
    assert src.count('ROOT = "/personal/wy/13_PJ7_Lift_ACT"') == 1, \
        "ROOT anchor in " + name
    src = src.replace('ROOT = "/personal/wy/13_PJ7_Lift_ACT"',
                      "ROOT = %r" % SB, 1)
    g = {"__name__": "__main__", "__file__": os.path.join(SB, name)}
    print("--- exec", name)
    try:
        exec(compile(src, name, "exec"), g)
    except SystemExit as e:
        print("  (script returned", e.code, ")")

rep = open(os.path.join(SB, "05_report/PJ7_FINAL_REPORT_v321.md"),
           encoding="utf-8").read()
sta = open(os.path.join(SB, "05_report/FINAL_STATUS_v321.md"),
           encoding="utf-8").read()
rdm = open(os.path.join(SB, "05_report/README_v3.md"),
           encoding="utf-8").read()
aud = open(os.path.join(SB, "scripts/118_final_audit.py"),
           encoding="utf-8").read()
a0 = open(os.path.join(SB, "make_v321_archive.py"), encoding="utf-8").read()
a1 = open(os.path.join(SB, "scripts/make_v321_archive.py"),
          encoding="utf-8").read()

checks = {
    "report 10.39": "## 10.39 v3.40 OBJ" in rep,
    "report REFUTED": "HYPOTHESIS REFUTED" in rep,
    "report numbers": all(x in rep for x in
                          ("0.7386", "0.9391", "-0.2005", "1.04904e-5")),
    "no unreplaced placeholder": "%(" not in rep and "__" not in rep[
        rep.find("## 10.39"):rep.find("## 11. 局限")],
    "status 18": "## 18. v3.40" in sta,
    "readme bullet": "- v3.40 新增" in rdm,
    "118 -> 51": "EXPECTED_SLIDES = 51" in aud,
    "archive 51-page": "51-page deck" in a0 and "51-page deck" in a1,
    "archive OBJ": "ASR/PAM/RPR/PCD/CVR/OBJ)" in a0,
    "archive V340_KEYS": "V340_KEYS" in a0 and "V340_KEYS" in a1,
    "archive identical": a0 == a1,
    "archive compiles": True,
}
try:
    ast.parse(a0)
    compile(a0, "archive", "exec")
except Exception as e:
    checks["archive compiles"] = False
    print("archive compile ERROR", e)

for k, v in checks.items():
    print("  %-28s %s" % (k, "OK" if v else "FAIL"))
assert all(checks.values()), "sandbox dry-run FAILED"
print("V340 SANDBOX DRY-RUN PASS")
shutil.rmtree(SB, ignore_errors=True)
