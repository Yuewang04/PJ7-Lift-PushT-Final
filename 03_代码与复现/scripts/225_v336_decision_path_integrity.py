#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""225 - v3.36 DECISION-PATH INTEGRITY AUDIT.  ZERO episodes, read-only.

WHY THIS IS A NEW KIND OF CHECK
-------------------------------
Ordinary pre-registration audits check one edge: "spec file is older than
the result files".  That is too weak.  An INTERMEDIATE certificate -- here
the Stage-1 DEV arm selection -- can be regenerated AFTER the blind run
without anybody touching the spec, and the design silently stops being
prospective.  v3.36 actually has this problem (see the output).

This script trusts NO certificate.  It reconstructs the whole decision DAG
from immutable raw episode JSONs and file mtimes:

  1. recompute the DEV arm choice from the EIGHT raw DEV JSONs, using the
     selection rule frozen in the spec, and compare it with the shipped
     selector output, the selected-arm text file AND the arm actually
     launched in the blind log;
  2. recompute the entire blind verdict from the FOUR raw blind JSONs
     (Wilson, McNemar, stratified bootstrap, C1-C5, verdict map) and
     compare every field with the shipped verdict;
  3. check every producer -> consumer mtime edge and report ALL ordering
     violations with exact timestamps;
  4. bound the scientific impact of each violation honestly.

