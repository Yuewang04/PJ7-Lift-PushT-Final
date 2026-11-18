#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""739 - v3.57 ZERO-EPISODE archive + packed verification.

Builds v357_evidence.tgz (scientific evidence) and v357_closure.tgz
(full delivery snapshot), writes a member manifest, then RE-OPENS both
archives and verifies every member byte-for-byte, including the
"archived code == actually executed code" invariant.
"""
import os
import json
import glob
import shutil
import hashlib
import tarfile
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "results")
SDIR = os.path.join(ROOT, "scripts")
V357 = os.path.join(RDIR, "v357")
EV = os.path.join(V357, "v357_evidence.tgz")
CL = os.path.join(V357, "v357_closure.tgz")
MAN = os.path.join(V357, "v357_closure_manifest.json")
OUT = os.path.join(V357, "v357_packed_verify.json")

CHECKS = []


def ck(name, cond, detail=""):
    CHECKS.append({"name": name, "pass": bool(cond),
                   "detail": str(detail)[:300]})
    return bool(cond)


def sha_b(b):
    return hashlib.sha256(b).hexdigest()


def sha(p):
    return sha_b(open(p, "rb").read())


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


gate = J(os.path.join(V357, "v357_final_gate.json"))
ck("final gate ALL PASS", gate["ALL_PASS"],
   "%d/%d" % (gate["n_ok"], gate["n_gates"]))
ck("final gate 0 policy episodes", gate["policy_episodes_run"] == 0)
ck("final gate blind test not opened", gate["blind_test_opened"] is False)

# stage-1 plan also lives in scripts/ for archival parity with earlier rounds
plan_src = os.path.join(ROOT, "_work", "v357", "src",
                        "v357_stage1_plan.md")
plan_dst = os.path.join(SDIR, "v357_stage1_plan.md")
if os.path.isfile(plan_src) and not os.path.isfile(plan_dst):
    shutil.copy2(plan_src, plan_dst)

# ---- member inventory -----------------------------------------------------
EVIDENCE = [
    os.path.join(PDIR, "v357_scope_preregistration.json"),
    os.path.join(PDIR, "v357_orthogonality.json"),
    os.path.join(PDIR, "v357_idm_dataset.json"),
    os.path.join(PDIR, "v357_idm_dataset.npz"),
    os.path.join(PDIR, "v357_premise_measurement.json"),
    os.path.join(PDIR, "v357_negative_release.json"),
]
EVIDENCE += sorted(glob.glob(os.path.join(V357, "*.json")))
EVIDENCE += [os.path.join(V357, "V357_轮次报告.md")]
EVIDENCE += [os.path.join(RDIR, "V357_ACID_TRANSFER_NEGATIVE_DIAGNOSIS.md")]
EVIDENCE += sorted(glob.glob(os.path.join(RDIR, "fig_v3_v357_*.png")))
EVIDENCE += sorted(glob.glob(os.path.join(RDIR, "ppt_v357_*.png")))
EVIDENCE += sorted(glob.glob(os.path.join(SDIR, "7??_v357_*.py")))
EVIDENCE += [plan_dst]
EVIDENCE = [p for p in EVIDENCE if os.path.isfile(p)
            and os.path.basename(p) not in
            ("v357_closure_manifest.json", "v357_packed_verify.json")]
EVIDENCE = sorted(set(EVIDENCE))

CLOSURE = EVIDENCE + [
    os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"),
    os.path.join(RDIR, "FINAL_STATUS_v321.md"),
    os.path.join(RDIR, "README_v3.md"),
    os.path.join(RDIR, "PJ7_v3_Pre_CAC_v357_79p.pptx"),
]
CLOSURE = sorted(set(p for p in CLOSURE if os.path.isfile(p)))

scripts = [p for p in EVIDENCE if p.endswith(".py")]
figs = [p for p in EVIDENCE if p.endswith(".png")]
ck("10 v357 scripts archived", len(scripts) == 10, len(scripts))
ck("6 v357 figures in evidence", len(figs) == 6, len(figs))
ck("evidence members", len(EVIDENCE) >= 24, len(EVIDENCE))
ck("closure members", len(CLOSURE) >= 28, len(CLOSURE))
ck("stage1 plan archived", plan_dst in EVIDENCE)
ck("diagnosis archived",
   os.path.join(RDIR, "V357_ACID_TRANSFER_NEGATIVE_DIAGNOSIS.md") in EVIDENCE)


def build(path, members):
    with tarfile.open(path, "w:gz") as t:
        for p in members:
            t.add(p, arcname=rel(p), recursive=False)


build(EV, EVIDENCE)
build(CL, CLOSURE)

manifest = {
    "certificate": "V357 CLOSURE MANIFEST",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "scope_rule_sha256": J(os.path.join(
        PDIR, "v357_scope_preregistration.json"))["rule_sha256"],
    "evidence_tgz": "results/v357/v357_evidence.tgz",
    "evidence_tgz_md5": md5(EV),
    "evidence_tgz_sha256": sha(EV),
    "closure_tgz": "results/v357/v357_closure.tgz",
    "closure_tgz_md5": md5(CL),
    "closure_tgz_sha256": sha(CL),
    "members": [{"path": rel(p), "bytes": os.path.getsize(p),
                 "sha256": sha(p)} for p in CLOSURE],
    "evidence_members": [rel(p) for p in EVIDENCE],
    "episodes_run_by_this_script": 0,
    "policy_episodes_run": 0,
}
with open(MAN, "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=1, sort_keys=True)

# ---- RE-OPEN both archives and verify every member -----------------------
ck("manifest evidence md5", md5(EV) == manifest["evidence_tgz_md5"])
ck("manifest closure md5", md5(CL) == manifest["closure_tgz_md5"])
ck("manifest evidence sha256", sha(EV) == manifest["evidence_tgz_sha256"])
ck("manifest closure sha256", sha(CL) == manifest["closure_tgz_sha256"])

with tarfile.open(EV, "r:gz") as t:
    ev_names = set(t.getnames())
    ck("evidence member set exact",
       ev_names == set(rel(p) for p in EVIDENCE),
       "%d members" % len(ev_names))
    for p in EVIDENCE:
        arc = rel(p)
        ck("evidence byte equality " + os.path.basename(p),
           arc in t.getnames()
           and t.extractfile(arc).read() == open(p, "rb").read())

with tarfile.open(CL, "r:gz") as t:
    cl_names = set(t.getnames())
    ck("closure member set exact",
       cl_names == set(rel(p) for p in CLOSURE),
       "%d members" % len(cl_names))
    for p in CLOSURE:
        arc = rel(p)
        ck("closure byte equality " + os.path.basename(p),
           arc in t.getnames()
           and t.extractfile(arc).read() == open(p, "rb").read())
    archived_eq_executed = all(
        rel(p) in t.getnames()
        and t.extractfile(rel(p)).read() == open(p, "rb").read()
        for p in scripts)
    for p in scripts:
        ck("archived code equals executed " + os.path.basename(p),
           rel(p) in t.getnames()
           and t.extractfile(rel(p)).read() == open(p, "rb").read())

ck("archived_code_equals_executed_code", archived_eq_executed,
   "%d scripts" % len(scripts))

# ---- historical archives unchanged ---------------------------------------
hist = []
for pvf in sorted(glob.glob(os.path.join(RDIR, "v35*",
                                        "*_packed_verify.json"))):
    d = J(pvf)
    folder = os.path.dirname(pvf)
    for key, prefix in [("closure_tgz_md5", "closure"),
                        ("evidence_tgz_md5", "evidence")]:
        exp = d.get(key)
        if not exp:
            continue
        cand = glob.glob(os.path.join(folder, "*_" + prefix + ".tgz"))
        if len(cand) == 1:
            got = md5(cand[0])
            hist.append({"file": os.path.relpath(cand[0], RDIR),
                         "expected": exp, "actual": got,
                         "match": got == exp})
            ck("historical archive md5 " + os.path.basename(cand[0]),
               got == exp, got)
ck("historical archives enumerated", len(hist) >= 6, len(hist))
ck("all historical archives unchanged", all(h["match"] for h in hist))

# ---- honesty --------------------------------------------------------------
ck("0 policy episodes in manifest", manifest["policy_episodes_run"] == 0)
ck("no blind verdict in evidence",
   not any("blind_verdict" in n for n in ev_names))
ck("no preregistration in evidence",
   not any("preregistration.json" in n and "scope" not in n
           for n in ev_names))
ck("no derived runner in evidence",
   not any("512_pusht_iac" in n for n in ev_names))

n_ok = sum(1 for c in CHECKS if c["pass"])
out = {
    "certificate": "V357 PACKED VERIFY",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "scope_rule_sha256": manifest["scope_rule_sha256"],
    "evidence_tgz_md5": manifest["evidence_tgz_md5"],
    "closure_tgz_md5": manifest["closure_tgz_md5"],
    "n_evidence_members": len(EVIDENCE),
    "n_closure_members": len(CLOSURE),
    "n_scripts": len(scripts),
    "archived_code_equals_executed_code": archived_eq_executed,
    "historical_archives": hist,
    "n_checks": len(CHECKS), "n_ok": n_ok,
    "all_pass": n_ok == len(CHECKS),
    "checks": CHECKS,
    "chain_fix_disclosure": (
        "First 737 audit was 145/153 (CRLF text-mode append byte counts + "
        "two audit literal mismatches). Fixed before the final gate: "
        "documents restored from local pre-append authoritative bytes and "
        "re-appended ONCE in binary UTF-8; audit literals aligned with "
        "published text. scientific_changes = NONE."),
    "honest_boundary": (
        "Packed verify green is NOT an effect improvement. v3.57 produced "
        "no new Tier, delta, p value, success rate or deployable lift."),
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V357 PACKED VERIFY %d/%d all_pass=%s" %
      (n_ok, len(CHECKS), out["all_pass"]))
print("evidence md5", out["evidence_tgz_md5"])
print("closure  md5", out["closure_tgz_md5"])
print("archived==executed", archived_eq_executed, "(%d scripts)" % len(scripts))
for c in CHECKS:
    if not c["pass"]:
        print("  FAIL:", c["name"], "|", c["detail"])
