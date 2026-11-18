#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.45 delivery orchestrator (local -> remote archive -> local mirror).

Stages:
  1 upload_scripts : push every v3.45 script + the three local builders
  2 prep           : stage v3.45 evidence into the flat local mirror
  3 deck           : build / lint / byte-check the 59-page deck
  4 upload_deck    : push the deck to the remote 05_report/
  5 remote_audits  : 347 figures, 348 docs, 349 archive keys, 351 audit,
                     118 project audit, archive #1, 352 final gate,
                     archive #2, final md5
  6 local_sync     : tgz -> extract/sync/verify -> packed verify

347/348/349 are NOT idempotent; a resumed chain MUST use --skip-written.
There is NO 338-style disclosure append in v3.45 (the PROBE incident is
fully disclosed by 343 + 348 before any effect episode, with no later
append step).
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
WORK = os.path.join(ROOT, "_work", "v345")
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


def all_scripts():
    pats = ["34*_v345*.py", "35*_v345*.py", "350_pusht_orb.py",
            "run_v345_*.sh", "prep_v345_local.py",
            "build_deck_v345.py", "finish_v345_all.py"]
    out = []
    for pat in pats:
        out += glob.glob(os.path.join(WORK, pat))
    return sorted(set(out))


def stage_upload_scripts():
    ss = all_scripts()
    log("uploading %d v3.45 scripts" % len(ss))
    # Local glob yields the 340-343 + 347-349 + 351-352 scripts, the three
    # sh files and the three local builders.  350_pusht_orb.py is derived on
    # the remote only and may be absent locally; leave headroom.
    assert len(ss) >= 12, "unexpected script count %d" % len(ss)
    scp(ss, "%s:%s/scripts/" % (REM, RR))
    rc, out = ssh("cd %s && .venv/bin/python -m py_compile "
                  "scripts/34*_v345*.py scripts/35*_v345*.py "
                  "scripts/350_pusht_orb.py && echo REMOTE_COMPILE_OK" % RR)
    assert "REMOTE_COMPILE_OK" in out, out[-500:]


def stage_prep():
    run([sys.executable, os.path.join(WORK, "prep_v345_local.py")],
        cwd=ROOT, timeout=1800)


def stage_deck():
    run([sys.executable, os.path.join(WORK, "build_deck_v345.py")],
        cwd=ROOT, timeout=3600)


def stage_upload_deck():
    scp(DECK, "%s:%s/05_report/PJ7_v3_Pre_CAC.pptx" % (REM, RR))
    rc, out = ssh("cd %s && md5sum 05_report/PJ7_v3_Pre_CAC.pptx" % RR)
    log("remote deck md5: " + out.strip())