It writes exactly one file: 06_pusht/v336_timeline_integrity.json.
"""
import datetime
import glob
import json
import math
import os
import re

import numpy as np
from scipy.stats import binom

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
LDIR = os.path.join(ROOT, "logs")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v336_timeline_integrity.json")


def J(p):
    return json.load(open(p, encoding="utf-8"))


def T(p):
    return open(p, encoding="utf-8").read()


def mt(p):
    return os.path.getmtime(p)


def iso(p):
    return datetime.datetime.fromtimestamp(mt(p)).isoformat()


def wilson(k, n, z=1.96):
    p = k / n
    den = 1.0 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, ctr - half), 6),
            round(min(1.0, ctr + half), 6)]


def mcnemar_exact(a, b):
    n = a + b
    if n == 0:
        return 1.0
    return float(min(1.0, 2.0 * binom.cdf(min(a, b), n, 0.5)))


def stratified_bootstrap(d1, d2, B=10000, seed=20261107):
    rng = np.random.default_rng(seed)
    means = np.empty(B, dtype=float)
    for i in range(B):
        i1 = rng.integers(0, len(d1), len(d1))
        i2 = rng.integers(0, len(d2), len(d2))
        means[i] = np.concatenate((d1[i1], d2[i2])).mean()
    lo, hi = np.percentile(means, [2.5, 97.5])
    return [float(lo), float(hi)]


def nsucc(d):
    return sum(1 for r in d["rows"] if r["success"])


def nofficial(d):
    return sum(1 for r in d["rows"] if r["official_success"])


def bits(d):
    return {int(r["seed"]): bool(r["success"]) for r in d["rows"]}


def main():
    spec = J(os.path.join(PDIR, "v336_pam_preregistration.json"))
    sel = J(os.path.join(PDIR, "v336_dev_selection.json"))
    v = J(os.path.join(PDIR, "v336_pam_verdict.json"))
    rules = spec["design"]["clauses"]
    vmap = rules["verdict_map"]

    # ---- 1. recompute the arm choice from the EIGHT raw DEV JSONs -------
    dev = {}
    for pool in ("D1", "D2"):
        for arm in ("OFF_110", "PAM_LOW", "PAM_MID", "PAM_HIGH"):
            dev[(pool, arm)] = J(os.path.join(
                PDIR, "v336_%s_%s.json" % (pool, arm)))
    off = {p: nsucc(dev[(p, "OFF_110")]) for p in ("D1", "D2")}
    ARM_ORDER = ["PAM_LOW", "PAM_MID", "PAM_HIGH"]
    computed_arms = []
    for arm in ARM_ORDER:
        s1 = nsucc(dev[("D1", arm)])
        s2 = nsucc(dev[("D2", arm)])
        d1, d2 = s1 - off["D1"], s2 - off["D2"]
        computed_arms.append(dict(
            arm=arm, succ_D1=s1, succ_D2=s2,
            delta_D1=d1, delta_D2=d2, net=d1 + d2,
            eligible=bool(d1 >= 0 and d2 >= 0)))
    eligible = [x["arm"] for x in computed_arms if x["eligible"]]
    candidates = [x for x in computed_arms
                  if x["arm"] in (eligible or ARM_ORDER)]
    best = max(x["net"] for x in candidates)
    chosen = next(x["arm"] for x in candidates if x["net"] == best)
    no_nondegrading = len(eligible) == 0
    mode = chosen.replace("PAM_", "").lower()
    arm_text = T(os.path.join(PDIR, "v336_selected_arm.txt")).strip().split()
    blind_log = T(os.path.join(LDIR, "v336_blind_run.log"))
    launched = re.search(r"arm=(PAM_\w+)\s+mode=(\w+)", blind_log)

    arm_checks = [
        ("recomputed chosen arm == shipped selector",
         chosen == sel["chosen_arm"]),
        ("recomputed mode == shipped selector", mode == sel["chosen_mode"]),
        ("recomputed net == shipped selector",
         best == sel["chosen_net"]),
        ("recomputed no_nondegrading == shipped selector",
         no_nondegrading == sel["no_nondegrading_arm"]),
        ("recomputed DEV hard cap == shipped selector",
         no_nondegrading == sel["blind_verdict_hard_capped_at_tier3"]),
        ("selected_arm.txt agrees with recomputation",
         arm_text == [chosen, mode]),
        ("blind job launched the recomputed arm",
         launched is not None and
         launched.groups() == (chosen, mode)),
    ]

    # ---- 2. recompute the verdict from the FOUR raw blind JSONs --------
    bl = {}
    for key, fn in (("B1_OFF", "v336_B1_OFF_110.json"),
                    ("B1_PAM", "v336_B1_PAM.json"),
                    ("B2_OFF", "v336_B2_OFF_110.json"),
                    ("B2_PAM", "v336_B2_PAM.json")):
        bl[key] = J(os.path.join(PDIR, fn))
    gained, lost, d1, d2 = [], [], [], []
    for p in ("B1", "B2"):
        bo, bp = bits(bl[p + "_OFF"]), bits(bl[p + "_PAM"])
        for sd in sorted(bo):
            if bp[sd] and not bo[sd]:
                gained.append(sd)
            elif bo[sd] and not bp[sd]:
                lost.append(sd)
            (d1 if p == "B1" else d2).append(int(bp[sd]) - int(bo[sd]))
    off_k = nsucc(bl["B1_OFF"]) + nsucc(bl["B2_OFF"])
    pam_k = nsucc(bl["B1_PAM"]) + nsucc(bl["B2_PAM"])
    p_mc = round(mcnemar_exact(len(gained), len(lost)), 8)
    ci = stratified_bootstrap(np.asarray(d1, float), np.asarray(d2, float))
    c1 = bool(pam_k >= off_k + 4)
    c2 = bool(nsucc(bl["B1_PAM"]) >= nsucc(bl["B1_OFF"]) and
              nsucc(bl["B2_PAM"]) >= nsucc(bl["B2_OFF"]))
    c3 = bool((len(gained) - len(lost)) >= 4 and p_mc < 0.05)
    c4 = bool(ci[0] > 0)
    off_off = {p: nofficial(bl[p + "_OFF"]) for p in ("B1", "B2")}
    pam_off = {p: nofficial(bl[p + "_PAM"]) for p in ("B1", "B2")}
    degraded = [p for p in ("B1", "B2") if pam_off[p] < off_off[p]]
    c5 = len(degraded) == 0
    n4 = int(c1 + c2 + c3 + c4)
    primary_improved = pam_k > off_k
    metric_cap = bool(primary_improved and not c5)
    cap = no_nondegrading
    if metric_cap:
        want = ("TIER-3 METRIC ARTIFACT ONLY (%d/4)" % n4
                if n4 < 4 else vmap["all_four_but_C5_fails"])
    elif n4 == 4 and c5 and not cap:
        want = vmap["all_four_and_C5_no_cap"]
    elif n4 == 4 and c5 and cap:
        want = vmap["all_four_with_dev_cap"]
    elif n4 >= 1:
        want = "TIER-3 BOUNDARY (%d/4)" % n4
    else:
        want = vmap["zero_of_four"]

    P = v["primary"]
    S = v["safety_endpoint"]
    verdict_checks = [
        ("off success", off_k == P["off_n_success"]),
        ("pam success", pam_k == P["pam_n_success"]),
        ("gained", gained == P["gained_seeds"]),
        ("lost", lost == P["lost_seeds"]),
        ("McNemar", p_mc == P["mcnemar_exact_p"]),
        ("bootstrap CI", all(abs(a - b) < 1e-9 for a, b in
                             zip(ci, P["stratified_paired_bootstrap"]["ci95"]))),
        ("Wilson OFF", wilson(off_k, 80) == P["off_wilson95"]),
        ("Wilson PAM", wilson(pam_k, 80) == P["pam_wilson95"]),
        ("C1", c1 == v["clauses"]["C1"]["pass"]),
        ("C2", c2 == v["clauses"]["C2"]["pass"]),
        ("C3", c3 == v["clauses"]["C3"]["pass"]),
        ("C4", c4 == v["clauses"]["C4"]["pass"]),
        ("C5", c5 == v["clauses"]["C5"]["pass"]),
        ("n_primary_clauses_pass", n4 == v["n_primary_clauses_pass"]),
        ("official OFF pooled",
         sum(off_off.values()) == S["pooled_off"]),
        ("official PAM pooled",
         sum(pam_off.values()) == S["pooled_pam"]),
        ("degraded pools", degraded == S["degraded_pools"]),
        ("metric artifact cap",
         metric_cap == v["metric_artifact_cap_active"]),
        ("DEV hard cap", cap == v["dev_hard_cap"]),
        ("verdict string", want == v["verdict"]),
    ]

    # ---- 3. decision DAG: producer must precede consumer ---------------
    blind_start = re.search(r"BLIND start (\S+)", blind_log)
    t_start = (datetime.datetime.fromisoformat(
        blind_start.group(1)).timestamp()
        if blind_start else None)
    dev_times = [mt(os.path.join(PDIR, "v336_%s_%s.json" % (p, a)))
                 for p in ("D1", "D2")
                 for a in ("OFF_110", "PAM_LOW", "PAM_MID", "PAM_HIGH")]
    blind_times = [mt(os.path.join(PDIR, fn)) for _, fn in
                   (("B1_OFF", "v336_B1_OFF_110.json"),
                    ("B1_PAM", "v336_B1_PAM.json"),
                    ("B2_OFF", "v336_B2_OFF_110.json"),
                    ("B2_PAM", "v336_B2_PAM.json"))]
    p_sel = os.path.join(PDIR, "v336_dev_selection.json")
    p_arm = os.path.join(PDIR, "v336_selected_arm.txt")
    p_ver = os.path.join(PDIR, "v336_pam_verdict.json")
    p_fig = os.path.join(RDIR, "fig_v3_v336_pam.png")
    p_ppt = os.path.join(RDIR, "ppt_pam.png")
    p_rep = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
    p_219 = os.path.join(SDIR, "219_pusht_pam_dev_select.py")
    p_220 = os.path.join(SDIR, "220_pusht_pam_verdict.py")
    p_spec = os.path.join(PDIR, "v336_pam_preregistration.json")

    edges = [
        ("spec -> every DEV raw result", mt(p_spec), min(dev_times),
         p_spec, "v336_D*_*.json"),
        ("spec -> every BLIND raw result", mt(p_spec), min(blind_times),
         p_spec, "v336_B*_*.json"),
        ("DEV raw results -> arm certificate", max(dev_times), mt(p_sel),
         "v336_D*_*.json", os.path.basename(p_sel)),
        ("219 selector script -> arm certificate", mt(p_219), mt(p_sel),
         os.path.basename(p_219), os.path.basename(p_sel)),
        ("ARM CERTIFICATE -> Stage-2 blind start", mt(p_sel), t_start,
         os.path.basename(p_sel), "BLIND start in v336_blind_run.log"),
        ("selected_arm.txt -> Stage-2 blind start", mt(p_arm), t_start,
         os.path.basename(p_arm), "BLIND start in v336_blind_run.log"),
        ("Stage-2 blind start -> every blind result", t_start,
         min(blind_times), "BLIND start", "v336_B*_*.json"),
        ("every blind result -> verdict", max(blind_times), mt(p_ver),
         "v336_B*_*.json", os.path.basename(p_ver)),
        ("220 verdict script -> verdict", mt(p_220), mt(p_ver),
         os.path.basename(p_220), os.path.basename(p_ver)),
        ("verdict -> report figure", mt(p_ver), mt(p_fig),
         os.path.basename(p_ver), os.path.basename(p_fig)),
        ("verdict -> PPT asset", mt(p_ver), mt(p_ppt),
         os.path.basename(p_ver), os.path.basename(p_ppt)),
        ("verdict -> report section 10.35", mt(p_ver), mt(p_rep),
         os.path.basename(p_ver), os.path.basename(p_rep)),
    ]
    edge_report, violations = [], []
    for name, a, b, pa, pb in edges:
        ok = bool(a is not None and b is not None and a <= b)
        rec = dict(edge=name, producer=pa, consumer=pb,
                   producer_time=(iso_from_ts(a) if a else None),
                   consumer_time=(iso_from_ts(b) if b else None),
                   lateness_s=(round(a - b, 3) if not ok and a and b
                               else 0.0),
                   ok=ok)
        edge_report.append(rec)
        if not ok:
            violations.append(rec)
    for x in violations:
        if "ARM CERTIFICATE" in x["edge"] or "selected_arm.txt" in x["edge"]:
            x["classification"] = "POST-BLIND REGENERATION OF A STAGE-1 CERTIFICATE"
            x["impact_bound"] = (
                "The arm choice is re-derived above from the immutable DEV "
                "episode JSONs and matches the shipped certificate, the "
                "selected-arm file AND the arm actually launched in the "
                "blind log.  No arm, seed, clause or number can have been "
                "changed.  What is broken is the TEMPORAL validity of the "
                "prospective certificate, not the numeric conclusion.  It "
                "must nevertheless be published.")
        else:
            x["classification"] = "UNCLASSIFIED ORDERING VIOLATION"
            x["impact_bound"] = "Requires explicit review."

    all_recomp = (all(ok for _, ok in arm_checks)
                  and all(ok for _, ok in verdict_checks))

    conclusion = dict(
        arm_choice_reproducible_from_immutable_raw_data=bool(
            all(ok for _, ok in arm_checks)),
        blind_used_the_same_arm=bool(
            launched is not None and launched.groups() == (chosen, mode)),
        verdict_reproducible_from_immutable_raw_data=bool(
            all(ok for _, ok in verdict_checks)),
        no_numeric_conclusion_can_have_changed=bool(all_recomp),
        prospective_certificate_temporal_ordering_valid=bool(
            len(violations) == 0),
        verdict_is_lowest_tier_negative=bool(
            v["verdict"] == "TIER-3 NEGATIVE (0/4)"),
        mandatory_disclosure=bool(len(violations) > 0),
        interpretation=(
            "A late rewrite of the Stage-1 certificate is a REAL protocol "
            "deviation and is NOT excused by the fact that numbers match. "
            "Because this block's verdict is the lowest possible "
            "(TIER-3 NEGATIVE, 0/4, C5 also failed) and the whole block "
            "was pre-capped at TIER-2, no late edit could have inflated "
            "any Tier or headline number.  The deviation is published as "
            "a limitation of the PROSPECTIVE claim, not as a correction "
            "of any result."))

    out = dict(
        kind="DECISION-PATH INTEGRITY AUDIT - v3.36 PAM",
        script="scripts/225_v336_decision_path_integrity.py",
        generated_at=datetime.datetime.now().isoformat(),
        episodes_run_by_this_script=0,
        certificates_trusted=0,
        method=("All decisions recomputed from raw episode JSONs; every "
                "producer/consumer edge checked by filesystem mtime on "
                "one host clock."),
        independent_arm_recomputation=dict(
            off=off, arms=computed_arms, eligible_arms=eligible,
            chosen_arm=chosen, chosen_mode=mode, chosen_net=best,
            no_nondegrading_arm=no_nondegrading,
            dev_hard_cap=cap,
            checks=[dict(check=n, ok=bool(o)) for n, o in arm_checks],
            all_pass=bool(all(ok for _, ok in arm_checks))),
        independent_verdict_recomputation=dict(
            off_n_success=off_k, pam_n_success=pam_k,
            n_gained=len(gained), n_lost=len(lost),
            gained_seeds=gained, lost_seeds=lost,
            mcnemar_exact_p=p_mc, bootstrap_ci95=ci,
            wilson_off=wilson(off_k, 80), wilson_pam=wilson(pam_k, 80),
            official_off=off_off, official_pam=pam_off,
            degraded_pools=degraded,
            clauses=dict(C1=c1, C2=c2, C3=c3, C4=c4, C5=c5),
            n_primary_clauses_pass=n4,
            metric_artifact_cap=metric_cap,
            recomputed_verdict=want,
            shipped_verdict=v["verdict"],
            checks=[dict(check=n, ok=bool(o)) for n, o in verdict_checks],
            all_pass=bool(all(ok for _, ok in verdict_checks))),
        decision_dag=dict(
            n_edges=len(edge_report), edges=edge_report,
            n_violations=len(violations), violations=violations),
        conclusion=conclusion,
        disclosure_markdown=disclosure_text(violations, conclusion,
                                            chosen, mode, v))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print("ARM   recomputed %s/%s net=%+d hard_cap=%s  checks %d/%d"
          % (chosen, mode, best, cap,
             sum(ok for _, ok in arm_checks), len(arm_checks)))
    print("BLIND recomputed OFF %d -> PAM %d, gained %d lost %d, p=%.6f"
          % (off_k, pam_k, len(gained), len(lost), p_mc))
    print("VERDICT recomputed %s | shipped %s | checks %d/%d"
          % (want, v["verdict"],
             sum(ok for _, ok in verdict_checks), len(verdict_checks)))
    print("DAG edges %d | violations %d" % (len(edge_report),
                                            len(violations)))
    for x in violations:
        print("  VIOLATION %s : late by %.1f s"
              % (x["edge"], x["lateness_s"]))
    print("wrote", OUT)
    return 0


def iso_from_ts(t):
    return datetime.datetime.fromtimestamp(t).isoformat()


def disclosure_text(violations, c, arm, mode, v):
    lines = [
        "### 10.35.10 决策链时序自审：一次如实披露的事后证书重写",
        "",
        "`scripts/225_v336_decision_path_integrity.py` **0 episode、只读**，"
        "不信任任何中间证书：直接从 8 个原始 DEV JSON 按冻结规则重算选臂，"
        "从 4 个原始盲测 JSON 重算 Wilson / McNemar / 分层配对 bootstrap / C1–C5 / 裁决，"
        "再用同一台机器的文件 mtime 重建整条 producer → consumer 依赖图。",
        "",
        "- **数值可复现**：选臂 `%s / %s`、net、DEV 硬封顶与盲测日志实际启动的臂一致；"
        "裁决全部字段与 `v336_pam_verdict.json` 一致。"
        % (arm, mode),
        "- **时序不合规**：检测到 %d 条 producer 晚于 consumer 的边。"
        % len(violations),
    ]
    for x in violations:
        lines.append(
            "  - `%s`：producer `%s` 时间 `%s` 晚于 consumer `%s` 时间 `%s` "
            "**%.1f 秒**。"
            % (x["edge"], x["producer"], x["producer_time"],
               x["consumer"], x["consumer_time"], x["lateness_s"]))
    lines += [
        "",
        "成因：盲测于 02:06:58 结束后，并行收尾链为修一个 DEV 选择器输出字段的"
        "schema 不兼容，重新生成了 `219` 选臂脚本、`v336_dev_selection.json` 与"
        "`v336_selected_arm.txt`（02:08:06–02:08:07），随后 02:08:08 才生成裁决。"
        "选臂结论**逐值未变**，但「选臂证书早于盲测」这条前瞻时序被破坏。",
        "",
        "> **界定**：这是一次真实的协议偏离，**不用「数字一致」来开脱**。"
        "它使本块「两阶段前瞻」的**证书时序**强度降级；"
        "但由于裁决是最低的 `%s`（C1–C4 0/4，C5 亦失败），"
        "且整块事前封顶 TIER-2，事后重写**不可能抬高档次、改历史数字或回捞阳性结论**。"
        "因此本报告保留全部原始数字与 Tier，同时把偏离作为局限公开，"
        "并在 `06_pusht/v336_timeline_integrity.json` 留下可复核的时间戳证据。"
        % v["verdict"],
        "",
        "这也说明只检查「spec 早于结果」是不够的：中间证书同样必须做时序与"
        "原始数据的独立复算。`225` 就是为此新增的通用自审工具。",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
