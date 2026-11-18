#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""240 - ZERO-episode failure topology of the DEPLOYABLE 60-seed estimate.

Reads only frozen evaluation JSONs.  Answers, before any new mechanism is
designed:

  * teacher vs student 2x2 over all 60 confirmation seeds;
  * for the recoverable set (teacher OK, student FAIL), how many never reached
    the 0.90 band, how many reached it but could not hold 5 steps, and how
    many are near-misses (max_coverage in [0.80, 0.90));
  * whether failures are global-search/local-minimum problems (low max
    coverage, many replans, many aborts/escapes) or terminal-boundary problems;
  * the same decomposition for the 6 seeds even the teacher fails.

NO episode is executed.  Nothing is modified except this script's own JSON.
"""
import json
import os
import statistics

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
HERE = os.path.dirname(os.path.abspath(__file__))
PDIR = (os.path.join(ROOT, "06_pusht")
        if os.path.isdir(os.path.join(ROOT, "06_pusht"))
        else os.path.join(HERE, "inputs"))
OUT = (os.path.join(PDIR, "v337_failure_topology.json")
       if PDIR.startswith("/") else
       os.path.join(HERE, "v337_failure_topology.json"))

P7 = os.path.join(PDIR, "v321_holdout7_formal.json")
CPE = os.path.join(PDIR, "v328_cpe_formal.json")


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def rows(cond, arm):
    return cond[arm]["rows"]


def by_seed(rs):
    return {int(r["seed"]): r for r in rs}


def classify(r):
    cov = float(r.get("max_coverage", 0.0) or 0.0)
    hold = int(r.get("max_hold", 0) or 0)
    if cov >= 0.90:
        if hold >= 5:
            return "REACHED_AND_HELD_BUT_JUDGE_FAIL"
        return "REACHED_BUT_DWELL_BROKEN"
    if cov >= 0.80:
        return "NEAR_MISS_080_090"
    if cov >= 0.50:
        return "MID_050_080"
    return "STUCK_BELOW_050"


def main():
    a = J(P7)
    b = J(CPE)
    s7 = by_seed(rows(a["conditions"], "LBX_FROZEN"))
    t7 = by_seed(rows(a["conditions"], "LBX_TEACHER"))
    sc = by_seed(rows(b["conditions"], "LBX_FROZEN"))
    tc = by_seed(rows(b["conditions"], "LBX_TEACHER"))
    student = dict(s7)
    student.update(sc)
    teacher = dict(t7)
    teacher.update(tc)
    seeds = sorted(student)
    assert len(seeds) == 60 and set(teacher) == set(seeds), "seed mismatch"

    cells = {"both_ok": [], "teacher_only": [], "student_only": [],
             "both_fail": []}
    for s in seeds:
        so = bool(student[s]["success"])
        to = bool(teacher[s]["success"])
        k = ("both_ok" if so and to else "teacher_only" if to and not so
             else "student_only" if so and not to else "both_fail")
        cells[k].append(s)

    print("=== 60-seed teacher/student 2x2 ===")
    for k, v in cells.items():
        print("  %-12s %2d" % (k, len(v)))
    print("  student", sum(bool(student[s]["success"]) for s in seeds),
          "/ 60   teacher",
          sum(bool(teacher[s]["success"]) for s in seeds), "/ 60")

    def describe(tag, ss, who):
        out = {"n": len(ss), "classes": {}, "seeds": [],
               "max_coverage": [], "n_plans": [], "n_aborts": [],
               "n_escapes": [], "n_parks": [], "steps": []}
        for s in ss:
            r = who[s]
            c = classify(r)
            out["classes"][c] = out["classes"].get(c, 0) + 1
            out["seeds"].append(dict(seed=s, cls=c,
                                     max_coverage=r.get("max_coverage"),
                                     max_hold=r.get("max_hold"),
                                     steps=r.get("steps"),
                                     n_plans=r.get("n_plans"),
                                     n_aborts=r.get("n_aborts"),
                                     n_escapes=r.get("n_escapes"),
                                     n_parks=r.get("n_parks"),
                                     final_coverage=r.get("final_coverage")))
            for key in ("max_coverage", "n_plans", "n_aborts", "n_escapes",
                        "n_parks", "steps"):
                v = r.get(key)
                if isinstance(v, (int, float)):
                    out[key].append(float(v))
        for key in ("max_coverage", "n_plans", "n_aborts", "n_escapes",
                    "n_parks", "steps"):
            v = out[key]
            out[key + "_mean"] = (round(statistics.mean(v), 4) if v else None)
            del out[key]
        print("=== %s (n=%d) ===" % (tag, len(ss)))
        print("  classes", out["classes"])
        print("  mean max_coverage", out["max_coverage_mean"],
              "| mean n_plans", out["n_plans_mean"],
              "| mean n_aborts", out["n_aborts_mean"],
              "| mean n_escapes", out["n_escapes_mean"],
              "| mean steps", out["steps_mean"])
        return out

    rec = describe("RECOVERABLE: teacher OK, student FAIL",
                   cells["teacher_only"], student)
    unrec = describe("UNRECOVERABLE-BY-TEACHER: both FAIL",
                     cells["both_fail"], student)
    ok = describe("CONTROL: both OK", cells["both_ok"], student)
    stu_only = describe("STUDENT-ONLY (boundary conversion candidates)",
                        cells["student_only"], student)

    n_stuck = rec["classes"].get("STUCK_BELOW_050", 0) \
        + rec["classes"].get("MID_050_080", 0)
    n_boundary = rec["classes"].get("NEAR_MISS_080_090", 0) \
        + rec["classes"].get("REACHED_BUT_DWELL_BROKEN", 0)
    print("=== diagnosis ===")
    print("  global-search / local-minimum failures:", n_stuck,
          "/", rec["n"])
    print("  boundary / dwell failures:", n_boundary, "/", rec["n"])

    out = dict(
        kind="v3.37 ZERO-EPISODE deployable failure topology",
        script="scripts/240_v337_failure_topology.py",
        episodes_run_by_this_script=0,
        sources=[os.path.basename(P7), os.path.basename(CPE)],
        n_seeds=len(seeds),
        student_success=sum(bool(student[s]["success"]) for s in seeds),
        teacher_success=sum(bool(teacher[s]["success"]) for s in seeds),
        cells={k: len(v) for k, v in cells.items()},
        recoverable_seeds=cells["teacher_only"],
        both_fail_seeds=cells["both_fail"],
        recoverable=rec, unrecoverable=unrec, control=ok,
        student_only=stu_only,
        diagnosis=dict(
            global_search_failures=n_stuck,
            boundary_or_dwell_failures=n_boundary,
            dominant=("GLOBAL_SEARCH_LOCAL_MINIMUM"
                      if n_stuck > n_boundary else "TERMINAL_BOUNDARY"),
            note=("Read-only decomposition of FROZEN results. It motivates "
                  "a mechanism but is NOT itself evidence of improvement.")),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