def stage_remote_audits():
    skip = "--skip-written" in sys.argv
    if skip:
        log("RESUME: 347/348/349 already written; skipped on purpose")
        head = ""
    else:
        head = ("echo '=== 347 figures ===' && "
                ".venv/bin/python scripts/347_v345_figure.py && "
                "echo '=== 348 finalize ===' && "
                ".venv/bin/python scripts/348_v345_finalize.py && "
                "echo '=== 349 archive keys ===' && "
                ".venv/bin/python scripts/349_v345_archive.py && ")
    # With --skip-written, head == "" so the chain starts at 351 and NEVER
    # re-runs the non-idempotent 347 / 348 / 349.  No 338 disclosure append.
    chain = (
        "cd %s && " % RR + head +
        "echo '=== 351 v345 audit ===' && "
        ".venv/bin/python scripts/351_v345_audit.py && "
        "echo '=== 118 project audit ===' && "
        ".venv/bin/python scripts/118_final_audit.py && "
        "echo '=== archive #1 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== 352 final gate ===' && "
        ".venv/bin/python scripts/352_v345_final_gate.py && "
        "echo '=== archive #2 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== final md5 ===' && md5sum pj7_v321_final.tgz")
    rc, out = ssh(chain)
    assert "V345 AUDIT" in out and "V345 FINAL GATE" in out, \
        "audit / gate output missing"
    assert out.count("key_missing_total 0") >= 2, "archive key missing"
    assert "V345 AUDIT " in out and " all_pass True" in out, \
        "v345 audit did not pass"
    assert "V345 FINAL GATE " in out and " passed True" in out, \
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

    au = json.loads(blob["06_pusht/v345_audit.json"])
    ga = json.loads(blob["06_pusht/v345_final_gate.json"])
    fa = json.loads(blob["06_pusht/v321_final_audit.json"])
    V = json.loads(blob["06_pusht/v345_verdict.json"])
    log("packed V345 AUDIT %d/%d | FINAL GATE %d/%d | 118 %d/%d" %
        (au["n_pass"], au["n_checks"], ga["n_pass"], ga["n_checks"],
         fa["n_pass"], fa["n_checks"]))
    assert au["all_pass"] and ga["passed"] and fa["all_pass"]
    assert au["episodes_run"] == 0
    assert V["episodes_run_by_this_script"] == 0

    # v3.45 zero-episode declarations are UNIFORM and follow the real
    # producers: 340/341/342 (and rev0 derivation) write `episodes_run = 0`;
    # 343 writes `episodes_run_by_this_script = 0`.  There are NO v3.44-style
    # offline boot/teacher asset-generation certificates and therefore NO
    # `episode_kind = OFFLINE_ASSET_GENERATION...` tagging here.  A missing
    # field FAILS loudly (no silent default).
    zero_episode = {
        "v345_orb_novelty_certificate.json": "episodes_run",
        "v345_orb_preregistration.json": "episodes_run",
        "v345_runner_derivation.json": "episodes_run",
        "v345_runner_derivation_rev0_superseded.json": "episodes_run",
        "v345_probe_stat_incident.json": "episodes_run_by_this_script",
        "v345_verdict.json": "episodes_run_by_this_script",
        "v345_audit.json": "episodes_run",
        "v345_final_gate.json": "episodes_run",
    }
    for f, key in zero_episode.items():
        d = json.loads(blob["06_pusht/" + f])
        assert key in d and d[key] == 0, (f, key, d.get(key))

    # v3.45 REALLY ran episodes: all 10 paired result files must be packed.
    results = [k for k in blob if re.fullmatch(
        r"06_pusht/v345_(cal|D[12]|B[12])_(OFF|ON)\.json", k)]
    assert len(results) == 10, "packed result files %d" % len(results)
    log("packed v3.45 paired result files %d" % len(results))
    for k in results:
        d = json.loads(blob[k])
        assert len(d["rows"]) == 40, k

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
    assert len(slides) == 59 and not svg
    assert len(foot) >= 57 and all(x == 59 for x in foot if x >= 30)
    for pg in (57, 58):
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
    log("packed deck 59 slides / svg 0 / footers /59 / pages 57,58 300 DPI")

    rep = blob["05_report/PJ7_FINAL_REPORT_v321.md"].decode("utf-8")
    sta = blob["05_report/FINAL_STATUS_v321.md"].decode("utf-8")
    rdm = blob["05_report/README_v3.md"].decode("utf-8")
    assert "## 10.44 v3.45" in rep and "## 22. v3.45" in sta
    assert "- v3.45 新增" in rdm
    assert "确实跑了 episode" in rep and "一字未改" in rep
    assert "45/60 = 75%" in rep and "17/20" in rep and "Tier 1" in rep
    for f in ("05_report/fig_v3_v345_orb.png",
              "05_report/fig_v3_v345_blind.png",
              "05_report/ppt_v345a.png", "05_report/ppt_v345b.png"):
        im = Image.open(io.BytesIO(blob[f]))
        assert im.size[0] >= 3000
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5
    nev = len([k for k in blob if "v345_" in k])
    log("packed v3.45 evidence files %d" % nev)
    assert nev >= 15
    log("PACKED V345 VERIFY PASS")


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


STAGES = [("upload_scripts", stage_upload_scripts),
          ("prep", stage_prep),
          ("deck", stage_deck),
          ("upload_deck", stage_upload_deck),
          ("remote_audits", stage_remote_audits),
          ("local_sync", stage_local_sync)]


def main():
    start = 1
    if "--from" in sys.argv:
        start = int(sys.argv[sys.argv.index("--from") + 1])
    done = []
    for idx, (name, fn) in enumerate(STAGES, 1):
        if idx < start:
            log("=== STAGE %d / %d : %s SKIPPED (resume) ===" %
                (idx, len(STAGES), name))
            continue
        log("=== STAGE %d / %d : %s ===" % (idx, len(STAGES), name))
        fn()
        done.append(name)
        log("=== STAGE %d %s OK ===" % (idx, name))
    with open(RESULT, "w", encoding="utf-8") as f:
        json.dump(dict(version="V345 FINISH ALL", stages_done=done,
                       start=start,
                       deck_md5=hashlib.md5(
                           open(DECK, "rb").read()).hexdigest(),
                       tgz_md5=hashlib.md5(
                           open(TGZ, "rb").read()).hexdigest(),
                       finished=time.strftime("%Y-%m-%d %H:%M:%S")),
                  f, ensure_ascii=False, indent=2)
    log("V345 ALL FINISHED")


if __name__ == "__main__":
    main()
