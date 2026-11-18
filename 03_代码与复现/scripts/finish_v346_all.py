#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.46 TBF delivery orchestrator (local -> remote archive -> local mirror).

Stages:
  1 upload_scripts : push every v3.46 script + the three local builders
  2 figures        : 367 generates the four 300 DPI PNGs on the REMOTE
                     (MUST precede prep/deck: the deck embeds two of them)
  3 prep           : stage v3.46 evidence into the flat local mirror and
                     mirror ppt_v346a/b.png into PJ7_v3_Pre/assets/
  4 deck           : build / lint / byte-check the 61-page deck
  5 upload_deck    : push the deck to the remote 05_report/
  6 remote_audits  : 373 narrative-correction disclosure, 368 docs,
                     369 archive keys, 371 audit, 118 project audit,
                     archive #1, 372 final gate, archive #2, final md5
  7 local_sync     : tgz -> extract/sync/verify -> packed verify

STAGE 6 ORDER (per spec):
  373 -> 368 -> 369 -> 371 -> 118 -> archive #1 -> 372 -> archive #2
  -> final md5
373/368/369 are NOT idempotent; a resumed chain MUST use --skip-written,
which drops the 373/368/369 head, runs 374 (audit-implementation
correction disclosure) and starts the audit chain at 371.
373 discloses the post-verdict narrative correction (verdict language must
come from TIER, never from delta sign) BEFORE any documentation is written.

The chain NEVER executes any run_v346_*.sh and NEVER invokes a runner: it
runs ONLY figure / documentation / archive-key / audit / archive / md5
scripts.  These delivery scripts are zero-episode by construction.
371_v346_audit.py and 372_v346_final_gate.py are written by the main agent;
this file only CALLS them by name and does not create them.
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
WORK = os.path.join(ROOT, "_work", "v346")
RES = os.path.join(ROOT, "results")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"
DECK = os.path.join(RES, "PJ7_v3_Pre_CAC.pptx")
TGZ = os.path.join(RES, "pj7_v321_final.tgz")
RESULT = os.path.join(WORK, "finish_all_result.json")

TBF_FIELDS = ("enabled", "plans", "plans_with_dual", "dual_rollouts",
              "belief_updates", "votes_main", "votes_alt",
              "belief_nonprior_plans", "final_belief")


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
    pats = ["36*_v346*.py", "37*_v346*.py", "370_pusht_tbf.py",
            "run_v346_*.sh", "prep_v346_local.py",
            "build_deck_v346.py", "finish_v346_all.py"]
    out = []
    for pat in pats:
        out += glob.glob(os.path.join(WORK, pat))
    return sorted(set(out))


def stage_upload_scripts():
    ss = all_scripts()
    log("uploading %d v3.46 scripts" % len(ss))
    # 360-369 + 371/372 (main agent) + the 4 run_v346_*.sh + 3 builders.
    # 370_pusht_tbf.py is derived on the remote by 362 and may be absent
    # locally; leave headroom.  ref_* and 110_frozen.py are NOT matched.
    assert len(ss) >= 12, "unexpected script count %d" % len(ss)
    scp(ss, "%s:%s/scripts/" % (REM, RR))
    # Compile via an in-process glob so an empty 37* glob cannot break the
    # command (shell would otherwise pass a literal pattern to py_compile).
    compile_cmd = (
        "cd %s && .venv/bin/python -c "
        "\"import glob,py_compile; "
        "fs=sorted(set(glob.glob('scripts/36*_v346*.py')+"
        "glob.glob('scripts/37*_v346*.py')+"
        "glob.glob('scripts/370_pusht_tbf.py'))); "
        "[py_compile.compile(f,doraise=True) for f in fs]; "
        "print('REMOTE_COMPILE_OK',len(fs))\"" % RR)
    rc, out = ssh(compile_cmd)
    assert "REMOTE_COMPILE_OK" in out, out[-500:]


def stage_figures():
    """Generate the four v3.46 300 DPI figures on the REMOTE before `prep`
    downloads them and BEFORE the 61-page deck is built.

    This ordering is REQUIRED: build_deck_v346.py embeds
    assets/ppt_v346a.png and assets/ppt_v346b.png, which are produced by 367.
    Running 367 here exactly once also keeps the archived PNGs byte-identical
    to the ones embedded in the deck.
    """
    rc, out = ssh("cd %s && .venv/bin/python scripts/367_v346_figure.py" % RR)
    assert "episodes_run_by_this_script: 0" in out, out[-600:]
    log("367 figures generated on remote (zero episodes)")


