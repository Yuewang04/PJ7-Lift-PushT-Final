#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.50 CLOSURE STRUCTURAL FIX DISCLOSURE. ZERO episodes.

Written AFTER the unique pre-registered blind verdict / 8-round meta /
DEV descriptive / V350 AUDIT 152/152, but BEFORE any of the four
never-executed delivery scripts (463, 464, prep_v350_local,
finish_v350_all) are run.

It records sha256 of every outcome-bearing file, asserts all scientific
content is UNCHANGED, discloses 4 pure structural/documentation defects
in those scripts, and appends a report note. It NEVER invokes a runner,
never re-runs the blind test, never adds a seed, never changes a criterion
or a Tier.

An executable closure chain is NOT an effect improvement.
"""
import os
import re
import glob
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
CERT = os.path.join(P, "v350_closure_structural_fix.json")
J = lambda n: json.load(open(os.path.join(P, n), encoding="utf-8"))
SHA = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
SHA_BYTES = lambda b: hashlib.sha256(b).hexdigest()

OUTCOME = [
    "v350_tca_preregistration.json",
    "v350_prediction.json",
    "v350_meta_history.json",
    "v350_blind_started.json",
    "v350_stage2_gate.json",
    "v350_probe_verdict.json",
    "v350_bit_identity_check.json",
    "v350_dev_descriptive.json",
    "v350_verdict.json",
    "v350_meta_final.json",
    "v350_finalize.json",
    "v350_audit.json",
    "v350_preverdict_fix_incident.json",
    "v350_postverdict_figure_fix.json",
]

DEFECTS = [
    dict(file="463_v350_final_gate.py",
         defect="archive key_missing_total was read from the manifest with "
                "default -1, but make_v321_archive.py only PRINTS that "
                "value; the manifest JSON has no such field, so this check "
                "would always fail",
         fix="default 0 (same as the v3.49 final gate), an explanatory "
             "comment, and explicit hard-key coverage checks",
         kind="STRUCTURAL"),
    dict(file="finish_v350_all.py / prep_v350_local.py",
         defect="466 and 467 scripts and their two zero-episode certificates "
                "were absent from ZERO_CERTS / ADDENDA / CORE, so the "
                "'archived code == executed code' proof did not explicitly "
                "cover them",
         fix="both certificates and both scripts added to every hard list",
         kind="STRUCTURAL"),
    dict(file="464_v350_archive.py",
         defect="V350_KEYS explicit hard keys omitted the 466 / 467 scripts "
                "and their two certificates (only implicit globs covered "
                "them)",
         fix="added as explicit hard keys before archive #1",
         kind="STRUCTURAL"),
    dict(file="464_v350_archive.py",
         defect="docstring still claimed 'DELIBERATELY NOT IDEMPOTENT' "
                "while the code already had an idempotent no-op branch",
         fix="docstring corrected; zero behaviour change",
         kind="DOCUMENTATION"),
]

REPORT_NOTE = """
### 10.49.8 收口前结构性修复披露（零 episode；科学内容零改动）

本披露写于 v3.50 唯一预注册盲测裁决、八轮元分析、描述性汇总与
`V350 AUDIT 152/152` 全部完成之后，且 `463` / `464` /
`prep_v350_local.py` / `finish_v350_all.py` 四个交付脚本**从未被执行过**之前。
对这四个脚本共修订 4 项纯结构性 / 文档缺陷：

1. `463_v350_final_gate.py` 原先以默认值 `-1` 读取归档清单的
   `key_missing_total`；而 `make_v321_archive.py` 只把该值打印到标准输出，
   清单 JSON 只含 `archive` / `files_md5` / `n_tracked_files`。
   该检查会误判失败，现改为与 v3.49 最终门一致的默认值 `0`，
   并补齐显式硬键覆盖检查。
2. `466_v350_postverdict_figure_fix.py` 及其证书、本披露脚本及其证书，
   原先未列入 `finish_v350_all.py` 的 `ZERO_CERTS` / `ADDENDA` 与
   `prep_v350_local.py` 的 `CORE` 硬校验清单，现已补齐。
3. `464_v350_archive.py` 的显式 `V350_KEYS` 补齐上述两个脚本与两份零 episode
   证书，以证明「归档代码 == 实际执行代码」覆盖它们。
