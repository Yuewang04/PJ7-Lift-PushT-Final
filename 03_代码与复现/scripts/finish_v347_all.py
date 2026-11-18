#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.47 CEP delivery orchestrator (local -> remote archive -> local mirror).

Stages (ORDER IS STRICT):
  1 upload_scripts : push every v3.47 script + the shell scripts
  2 figures        : 386 generates the four 300 DPI PNGs on the REMOTE
                     (MUST precede prep/deck: the deck embeds two of them)
  3 prep           : stage v3.47 evidence into the flat local mirror and
                     mirror ppt_v347a/b.png into PJ7_v3_Pre/assets/
  4 deck           : build / lint / byte-check the 63-page deck
  5 upload_deck    : push the deck to the remote 05_report/
  6 remote_audits  : 387 docs, 388 archive keys, 392 audit, 118 project
                     audit, archive #1, 393 final gate, archive #2, final md5
  7 local_sync     : tgz -> extract/sync/verify -> packed verify

STAGE 6 ORDER (per spec):
  387 -> 388 -> 394_v347_audit_correction.py -> 392_v347_audit.py
  -> 118_final_audit.py -> archive #1 -> 393_v347_final_gate.py
  -> archive #2 -> final md5
387/388 are NOT idempotent; a resumed chain MUST use --skip-written, which
drops the 387/388 head and starts at 394 (the audit-implementation incident
disclosure, IDEMPOTENT) then 392.  394 MUST precede the corrected 392 because
392 asserts the disclosure certificate exists.  --from N resumes from stage N.