def stage_prep():
    run([sys.executable, os.path.join(WORK, "prep_v346_local.py")],
        cwd=ROOT, timeout=1800)


def stage_deck():
    run([sys.executable, os.path.join(WORK, "build_deck_v346.py")],
        cwd=ROOT, timeout=3600)


def stage_upload_deck():
    scp(DECK, "%s:%s/05_report/PJ7_v3_Pre_CAC.pptx" % (REM, RR))
    rc, out = ssh("cd %s && md5sum 05_report/PJ7_v3_Pre_CAC.pptx" % RR)
    log("remote deck md5: " + out.strip())


def stage_remote_audits():
    skip = "--skip-written" in sys.argv
    if skip:
        log("RESUME: 373/368/369 already written; skipped on purpose")
        # 374 discloses the 371 implementation-bug correction and MUST run
        # before the corrected 371 audit is re-run (it reads the failed
        # 67/70 audit certificate as evidence).
        head = ("echo '=== 374 audit correction ===' && "
                ".venv/bin/python scripts/374_v346_audit_correction.py && ")
    else:
        head = ("echo '=== 373 narrative correction ===' && "
                ".venv/bin/python scripts/373_v346_narrative_correction.py && "
                "echo '=== 368 finalize ===' && "
                ".venv/bin/python scripts/368_v346_finalize.py && "
                "echo '=== 369 archive keys ===' && "
                ".venv/bin/python scripts/369_v346_archive.py && ")
    # With --skip-written, head == "" so the chain starts at 371 and NEVER
    # re-runs the non-idempotent 373 / 368 / 369.  NO 338-style append, NO
    # run_v346_*.sh, NO runner.  Only audit / archive / docs / md5.
    chain = (
        "cd %s && " % RR + head +
        "echo '=== 371 v346 audit ===' && "
        ".venv/bin/python scripts/371_v346_audit.py && "
        "echo '=== 118 project audit ===' && "
        ".venv/bin/python scripts/118_final_audit.py && "
        "echo '=== archive #1 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== 372 final gate ===' && "
        ".venv/bin/python scripts/372_v346_final_gate.py && "
        "echo '=== archive #2 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== final md5 ===' && md5sum pj7_v321_final.tgz")
    rc, out = ssh(chain)
    assert "V346 AUDIT" in out and "V346 FINAL GATE" in out, \
        "audit / gate output missing"
    assert out.count("key_missing_total 0") >= 2, "archive key missing"
    assert "V346 AUDIT " in out and " all_pass True" in out, \
        "v346 audit did not pass"
    assert "V346 FINAL GATE " in out and " passed True" in out, \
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

    au = json.loads(blob["06_pusht/v346_audit.json"])
    ga = json.loads(blob["06_pusht/v346_final_gate.json"])
    fa = json.loads(blob["06_pusht/v321_final_audit.json"])
    V = json.loads(blob["06_pusht/v346_verdict.json"])
    nc = json.loads(blob["06_pusht/v346_narrative_correction.json"])
    ac = json.loads(blob["06_pusht/v346_audit_correction.json"])
    assert nc["episodes_run"] == 0 and ac["episodes_run"] == 0
    vsha = hashlib.sha256(
        blob["06_pusht/v346_verdict.json"]).hexdigest()
    assert nc["frozen_verdict_sha256"] == vsha, \
        "narrative certificate no longer matches frozen verdict bytes"
    assert ac["frozen_verdict_sha256"] == vsha, \
        "audit correction certificate no longer matches verdict bytes"
    assert nc["published_tier"] == V["criteria"]["tier"]
    assert ac["published_tier"] == V["criteria"]["tier"]
    assert ac["failed_check_count"] == 3
    log("packed V346 AUDIT %d/%d | FINAL GATE %d/%d | 118 %d/%d" %
        (au["n_pass"], au["n_checks"], ga["n_pass"], ga["n_checks"],
         fa["n_pass"], fa["n_checks"]))
    assert au["all_pass"] and ga["passed"] and fa["all_pass"]
    assert au["episodes_run"] == 0
    assert V["episodes_run_by_this_script"] == 0

    # v3.46 zero-episode declarations are UNIFORM and follow the REAL
    # producers: 360/361/362/365 write `episodes_run = 0`; 363 writes
    # `effect_episodes_run = 0`; 364/366 write
    # `episodes_run_by_this_script = 0`; 371/372 (audit / final gate) declare
    # `episodes_run = 0`.  A missing field FAILS loudly (no silent default).
    zero_episode = {
        "v346_bearing_diagnosis.json": "episodes_run",
        "v346_tbf_novelty_certificate.json": "episodes_run",
        "v346_tbf_preregistration.json": "episodes_run",
        "v346_runner_derivation.json": "episodes_run",
        "v346_probe_verdict.json": "effect_episodes_run",
        "v346_bit_identity_check.json": "episodes_run_by_this_script",
        "v346_dev_descriptive.json": "episodes_run_by_this_script",
        "v346_stage2_gate.json": "episodes_run",
        "v346_verdict.json": "episodes_run_by_this_script",
        "v346_narrative_correction.json": "episodes_run",
        "v346_audit_correction.json": "episodes_run",
        "v346_audit.json": "episodes_run",
        "v346_final_gate.json": "episodes_run",
    }
    for f, key in zero_episode.items():
        d = json.loads(blob["06_pusht/" + f])
        assert key in d and d[key] == 0, (f, key, d.get(key))

    # v3.46 REALLY ran episodes: all 10 paired result files must be packed,
    # each with 40 rows.  NOTE: the OFF arm of the blind/DEV shells runs the
    # FROZEN 110 (no `tbf` field), while the ON arm (and CAL OFF) runs the
    # derived 370 which appends a `tbf` dict.  So we validate the `tbf`
    # structure WHERE PRESENT and never demand it on every row of all 10
    # files -- demanding it would be a false failure on frozen-110 rows.
    results = [k for k in blob if re.fullmatch(
        r"06_pusht/v346_(cal|D[12]|B[12])_(OFF|ON)\.json", k)]
    assert len(results) == 10, "packed result files %d" % len(results)
    log("packed v3.46 paired result files %d" % len(results))
    for k in results:
        d = json.loads(blob[k])
        assert len(d["rows"]) == 40, k
        for row in d["rows"]:
            t = row.get("tbf")
            if isinstance(t, dict):
                assert all(x in t for x in TBF_FIELDS), k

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
    assert len(slides) == 61 and not svg
    assert len(foot) >= 59 and all(x == 61 for x in foot if x >= 30)
    for pg in (60, 61):
        rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
        tgt = [t for t in re.findall(r'Target="([^"]+)"',
                                     z.read(rel).decode("utf-8", "ignore"))
               if "media/" in t]
        assert len(tgt) == 1 and tgt[0].lower().endswith(".png"), tgt
        raw = z.read("ppt/slides/" + tgt[0])
        assert raw[:8] == b"\x89PNG\r\n\x1a\n"
        im = Image.open(io.BytesIO(raw))
        assert im.size[0] >= 3000 and im.size[1] >= 1500
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5
    log("packed deck 61 slides / svg 0 / footers /61 / pages 60,61 300 DPI")

    rep = blob["05_report/PJ7_FINAL_REPORT_v321.md"].decode("utf-8")
    sta = blob["05_report/FINAL_STATUS_v321.md"].decode("utf-8")
    rdm = blob["05_report/README_v3.md"].decode("utf-8")
    assert "## 10.45 v3.46" in rep and "## 23. v3.46" in sta
    assert "- v3.46 新增" in rdm
    assert "一字未改" in rep and "45/60 = 75%" in rep
    assert "17/20" in rep and "Tier 1" in rep
    assert "审计全绿" in rep and "本轮改的是承重变量" in rep
    # Narrative requirement: falsifying a load-bearing hypothesis, not just
    # "another TIER-3 negative".
    assert "证伪" in rep and "承重假设" in rep and "归档 md5 一致" in rep
    for f in ("05_report/fig_v3_v346_tbf.png",
              "05_report/fig_v3_v346_blind.png",
              "05_report/ppt_v346a.png", "05_report/ppt_v346b.png"):
        im = Image.open(io.BytesIO(blob[f]))
        assert im.size[0] >= 3000
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5
    nev = len([k for k in blob if "v346_" in k])
    log("packed v3.46 evidence files %d" % nev)
    assert nev >= 15
    log("PACKED V346 VERIFY PASS")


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
          ("figures", stage_figures),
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
        json.dump(dict(version="V346 FINISH ALL", stages_done=done,
                       start=start,
                       deck_md5=hashlib.md5(
                           open(DECK, "rb").read()).hexdigest(),
                       tgz_md5=hashlib.md5(
                           open(TGZ, "rb").read()).hexdigest(),
                       finished=time.strftime("%Y-%m-%d %H:%M:%S")),
                  f, ensure_ascii=False, indent=2)
    log("V346 ALL FINISHED")


if __name__ == "__main__":
    main()
