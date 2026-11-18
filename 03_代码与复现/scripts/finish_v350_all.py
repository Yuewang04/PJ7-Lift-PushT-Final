#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.50 TCA delivery orchestrator -- FINAL CLOSURE. ZERO episodes.

Stages (ORDER IS STRICT):
  1 upload_scripts : push every _work/v350/*.py and the run_v350_*.sh shells
                     so the archived code IS the executed code.
  2 remote_audits  : 464 archive patch -> 462 audit -> 118 project audit
                     -> archive #1 -> 463 final gate -> archive #2 -> md5
  3 local_sync     : scp tgz -> prep_v350_local.py -> extract_v321.py
                     -> sync_v321.py -> verify_v321.py -> packed_verify()

This chain NEVER executes any run_v350_*.sh and NEVER invokes a runner. The
ONE pre-registered blind test was already run once and is NEVER re-run.

An all-green chain is NOT an effect improvement.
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
WORK = os.path.join(ROOT, "_work", "v350")
RES = os.path.join(ROOT, "results")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"
TGZ = os.path.join(RES, "pj7_v321_final.tgz")
DECK = os.path.join(RES, "PJ7_v3_Pre_CAC.pptx")
RESULT = os.path.join(WORK, "finish_all_result.json")
BOUND = "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升"

ZERO_CERTS = [
    "v350_external_sources_certificate.json",
    "v350_bearing_diagnosis.json",
    "v350_orthogonality_certificate.json",
    "v350_tca_preregistration.json",
    "v350_runner_derivation.json",
    "v350_probe_verdict.json", "v350_preverdict_fix_incident.json",
    "v350_bit_identity_check.json",
    "v350_stage2_gate.json", "v350_prediction.json",
    "v350_meta_history.json", "v350_blind_started.json",
    "v350_dev_descriptive.json", "v350_verdict.json",
    "v350_meta_final.json",     "v350_finalize.json", "v350_audit.json",
    "v350_final_gate.json", "v350_postverdict_figure_fix.json",
    "v350_closure_structural_fix.json",
]
FIGS = ["05_report/fig_v3_v350_tca.png",
        "05_report/fig_v3_v350_meta.png",
        "05_report/ppt_v350a.png", "05_report/ppt_v350b.png"]
ADDENDA = [
    "scripts/450_v350_external_sources.py",
    "scripts/452_v350_spec.py",
    "scripts/453_v350_make_runner.py",
    "scripts/454_pusht_tca.py",
    "scripts/455_v350_probe.py",
    "scripts/456_v350_pre_blind.py",
    "scripts/457_v350_meta.py",
    "scripts/458_v350_verdict.py",
    "scripts/459_v350_dev_descriptive.py",
    "scripts/460_v350_figure.py",
    "scripts/461_v350_finalize.py",
    "scripts/462_v350_audit.py",
    "scripts/463_v350_final_gate.py",
    "scripts/464_v350_archive.py",
    "scripts/465_v350_preverdict_fix.py",
    "scripts/466_v350_postverdict_figure_fix.py",
    "scripts/467_v350_closure_structural_fix.py",
    "scripts/prep_v350_local.py",
    "scripts/finish_v350_all.py",
]


def log(msg):
    print("[%s] %s" % (time.strftime("%H:%M:%S"), msg), flush=True)


def run(args, cwd=None, timeout=3600, check=True):
    log("RUN " + " ".join(str(a) for a in args)[:220])
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                       timeout=timeout, encoding="utf-8", errors="replace")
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
    return run(args, check=check, timeout=3600)


def stage_upload_scripts():
    py = [p for p in glob.glob(os.path.join(WORK, "*.py"))
          if not os.path.basename(p).startswith("tmp_")]
    sh = glob.glob(os.path.join(WORK, "run_v350_*.sh"))
    ss = sorted(set(py + sh))
    assert len(ss) >= 18, "unexpected script count %d" % len(ss)
    log("uploading %d v3.50 scripts/shells" % len(ss))
    scp(ss, "%s:%s/scripts/" % (REM, RR))
    cmd = ("cd %s && .venv/bin/python -c \"import glob,py_compile;"
           "fs=sorted(set(glob.glob('scripts/*v350*.py')+"
           "glob.glob('scripts/454_pusht_tca.py')));"
           "[py_compile.compile(f,doraise=True) for f in fs];"
           "print('REMOTE_COMPILE_OK',len(fs))\"" % RR)
    rc, out = ssh(cmd)
    assert "REMOTE_COMPILE_OK" in out, out[-600:]
    log("remote compile OK (zero episodes)")


def stage_remote_audits():
    chain = (
        "cd %s && " % RR +
        "echo '=== 467 closure structural fix disclosure ===' && "
        ".venv/bin/python scripts/467_v350_closure_structural_fix.py && "
        "echo '=== 464 archive patch ===' && "
        ".venv/bin/python scripts/464_v350_archive.py && "
        "echo '=== 462 v350 audit ===' && "
        ".venv/bin/python scripts/462_v350_audit.py && "
        "echo '=== 118 project audit ===' && "
        ".venv/bin/python scripts/118_final_audit.py && "
        "echo '=== archive #1 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -20 && "
        "echo '=== 463 v350 final gate ===' && "
        ".venv/bin/python scripts/463_v350_final_gate.py && "
        "echo '=== archive #2 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -20 && "
        "echo '=== final md5 ===' && md5sum pj7_v321_final.tgz")
    rc, out = ssh(chain)
    assert "V350 CLOSURE STRUCTURAL FIX" in out, \
        "467 structural disclosure did not run"
    assert "V350 AUDIT" in out and "all_pass True" in out, \
        "462 audit did not pass"
    assert re.search(r"AUDIT (\d+) / \1 pass", out), \
        "118 project audit did not pass"
    assert "V350 FINAL GATE" in out and "passed True" in out, \
        "463 final gate did not pass"
    assert out.count("key_missing_total 0") >= 2, "archive key missing"
    log("audit / project audit / gate / 2 archives / md5 OK")


def stage_local_sync():
    scp("%s:%s/pj7_v321_final.tgz" % (REM, RR), TGZ)
    log("tgz md5 " + hashlib.md5(open(TGZ, "rb").read()).hexdigest())
    run([sys.executable, os.path.join(WORK, "prep_v350_local.py")],
        cwd=ROOT, timeout=3600)
    ext = os.path.join(RES, "_extract_v321")
    if os.path.isdir(ext):
        os.rename(ext, ext + "_prev_" + time.strftime("%Y%m%d_%H%M%S"))
        log("renamed old _extract_v321 staging tree")
    run([sys.executable, os.path.join(ROOT, "_work", "extract_v321.py")],
        cwd=ROOT, timeout=3600)
    run([sys.executable, os.path.join(ROOT, "_work", "sync_v321.py")],
        cwd=ROOT, timeout=3600)
    rc, out = run([sys.executable,
                   os.path.join(ROOT, "_work", "verify_v321.py")],
                  cwd=ROOT, timeout=3600)
    assert "VERIFY PASS" in out, "local md5 verification failed"
    packed_verify()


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

    au = json.loads(blob["06_pusht/v350_audit.json"])
    ga = json.loads(blob["06_pusht/v350_final_gate.json"])
    fa = json.loads(blob["06_pusht/v321_final_audit.json"])
    V = json.loads(blob["06_pusht/v350_verdict.json"])
    M = json.loads(blob["06_pusht/v350_meta_final.json"])
    spec = json.loads(blob["06_pusht/v350_tca_preregistration.json"])
    pred = json.loads(blob["06_pusht/v350_prediction.json"])
    lit = json.loads(blob["06_pusht/v350_external_sources_certificate.json"])

    assert au.get("all_pass") is True
    assert ga.get("passed") is True
    assert fa.get("all_pass") is True
    log("packed V350 AUDIT %s/%s | FINAL GATE %s/%s | 118 %s/%s" %
        (au.get("n_pass"), au.get("n_checks"), ga.get("n_pass"),
         ga.get("n_checks"), fa.get("n_pass"), fa.get("n_checks")))

    pr, cr = V["primary"], V["criteria"]
    assert pr["N"] == 80
    assert cr["n_pass"] == sum(cr["results"].values())
    assert cr["tier_rule"] == spec["tier_rule"]
    assert pred["prediction"]["frozen_before_blind"] is True
    assert "NOT a criterion" in pred["prediction"]["prediction_hit_rule"]
    assert len(M["rounds"]) == 8 and M["rule"]["cannot_change_any_tier"]
    assert M["rule_sha256"] == json.loads(
        blob["06_pusht/v350_meta_history.json"])["rule_sha256"]
    assert V["independent_recompute"]["match"] is True
    assert au["fifth_independent_recompute"]["match"] is True
    assert au["fifth_independent_recompute"]["published"]["tier"] == \
        cr["tier"]
    assert lit["n_source_files"] == 28 and lit["episodes_run"] == 0
    log("packed verdict: OFF %d/80 -> ON %d/80 | delta %+.4f | p %.8f | "
        "C1-C5 %d/5 | %s | prediction_hit %s" %
        (pr["off_success"], pr["on_success"], pr["delta"],
         pr["mcnemar_exact_two_sided_p"], cr["n_pass"], cr["tier"],
         V["prediction_check"]["prediction_hit"]))

    for c in ZERO_CERTS:
        k = "06_pusht/" + c
        assert k in blob, "missing certificate " + k
        d = json.loads(blob[k])
        assert d.get("episodes_run",
                     d.get("episodes_run_by_this_script", 0)) == 0, k
    log("packed %d v3.50 certificates declare ZERO episodes" %
        len(ZERO_CERTS))

    for f in ADDENDA:
        assert f in blob and f in man["files_md5"], \
            "executed script not archived: " + f
    log("packed %d executed v3.50 scripts archived byte-exact" %
        len(ADDENDA))

    shards = [k for k in blob if re.fullmatch(
        r"06_pusht/v350_(CAL|D[12]|B[12])_(OFF|ON)_s\d+\.json", k)]
    assert len(shards) == 40, "packed shard count %d" % len(shards)
    for k in shards:
        assert len(json.loads(blob[k])["rows"]) == 10, k
    log("packed v3.50 paired shards %d x 10 rows OK" % len(shards))

    for f in FIGS:
        im = Image.open(io.BytesIO(blob[f]))
        assert im.size[0] >= 2000, (f, im.size)
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5, f
    log("packed 4 figures all 300 DPI")

    d = blob["05_report/PJ7_v3_Pre_CAC.pptx"]
    assert md5b(d) == md5b(open(DECK, "rb").read()), "packed deck differs"
    z = zipfile.ZipFile(io.BytesIO(d))
    slides = [n for n in z.namelist()
              if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    assert len(slides) == 63, "deck slide count %d" % len(slides)
    log("packed deck 63 slides (v3.47 build preserved)")

    rep = blob["05_report/PJ7_FINAL_REPORT_v321.md"].decode("utf-8")
    sta = blob["05_report/FINAL_STATUS_v321.md"].decode("utf-8")
    rdm = blob["05_report/README_v3.md"].decode("utf-8")
    assert "## 10.49 v3.50 TCA" in rep and "## 27. v3.50 TCA" in sta
    assert "- v3.50 新增" in rdm
    for nm, t in (("report", rep), ("status", sta), ("readme", rdm)):
        assert BOUND in t, nm + " missing honest delta boundary"
    assert "arXiv:2506.07339" in rep and "diffusion_unet_hybrid_image_policy.py" in rep
    assert "17/20 vs 7/20" in rep and "p=0.012939" in rep and "Tier 1" in rep
    assert "没有提分" in rep
    if pr["delta"] < 0 and cr["results"]["C2"]:
        assert "统计显著的变差" in rep or "显著有害" in rep
        log("packed docs: statistically significant WORSENING disclosed")
    if V["prediction_check"]["prediction_hit"] is False:
        assert "预测错了" in rep
        log("packed docs: wrong pre-blind prediction published")
    log("packed docs: external sources / honest boundary / Tier 1 OK")

    nev = len([k for k in blob if "v350_" in k])
    log("packed v3.50 evidence files %d" % nev)
    assert nev >= 50
    log("PACKED V350 VERIFY PASS")


STAGES = [("upload_scripts", stage_upload_scripts),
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
    V = json.load(open(os.path.join(RES, "v350_verdict.json"),
                       encoding="utf-8"))
    with open(RESULT, "w", encoding="utf-8") as f:
        json.dump(dict(version="V350 FINISH ALL", stages_done=done,
                       start=start,
                       deck_md5=hashlib.md5(
                           open(DECK, "rb").read()).hexdigest(),
                       tgz_md5=hashlib.md5(
                           open(TGZ, "rb").read()).hexdigest(),
                       published_verdict=V["criteria"]["tier"],
                       published_delta=V["primary"]["delta"],
                       effect_improvement=False,
                       prediction_hit=V["prediction_check"][
                           "prediction_hit"],
                       finished=time.strftime("%Y-%m-%d %H:%M:%S")),
                  f, ensure_ascii=False, indent=2)
    log("V350 ALL FINISHED")
    log("REMINDER: all-green is NOT an effect improvement.")
    print("episodes_run_by_this_script: 0")


if __name__ == "__main__":
    main()
