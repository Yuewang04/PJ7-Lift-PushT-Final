#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""227 - v3.36 FINAL DELIVERY GATE.  ZERO episodes, strictly read-only.

Runs after 220/221/222/223/224/225/226 and the deck rebuild.  Besides the
usual delivery checks it makes the honest-disclosure itself auditable:

  * the decision-path timing violations MUST be present and published;
  * the certificate MUST state timing_ordering_valid = False;
  * the failed strict pre-result code freeze MUST be recorded as FAILED;
  * NO `v336_analysis_code_freeze.json` may exist (a post-hoc certificate
    claiming to be pre-result would be a fabrication);
  * the archive must actually contain all of this new evidence.

No file is modified except the gate's own JSON output.
"""
import datetime
import hashlib
import json
import os
import re
import tarfile
import zipfile

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
DECK = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
TGZ = os.path.join(ROOT, "pj7_v321_final.tgz")
OUT = os.path.join(PDIR, "v336_final_gate.json")
CHECKS = []


def J(p):
    return json.load(open(p, encoding="utf-8"))


def T(p):
    return open(p, encoding="utf-8").read()


def ck(name, cond, detail=""):
    CHECKS.append(dict(check=name, ok=bool(cond), detail=str(detail)))


def main():
    # ---- 1. the 223 independent compliance audit must be fully green ----
    ap = os.path.join(PDIR, "v336_audit.json")
    ck("223 compliance audit exists", os.path.isfile(ap))
    if os.path.isfile(ap):
        a = J(ap)
        ck("223 compliance audit 100% pass",
           a["n_pass"] == a["n_checks"],
           "%d/%d" % (a["n_pass"], a["n_checks"]))

    # ---- 2. deck -------------------------------------------------------
    ck("deck exists", os.path.isfile(DECK))
    if os.path.isfile(DECK):
        with zipfile.ZipFile(DECK) as z:
            names = set(z.namelist())
            slides = [n for n in names
                      if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
            ck("deck is 47 pages", len(slides) == 47, len(slides))
            stale = []
            for n in slides:
                txt = z.read(n).decode("utf-8", "ignore")
                for x in re.findall(r"<a:t>(.*?)</a:t>", txt, re.S):
                    x = x.strip()
                    if not re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                        continue
                    d = int(x.split("/")[-1].strip())
                    if d >= 30 and d != 47:
                        stale.append((n, x))
            ck("all slide footers show /47", len(stale) == 0, stale[:3])
            rel = "ppt/slides/_rels/slide46.xml.rels"
            ck("slide46 (v3.36 page) has an image relationship",
               rel in names and
               "image" in z.read(rel).decode("utf-8", "ignore"))
            # R23.16b: reject the SVG fallback that made the earlier 63/63
            # gate a false pass.  STRENGTHENED predicate, never relaxed.
            svg = []
            for rn in names:
                if not re.fullmatch(
                        r"ppt/slides/_rels/slide\d+\.xml\.rels", rn):
                    continue
                for tgt in re.findall(
                        r'Target="([^"]+)"',
                        z.read(rn).decode("utf-8", "ignore")):
                    if "media/" in tgt and tgt.lower().endswith(".svg"):
                        svg.append((rn, tgt))
            ck("deck has NO SVG image placeholders", len(svg) == 0, svg[:3])
            s46 = (z.read(rel).decode("utf-8", "ignore")
                   if rel in names else "")
            tgt46 = [x for x in re.findall(r'Target="([^"]+)"', s46)
                     if "media/" in x]
            ck("slide46 embeds exactly one raster PNG",
               len(tgt46) == 1 and tgt46[0].lower().endswith(".png"),
               tgt46)
            m46 = ("ppt/slides/" + tgt46[0]) if tgt46 else ""
            ck("slide46 PNG media entry exists in package",
               m46 in names, m46)
            if m46 in names:
                raw46 = z.read(m46)
                ck("slide46 media is a real PNG (magic bytes)",
                   raw46[:8] == b"\x89PNG\r\n\x1a\n",
                   repr(raw46[:8]))
                w46 = int.from_bytes(raw46[16:20], "big")
                h46 = int.from_bytes(raw46[20:24], "big")
                ck("slide46 PNG is the high-resolution 300-DPI figure",
                   len(raw46) > 100000 and w46 >= 3000 and h46 >= 1500,
                   "%dx%d, %d bytes" % (w46, h46, len(raw46)))

    # ---- 3. honest disclosure must be PUBLISHED, not hidden ------------
    rep = T(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    sta = T(os.path.join(RDIR, "FINAL_STATUS_v321.md"))
    rdm = T(os.path.join(RDIR, "README_v3.md"))
    ck("report has §10.35", "## 10.35 v3.36 PAM" in rep)
    ck("report has §10.35.10 timing self-audit",
       "### 10.35.10 决策链时序自审" in rep)
    ck("report has §10.35.11 failed freeze attempt",
       "### 10.35.11 一次未能成立的分析代码冻结尝试" in rep)
    ck("§10.35.10 precedes §10.35.11 precedes §11",
       0 < rep.find("### 10.35.10") < rep.find("### 10.35.11")
       < rep.find("## 11. 局限"))
    ck("report states temporal ordering is NOT valid",
       "时序不合规" in rep or "时序被破坏" in rep)
    ck("FINAL_STATUS has §14 and §14.1",
       "## 14. v3.36 PAM" in sta and "### 14.1 决策链时序自审" in sta)
    ck("README discloses the timing self-audit",
       "决策链时序自审" in rdm)
    # The SVG-placeholder audit false positive must be PUBLISHED, not hidden.
    ck("report has §10.35.14 deck-image disclosure",
       "### 10.35.14" in rep)
    ck("FINAL_STATUS has §14.4 deck-image disclosure",
       "### 14.4" in sta)
    ck("README discloses the deck-image audit fix",
       "10.35.14" in rdm)

    # ---- 4. the certificates must state the UNFAVOURABLE facts ---------
    tp = os.path.join(PDIR, "v336_timeline_integrity.json")
    dp = os.path.join(PDIR, "v336_deviation_disclosure.json")
    ck("225 timeline certificate exists", os.path.isfile(tp))
    ck("226 disclosure certificate exists", os.path.isfile(dp))
    if os.path.isfile(tp):
        ti = J(tp)
        ck("225 recomputed all decisions from raw JSON",
           ti["conclusion"]["no_numeric_conclusion_can_have_changed"] is True)
        ck("225 reports timing ordering INVALID",
           ti["conclusion"][
               "prospective_certificate_temporal_ordering_valid"] is False)
        ck("225 found the two late-certificate edges",
           ti["decision_dag"]["n_violations"] == 2,
           ti["decision_dag"]["n_violations"])
        ck("225 arm recomputation all pass",
           ti["independent_arm_recomputation"]["all_pass"] is True)
        ck("225 verdict recomputation all pass",
           ti["independent_verdict_recomputation"]["all_pass"] is True)
    if os.path.isfile(dp):
        d = J(dp)
        ck("226 marks strict code freeze as FAILED",
           d["strict_pre_result_code_freeze"]["succeeded"] is False)
        ck("226 marks no pre-result certificate exists",
           d["strict_pre_result_code_freeze"]["certificate_exists"] is False)
        ck("226 changed zero numbers/Tiers/clauses",
           d["numbers_or_tiers_changed"] == 0
           and d["clauses_or_statistics_changed"] == 0)
    ck("NO fabricated pre-result code-freeze certificate exists",
       not os.path.isfile(os.path.join(
           PDIR, "v336_analysis_code_freeze.json")))

    # ---- 4b. project-wide meta-audit must be published -----------------
    mp = os.path.join(PDIR, "v336_meta_timeline_audit.json")
    ck("228 project-wide meta-audit exists", os.path.isfile(mp))
    ck("report has §10.35.12 meta-audit", "### 10.35.12" in rep)
    ck("FINAL_STATUS has §14.2", "### 14.2 全项目时序元审计" in sta)
    ck("226-style meta disclosure certificate exists",
       os.path.isfile(os.path.join(PDIR, "v336_meta_disclosure.json")))
    if os.path.isfile(mp):
        m = J(mp)
        ck("meta-audit violation is local to v3.36",
           m["conclusion"]["violation_is_local_to_v336"] is True)
        ck("meta-audit shows NO systematic post-hoc arm editing",
           m["conclusion"]["systematic_post_hoc_arm_editing"] is False)
        ck("meta-audit never counts incomplete metadata as a pass",
           all(r["metadata"] in ("COMPLETE", "INSUFFICIENT_METADATA")
               for r in m["blocks"]))

    # ---- 4c. exploratory attribution must stay labelled post-hoc -------
    atp = os.path.join(PDIR, "v336_mechanism_attribution.json")
    ck("231 exploratory attribution certificate exists",
       os.path.isfile(atp))
    ck("232 attribution disclosure exists",
       os.path.isfile(os.path.join(
           PDIR, "v336_attribution_disclosure.json")))
    ck("report has §10.35.13 attribution", "### 10.35.13" in rep)
    ck("FINAL_STATUS has §14.3", "### 14.3 负面结果的机制归因" in sta)
    if os.path.isfile(atp):
        at = J(atp)
        ck("attribution is labelled EXPLORATORY POST-HOC",
           at["exploratory_post_hoc"] is True
           and at["not_pre_registered"] is True)
        ck("attribution cannot change any Tier",
           at["cannot_change_any_clause_statistic_or_tier"] is True)
        ck("attribution leaves the verdict unchanged",
           at["verdict_unchanged"]
           == J(os.path.join(PDIR, "v336_pam_verdict.json"))["verdict"])

    # ---- 5. constants and sources --------------------------------------
    ck("118 audit expects 47 slides",
       "EXPECTED_SLIDES = 47" in T(os.path.join(SDIR, "118_final_audit.py")))
    ck("root and scripts archive scripts identical",
       T(os.path.join(ROOT, "make_v321_archive.py"))
       == T(os.path.join(SDIR, "make_v321_archive.py")))
    for fn in ("scripts/219c_v336_analysis_dryrun_freeze.py",
               "scripts/225_v336_decision_path_integrity.py",
               "scripts/226_publish_v336_deviation.py",
               "scripts/227_v336_final_gate.py"):
        ck("source present: " + os.path.basename(fn),
           os.path.isfile(os.path.join(ROOT, fn)))

    # ---- 6. archive must carry all new evidence ------------------------
    ck("archive exists", os.path.isfile(TGZ))
    required = [
        "06_pusht/v336_pam_verdict.json",
        "06_pusht/v336_audit.json",
        "06_pusht/v336_timeline_integrity.json",
        "06_pusht/v336_deviation_disclosure.json",
        "06_pusht/v336_meta_timeline_audit.json",
        "06_pusht/v336_meta_disclosure.json",
        "06_pusht/v336_mechanism_attribution.json",
        "06_pusht/v336_attribution_disclosure.json",
        "06_pusht/v336_pam_preregistration.json",
        "05_report/fig_v3_v336_pam.png",
        "05_report/ppt_pam.png",
        "scripts/225_v336_decision_path_integrity.py",
        "scripts/226_publish_v336_deviation.py",
        "scripts/228_v336_meta_timeline_audit.py",
        "scripts/229_publish_v336_meta_audit.py",
        "scripts/231_v336_mechanism_attribution.py",
        "scripts/232_publish_v336_attribution.py",
    ]
    if os.path.isfile(TGZ):
        with tarfile.open(TGZ, "r:gz") as tf:
            members = set(m.name.lstrip("./") for m in tf.getmembers())
        for r in required:
            ck("archive contains " + os.path.basename(r),
               any(m.endswith(r) for m in members))
        ck("archive contains the 47-page deck",
           any(m.endswith("PJ7_v3_Pre_CAC.pptx") for m in members))
        # The archive must carry the SAME deck that was just audited above,
        # byte for byte; otherwise a stale SVG-placeholder deck could still
        # satisfy the "contains the 47-page deck" predicate.
        with open(DECK, "rb") as fh:
            disk_md5 = hashlib.md5(fh.read()).hexdigest()
        with tarfile.open(TGZ, "r:gz") as tf:
            dm = [x for x in tf.getmembers()
                  if x.name.lstrip("./").endswith("PJ7_v3_Pre_CAC.pptx")]
            blob = tf.extractfile(dm[0]).read() if dm else b""
        packed_md5 = hashlib.md5(blob).hexdigest() if blob else ""
        ck("archived deck is byte-identical to audited deck",
           bool(blob) and packed_md5 == disk_md5,
           "%s vs %s" % (packed_md5[:12], disk_md5[:12]))

    out = dict(
        kind="v3.36 FINAL DELIVERY GATE",
        script="scripts/227_v336_final_gate.py",
        generated_at=datetime.datetime.now().isoformat(),
        episodes_run_by_this_script=0,
        files_modified=["06_pusht/v336_final_gate.json"],
        verdict=J(os.path.join(PDIR, "v336_pam_verdict.json"))["verdict"],
        n_checks=len(CHECKS),
        n_pass=sum(c["ok"] for c in CHECKS),
        checks=CHECKS)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    bad = [c for c in CHECKS if not c["ok"]]
    print("V336 FINAL GATE %d / %d pass"
          % (out["n_pass"], out["n_checks"]))
    for c in bad:
        print("  FAIL", c["check"], c["detail"])
    print("wrote", OUT)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
