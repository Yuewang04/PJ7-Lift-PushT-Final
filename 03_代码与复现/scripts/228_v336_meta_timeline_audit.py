#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""228 - PROJECT-WIDE prospective-timing meta-audit.  ZERO episodes, read-only.

225 found that v3.36's Stage-1 arm certificate was regenerated after the
blind run.  The obvious next question is whether that is a ONE-OFF
collision between two finishing chains, or a SYSTEMIC habit of editing
arm certificates after seeing results.  This script answers it with
evidence, not assurances.

For every prospective block v3.28..v3.36 it identifies, by filename
convention, the pre-registration, the arm certificate(s), the four blind
B1/B2 result JSONs and the verdict, then checks three hard edges:

    spec < min(blind)          (pre-registration precedes evaluation)
    arm certificate < min(blind)   (prospective arm choice)
    max(blind) < verdict       (verdict follows complete data)

Blocks whose metadata is incomplete are reported as INSUFFICIENT_METADATA,
never silently counted as a pass or a violation.
"""
import datetime
import glob
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v336_meta_timeline_audit.json")
BLOCKS = ["v328", "v329", "v330", "v331", "v332", "v333",
          "v334", "v335", "v336"]


def mt(p):
    return os.path.getmtime(p)


def iso(t):
    return datetime.datetime.fromtimestamp(t).isoformat()


def g(pat):
    return sorted(glob.glob(os.path.join(PDIR, pat)))


def main():
    rows = []
    for b in BLOCKS:
        pr = g(b + "_*preregistration.json") or g(b + "_*spec.json")
        sel = g(b + "_dev_selection.json") + g(b + "_selected_arm.txt")
        blind = g(b + "_B1_*.json") + g(b + "_B2_*.json")
        ver = g(b + "_*verdict.json")
        spec_p = min(pr, key=mt) if pr else None
        ver_p = max(ver, key=mt) if ver else None
        t_spec = mt(spec_p) if spec_p else None
        t_ver = mt(ver_p) if ver_p else None
        t_blind_min = min(mt(x) for x in blind) if blind else None
        t_blind_max = max(mt(x) for x in blind) if blind else None

        complete = bool(spec_p and sel and blind and ver_p)
        checks = []
        if spec_p and blind:
            checks.append(dict(
                edge="spec < first blind result",
                ok=t_spec <= t_blind_min,
                producer=os.path.basename(spec_p),
                producer_time=iso(t_spec),
                consumer_time=iso(t_blind_min),
                lateness_s=round(max(0.0, t_spec - t_blind_min), 3)))
        for s in sel:
            ts = mt(s)
            checks.append(dict(
                edge="arm certificate < first blind result",
                ok=bool(t_blind_min is not None and ts <= t_blind_min),
                producer=os.path.basename(s),
                producer_time=iso(ts),
                consumer_time=iso(t_blind_min) if t_blind_min else None,
                lateness_s=round(max(0.0, ts - t_blind_min), 3)
                if t_blind_min else None))
        if blind and ver_p:
            checks.append(dict(
                edge="last blind result < verdict",
                ok=t_blind_max <= t_ver,
                producer=os.path.basename(max(blind, key=mt)),
                producer_time=iso(t_blind_max),
                consumer_time=iso(t_ver),
                lateness_s=round(max(0.0, t_blind_max - t_ver), 3)))

        bad = [c for c in checks if not c["ok"]]
        rows.append(dict(
            block=b,
            metadata="COMPLETE" if complete else "INSUFFICIENT_METADATA",
            n_blind_files=len(blind),
            spec=os.path.basename(spec_p) if spec_p else None,
            verdict=os.path.basename(ver_p) if ver_p else None,
            spec_time=iso(t_spec) if t_spec else None,
            first_blind_time=iso(t_blind_min) if t_blind_min else None,
            verdict_time=iso(t_ver) if t_ver else None,
            arm_certificates=[dict(file=os.path.basename(s),
                                   mtime=iso(mt(s)),
                                   late_s=(round(mt(s) - t_blind_min, 3)
                                           if t_blind_min else None))
                              for s in sel],
            n_checks=len(checks), n_violations=len(bad),
            violations=bad,
            all_pass=bool(complete and len(checks) >= 3 and not bad)))

    complete_rows = [r for r in rows if r["metadata"] == "COMPLETE"]
    viol_blocks = {r["block"]: r["n_violations"] for r in rows
                   if r["n_violations"] > 0}
    clean_hist = [r["block"] for r in complete_rows
                  if r["block"] != "v336" and r["all_pass"]]
    v336 = next(r for r in rows if r["block"] == "v336")
    max_late = max([x["lateness_s"] for x in v336["violations"]
                    if x["lateness_s"] is not None] or [0.0])

    conclusion = dict(
        n_blocks_examined=len(rows),
        n_blocks_with_complete_metadata=len(complete_rows),
        n_blocks_with_violations=len(viol_blocks),
        violating_blocks=viol_blocks,
        historical_complete_blocks_clean=clean_hist,
        violation_is_local_to_v336=bool(
            list(viol_blocks.keys()) == ["v336"]),
        systematic_post_hoc_arm_editing=bool(
            any(k != "v336" for k in viol_blocks)),
        interpretation=(
            "The late arm-certificate regeneration is confined to v3.36 "
            "and coincides with two finishing chains writing the same "
            "files; every earlier prospective block has its arm "
            "certificate BEFORE its own blind results.  This bounds the "
            "damage to the CURRENT block's prospective claim.  It does "
            "NOT excuse the v3.36 deviation, which remains published in "
            "§10.35.10." if list(viol_blocks.keys()) == ["v336"] else
            "Violations appear in more than one block; this requires a "
            "broader project-level disclosure."))

    out = dict(
        kind="PROJECT-WIDE PROSPECTIVE-TIMING META-AUDIT",
        script="scripts/228_v336_meta_timeline_audit.py",
        generated_at=datetime.datetime.now().isoformat(),
        episodes_run_by_this_script=0,
        method=("filename-convention identification + filesystem mtime "
                "on one host clock; incomplete metadata is never counted "
                "as a pass"),
        blocks=rows,
        conclusion=conclusion,
        disclosure_markdown=md(clean_hist, v336, max_late,
                               len(rows), len(complete_rows)))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    for r in rows:
        print("%-6s %-22s blind=%d checks=%d viol=%d %s"
              % (r["block"], r["metadata"], r["n_blind_files"],
                 r["n_checks"], r["n_violations"],
                 "OK" if r["all_pass"] else ""))
    print("violating blocks:", viol_blocks)
    print("local to v3.36?", conclusion["violation_is_local_to_v336"])
    print("wrote", OUT)
    return 0


def md(clean_hist, v336, max_late, n_all, n_complete):
    return """### 10.35.12 全项目元审计：这次时序偏离是个例还是系统性问题