The chain NEVER executes any run_v347_*.sh and NEVER invokes a runner: it
runs ONLY figure / documentation / archive-key / audit / archive / md5
scripts.  These delivery scripts are zero-episode by construction.
392_v347_audit.py and 393_v347_final_gate.py are written by the main agent;
this file only CALLS them by name and does not create them.  The upload glob
(_work/v347/*.py) automatically sweeps in 379_v347_train_prediction.py,
392_v347_audit.py and 393_v347_final_gate.py -- none needs an explicit list
entry.  379 (the pre-blind falsifiable forecast, ALREADY executed on the
remote) is NEVER re-run by this chain; its certificate
v347_train_prediction.json is validated in packed_verify.

NARRATIVE RED LINE: the packed verification requires the report to contain
"Δ 为正 ≠ 显著性", "元分析" and "承重假设".  No verdict language is derived
from the sign of delta anywhere in this chain; "净收益 / 有效 / 正向裁决 /
结果为正向" are never emitted as conclusions (only in a negated compliance
declaration).  "提分" is never written.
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
WORK = os.path.join(ROOT, "_work", "v347")
RES = os.path.join(ROOT, "results")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"
DECK = os.path.join(RES, "PJ7_v3_Pre_CAC.pptx")
TGZ = os.path.join(RES, "pj7_v321_final.tgz")
RESULT = os.path.join(WORK, "finish_all_result.json")

ZERO_KEYS = ("episodes_run", "episodes_run_by_this_script",
             "effect_episodes_run")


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
    """Glob _work/v347/*.py + the run_v347_*.sh shells (do not miss any)."""
    out = glob.glob(os.path.join(WORK, "*.py"))
    out += glob.glob(os.path.join(WORK, "run_v347_*.sh"))
    return sorted(set(out))


def stage_upload_scripts():
    ss = all_scripts()
    log("uploading %d v3.47 scripts" % len(ss))
    # 375-385 producers (incl. 379 pre-blind forecast) + 386/387/388 +
    # 392/393 (main agent) + 3 builders + run_v347_*.sh shells.  The glob
    # in all_scripts() sweeps ALL of these *.py automatically, so 379/392/393
    # are NEVER omitted from the upload.  380_pusht_cep.py is derived on the
    # remote by 377 and may be absent locally; leave headroom.
    assert len(ss) >= 6, "unexpected script count %d" % len(ss)
    scp(ss, "%s:%s/scripts/" % (REM, RR))
    # In-process glob so an empty glob cannot break py_compile.
    compile_cmd = (
        "cd %s && .venv/bin/python -c "
        "\"import glob,py_compile; "
        "fs=sorted(set(glob.glob('scripts/*v347*.py')+"
        "glob.glob('scripts/380_pusht_cep.py'))); "
        "[py_compile.compile(f,doraise=True) for f in fs]; "
        "print('REMOTE_COMPILE_OK',len(fs))\"" % RR)
    rc, out = ssh(compile_cmd)
    assert "REMOTE_COMPILE_OK" in out, out[-500:]
    log("remote compile OK (zero episodes)")


def stage_figures():
    """Generate the four v3.47 300 DPI figures on the REMOTE before `prep`
    downloads them and BEFORE the 63-page deck is built.

    This ordering is REQUIRED: build_deck_v347.py embeds
    assets/ppt_v347a.png and assets/ppt_v347b.png, which are produced by 386.
    """
    rc, out = ssh("cd %s && .venv/bin/python scripts/386_v347_figure.py" % RR)
    assert "episodes_run_by_this_script: 0" in out, out[-600:]
    log("386 figures generated on remote (zero episodes)")


def stage_prep():
    run([sys.executable, os.path.join(WORK, "prep_v347_local.py")],
        cwd=ROOT, timeout=1800)


def stage_deck():
    run([sys.executable, os.path.join(WORK, "build_deck_v347.py")],
        cwd=ROOT, timeout=3600)


def stage_upload_deck():
    scp(DECK, "%s:%s/05_report/PJ7_v3_Pre_CAC.pptx" % (REM, RR))
    rc, out = ssh("cd %s && md5sum 05_report/PJ7_v3_Pre_CAC.pptx" % RR)
    log("remote deck md5: " + out.strip())


def stage_remote_audits():
    skip = "--skip-written" in sys.argv
    if skip:
        # 387/388 are non-idempotent; a resumed chain MUST NOT re-run them.
        log("RESUME: 387/388 already written; skipped on purpose")
        # 394 discloses the 93/96 audit-implementation incident BEFORE the
        # corrected 392 runs.  It is idempotent (re-validates an existing
        # certificate), so it is safe as the resume head.
        head = ("echo '=== 394 audit correction ===' && "
                ".venv/bin/python scripts/394_v347_audit_correction.py && ")
    else:
        head = ("echo '=== 387 finalize ===' && "
                ".venv/bin/python scripts/387_v347_finalize.py && "
                "echo '=== 388 archive keys ===' && "
                ".venv/bin/python scripts/388_v347_archive.py && "
                "echo '=== 394 audit correction ===' && "
                ".venv/bin/python scripts/394_v347_audit_correction.py && ")
    # With --skip-written, head starts at 394 and NEVER re-runs the
    # non-idempotent 387 / 388.  NO run_v347_*.sh, NO runner.
    chain = (
        "cd %s && " % RR + head +
        "echo '=== 392 v347 audit ===' && "
        ".venv/bin/python scripts/392_v347_audit.py && "
        "echo '=== 118 project audit ===' && "
        ".venv/bin/python scripts/118_final_audit.py && "
        "echo '=== archive #1 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== 393 final gate ===' && "
        ".venv/bin/python scripts/393_v347_final_gate.py && "
        "echo '=== archive #2 ===' && "
        ".venv/bin/python make_v321_archive.py 2>&1 | tail -9 && "
        "echo '=== final md5 ===' && md5sum pj7_v321_final.tgz")
    rc, out = ssh(chain)
    # ASSUMPTION (main agent writes 392/393): they print a line containing
    # "V347 AUDIT" / "V347 FINAL GATE" respectively; the two archive
    # rebuilds print "key_missing_total 0".  A failing 392/393 stops the
    # &&-chain (ssh check=True), so stdout markers are a light presence
    # check; the semantic all_pass / passed checks live in packed_verify.
    assert "V347 AUDIT CORRECTION" in out, "audit-incident disclosure missing"
    assert "V347 AUDIT" in out, "audit output missing"
    assert "V347 FINAL GATE" in out, "final gate output missing"
    assert out.count("key_missing_total 0") >= 2, "archive key missing"
    log("stage-6 audit / gate / archive / md5 chain OK")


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

    au = json.loads(blob["06_pusht/v347_audit.json"])
    ga = json.loads(blob["06_pusht/v347_final_gate.json"])
    fa = json.loads(blob["06_pusht/v321_final_audit.json"])
    V = json.loads(blob["06_pusht/v347_verdict.json"])
    meta = json.loads(blob["06_pusht/v347_meta_final.json"])
    pri = json.loads(blob["06_pusht/v347_cep_prior.json"])

    # ---- certificates declare ZERO episodes (generic + explicit) ----
    for k, b in blob.items():
        if not re.fullmatch(r"06_pusht/v347_.*\.json", k):
            continue
        d = json.loads(b)
        zk = [x for x in ZERO_KEYS if x in d]
        if zk:
            assert all(d[x] == 0 for x in zk), (k, "non-zero episode field")
    for name, d in (("verdict", V), ("meta", meta), ("prior", pri),
                    ("audit", au), ("final_gate", ga)):
        zk = [x for x in ZERO_KEYS if x in d]
        assert zk and all(d[x] == 0 for x in zk), \
            (name, "missing/zero-episode declaration")
    log("packed certificates: zero-episode declarations OK")

    # ---- audit / gate / project audit all pass; published tier matches ----
    assert au.get("all_pass") is True, "v347 audit all_pass not True"
    assert ga.get("passed") is True, "v347 final gate passed not True"
    assert fa.get("all_pass") is True, "118 project audit all_pass not True"
    pub_tier = V["criteria"]["tier"]
    assert au.get("published_tier", pub_tier) == pub_tier
    assert ga.get("published_tier", pub_tier) == pub_tier
    log("packed V347 AUDIT %s/%s | FINAL GATE %s/%s | 118 %s/%s | tier %s"
        % (au.get("n_pass"), au.get("n_checks"),
           ga.get("n_pass"), ga.get("n_checks"),
           fa.get("n_pass"), fa.get("n_checks"), pub_tier))

    # ---- five-round meta-analysis certificate present / complete ----
    assert len(meta.get("rounds", [])) == 5, "meta rounds != 5"
    assert "pooled" in meta, "meta pooled missing"
    assert ("heterogeneity" in meta.get("pooled", {})
            or "heterogeneity" in meta), "meta heterogeneity missing"
    assert "a0" in pri, "cep prior a0 missing"
    log("packed meta_final rounds=5 pooled+heterogeneity OK | cep_prior OK")

    # ---- 379 pre-blind falsifiable forecast certificate (ZERO episodes) ----
    pred = json.loads(blob["06_pusht/v347_train_prediction.json"])
    assert pred.get("episodes_run", 0) == 0, "prediction declares episodes"
    assert pred.get("frozen_before_blind") is True, "prediction not pre-blind"
    pevd = pred.get("evidence_used", {})
    ppr = pred.get("prediction", {})
    assert "dispersion_ratio" in pevd, "prediction dispersion missing"
    assert "predicted_no_robust_gain" in ppr, "prediction conclusion missing"
    assert pred["not_a_gate"]["blind_test_must_still_run"] is True, \
        "prediction must NOT halt the blind test"
    log("packed 379 pre-blind forecast: zero-episode / frozen-before-blind / "
        "not-a-gate / blind-still-runs OK")

    # ---- 394 audit-implementation incident disclosure (ZERO episodes) ----
    corr = json.loads(blob["06_pusht/v347_audit_correction.json"])
    assert corr.get("kind") == "V347_AUDIT_IMPLEMENTATION_CORRECTION"
    assert corr.get("episodes_run", 0) == 0
    assert corr.get("scientific_anchors_unchanged") is True
    assert corr.get("deck_rebuilt") is False
    cbody = dict(corr)
    cbody.pop("content_self_sha256", None)
    assert hashlib.sha256(json.dumps(
        cbody, ensure_ascii=False, sort_keys=True,
        separators=(",", ":")).encode("utf-8")).hexdigest() == \
        corr["content_self_sha256"], "correction cert self-sha mismatch"
    log("packed 394 audit-implementation correction: disclosed / zero-episode "
        "/ anchors unchanged / deck not rebuilt OK")

    # ---- 10 paired result files, each 40 rows ----
    results = [k for k in blob if re.fullmatch(
        r"06_pusht/v347_(CAL|D[12]|B[12])_(OFF|ON)\.json", k)]
    assert len(results) == 10, "packed result files %d" % len(results)
    for k in results:
        d = json.loads(blob[k])
        rows = (d["rows"] if isinstance(d, dict) and "rows" in d
                else d if isinstance(d, list) else [])
        assert len(rows) == 40, (k, len(rows))
    log("packed v3.47 paired result files %d x 40 rows OK" % len(results))

    # ---- 63-page deck, /63 footers, pages 62/63 300 DPI PNG ----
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
    assert len(slides) == 63 and not svg, (len(slides), svg[:3])
    assert len(foot) >= 59 and all(x == 63 for x in foot if x >= 30), foot
    for pg in (62, 63):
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
    log("packed deck 63 slides / svg 0 / footers /63 / pages 62,63 300 DPI")

    # ---- report / status / README + narrative red-line strings ----
    rep = blob["05_report/PJ7_FINAL_REPORT_v321.md"].decode("utf-8")
    sta = blob["05_report/FINAL_STATUS_v321.md"].decode("utf-8")
    rdm = blob["05_report/README_v3.md"].decode("utf-8")
    assert "## 10.46 v3.47" in rep and "## 24. v3.47" in sta
    assert "- v3.47 新增" in rdm
    assert "Δ 为正 ≠ 显著性" in rep, "honest Δ-sign caveat missing"
    assert "元分析" in rep, "meta-analysis narrative missing"
    assert "承重假设" in rep, "load-bearing-hypothesis narrative missing"
    assert "一字未改" in rep and "45/60 = 75%" in rep
    assert "17/20" in rep and "Tier 1" in rep
    assert "审计全绿" in rep
    # pre-blind falsifiable forecast (379) subsection + honest boundary
    assert "前瞻预测" in rep, "pre-blind forecast subsection missing"
    assert "预测不是门" in rep, "prediction not-a-gate statement missing"
    assert "承重假设是可证伪的" in rep, "falsifiable-hypothesis line missing"
    assert "预测正确" in rep, "prediction-correct boundary missing"
    log("packed report: Δ-sign / 元分析 / 承重假设 / 前瞻预测 / histories OK")

    # ---- 4 figures at 300 DPI ----
    for f in ("05_report/fig_v3_v347_cep.png",
              "05_report/fig_v3_v347_meta.png",
              "05_report/ppt_v347a.png", "05_report/ppt_v347b.png"):
        im = Image.open(io.BytesIO(blob[f]))
        assert im.size[0] >= 3000
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5
    nev = len([k for k in blob if "v347_" in k])
    log("packed v3.47 evidence files %d" % nev)
    assert nev >= 15
    log("PACKED V347 VERIFY PASS")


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
        json.dump(dict(version="V347 FINISH ALL", stages_done=done,
                       start=start,
                       deck_md5=hashlib.md5(
                           open(DECK, "rb").read()).hexdigest(),
                       tgz_md5=hashlib.md5(
                           open(TGZ, "rb").read()).hexdigest(),
                       finished=time.strftime("%Y-%m-%d %H:%M:%S")),
                  f, ensure_ascii=False, indent=2)
    log("V347 ALL FINISHED")
    print("episodes_run_by_this_script: 0")


if __name__ == "__main__":
    main()
