#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.48 CLC delivery orchestrator -- FINAL CLOSURE.  ZERO episodes.

Stages (ORDER IS STRICT):
  1 upload_scripts : push every _work/v348/*.py (except tmp_*) and the four
                     run_v348_*.sh shells to the remote scripts/ directory,
                     so the archived code IS the executed code.
  2 remote_audits  : 415 v3.48 audit -> 118 project audit -> archive #1
                     -> 416 final gate -> archive #2 -> final md5
  3 local_sync     : scp tgz -> prep_v348_local.py -> extract_v321.py
                     -> sync_v321.py -> verify_v321.py -> packed_verify()

This chain NEVER executes any run_v348_*.sh and NEVER invokes a runner.
The ONE pre-registered blind test (80 paired seeds) was already run once
and is NEVER re-run, extended or rescued here.  415 / 416 / 419-422 and
this wrapper are zero-episode by construction.

HONESTY (must not be blurred by an all-green chain): the published verdict
is TIER-3 NEGATIVE (2/5), OFF 58/80 -> ON 46/80, Delta = -0.1500,
McNemar p = 0.04277395, 95% CI [-0.264491, -0.004531] (does NOT cross 0).
C2 passed with a NEGATIVE delta => a statistically significant WORSENING,
NOT an improvement.  The pre-blind prediction was WRONG and is published
verbatim.  Audit all-green / archive md5 consistency / mechanism activation
/ literature grounding are NOT effect improvements.  The 65-page deck is
still PENDING; the shipped deck stays the 63-page v3.47 build.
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
WORK = os.path.join(ROOT, "_work", "v348")
RES = os.path.join(ROOT, "results")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"
TGZ = os.path.join(RES, "pj7_v321_final.tgz")
DECK = os.path.join(RES, "PJ7_v3_Pre_CAC.pptx")
RESULT = os.path.join(WORK, "finish_all_result.json")
BOUND = "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升"

ZERO_CERTS = [
    "v348_literature_certificate.json", "v348_bearing_diagnosis.json",
    "v348_clc_novelty_certificate.json", "v348_clc_preregistration.json",
    "v348_runner_derivation.json", "v348_probe_verdict.json",
    "v348_bit_identity_check.json", "v348_stage2_gate.json",
    "v348_stage2_gate_rev0.json", "v348_gate_correction.json",
    "v348_prediction.json", "v348_meta_history.json",
    "v348_dev_descriptive.json", "v348_verdict.json",
    "v348_meta_final.json", "v348_finalize_incident.json",
    "v348_audit_rev0.json", "v348_audit.json",
    "v348_audit_correction.json", "v348_figure_correction.json",
    "v348_figure_revision2.json", "v348_final_gate.json",
]
FIGS = ["05_report/fig_v3_v348_clc.png",
        "05_report/fig_v3_v348_meta.png",
        "05_report/ppt_v348a.png", "05_report/ppt_v348b.png"]
ADDENDA = [
    "scripts/419_v348_spin_diagnosis.py",
    "scripts/420_v348_audit_correction.py",
    "scripts/421_v348_figure_correction.py",
    "scripts/422_v348_figure_revision2.py",
    "06_pusht/v348_audit_rev0.json",
    "06_pusht/v348_audit_correction.json",
    "06_pusht/v348_figure_correction.json",
    "06_pusht/v348_figure_revision2.json",
]


def log(msg):
    print("[%s] %s" % (time.strftime("%H:%M:%S"), msg), flush=True)


def run(args, cwd=None, timeout=3600, check=True):
    log("RUN " + " ".join(str(a) for a in args)[:240])
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                       timeout=timeout)
    out = (r.stdout or "") + (r.stderr or "")
    if out.strip():
        log("OUT " + out.strip()[-1500:])
    if check and r.returncode != 0:
        raise RuntimeError("command failed rc=%d: %s" %
                           (r.returncode, args))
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
    sh = glob.glob(os.path.join(WORK, "run_v348_*.sh"))
    ss = sorted(set(py + sh))
    assert len(ss) >= 24, "unexpected script count %d" % len(ss)
    log("uploading %d v3.48 scripts/shells" % len(ss))
    scp(ss, "%s:%s/scripts/" % (REM, RR))
    cmd = ("cd %s && .venv/bin/python -c \"import glob,py_compile;"
           "fs=sorted(set(glob.glob('scripts/*v348*.py')+"
           "glob.glob('scripts/404_pusht_clc.py')));"
           "[py_compile.compile(f,doraise=True) for f in fs];"
           "print('REMOTE_COMPILE_OK',len(fs))\"" % RR)
    rc, out = ssh(cmd)
    assert "REMOTE_COMPILE_OK" in out, out[-600:]
    log("remote compile OK (zero episodes)")


def stage_remote_audits():
    chain = (
        "cd %s && " % RR +
        "echo '=== 415 v348 audit (final state) ===' && "
        ".venv/bin/python scripts/415_v348_audit.py && "
        "echo '=== 118 project audit ===' && "
        ".venv/bin/python scripts/118_final_audit.py && "
        "echo '=== archive #1 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== 416 v348 final gate ===' && "
        ".venv/bin/python scripts/416_v348_final_gate.py && "
        "echo '=== archive #2 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== final md5 ===' && md5sum pj7_v321_final.tgz")
    rc, out = ssh(chain)
    assert "V348 AUDIT" in out and "all_pass True" in out, \
        "415 audit did not pass"
    assert "AUDIT 167 / 167 pass" in out, "118 project audit did not pass"
    assert "V348 FINAL GATE" in out and "passed True" in out, \
        "416 final gate did not pass"
    assert out.count("key_missing_total 0") >= 2, "archive key missing"
    log("stage-2 audit / project audit / gate / 2 archives / md5 OK")


def stage_local_sync():
    scp("%s:%s/pj7_v321_final.tgz" % (REM, RR), TGZ)
    log("tgz md5 " + hashlib.md5(open(TGZ, "rb").read()).hexdigest())
    run([sys.executable, os.path.join(WORK, "prep_v348_local.py")],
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

    au = json.loads(blob["06_pusht/v348_audit.json"])
    ga = json.loads(blob["06_pusht/v348_final_gate.json"])
    fa = json.loads(blob["06_pusht/v321_final_audit.json"])
    V = json.loads(blob["06_pusht/v348_verdict.json"])
    M = json.loads(blob["06_pusht/v348_meta_final.json"])
    spec = json.loads(blob["06_pusht/v348_clc_preregistration.json"])
    pred = json.loads(blob["06_pusht/v348_prediction.json"])

    assert au.get("all_pass") is True, "v348 audit all_pass not True"
    assert ga.get("passed") is True, "v348 final gate passed not True"
    assert fa.get("all_pass") is True, "118 project audit all_pass not True"
    log("packed V348 AUDIT %s/%s | FINAL GATE %s/%s | 118 %s/%s" %
        (au.get("n_pass"), au.get("n_checks"), ga.get("n_pass"),
         ga.get("n_checks"), fa.get("n_pass"), fa.get("n_checks")))

    # ---- the published NEGATIVE verdict is byte-checked, not narrated ----
    pr = V["primary"]
    assert V["criteria"]["tier"] == "TIER-3 NEGATIVE (2/5)"
    assert pr["N"] == 80 and pr["off_success"] == 58 and \
        pr["on_success"] == 46
    assert abs(pr["delta"] + 0.15) < 1e-9
    assert abs(pr["mcnemar_exact_two_sided_p"] - 0.04277395) < 1e-6
    assert pr["n_gained"] == 9 and pr["n_lost"] == 21
    assert V["criteria"]["results"] == dict(
        C1=False, C2=True, C3=False, C4=False, C5=True)
    assert V["criteria"]["tier_rule"] == spec["tier_rule"]
    assert V["preregistration_content_self_sha256"] == \
        spec["content_self_sha256"], "pre-registration sha changed"
    assert V["prediction_check"]["prediction_hit"] is False, \
        "prediction error must be published"
    assert BOUND in V["honest_boundary"]
    assert len(M["rounds"]) == 6 and M["rule"]["cannot_change_any_tier"]
    assert pred["frozen_before_blind"] is True and \
        pred["not_a_gate"] is True
    log("packed verdict: OFF 58/80 -> ON 46/80 | Δ -0.1500 | "
        "p 0.04277395 | C1-C5 2/5 | TIER-3 NEGATIVE | prediction WRONG")

    # ---- zero-episode declarations on every v3.48 CERTIFICATE ---------
    for c in ZERO_CERTS:
        k = "06_pusht/" + c
        assert k in blob, "missing certificate " + k
        d = json.loads(blob[k])
        assert d.get("episodes_run",
                     d.get("episodes_run_by_this_script", 0)) == 0, \
            (k, "non-zero episode declaration")
    log("packed %d v3.48 certificates declare ZERO episodes" %
        len(ZERO_CERTS))

    # ---- 419-422 executed scripts AND their certificates archived -----
    for f in ADDENDA:
        assert f in blob and f in man["files_md5"], \
            "executed addendum not archived: " + f
    corr = json.loads(blob["06_pusht/v348_audit_correction.json"])
    assert corr["rev0"]["all_pass"] is False and \
        corr["fix"]["relaxation"] is False
    assert corr["registration_disclosure"]["first_run_aborted"] is True
    r2 = json.loads(blob["06_pusht/v348_figure_revision2.json"])
    assert r2["episodes_run"] == 0
    log("packed 419-422 scripts + rev0/correction/figure-revision certs OK")

    # ---- 40 paired shard files, each exactly 10 rows ------------------
    shards = [k for k in blob if re.fullmatch(
        r"06_pusht/v348_(CAL|D[12]|B[12])_(OFF|ON)_s\d+\.json", k)]
    assert len(shards) == 40, "packed shard count %d" % len(shards)
    for k in shards:
        assert len(json.loads(blob[k])["rows"]) == 10, k
    log("packed v3.48 paired shards %d x 10 rows OK" % len(shards))

    # ---- four 300 DPI figures -----------------------------------------
    for f in FIGS:
        im = Image.open(io.BytesIO(blob[f]))
        assert im.size[0] >= 3000, (f, im.size)
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5, f
    log("packed 4 figures all 300 DPI")

    # ---- 63-page deck UNCHANGED (no false 65-page claim) --------------
    d = blob["05_report/PJ7_v3_Pre_CAC.pptx"]
    assert md5b(d) == md5b(open(DECK, "rb").read()), "packed deck differs"
    z = zipfile.ZipFile(io.BytesIO(d))
    slides = [n for n in z.namelist()
              if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    assert len(slides) == 63, "deck slide count %d" % len(slides)
    log("packed deck 63 slides (v3.47 build preserved)")

    # ---- report / status / README: honest negative narrative ----------
    rep = blob["05_report/PJ7_FINAL_REPORT_v321.md"].decode("utf-8")
    sta = blob["05_report/FINAL_STATUS_v321.md"].decode("utf-8")
    rdm = blob["05_report/README_v3.md"].decode("utf-8")
    assert "## 10.47 v3.48" in rep and "## 25. v3.48" in sta
    assert "- v3.48 新增" in rdm
    for nm, t in (("report", rep), ("status", sta), ("readme", rdm)):
        assert BOUND in t, nm + " missing honest Δ boundary"
        assert ("显著变差" in t or "显著有害" in t), \
            nm + " missing significant-HARM narrative"
    assert "p<0.05 且 Δ<0" in rep, "C2-pass/negative-delta boundary missing"
    assert "预测错了" in rep, "prediction error not published"
    assert "不能改 Tier" in rep or "不能改 Tier" in sta
    assert "DCDP" in rep and "2603.01953" in rep
    assert "尚未补入" in rep and "63 页" in rep, \
        "pending 65-page deck not honestly disclosed"
    assert "17/20 vs 7/20" in rep and "p=0.012939" in rep and \
        "Tier 1" in rep, "historical Tier 1 altered"
    assert "审计全绿" in rep, "audit-all-green boundary missing"
    log("packed docs: significant HARM / prediction wrong / historical "
        "Tier 1 untouched / pending deck disclosed")

    nev = len([k for k in blob if "v348_" in k])
    log("packed v3.48 evidence files %d" % nev)
    assert nev >= 55
    log("PACKED V348 VERIFY PASS")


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
    with open(RESULT, "w", encoding="utf-8") as f:
        json.dump(dict(version="V348 FINISH ALL", stages_done=done,
                       start=start,
                       deck_md5=hashlib.md5(
                           open(DECK, "rb").read()).hexdigest(),
                       tgz_md5=hashlib.md5(
                           open(TGZ, "rb").read()).hexdigest(),
                       published_verdict="TIER-3 NEGATIVE (2/5)",
                       published_delta=-0.1500,
                       effect_improvement=False,
                       finished=time.strftime("%Y-%m-%d %H:%M:%S")),
                  f, ensure_ascii=False, indent=2)
    log("V348 ALL FINISHED")
    log("REMINDER: this chain is all-green but that is NOT an effect "
        "improvement; v3.48 is a statistically significant WORSENING.")
    print("episodes_run_by_this_script: 0")


if __name__ == "__main__":
    main()
