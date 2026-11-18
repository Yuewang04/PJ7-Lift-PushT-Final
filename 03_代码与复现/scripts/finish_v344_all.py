#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.44 delivery orchestrator (local -> remote archive -> local mirror).

Stages:
  1 upload_scripts : push every v3.44 script + the three local builders
  2 prep           : stage v3.44 evidence into the flat local mirror
  3 deck           : build / lint / byte-check the 57-page deck
  4 upload_deck    : push the deck to the remote 05_report/
  5 remote_audits  : 332 figures, 333 docs, 334 archive keys, 335 audit,
                     118 project audit, archive #1, 336 final gate,
                     archive #2, final md5
  6 local_sync     : tgz -> extract/sync/verify -> packed verify

333/334 are NOT idempotent; a resumed chain MUST use --skip-written.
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
WORK = os.path.join(ROOT, "_work", "v344")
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
    pats = ["32*_v344*.py", "33*_v344*.py", "328_pusht_tdb.py",
            "run_v344_*.sh", "prep_v344_local.py",
            "build_deck_v344.py", "finish_v344_all.py"]
    out = []
    for pat in pats:
        out += glob.glob(os.path.join(WORK, pat))
    return sorted(set(out))


def stage_upload_scripts():
    ss = all_scripts()
    log("uploading %d v3.44 scripts" % len(ss))
    # Local glob yields 22 v3.44 scripts (328_pusht_tdb.py is derived on the
    # remote only and may be absent locally); leave a little headroom.
    assert len(ss) >= 18, "unexpected script count %d" % len(ss)
    scp(ss, "%s:%s/scripts/" % (REM, RR))
    rc, out = ssh("cd %s && .venv/bin/python -m py_compile "
                  "scripts/32*_v344*.py scripts/33*_v344*.py "
                  "scripts/328_pusht_tdb.py && echo REMOTE_COMPILE_OK" % RR)
    assert "REMOTE_COMPILE_OK" in out, out[-500:]


def stage_prep():
    run([sys.executable, os.path.join(WORK, "prep_v344_local.py")],
        cwd=ROOT, timeout=1800)


def stage_deck():
    run([sys.executable, os.path.join(WORK, "build_deck_v344.py")],
        cwd=ROOT, timeout=3600)


def stage_upload_deck():
    scp(DECK, "%s:%s/05_report/PJ7_v3_Pre_CAC.pptx" % (REM, RR))
    rc, out = ssh("cd %s && md5sum 05_report/PJ7_v3_Pre_CAC.pptx" % RR)
    log("remote deck md5: " + out.strip())


