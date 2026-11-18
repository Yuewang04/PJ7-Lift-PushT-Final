#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""420 - v3.48 INDEPENDENT AUDIT CORRECTION disclosure.  ZERO episodes.

415 rev0 returned ``V348 AUDIT 104/105 all_pass False`` with one failure:
    "no spin phrases as conclusions: report"

419 (read-only fact check) established that this is a DETECTOR bug, NOT a
narrative spin:

  * The authoritative report contains exactly THREE SPIN hits, all on one
    line (byte offset 231011..), which is a v3.46-era COMPLIANCE STATEMENT
    that explicitly BANS those very phrases:
        ... 「净收益」「有效」「正向裁决」「结果为正向」
            「在全新 seed 上有净收益」「不是又一个 TIER-3 负面结果」
            等粉饰措辞一律不使用；Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升
  * FINAL_STATUS_v321.md and README_v3.md have ZERO SPIN hits.
  * rev0 has_spin() looked only 14 characters to the LEFT for a negation;
    it did not recognise (a) quoted banned-wording inventories, nor (b) a
    negation placed AFTER the list ("一律不使用").

FIX (applied to the AUDIT SCRIPT, never to the science):

  * This script archives the rev0 failing certificate VERBATIM as
    06_pusht/v348_audit_rev0.json, then writes
    06_pusht/v348_audit_correction.json BEFORE the corrected 415 is run.
  * 415's has_spin() now classifies at the COMPLIANCE-LINE level and
    exempts ONLY a line that simultaneously declares 合规声明,
    等粉饰措辞一律不使用 and the honest Δ boundary.  A per-hit test is
    unreliable because 有净收益 is a substring of the longer quoted phrase
    在全新 seed 上有净收益.  Every other line remains a HARD FAILURE.
  * The first run of this script ABORTED at that per-hit assertion, after
    writing the verbatim rev0 archive but BEFORE writing the correction
    certificate.  ZERO episodes.  Resume reuses the byte-identical archive
    and discloses the abort below.
  * 415 ADDS THREE STRICTER CHECKS (a tightening, not a relaxation): the
    v3.48-authored sections (report §10.47, status §25, README v3.48 entry)
    must contain NO spin phrase AT ALL, not even inside a negation.
  * 415's CORES list additionally requires the two new certificates.

NO scientific anchor changed: verdict, Tier, C1-C5, Delta, McNemar p, 95%
CI, pre-registration sha, seed pools, the single blind block, meta rule,
mechanism activation, prediction-hit=False, and the honest boundaries
(Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升; p<0.05 且 Δ<0 = 显著变差) are
all untouched.  No blind seed added, no rerun, no post-hoc criterion.