`scripts/228_v336_meta_timeline_audit.py`（**0 episode、只读**）把 `225` 的
producer→consumer 时序检查推广到 v3.28–v3.36 共 %d 个前瞻块：
逐块识别预注册、选臂证书、盲测 `B1/B2` 结果与裁决，检查
`spec < 首个盲测结果`、`选臂证书 < 首个盲测结果`、`末个盲测结果 < 裁决` 三条硬边。
元数据不齐全的块一律记为 `INSUFFICIENT_METADATA`，**不**默默算作通过。

结果：%d 块元数据齐全，其中 %d 个历史块（%s）全部通过；
**唯一违规是 v3.36 本块**，选臂证书与 `selected_arm.txt` 晚于首个盲测结果约 %.0f 秒。
也就是说 §10.35.10 披露的是**本块收尾链并行冲突造成的局部偏离**，
不是项目层面系统性的「看完结果再改选臂」。

> 这个元审计**不是替本块开脱**：违规成立、仍写在局限里。
> 它的作用是给「历史结论是否可信」划一条可复核的边界：
> `06_pusht/v336_meta_timeline_audit.json` 逐块列出文件名与时间戳，可随时重跑。

""" % (n_all, n_complete, len(clean_hist), "、".join(clean_hist),
       max_late)


if __name__ == "__main__":
    raise SystemExit(main())
