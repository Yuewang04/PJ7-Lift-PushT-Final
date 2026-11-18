#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""147 - v3.27 CBE compliance audit.  ZERO episodes, read-only.

Checks the pre-registration order, frozen-runner integrity, OFF bit identity,
the four pre-frozen clauses, the honesty boundary, confirmation-set immutability,
documentation coverage and figure specs.  Produces 06_pusht/v327_audit.json.
"""
import os
import json
import glob
import datetime
import hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
ARMS = ["OFF", "N2_24", "N2_36", "N2_ALL"]
POOLS = ["CAL", "GEN"]


def J(name, base=PDIR):
    with open(os.path.join(base, name), encoding="utf-8") as f:
        return json.load(f)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def main():
    checks = []

    def ck(name, ok, detail=""):
        checks.append(dict(name=name, passed=bool(ok), detail=str(detail)))

    spec = J("v327_probe_spec.json")
    v = J("v327_cbe_verdict.json")
    h = J("v321_holdout7_formal.json")

    # 1-3 pre-registration integrity
    ck("spec exists and declares zero prior probe results",
       spec.get("prior_v327_probe_results") == 0,
       spec.get("prior_v327_probe_results"))
    spec_m = os.path.getmtime(os.path.join(PDIR, "v327_probe_spec.json"))
    probes = sorted(glob.glob(os.path.join(
        PDIR, "v327_probe_%s_*.json" % POOLS[0])) +
        glob.glob(os.path.join(
            PDIR, "v327_probe_%s_*.json" % POOLS[1])))
    earliest = min(os.path.getmtime(p) for p in probes)
    ck("spec mtime strictly before every probe",
       spec_m < earliest,
       "spec=%s earliest=%s" % (
           datetime.datetime.fromtimestamp(spec_m).isoformat(),
           datetime.datetime.fromtimestamp(earliest).isoformat()))
    ck("verdict independently confirms prereg order",
       v.get("preregistration_order_verified") is True)

    # 4 frozen runner unchanged
    cur = sha256(os.path.join(SDIR, "110_pusht_lbx.py"))
    ck("frozen runner 110 byte-identical to spec hash",
       cur == spec["runner"]["sha256"], cur[:16])

    # 5-6 all eight probes complete
    ck("all 8 probe JSONs present", len(probes) == 8, len(probes))
    all40 = all(J(os.path.basename(p))["n"] == 40 for p in probes)
    ck("every probe has exactly 40 seeds", all40)

    # 7 OFF bit identity
    ck("OFF arm CAL bit-identical to frozen LBX",
       v["off_arm_bit_identity"]["CAL"]["bit_identical"])
    ck("OFF arm GEN bit-identical to frozen LBX",
       v["off_arm_bit_identity"]["GEN"]["bit_identical"])

    # 8 verdict is zero-episode
    ck("verdict executed zero episodes", v.get("episode_count") == 0)

    # 9 four clauses frozen in advance and all fail (=> negative)
    cl = spec["acceptance_rule"]["clauses"]
    ck("four acceptance clauses frozen in the spec", len(cl) == 4, len(cl))
    all_fail = all(not v["contrasts"][a]["all_four"] for a in
                   ("N2_24", "N2_36", "N2_ALL"))
    ck("no candidate satisfies all four clauses", all_fail)
    ck("verdict is TIER-3 NEGATIVE with no promising arm",
       v["promising_arms"] == [] and "TIER-3 NEGATIVE" in v["verdict"])

    # 10 boundary
    bd = v["boundary"]
    for key, want in [
            ("tier1_unchanged", True),
            ("seventh_block_not_consumed_or_reopened", True),
            ("no_new_confirmation_block", True),
            ("success_rule_changed", False),
            ("historical_results_not_modified", True),
            ("promising_is_not_confirmatory", True),
            ("pooled_statistics_are_descriptive_only", True)]:
        ck("boundary %s" % key, bd.get(key) is want, bd.get(key))

    # 11 confirmation result untouched
    cond = h["conditions"]
    ck("holdout-7 LBX still 17/20",
       cond["LBX_FROZEN"]["n_success"] == 17)
    ck("holdout-7 OCVC still 7/20",
       cond["OCVC_10_DRBH"]["n_success"] == 7)
    ck("holdout-7 teacher bound still 18/20",
       cond["LBX_TEACHER"]["n_success"] == 18)

    # 12 documentation coverage
    def has(path, needle):
        with open(path, encoding="utf-8") as f:
            return needle in f.read()
    ck("report has section 10.26",
       has(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"),
           "## 10.26 v3.27 CBE"))
    ck("report has final-verdict figure note",
       has(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"),
           "一图速览最终结论"))
    ck("FINAL_STATUS has v3.27 section",
       has(os.path.join(RDIR, "FINAL_STATUS_v321.md"),
           "## 5. v3.27 CBE"))
    ck("README_v3 has v3.27 note",
       has(os.path.join(RDIR, "README_v3.md"), "v3.27 新增"))

    # 13 figure specs
    from PIL import Image
    ims = {}
    for fn in ("fig_v3_v327_cbe.png", "ppt_cbe.png",
               "fig_v3_final_verdict.png", "ppt_final_verdict.png"):
        p = os.path.join(RDIR, fn)
        ims[fn] = Image.open(p).size if os.path.exists(p) else None
    ck("all four v3.27 figures exist",
       all(x is not None for x in ims.values()), ims)
    ck("both PPT assets are 2520x1245",
       ims.get("ppt_cbe.png") == (2520, 1245) and
       ims.get("ppt_final_verdict.png") == (2520, 1245))
    ck("both report figures exceed 4000 px width (300 DPI)",
       (ims.get("fig_v3_v327_cbe.png") or (0, 0))[0] > 4000 and
       (ims.get("fig_v3_final_verdict.png") or (0, 0))[0] > 4000)

    n = len(checks)
    npass = sum(c["passed"] for c in checks)
    out = dict(version="v3.27", script="scripts/147_v327_audit.py",
               kind="ZERO-EPISODE READ-ONLY COMPLIANCE AUDIT",
               episode_count=0,
               created_at=datetime.datetime.now().isoformat(),
               n_checks=n, n_pass=npass,
               all_pass=(npass == n), checks=checks,
               spec_sha256=sha256(os.path.join(
                   PDIR, "v327_probe_spec.json")),
               boundary_note=("This audit covers v3.27 only.  The additive "
                              "course-wide audit is 118_final_audit.py "
                              "(166/166) and is unchanged."))
    path = os.path.join(PDIR, "v327_audit.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("V327 AUDIT", npass, "/", n, "pass")
    for c in checks:
        if not c["passed"]:
            print("  FAIL", c["name"], c["detail"])
    assert npass == n, "v3.27 audit FAILED"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