episodes_run = 0.
"""
import io
import os
import re
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
REPDIR = os.path.join(ROOT, "05_report")
AUDIT = os.path.join(PDIR, "v348_audit.json")
REV0 = os.path.join(PDIR, "v348_audit_rev0.json")
OUT = os.path.join(PDIR, "v348_audit_correction.json")

SPIN = ["结果为正向", "有净收益", "有效提升", "成功提分",
        "实现提分", "显著提分", "净收益只说明", "在全新 seed 上有净收益"]
NEG = ("≠", "不等于", "不是", "没有", "不代表", "不写成", "非")
BOUND = "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升"


def main():
    assert os.path.isfile(AUDIT), "rev0 audit certificate missing"
    assert not os.path.isfile(OUT), "correction certificate already written"

    raw = open(AUDIT, "rb").read()
    d = json.loads(raw.decode("utf-8"))
    failed = [c["check"] for c in d["checks"] if not c["passed"]]
    assert d["all_pass"] is False, "rev0 must be the failing certificate"
    assert failed == ["no spin phrases as conclusions: report"], failed
    assert d["n_pass"] == 104 and d["n_checks"] == 105, "unexpected rev0 shape"
    assert d["episodes_run"] == 0, "rev0 must be zero episode"

    # ---- VERBATIM archive of the rev0 certificate (RESUME) ------------
    # The first (aborted) run already wrote REV0 byte-for-byte before it
    # failed at the per-hit quoted-inventory assertion.  Reuse it ONLY if
    # byte-identical; the abort is disclosed in the certificate below.
    first_run_aborted = os.path.isfile(REV0)
    if first_run_aborted:
        assert open(REV0, "rb").read() == raw, "rev0 archive diverges"
    else:
        with open(REV0, "wb") as f:
            f.write(raw)
    rev0_sha = hashlib.sha256(raw).hexdigest()
    assert hashlib.sha256(open(REV0, "rb").read()).hexdigest() == rev0_sha

    # ---- reproduce the exact detector hit on authoritative documents ---
    rep = io.open(os.path.join(REPDIR, "PJ7_FINAL_REPORT_v321.md"),
                  encoding="utf-8").read()
    sta = io.open(os.path.join(REPDIR, "FINAL_STATUS_v321.md"),
                  encoding="utf-8").read()
    rdm = io.open(os.path.join(REPDIR, "README_v3.md"),
                  encoding="utf-8").read()

    def hits(t):
        out = []
        for s in SPIN:
            for m in re.finditer(re.escape(s), t):
                out.append(dict(
                    phrase=s, offset=m.start(),
                    left14=t[max(0, m.start() - 14):m.start()],
                    before60=t[max(0, m.start() - 60):m.start()],
                    after60=t[m.end():m.end() + 60],
                    quoted_inventory=(
                        "「" in t[max(0, m.start() - 2):m.start()] or
                        "「" in t[max(0, m.start() - 1):m.start()]),
                ))
        return out

    hr, hs, hd = hits(rep), hits(sta), hits(rdm)
    assert len(hr) == 3 and hs == [] and hd == [], "fact check drifted"
    assert all("一律不使用" in h["after60"] or
               "等粉饰措辞" in h["after60"] for h in hr), \
        "banned-wording negation missing"
    # CLASSIFY AT LINE LEVEL.  有净收益 is a SUBSTRING of the longer quoted
    # phrase 在全新 seed 上有净收益, so a per-hit "quoted" flag is False for
    # that hit even though it is inside the same quoted inventory.
    ls = rep.rfind("\n", 0, hr[0]["offset"]) + 1
    le = rep.find("\n", hr[0]["offset"])
    le = len(rep) if le < 0 else le
    compliance_line = rep[ls:le]
    assert all(ls <= h["offset"] < le for h in hr), \
        "hits are not on one compliance line"
    assert "合规声明" in compliance_line and \
        "等粉饰措辞一律不使用" in compliance_line and \
        BOUND in compliance_line, "not the banned-wording compliance line"

    # v3.48-authored sections must be completely free of spin phrases
    sec_rep = rep[rep.find("## 10.47 v3.48"):]
    sec_sta = sta[sta.find("## 25. v3.48"):]
    i = rdm.find("- v3.48 新增")
    sec_rdm = rdm[i:] if i >= 0 else ""
    assert sec_rep and sec_sta and sec_rdm, "v3.48 sections missing"
    for nm, t in (("report §10.47", sec_rep), ("status §25", sec_sta),
                  ("README v3.48 entry", sec_rdm)):
        assert not any(s in t for s in SPIN), nm + " contains spin"

    doc = dict(
        certificate="v3.48 independent audit correction disclosure",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0,
        episodes_run_by_this_script=0,
        rev0=dict(
            certificate="06_pusht/v348_audit.json (archived verbatim as "
                        "06_pusht/v348_audit_rev0.json)",
            n_pass=d["n_pass"], n_checks=d["n_checks"],
            all_pass=d["all_pass"], failed_checks=failed,
            sha256=rev0_sha, bytes=len(raw)),
        fact_check=dict(
            tool="scripts/419_v348_spin_diagnosis.py (read-only, "
                 "writes no certificate)",
            report_hits=hr,
            status_hits=hs,
            readme_hits=hd,
            compliance_line=compliance_line,
            substring_note="有净收益 is a substring of the longer quoted "
                           "phrase 在全新 seed 上有净收益; a per-hit "
                           "quoted flag is therefore False for that hit "
                           "and classification must be done per LINE",
            classification="ONE v3.46-era BANNED-WORDING COMPLIANCE LINE, "
                           "explicitly negated (等粉饰措辞一律不使用) and "
                           "carrying the honest Δ boundary; NOT a positive "
                           "assertion and NOT narrative spin",
            detector_defect="rev0 has_spin() inspected only 14 characters "
                            "to the LEFT for a negation; it did not "
                            "recognise a quoted inventory whose negation "
                            "is placed AFTER the list (一律不使用), nor "
                            "substring hits inside a longer quoted phrase"),
        fix=dict(
            file="scripts/415_v348_audit.py",
            change="has_spin() now classifies per LINE and exempts ONLY a "
                   "line that simultaneously declares 合规声明, "
                   "等粉饰措辞一律不使用 and the honest Δ boundary; "
                   "all other lines stay a hard failure",
            tightening="THREE NEW STRICTER CHECKS: report §10.47, status "
                       "§25 and the README v3.48 entry must contain NO "
                       "spin phrase at all, even inside a negation",
            cores="rev0 and correction certificates added to CORES",
            relaxation=False,
            red_lines_unchanged=[
                BOUND,
                "p<0.05 且 Δ<0 = 统计显著变差（显著有害），不是提分",
                "C2 通过 ≠ 有效 ≠ 提分",
                "预测错了如实发布，不能改 Tier",
                "审计全绿 / 归档 md5 一致 ≠ 效果提升",
            ]),
        scientific_anchors_unchanged=dict(
            verdict="TIER-3 NEGATIVE (2/5)",
            delta=-0.1500,
            mcnemar_exact_two_sided_p=0.04277395,
            delta_ci_95=[-0.264491, -0.004531],
            n_blind_pairs=80,
            n_blind_tests=1,
            preregistration_content_self_sha256="de76266a6c5e7e664aa696"
                                                "29210fdae6bd378d0f436bd"
                                                "3e2d52f337fcd593a32",
            prediction_hit=False,
            no_seed_top_up=True,
            no_blind_rerun=True,
            no_post_hoc_criterion=True,
            frozen_certificates_edited=False,
            verdict_certificate_edited=False,
            documents_edited=False,
        ),
        registration_disclosure=dict(
            first_run_aborted=first_run_aborted,
            abort_point="assert all(h['quoted_inventory'] for h in hr)",
            abort_cause="per-hit quoted flag is unreliable for the "
                        "substring hit 有净收益",
            abort_wrote=["06_pusht/v348_audit_rev0.json (verbatim)"],
            abort_did_not_write=["06_pusht/v348_audit_correction.json"],
            abort_episodes=0,
            abort_changed_no_scientific_anchor=True,
            resume_mode=True,
            resume_assertion="existing rev0 archive is byte-identical to "
                             "06_pusht/v348_audit.json",
        ),
        compliance=dict(
            disclosure_written_before_corrected_audit_ran=True,
            rev0_archived_verbatim=True,
            no_effect_episode_executed=True,
            audit_all_green_is_not_an_effect_improvement=True),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("V348 AUDIT CORRECTION DISCLOSED")
    print("  rev0 %d/%d all_pass %s -> archived %s sha %s"
          % (d["n_pass"], d["n_checks"], d["all_pass"],
             os.path.basename(REV0), rev0_sha[:16]))
    print("  failed:", failed)
    print("  report hits", len(hr), "status hits", len(hs),
          "readme hits", len(hd))
    print("  classification: ONE banned-wording COMPLIANCE LINE "
          "(detector bug)")
    print("  first run aborted:", first_run_aborted,
          "| resume reused byte-identical rev0 archive")
    print("  v3.48 sections spin-free: True | tightening: +3 checks")
    print("  scientific anchors unchanged | episodes_run 0")


if __name__ == "__main__":
    main()