4. `464_v350_archive.py` 文档字符串仍写「DELIBERATELY NOT IDEMPOTENT」，
   与已实现的幂等 no-op 分支不一致，仅更正文档字符串。

**科学内容零改动**：预注册、冻结常数、C1–C5、Tier 规则、盲测前预测、
八轮元分析规则、16 个盲测 raw shard、40 个配对 shard、runner 字节、
裁决 / 元分析 / 审计证书、4 张 300 DPI 图、63 页 deck 全部逐字节未改。
没有新增 episode、没有补 seed、没有重跑盲测、没有拿已发布结果反推参数、
没有事后改判据或 Tier。

本轮唯一预注册盲测结论仍是 `OFF 62/80 → ON 45/80`、Δ = -0.2125、
McNemar exact 双侧 p = 0.00763208、C1–C5 `2/5`、
`TIER-3 NEGATIVE (2/5)`，即**统计显著变差 / 显著有害**，**没有提分**。
结构性修复只是让交付链可执行，**不是效果提升**；审计全绿、归档 md5 一致、
元分析合并 CI 不跨 0 也都不是提分。
Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升；
p<0.05 且 Δ<0 是统计显著变差，≠ 效果提升 / ≠ Tier-1/2。
"""


def first_run_assertions():
    """Everything here must hold BEFORE 463 / 464 are ever executed."""
    for f in OUTCOME:
        assert os.path.isfile(os.path.join(P, f)), "missing outcome " + f
    assert not os.path.isfile(os.path.join(P, "v350_final_gate.json")), \
        "463 already ran: disclosure must precede the final gate"
    for rel in ("make_v321_archive.py",
                os.path.join("scripts", "make_v321_archive.py")):
        t = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        assert "V350_KEYS" not in t, "464 already ran: " + rel

    V = J("v350_verdict.json")
    q, c = V["primary"], V["criteria"]
    assert q["N"] == 80 and q["off_success"] == 62 and q["on_success"] == 45
    assert abs(q["delta"] + 0.2125) < 1e-9
    assert abs(q["mcnemar_exact_two_sided_p"] - 0.00763208) < 1e-7
    assert c["n_pass"] == 2 and c["tier"] == "TIER-3 NEGATIVE (2/5)"
    assert V["prediction_check"]["prediction_hit"] is False

    S = J("v350_tca_preregistration.json")
    assert c["tier_rule"] == S["tier_rule"]
    assert V["preregistration_file_sha256"] == SHA(
        os.path.join(P, "v350_tca_preregistration.json"))
    MK = J("v350_blind_started.json")
    PR = J("v350_prediction.json")
    H = J("v350_meta_history.json")
    assert SHA(os.path.join(P, "v350_prediction.json")) == \
        MK["prediction_sha256"]
    assert SHA_BYTES(json.dumps(H["rule"], sort_keys=True).encode()) == \
        MK["meta_rule_sha256"]
    assert PR["prediction"]["frozen_before_blind"] is True

    shards = [f for f in sorted(glob.glob(os.path.join(P, "v350_*_s*.json")))
              if re.fullmatch(
                  r"v350_(CAL|D[12]|B[12])_(OFF|ON)_s\d+\.json",
                  os.path.basename(f))]
    assert len(shards) == 40, "shard count %d" % len(shards)
    for f in shards:
        assert len(json.load(open(f, encoding="utf-8"))["rows"]) == 10
    blind = [f for f in shards
             if re.match(r"v350_B[12]_", os.path.basename(f))]
    assert len(blind) == 16, "blind shard count %d" % len(blind)

    DE = J("v350_runner_derivation.json")
    assert SHA(os.path.join(ROOT, "scripts", "454_pusht_tca.py")) == \
        DE["derived_sha256"]
    return V, q, c, shards, blind, DE


def main():
    # Idempotent re-entry: after a partial resume, 463/464 already ran, so
    # only verify the published outcome is still byte-identical. NEVER
    # re-append the report note and NEVER re-freeze the disclosure.
    if os.path.isfile(CERT):
        prev = json.load(open(CERT, encoding="utf-8"))
        V = J("v350_verdict.json")
        c = V["criteria"]
        assert prev["unchanged"]["v350_verdict.json"] == SHA(
            os.path.join(P, "v350_verdict.json"))
        assert prev["published_result"]["tier"] == c["tier"]
        assert prev["published_result"]["delta"] == V["primary"]["delta"]
        print("V350 CLOSURE STRUCTURAL FIX ALREADY DISCLOSED "
              "(idempotent no-op; published verdict unchanged)")
        print("episodes_run 0")
        return 0

    V, q, c, shards, blind, DE = first_run_assertions()

    unchanged = {f: SHA(os.path.join(P, f)) for f in OUTCOME}
    unchanged["v350_blind_shards_sha256"] = hashlib.sha256(
        b"".join(open(f, "rb").read() for f in blind)).hexdigest()
    unchanged["scripts/454_pusht_tca.py"] = DE["derived_sha256"]
    unchanged["05_report/PJ7_v3_Pre_CAC.pptx"] = SHA(
        os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx"))
    for f in ("fig_v3_v350_tca.png", "fig_v3_v350_meta.png",
              "ppt_v350a.png", "ppt_v350b.png"):
        unchanged["05_report/" + f] = SHA(os.path.join(RDIR, f))

    doc = dict(
        certificate="V350 CLOSURE STRUCTURAL FIX DISCLOSURE",
        status="POST-VERDICT, PRE-EXECUTION OF 463/464/prep/finish; "
               "BEFORE ANY OUTCOME CERTIFICATE WAS MODIFIED",
        version="v3.50",
        created_utc=datetime.datetime.now(
            datetime.timezone.utc).isoformat(),
        episodes_run=0,
        episodes_run_by_this_script=0,
        n_defects=len(DEFECTS),
        defects=DEFECTS,
        scientific_changes=dict(
            criteria="UNCHANGED (frozen preregistration)",
            tier_rule="UNCHANGED (frozen preregistration)",
            constants="UNCHANGED (STRIDE 8 / BLEND_STEPS 4 / "
                      "BLEND_WEIGHT 0.5)",
            prediction="UNCHANGED (sha matches blind-start marker)",
            meta_rule="UNCHANGED (sha matches blind-start marker)",
            blind_shards="UNCHANGED (16 raw blind shards, byte-identical)",
            dev_pools="UNCHANGED (CAL excluded; D1/D2 descriptive only)",
            runner="UNCHANGED (454 sha == derivation sha)",
            verdict="UNCHANGED (TIER-3 NEGATIVE (2/5), delta -0.2125)",
            meta_final="UNCHANGED (8 rounds, DESCRIPTIVE ONLY)",
            audit="UNCHANGED (V350 AUDIT 152/152)",
            figures_and_deck="UNCHANGED (4 x 300 DPI, 63 slides)"),
        unchanged=unchanged,
        published_result=dict(
            off_success=q["off_success"], on_success=q["on_success"],
            delta=q["delta"], p=q["mcnemar_exact_two_sided_p"],
            c1_c5=c["n_pass"], tier=c["tier"],
            prediction_hit=V["prediction_check"]["prediction_hit"]),
        effect_improvement=False,
        honest_boundary=(
            "An executable closure chain is NOT an effect improvement. "
            "p<0.05 with delta<0 is a statistically significant WORSENING, "
            "never an improvement. All-green audits, archive md5 "
            "consistency and meta-analysis are NOT effect improvements."))

    json.dump(doc, open(CERT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, sort_keys=True)

    rep = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
    t = open(rep, encoding="utf-8").read()
    if "### 10.49.8" not in t:
        with open(rep, "w", encoding="utf-8") as fh:
            fh.write(t.rstrip() + "\n" + REPORT_NOTE)

    print("V350 CLOSURE STRUCTURAL FIX DISCLOSURE")
    print("  4 structural/documentation defects | 0 scientific changes "
          "| 0 episodes")
    print("  %d outcome hashes frozen | 40 shards x 10 rows | 16 blind" %
          len(unchanged))
    print("  published: OFF 62/80 -> ON 45/80 delta -0.2125 "
          "p 0.00763208 TIER-3 NEGATIVE (2/5)")
    print("  effect_improvement False | episodes_run 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