def stage_remote_audits():
    skip = "--skip-written" in sys.argv
    if skip:
        log("RESUME: 333/334 already written; skipped on purpose")
        head = ""
    else:
        head = ("echo '=== 332 figures ===' && "
                ".venv/bin/python scripts/332_v344_figure.py && "
                "echo '=== 333 finalize ===' && "
                ".venv/bin/python scripts/333_v344_finalize.py && "
                "echo '=== 334 archive keys ===' && "
                ".venv/bin/python scripts/334_v344_archive.py && "
                "echo '=== 338 disclosure append ===' && "
                ".venv/bin/python scripts/338_v344_disclosure_append.py && ")
    # With --skip-written, head == "" so the chain starts at 335 and NEVER
    # re-runs the non-idempotent 332 / 333 / 334 / 338.
    chain = (
        "cd %s && " % RR + head +
        "echo '=== 335 v344 audit ===' && "
        ".venv/bin/python scripts/335_v344_audit.py && "
        "echo '=== 118 project audit ===' && "
        ".venv/bin/python scripts/118_final_audit.py && "
        "echo '=== archive #1 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== 336 final gate ===' && "
        ".venv/bin/python scripts/336_v344_final_gate.py && "
        "echo '=== archive #2 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== final md5 ===' && md5sum pj7_v321_final.tgz")
    rc, out = ssh(chain)
    assert "V344 AUDIT" in out and "V344 FINAL GATE" in out, \
        "audit / gate output missing"
    assert out.count("key_missing_total 0") >= 2, "archive key missing"
    assert "V344 AUDIT " in out and " all_pass True" in out, \
        "v344 audit did not pass"
    assert "V344 FINAL GATE " in out and " passed True" in out, \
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

    au = json.loads(blob["06_pusht/v344_audit.json"])
    ga = json.loads(blob["06_pusht/v344_final_gate.json"])
    fa = json.loads(blob["06_pusht/v321_final_audit.json"])
    V = json.loads(blob["06_pusht/v344_verdict.json"])
    log("packed V344 AUDIT %d/%d | FINAL GATE %d/%d | 118 %d/%d" %
        (au["n_pass"], au["n_checks"], ga["n_pass"], ga["n_checks"],
         fa["n_pass"], fa["n_checks"]))
    assert au["all_pass"] and ga["passed"] and fa["all_pass"]
    assert au["episodes_run"] == 0
    assert V["episodes_run_by_this_script"] == 0

    # v3.44 zero-EFFECT-episode declarations are heterogeneous by design.
    # Certificates from OFFLINE ASSET GENERATION must NOT be judged by their
    # asset-generation episode count (boot = 60); use the explicit
    # effect_estimation_episodes_run field plus the episode_kind tag so the
    # 60 offline-generation episodes are never mistaken for effect episodes.
    # Every file is named explicitly with its field: a missing field FAILS.
    zero_episode = {
        "v344_tdb_novelty_certificate.json": ("episodes_run", None),
        "v344_tdb_preregistration.json": ("episodes_run", None),
        "v344_prereg_rev0_superseded.json": ("episodes_run", None),
        "v344_runner_derivation.json": ("episodes_run", None),
        "v344_asset_generation_incident.json":
            ("effect_estimation_episodes_run_before_revision", None),
        "v344_gate_check_correction.json":
            ("episodes_run_by_this_script", None),
        "v344_boot_library_certificate.json":
            ("effect_estimation_episodes_run",
             "OFFLINE_ASSET_GENERATION_NOT_EFFECT_EVALUATION"),
        "v344_teacher_library_certificate.json":
            ("effect_estimation_episodes_run",
             "OFFLINE_ASSET_GENERATION_NOT_EFFECT_EVALUATION"),
    }
    for f, (key, kind) in zero_episode.items():
        d = json.loads(blob["06_pusht/" + f])
        assert key in d and d[key] == 0, (f, key, d.get(key))
        if kind is not None:
            assert d.get("episode_kind") == kind, (f, "episode_kind")

    # v3.44 REALLY ran episodes: all 10 paired result files must be packed.
    results = [k for k in blob if re.fullmatch(
        r"06_pusht/v344_(cal|D[12]|B[12])_(OFF|ON)\.json", k)]
    assert len(results) == 10, "packed result files %d" % len(results)
    log("packed v3.44 paired result files %d" % len(results))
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
    assert len(slides) == 57 and not svg
    assert len(foot) >= 55 and all(x == 57 for x in foot if x >= 30)
    for pg in (55, 56):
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
    log("packed deck 57 slides / svg 0 / footers /57 / pages 55,56 300 DPI")

    rep = blob["05_report/PJ7_FINAL_REPORT_v321.md"].decode("utf-8")
    sta = blob["05_report/FINAL_STATUS_v321.md"].decode("utf-8")
    rdm = blob["05_report/README_v3.md"].decode("utf-8")
    assert "## 10.43 v3.44" in rep and "## 21. v3.44" in sta
    assert "- v3.44 新增" in rdm
    assert "确实跑了 episode" in rep and "一字未改" in rep
    assert "45/60 = 75%" in rep and "17/20" in rep and "Tier 1" in rep
    for f in ("05_report/fig_v3_v344_tdb.png",
              "05_report/fig_v3_v344_blind.png",
              "05_report/ppt_v344a.png", "05_report/ppt_v344b.png"):
        im = Image.open(io.BytesIO(blob[f]))
        assert im.size[0] >= 3000
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5
    nev = len([k for k in blob if "v344_" in k])
    log("packed v3.44 evidence files %d" % nev)
    assert nev >= 20
    log("PACKED V344 VERIFY PASS")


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
        json.dump(dict(version="V344 FINISH ALL", stages_done=done,
                       start=start,
                       deck_md5=hashlib.md5(
                           open(DECK, "rb").read()).hexdigest(),
                       tgz_md5=hashlib.md5(
                           open(TGZ, "rb").read()).hexdigest(),
                       finished=time.strftime("%Y-%m-%d %H:%M:%S")),
                  f, ensure_ascii=False, indent=2)
    log("V344 ALL FINISHED")


if __name__ == "__main__":
    main()
