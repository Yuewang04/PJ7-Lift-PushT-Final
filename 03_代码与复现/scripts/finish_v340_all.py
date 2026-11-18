#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Finish the v3.40 OBJ delivery.  ZERO policy episodes in every stage.

  1. stage v3.40 evidence into the flat local mirror;
  2. build the 51-page deck locally (slides -> footers -> slidep -> lint);
  3. verify the deck (51 slides / zero .svg / all /51 / slide50 300-DPI PNG);
  4. upload deck + PPT asset + all v3.40 scripts;
  5. remote: 295 finalize -> 296 archive keys -> 297 v340 audit -> 118
     project audit -> archive#1 -> 298 final gate -> archive#2 -> md5;
  6. local: download tgz -> extract -> sync -> verify -> packed verify.

Stages are idempotent so a resume via `--from N` never re-opens anything.
"""
import glob
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import zipfile

from PIL import Image

ROOT = r"D:/机器学习/pj7_remote"
WORK = os.path.join(ROOT, "_work", "v340")
RES = os.path.join(ROOT, "results")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"
DECK = os.path.join(RES, "PJ7_v3_Pre_CAC.pptx")
TGZ = os.path.join(RES, "pj7_v321_final.tgz")
EDSDK = (r"D:/Program Files/WorkBuddy/resources/app.asar.unpacked/"
         r"resources/plugins/workbuddy-builtin/skills/"
         r"workbuddy-local-office-edit/edsdk.py")
RESULT = os.path.join(WORK, "finish_all_result.json")


def log(msg):
    print("[%s] %s" % (time.strftime("%H:%M:%S"), msg), flush=True)


def run(args, cwd=None, timeout=1800, check=True):
    log("RUN " + " ".join(str(a) for a in args)[:240])
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                       timeout=timeout)
    out = (r.stdout or "") + (r.stderr or "")
    if out.strip():
        log("OUT " + out.strip()[-1200:])
    if check and r.returncode != 0:
        raise RuntimeError("command failed rc=%d: %s" % (r.returncode, args))
    return r.returncode, out


def ssh(cmd, check=True, timeout=1800):
    return run(["ssh", "-i", KEY, "-o", "StrictHostKeyChecking=no",
                "-o", "ConnectTimeout=15", REM, cmd],
               timeout=timeout, check=check)


def scp(src, dst, check=True):
    args = ["scp", "-i", KEY, "-o", "StrictHostKeyChecking=no"]
    if isinstance(src, (list, tuple)):
        args += list(src)
    else:
        args.append(src)
    args.append(dst)
    return run(args, check=check)


def stage_prep():
    run([sys.executable, os.path.join(WORK, "prep_v340_local.py")],
        cwd=ROOT)


def deck_check():
    with zipfile.ZipFile(DECK) as z:
        names = z.namelist()
        slides = [n for n in names
                  if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        assert len(slides) == 51, "deck has %d slides" % len(slides)
        svg = [t for n in names
               if re.fullmatch(
                   r"ppt/slides/_rels/slide\d+\.xml\.rels", n)
               for t in re.findall(
                   r'Target="([^"]+)"',
                   z.read(n).decode("utf-8", "ignore"))
               if "media/" in t and t.lower().endswith(".svg")]
        assert not svg, "SVG placeholders %s" % svg[:3]
        foot = []
        for n in slides:
            for x in re.findall(
                    r"<a:t>(.*?)</a:t>",
                    z.read(n).decode("utf-8", "ignore"), re.S):
                x = x.strip()
                if re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                    foot.append(int(x.split("/")[-1].strip()))
        assert len(foot) >= 50 and all(d == 51 for d in foot if d >= 30), foot
        rel = "ppt/slides/_rels/slide50.xml.rels"
        tgt = [t for t in re.findall(
            r'Target="([^"]+)"', z.read(rel).decode("utf-8", "ignore"))
            if "media/" in t]
        assert len(tgt) == 1 and tgt[0].lower().endswith(".png"), tgt
        raw = z.read("ppt/slides/" + tgt[0])
        im = Image.open(io.BytesIO(raw))
        assert raw[:8] == b"\x89PNG\r\n\x1a\n"
        assert im.size[0] >= 3000 and im.size[1] >= 1500, im.size
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300) < 0.5
        log("DECK OK slides=51 svg=0 footers=%d slide50=%s %s dpi=%s"
            % (len(foot), tgt[0], im.size, im.info.get("dpi")))


def stage_deck():
    try:
        run([sys.executable, EDSDK, "call", "open_file", "--json",
             json.dumps({"file_path": DECK, "file_type": "slide",
                         "open_with_existing": True, "wait": True})],
            cwd=os.path.dirname(EDSDK), check=False, timeout=180)
    except Exception as e:
        log("edsdk open_file skipped: " + str(e))
    # Probe with ONE real upsert to catch "presentation is not open" BEFORE
    # the expensive full rebuild (v3.38 lesson).
    r = subprocess.run(
        ["slidep", "upsert-dsl", DECK,
         "--dsl-file", os.path.join("slides", "01.slide"),
         "--page-index", "0"],
        cwd=os.path.join(ROOT, "PJ7_v3_Pre"),
        capture_output=True, text=True, timeout=180,
        shell=(os.name == "nt"))
    out = (r.stdout or "") + (r.stderr or "")
    log("PROBE " + out.strip()[-300:])
    if "presentation is not open" in out or '"ok":false' in out:
        raise RuntimeError("editor instance is not open / probe failed: "
                           + out[-400:])
    run([sys.executable, os.path.join(WORK, "gen_slides_v340.py")],
        cwd=ROOT)
    run([sys.executable, os.path.join(WORK, "update_footer_v340.py")],
        cwd=ROOT)
    run([sys.executable, os.path.join(WORK, "build_ppt_v340.py")],
        cwd=ROOT, timeout=3600)
    rc, out = run([sys.executable, os.path.join(WORK, "check_v340.py"),
                   "1", "51", "--shots"], cwd=ROOT, timeout=3600)
    assert "LINT_BAD 0 /" in out, "lint reported bad slides"
    assert "SVG placeholders [] count 0" in out, "SVG placeholders remain"
    deck_check()


def stage_upload():
    scp(DECK, "%s:%s/05_report/PJ7_v3_Pre_CAC.pptx" % (REM, RR))
    scp(os.path.join(RES, "ppt_v340.png"),
        "%s:%s/05_report/ppt_v340.png" % (REM, RR))
    scripts = sorted(glob.glob(os.path.join(WORK, "*_v340*.py")) +
                     glob.glob(os.path.join(WORK, "gen_slides_v340.py")) +
                     glob.glob(os.path.join(WORK, "update_footer_v340.py")) +
                     glob.glob(os.path.join(WORK, "build_ppt_v340.py")) +
                     glob.glob(os.path.join(WORK, "check_v340.py")) +
                     glob.glob(os.path.join(WORK, "finish_v340_all.py")))
    scripts = sorted(set(scripts))
    log("uploading %d v3.40 scripts" % len(scripts))
    scp(scripts, "%s:%s/scripts/" % (REM, RR))
    rc, out = ssh("cd %s && md5sum 05_report/PJ7_v3_Pre_CAC.pptx "
                  "05_report/ppt_v340.png && "
                  ".venv/bin/python -m py_compile scripts/29*_v340*.py "
                  "scripts/293b_v340*.py && echo REMOTE_COMPILE_OK" % RR)
    log("remote md5: " + out.strip().replace("\n", " | "))


def stage_remote_audits():
    # 295/296 are intentionally NOT idempotent (they assert "not already
    # inserted").  On a resume they must be skipped, never re-run.
    skip = "--skip-written" in sys.argv
    if skip:
        log("RESUME: 295/296 already written in the first pass; "
            "skipped on purpose (no document is rewritten)")
        head = ""
    else:
        head = (
            "echo '=== 295 v340 finalize (zero episode) ===' && "
            ".venv/bin/python scripts/295_v340_finalize.py && "
            "echo '=== 296 v340 archive keys ===' && "
            ".venv/bin/python scripts/296_v340_archive.py && ")
    chain = (
        "cd %s && " % RR + head +
        "echo '=== 299 audit precision note (append-only) ===' && "
        ".venv/bin/python scripts/299_v340_audit_precision_note.py && "
        "echo '=== 297 v340 audit ===' && "
        ".venv/bin/python scripts/297_v340_audit.py && "
        "echo '=== 118 project audit ===' && "
        ".venv/bin/python scripts/118_final_audit.py && "
        "echo '=== archive #1 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -8 && "
        "echo '=== 298 final gate ===' && "
        ".venv/bin/python scripts/298_v340_final_gate.py && "
        "echo '=== archive #2 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -8 && "
        "echo '=== final md5 ===' && md5sum pj7_v321_final.tgz"
    )
    rc, out = ssh(chain, timeout=3600)
    assert "V340 AUDIT" in out and "V340 FINAL GATE" in out, \
        "audit/gate output missing"
    assert "AUDIT" in out, "118 output missing"
    assert "V340 AUDIT " in out and " pass" in out


def stage_local_sync():
    scp("%s:%s/pj7_v321_final.tgz" % (REM, RR), TGZ)
    log("tgz md5 " + hashlib.md5(open(TGZ, "rb").read()).hexdigest())
    # v3.39 lesson: extract_v321.py rmtree's a 1200-file staging tree and
    # trips the bulk-delete guard.  Rename it to a backup instead.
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
    rc, out = run([sys.executable,
                   os.path.join(WORK, "verify_packed_v340.py")],
                  cwd=ROOT, timeout=1800)
    assert "PACKED V340 VERIFY PASS" in out, "packed verification failed"


STAGES = [
    ("prep", stage_prep),
    ("deck", stage_deck),
    ("upload", stage_upload),
    ("remote_audits", stage_remote_audits),
    ("local_sync", stage_local_sync),
]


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
    diag = json.load(open(os.path.join(RES,
                                       "v340_objective_gap_diagnosis.json"),
                          encoding="utf-8"))
    result = dict(passed=True,
                  verdict="HYPOTHESIS REFUTED / zero episodes / family CLOSED",
                  finished_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
                  episodes_run=diag["episodes_run"],
                  deck_md5=hashlib.md5(
                      open(DECK, "rb").read()).hexdigest(),
                  tgz_md5=hashlib.md5(open(TGZ, "rb").read()).hexdigest())
    if "--skip-written" in sys.argv:
        result["note"] = (
            "First pass built the 51-page deck and ran 295/296 successfully, "
            "then stopped at 297 (56/57): the audit's own detector pattern "
            "literals were misread as seed declarations (self-referential "
            "false positive). 297 was changed to an AST-based structural "
            "scan, 299 appends an honest disclosure to report 10.39.11, and "
            "the chain resumed from stage 3 with --skip-written so 295/296 "
            "were NOT re-run. No verdict, number, seed, certificate, figure "
            "or slide changed; zero policy episodes throughout. See report "
            "section 10.39.11.")
    json.dump(result, open(RESULT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    log("V340 ALL FINISHED | episodes_run 0")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as e:
        log("FAILED: %s: %s" % (type(e).__name__, e))
        raise
