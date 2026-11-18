#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.49 IBC delivery orchestrator -- FINAL CLOSURE.  ZERO episodes.

Stages (ORDER IS STRICT):
  1 upload_scripts : push every _work/v349/*.py (except tmp_*) and the four
                     run_v349_*.sh shells to remote scripts/, so the
                     archived code IS the executed code.
  2 remote_audits  : 442 v3.49 audit -> 118 project audit -> archive #1
                     -> 443 final gate -> archive #2 -> final md5
  3 local_sync     : scp tgz -> prep_v349_local.py -> extract_v321.py
                     -> sync_v321.py -> verify_v321.py -> packed_verify()

This chain NEVER executes any run_v349_*.sh and NEVER invokes a runner.
The ONE pre-registered blind test (80 paired seeds, all-new pool) was
already run once and is NEVER re-run, extended or rescued here.

HONESTY: the verdict is read DYNAMICALLY from the packed certificate.  An
all-green chain / archive md5 consistency / mechanism activation /
literature grounding / attribution hit are NOT effect improvements.
p<0.05 with Delta<0 is a statistically significant WORSENING.  A wrong
pre-blind prediction is published, not hidden.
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
WORK = os.path.join(ROOT, "_work", "v349")
RES = os.path.join(ROOT, "results")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"
TGZ = os.path.join(RES, "pj7_v321_final.tgz")
DECK = os.path.join(RES, "PJ7_v3_Pre_CAC.pptx")
RESULT = os.path.join(WORK, "finish_all_result.json")
BOUND = "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升"

ZERO_CERTS = [
    "v349_literature_certificate.json", "v349_bearing_diagnosis.json",
    "v349_orthogonality_certificate.json",
    "v349_ibc_preregistration.json", "v349_runner_derivation.json",
    "v349_probe_verdict.json", "v349_bit_identity_check.json",
    "v349_stage2_gate.json", "v349_prediction.json",
    "v349_meta_history.json", "v349_blind_started.json",
    "v349_dev_descriptive.json", "v349_verdict.json",
    "v349_meta_final.json", "v349_finalize.json", "v349_audit.json",
    "v349_final_gate.json",
]
FIGS = ["05_report/fig_v3_v349_ibc.png",
        "05_report/fig_v3_v349_meta.png",
        "05_report/ppt_v349a.png", "05_report/ppt_v349b.png"]
ADDENDA = [
    "scripts/430_v349_literature_certificate.py",
    "scripts/431_v349_bearing_diagnosis.py",
    "scripts/432_v349_spec.py",
    "scripts/433_v349_make_runner.py",
    "scripts/434_pusht_ibc.py",
    "scripts/435_v349_probe.py",
    "scripts/436_v349_pre_blind.py",
    "scripts/437_v349_meta.py",
    "scripts/438_v349_verdict.py",
    "scripts/439_v349_dev_descriptive.py",
    "scripts/440_v349_figure.py",
    "scripts/441_v349_finalize.py",
    "scripts/442_v349_audit.py",
    "scripts/443_v349_final_gate.py",
    "scripts/444_v349_archive.py",
    "scripts/prep_v349_local.py",
    "scripts/finish_v349_all.py",
]


def log(msg):
    print("[%s] %s" % (time.strftime("%H:%M:%S"), msg), flush=True)


def run(args, cwd=None, timeout=3600, check=True):
    log("RUN " + " ".join(str(a) for a in args)[:240])
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                       timeout=timeout, encoding="utf-8", errors="replace")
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
    sh = glob.glob(os.path.join(WORK, "run_v349_*.sh"))
    ss = sorted(set(py + sh))
    assert len(ss) >= 18, "unexpected script count %d" % len(ss)
    log("uploading %d v3.49 scripts/shells" % len(ss))
    scp(ss, "%s:%s/scripts/" % (REM, RR))
    cmd = ("cd %s && .venv/bin/python -c \"import glob,py_compile;"
           "fs=sorted(set(glob.glob('scripts/*v349*.py')+"
           "glob.glob('scripts/434_pusht_ibc.py')));"
           "[py_compile.compile(f,doraise=True) for f in fs];"
           "print('REMOTE_COMPILE_OK',len(fs))\"" % RR)
    rc, out = ssh(cmd)
    assert "REMOTE_COMPILE_OK" in out, out[-600:]
    log("remote compile OK (zero episodes)")


def stage_remote_audits():
    chain = (
        "cd %s && " % RR +
        "echo '=== 442 v349 audit (final state) ===' && "
        ".venv/bin/python scripts/442_v349_audit.py && "
        "echo '=== 118 project audit ===' && "
        ".venv/bin/python scripts/118_final_audit.py && "
        "echo '=== archive #1 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== 443 v349 final gate ===' && "
        ".venv/bin/python scripts/443_v349_final_gate.py && "
        "echo '=== archive #2 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== final md5 ===' && md5sum pj7_v321_final.tgz")
    rc, out = ssh(chain)
    assert "V349 AUDIT" in out and "all_pass True" in out, \
        "442 audit did not pass"
    assert re.search(r"AUDIT (\d+) / \1 pass", out), \
        "118 project audit did not pass"
    assert "V349 FINAL GATE" in out and "passed True" in out, \
        "443 final gate did not pass"
    assert out.count("key_missing_total 0") >= 2, "archive key missing"
    log("audit / project audit / gate / 2 archives / md5 OK")


def stage_local_sync():
    scp("%s:%s/pj7_v321_final.tgz" % (REM, RR), TGZ)
    log("tgz md5 " + hashlib.md5(open(TGZ, "rb").read()).hexdigest())
    run([sys.executable, os.path.join(WORK, "prep_v349_local.py")],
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

    au = json.loads(blob["06_pusht/v349_audit.json"])
    ga = json.loads(blob["06_pusht/v349_final_gate.json"])
    fa = json.loads(blob["06_pusht/v321_final_audit.json"])
    V = json.loads(blob["06_pusht/v349_verdict.json"])
    M = json.loads(blob["06_pusht/v349_meta_final.json"])
    spec = json.loads(blob["06_pusht/v349_ibc_preregistration.json"])
    pred = json.loads(blob["06_pusht/v349_prediction.json"])

    assert au.get("all_pass") is True, "v349 audit all_pass not True"
    assert ga.get("passed") is True, "v349 final gate passed not True"
    assert fa.get("all_pass") is True, "118 project audit all_pass not True"
    log("packed V349 AUDIT %s/%s | FINAL GATE %s/%s | 118 %s/%s" %
        (au.get("n_pass"), au.get("n_checks"), ga.get("n_pass"),
         ga.get("n_checks"), fa.get("n_pass"), fa.get("n_checks")))

    pr, cr = V["primary"], V["criteria"]
    assert pr["N"] == 80
    assert cr["n_pass"] == sum(cr["results"].values())
    assert V["criteria"]["tier_rule"] == spec["tier_rule"]
    assert V["preregistration_content_self_sha256"] == \
        spec["content_self_sha256"], "pre-registration sha changed"
    assert pred["frozen_before_blind"] is True
    assert pred["status"]["is_a_gate"] is False
    assert BOUND in V["honest_boundary"]
    assert "Δ" in V["honest_boundary"]
    assert len(M["rounds"]) == 7 and M["rule"]["cannot_change_any_tier"]
    assert M["rule_sha256"] == json.loads(
        blob["06_pusht/v349_meta_history.json"])["rule_sha256"]
    assert V["attribution_check"]["attribution_hit"] in (True, False)
    assert V["independent_recompute"]["match"] is True
    assert au["fifth_independent_recompute"]["published"]["tier"] == \
        cr["tier"]
    log("packed verdict: OFF %d/80 -> ON %d/80 | Δ %+.4f | p %.8f | "
        "C1-C5 %d/5 | %s | prediction_hit %s | attribution_hit %s" %
        (pr["off_success"], pr["on_success"], pr["delta"],
         pr["mcnemar_exact_two_sided_p"], cr["n_pass"], cr["tier"],
         V["prediction_check"]["prediction_hit"],
         V["attribution_check"]["attribution_hit"]))

    for c in ZERO_CERTS:
        k = "06_pusht/" + c
        assert k in blob, "missing certificate " + k
        d = json.loads(blob[k])
        assert d.get("episodes_run",
                     d.get("episodes_run_by_this_script", 0)) == 0, \
            (k, "non-zero episode declaration")
    log("packed %d v3.49 certificates declare ZERO episodes" %
        len(ZERO_CERTS))

    for f in ADDENDA:
        assert f in blob and f in man["files_md5"], \
            "executed script not archived: " + f
    log("packed %d executed v3.49 scripts archived byte-exact" %
        len(ADDENDA))

    shards = [k for k in blob if re.fullmatch(
        r"06_pusht/v349_(CAL|D[12]|B[12])_(OFF|ON)_s\d+\.json", k)]
    assert len(shards) == 40, "packed shard count %d" % len(shards)
    for k in shards:
        assert len(json.loads(blob[k])["rows"]) == 10, k
    log("packed v3.49 paired shards %d x 10 rows OK" % len(shards))

    for f in FIGS:
        im = Image.open(io.BytesIO(blob[f]))
        assert im.size[0] >= 3000, (f, im.size)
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
    assert "## 10.48 v3.49 IBC" in rep and "## 26. v3.49 IBC" in sta
    assert "- v3.49 新增" in rdm
    for nm, t in (("report", rep), ("status", sta), ("readme", rdm)):
        assert BOUND in t, nm + " missing honest Δ boundary"
    assert "ACPPO-Corr" in rep and "2609.36250" in rep
    assert "没有拿 v3.48 盲测结果调参" in rep
    assert ("H_B_signal" in rep or "H_A_selectivity" in rep)
    assert "17/20 vs 7/20" in rep and "p=0.012939" in rep and \
        "Tier 1" in rep, "historical Tier 1 altered"
    assert "审计全绿" in rep, "audit-all-green boundary missing"
    if pr["delta"] < 0 and cr["results"]["C2"]:
        for nm, t in (("report", rep), ("status", sta), ("readme", rdm)):
            assert ("显著变差" in t or "显著有害" in t), \
                nm + " missing significant-HARM narrative"
        assert "p<0.05 且 Δ<0" in rep, "negative-delta boundary missing"
        log("packed docs: statistically significant WORSENING disclosed")
    if V["prediction_check"]["prediction_hit"] is False:
        assert "预测错了" in rep, "prediction error not published"
        log("packed docs: wrong pre-blind prediction published")
    log("packed docs: attribution / no-tuning / historical Tier 1 OK")

    nev = len([k for k in blob if "v349_" in k])
    log("packed v3.49 evidence files %d" % nev)
    assert nev >= 60
    log("PACKED V349 VERIFY PASS")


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
    V = json.load(open(os.path.join(RES, "v349_verdict.json"),
                       encoding="utf-8"))
    with open(RESULT, "w", encoding="utf-8") as f:
        json.dump(dict(version="V349 FINISH ALL", stages_done=done,
                       start=start,
                       deck_md5=hashlib.md5(
                           open(DECK, "rb").read()).hexdigest(),
                       tgz_md5=hashlib.md5(
                           open(TGZ, "rb").read()).hexdigest(),
                       published_verdict=V["criteria"]["tier"],
                       published_delta=V["primary"]["delta"],
                       effect_improvement=False,
                       attribution_hit=V["attribution_check"][
                           "attribution_hit"],
                       finished=time.strftime("%Y-%m-%d %H:%M:%S")),
                  f, ensure_ascii=False, indent=2)
    log("V349 ALL FINISHED")
    log("REMINDER: this chain is all-green but that is NOT an effect "
        "improvement.  A positive Delta is not significance/Tier/improvement; "
        "p<0.05 with Delta<0 is a significant WORSENING.")
    print("episodes_run_by_this_script: 0")


if __name__ == "__main__":
    main()
