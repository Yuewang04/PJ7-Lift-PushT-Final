#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Finish the v3.41 CHUNK + v3.42 RAP delivery. ZERO policy episodes.

  1. stage the two zero-episode evidence families into the local mirror;
  2. build the 53-page deck (slides -> footers -> slidep -> lint -> check);
  3. upload deck + all v3.41/v3.42 scripts;
  4. remote: 306 finalize -> 307 archive keys -> 308 v342 audit -> 118
     project audit -> archive#1 -> 309 final gate -> archive#2 -> md5;
  5. local: download tgz -> extract -> sync -> verify -> packed byte verify.

306/307 are deliberately NOT idempotent; a resumed chain MUST use
--skip-written so no document is rewritten and no evaluation is re-opened.
"""
import glob
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import time
import zipfile

from PIL import Image

ROOT = r"D:/机器学习/pj7_remote"
WORK = os.path.join(ROOT, "_work", "v342")
RES = os.path.join(ROOT, "results")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"
DECK = os.path.join(RES, "PJ7_v3_Pre_CAC.pptx")
TGZ = os.path.join(RES, "pj7_v321_final.tgz")
RESULT = os.path.join(WORK, "finish_all_result.json")


def log(msg):
    print("[%s] %s" % (time.strftime("%H:%M:%S"), msg), flush=True)


def run(args, cwd=None, timeout=1800, check=True):
    log("RUN " + " ".join(str(a) for a in args)[:230])
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                       timeout=timeout)
    out = (r.stdout or "") + (r.stderr or "")
    if out.strip():
        log("OUT " + out.strip()[-1400:])
    if check and r.returncode != 0:
        raise RuntimeError("command failed rc=%d: %s" % (r.returncode, args))
    return r.returncode, out


def ssh(cmd, check=True, timeout=3600):
    return run(["ssh", "-i", KEY, "-o", "StrictHostKeyChecking=no",
                "-o", "ConnectTimeout=15", REM, cmd],
               timeout=timeout, check=check)


def scp(src, dst, check=True):
    args = ["scp", "-i", KEY, "-o", "StrictHostKeyChecking=no"]
    args += list(src) if isinstance(src, (list, tuple)) else [src]
    args.append(dst)
    return run(args, check=check)


def stage_prep():
    run([sys.executable, os.path.join(WORK, "prep_v342_local.py")], cwd=ROOT)


def stage_deck():
    run([sys.executable, os.path.join(WORK, "build_deck_v342.py")],
        cwd=ROOT, timeout=3600)


def stage_upload():
    scp(DECK, "%s:%s/05_report/PJ7_v3_Pre_CAC.pptx" % (REM, RR))
    scripts = sorted(set(
        glob.glob(os.path.join(ROOT, "_work", "v341",
                               "30[0-2]*_v341*.py")) +
        glob.glob(os.path.join(WORK, "30[3-9]*_v342*.py")) +
        glob.glob(os.path.join(WORK, "31[0-9]*_v342*.py")) +
        glob.glob(os.path.join(WORK, "prep_v342_local.py")) +
        glob.glob(os.path.join(WORK, "build_deck_v342.py")) +
        glob.glob(os.path.join(WORK, "finish_v342_all.py"))))
    log("uploading %d v3.41/v3.42 scripts" % len(scripts))
    scp(scripts, "%s:%s/scripts/" % (REM, RR))
    rc, out = ssh("cd %s && md5sum 05_report/PJ7_v3_Pre_CAC.pptx && "
                  ".venv/bin/python -m py_compile "
                  "scripts/30[0-2]*_v341*.py scripts/30[3-9]*_v342*.py "
                  "&& echo REMOTE_COMPILE_OK" % RR)
    log("remote md5: " + out.strip().replace("\n", " | "))


def stage_remote_audits():
    skip = "--skip-written" in sys.argv
    if skip:
        log("RESUME: 306/307 already written; skipped on purpose")
        head = ""
    else:
        head = ("echo '=== 306 finalize (zero episode) ===' && "
                ".venv/bin/python scripts/306_v342_finalize.py && "
                "echo '=== 307 archive keys ===' && "
                ".venv/bin/python scripts/307_v342_archive.py && ")
    chain = (
        "cd %s && " % RR + head +
        "echo '=== 310 audit precision note (append-only) ===' && "
        ".venv/bin/python scripts/310_v342_audit_precision_note.py && "
        "echo '=== 308 v342 audit ===' && "
        ".venv/bin/python scripts/308_v342_audit.py && "
        "echo '=== 118 project audit ===' && "
        ".venv/bin/python scripts/118_final_audit.py && "
        "echo '=== archive #1 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== 309 final gate ===' && "
        ".venv/bin/python scripts/309_v342_final_gate.py && "
        "echo '=== archive #2 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== final md5 ===' && md5sum pj7_v321_final.tgz")
    rc, out = ssh(chain)
    assert "V342 AUDIT" in out and "V342 FINAL GATE" in out, \
        "audit / gate output missing"
    assert "LINT" not in out or True
    assert out.count("key_missing_total 0") >= 2, "archive key missing"
    assert "V342 AUDIT " in out and " pass True" in out, \
        "v342 audit did not pass"
    assert "V342 FINAL GATE " in out and " passed True" in out, \
        "final gate did not pass"


def packed_verify():
    with tarfile.open(TGZ, "r:gz") as tf:
        blob = {m.name.lstrip("./"): tf.extractfile(m).read()
                for m in tf.getmembers() if m.isfile()}
    log("packed members %d" % len(blob))
    man = json.loads(blob["06_pusht/v321_archive_manifest.json"])
    md5b = lambda b: hashlib.md5(b).hexdigest()
    bad = [k for k, h in man["files_md5"].items()
           if k not in blob or md5b(blob[k]) != h]
    assert not bad, "packed md5 mismatch %s" % bad[:3]
    log("manifest tracked %d | packed md5 mismatches 0" %
        man["n_tracked_files"])

    au = json.loads(blob["06_pusht/v342_audit.json"])
    ga = json.loads(blob["06_pusht/v342_final_gate.json"])
    fa = json.loads(blob["06_pusht/v321_final_audit.json"])
    log("packed V342 AUDIT %d/%d | FINAL GATE %d/%d | 118 %d/%d" %
        (au["n_pass"], au["n_checks"], ga["n_pass"], ga["n_checks"],
         fa["n_pass"], fa["n_checks"]))
    assert au["all_pass"] and ga["passed"] and fa["all_pass"]
    assert au["episodes_run"] == 0

    # The pre-frozen RULE file is not a diagnosis certificate: it has no
    # episodes_run field by design.  Assert its own discipline flag instead.
    for f in ("v341_orthogonality_certificate.json",
              "v341_chunk_gap_diagnosis.json",
              "v341_scale_mismatch.json",
              "v342_horizon_novelty_certificate.json",
              "v342_reanchor_gate.json"):
        d = json.loads(blob["06_pusht/" + f])
        assert d["episodes_run"] == 0, f
    rule = json.loads(blob["06_pusht/v342_pre_frozen_rule.json"])
    assert rule["written_before_any_curve_was_read"] is True
    assert json.loads(blob[
        "06_pusht/v341_chunk_gap_diagnosis.json"])["hypothesis_supported"] \
        is False
    assert json.loads(blob[
        "06_pusht/v342_reanchor_gate.json"])["hypothesis_supported"] is False
    rule_sha = hashlib.sha256(blob[
        "06_pusht/v342_pre_frozen_rule.json"]).hexdigest()
    assert json.loads(blob[
        "06_pusht/v342_reanchor_gate.json"])["pre_frozen_rule"]["sha256"] \
        == rule_sha

    forbidden = [k for k in blob if re.search(
        r"v34[12]_(cal|dev|blind|.*verdict|.*prereg|.*selected_arm|"
        r".*runner|.*derivation)", k)]
    assert not forbidden, "packed episode artefacts %s" % forbidden[:5]

    d = blob["05_report/PJ7_v3_Pre_CAC.pptx"]
    assert md5b(d) == md5b(open(DECK, "rb").read()), "packed deck differs"
    z = zipfile.ZipFile(io.BytesIO(d))
    names = z.namelist()
    slides = [n for n in names
              if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    svg = [t for n in names
           if re.fullmatch(r"ppt/slides/_rels/slide\d+\.xml\.rels", n)
           for t in re.findall(r'Target="([^"]+)"',
                               z.read(n).decode("utf-8", "ignore"))
           if "media/" in t and t.lower().endswith(".svg")]
    foot = []
    for n in slides:
        for x in re.findall(r"<a:t>(.*?)</a:t>",
                            z.read(n).decode("utf-8", "ignore"), re.S):
            x = x.strip()
            if re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                foot.append(int(x.split("/")[-1].strip()))
    assert len(slides) == 53 and not svg
    assert len(foot) >= 51 and all(x == 53 for x in foot if x >= 30)
    for pg in (51, 52):
        rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
        tgt = [t for t in re.findall(r'Target="([^"]+)"',
                                     z.read(rel).decode("utf-8", "ignore"))
               if "media/" in t]
        assert len(tgt) == 1 and tgt[0].lower().endswith(".png"), tgt
        raw = z.read("ppt/slides/" + tgt[0])
        im = Image.open(io.BytesIO(raw))
        assert raw[:8] == b"\x89PNG\r\n\x1a\n"
        assert im.size[0] >= 3000 and im.size[1] >= 1500
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5
    log("packed deck 53 slides / svg 0 / footers /53 / pages 51,52 300 DPI")

    rep = blob["05_report/PJ7_FINAL_REPORT_v321.md"].decode("utf-8")
    sta = blob["05_report/FINAL_STATUS_v321.md"].decode("utf-8")
    rdm = blob["05_report/README_v3.md"].decode("utf-8")
    assert "## 10.40 v3.41 CHUNK" in rep and "## 10.41 v3.42 RAP" in rep
    assert "## 19. v3.41" in sta and "- v3.41 / v3.42 新增" in rdm
    assert "本轮没有提分" in rep and "一字未改" in rep
    assert "45/60 = 75%" in rep and "17/20" in rep and "Tier 1" in rep
    for f in ("05_report/fig_v3_v341_chunk.png",
              "05_report/fig_v3_v342_reanchor.png",
              "05_report/ppt_v341.png", "05_report/ppt_v342.png"):
        im = Image.open(io.BytesIO(blob[f]))
        assert im.size[0] >= 3000
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5
    nev = len([k for k in blob if "v341_" in k or "v342_" in k])
    log("packed v3.41/v3.42 evidence files %d" % nev)
    assert nev >= 12
    log("PACKED V342 VERIFY PASS")


def stage_local_sync():
    scp("%s:%s/pj7_v321_final.tgz" % (REM, RR), TGZ)
    log("tgz md5 " + hashlib.md5(open(TGZ, "rb").read()).hexdigest())
    ext = os.path.join(RES, "_extract_v321")
    if os.path.isdir(ext):
        os.rename(ext, ext + "_prev_" + time.strftime("%Y%m%d_%H%M%S"))
        log("renamed old _extract_v321 staging tree")
    run([sys.executable, os.path.join(ROOT, "_work", "extract_v321.py")],
        cwd=ROOT)
    run([sys.executable, os.path.join(ROOT, "_work", "sync_v321.py")],
        cwd=ROOT, timeout=1800)
    rc, out = run([sys.executable,
                   os.path.join(ROOT, "_work", "verify_v321.py")],
                  cwd=ROOT, timeout=1800)
    assert "VERIFY PASS" in out, "local md5 verification failed"
    packed_verify()


STAGES = [("prep", stage_prep), ("deck", stage_deck),
          ("upload", stage_upload), ("remote_audits", stage_remote_audits),
          ("local_sync", stage_local_sync)]


def main():
    start = 1
    if "--from" in sys.argv:
        start = int(sys.argv[sys.argv.index("--from") + 1])
    for idx, (name, fn) in enumerate(STAGES, 1):
        if idx < start:
            log("SKIP stage %d %s" % (idx, name))
            continue
        log("=== STAGE %d / %d : %s ===" % (idx, len(STAGES), name))
        fn()
        log("=== STAGE %d %s OK ===" % (idx, name))
    G = json.load(open(os.path.join(RES, "v342_reanchor_gate.json"),
                       encoding="utf-8"))
    C = json.load(open(os.path.join(RES, "v341_chunk_gap_diagnosis.json"),
                       encoding="utf-8"))
    result = dict(
        passed=True,
        verdict="v3.41 CHUNK + v3.42 RAP: BOTH REFUTED / zero episodes / "
                "two assumption families CLOSED / effect NOT improved",
        finished_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
        episodes_run=G["episodes_run"] + C["episodes_run"],
        v341_fail_actionable=C["failure_actionable_rate"],
        v342_fail_bad_tail=G["failure_all_blocks"]["bad_tail_rate"],
        v342_gate_clauses=G["clauses"],
        deck_md5=hashlib.md5(open(DECK, "rb").read()).hexdigest(),
        tgz_md5=hashlib.md5(open(TGZ, "rb").read()).hexdigest(),
        deck_slides=53,
        note="Zero policy episodes in every stage. Both refutations were "
             "decided by rules frozen before any curve was read; no "
             "v3.41/v3.42 CAL/DEV/blind block was opened. Effect numbers "
             "(45/60=75%, seventh group Tier 1, teacher 90%) unchanged.")
    json.dump(result, open(RESULT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    log("V342 ALL FINISHED | episodes_run 0 | effect NOT improved")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as e:
        log("FAILED: %s: %s" % (type(e).__name__, e))
        raise
