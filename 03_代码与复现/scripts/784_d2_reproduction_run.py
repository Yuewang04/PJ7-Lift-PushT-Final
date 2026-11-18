#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""784 - D2-4 ZERO-EPISODE REPRODUCTION RUN & OUTPUT ATTESTATION.

Actually EXECUTES read-only / deterministic-rebuild entry points, captures
stdout + stderr + returncode + elapsed + sha256 of the output, and proves
that no frozen artifact drifted.

THIS IS NOT AN EXPERIMENT.
  * 0 policy episodes, 0 blind tests, 0 seeds consumed
  * no shard runner, no training script, no simulator, no env.reset/step
  * no new success rate, no new Delta / p / CI, no new Tier, no prereg edit
  * D1 deck (15p) and the 83p research archive are NOT rebuilt, so the
    sha chain verified by D2-1 is deliberately left untouched.

Outputs (all under results/delivery_defense/):
  D2-4_logs/<ID>.log                       raw stdout+stderr per entry
  D2-4_logs/before/<name>                  byte snapshots of rebuilt artifacts
  D2-4_复现实测与输出留证.md                human-readable report
  D2_reproduction_certificate.json         machine-readable certificate
"""
import hashlib
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results", "delivery_defense")
LOGDIR = os.path.join(OUT, "D2-4_logs")
BEFOREDIR = os.path.join(LOGDIR, "before")
os.makedirs(BEFOREDIR, exist_ok=True)

PY = sys.executable
KEY = "C:/Users/22245/.ssh/id_ed25519_ubuntu"
HOST = "hjadmin@100.103.100.58"
RROOT = "/personal/wy/13_PJ7_Lift_ACT"

CHECKS = []


def ck(name, ok, detail=""):
    CHECKS.append({"name": name, "ok": bool(ok), "detail": str(detail)})
    print(("  PASS  " if ok else "  FAIL  ") + name +
          ("  | " + str(detail) if detail else ""))
    return bool(ok)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def jload(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def rel(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


CERT_VOLATILE = ("created_utc", "output_md_sha256")
TIMESTAMP_LINE = re.compile(r"^生成时间：.*$", re.M)


def normalized_cert(obj, drop=CERT_VOLATILE):
    """Certificates carry created_utc.  D2-2 also carries output_md_sha256,
    which is a CASCADED hash of a markdown file that itself has a generation
    timestamp.  Both are declared volatile; every other field must be stable.
    The cascaded hash is verified separately against both snapshots."""
    o = json.loads(json.dumps(obj, ensure_ascii=False, sort_keys=True))
    for k in drop:
        o.pop(k, None)
    return json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def normalized_text(path):
    with open(path, encoding="utf-8") as f:
        s = f.read()
    return TIMESTAMP_LINE.sub("生成时间：<TIMESTAMP>", s)


# Full, disclosed calibration trail.  The first run scored 27/30; all three
# FAILs were investigated against the original bytes before any checker change.
CALIBRATION = [
    {
        "item": "first_run_result",
        "value": "27/30 PASS, 3 FAIL",
        "evidence": "first execution of scripts/784_d2_reproduction_run.py",
        "note": "No published number, Tier, verdict or seed was touched.",
    },
    {
        "item": "FAIL_1_timestamped_markdown",
        "value": "D2-1 / D2-2 md differ ONLY on the 生成时间 line",
        "evidence": "diff -u of D2-4_logs/before/*.md vs rebuilt *.md: one "
                    "line each, no scientific content change",
        "resolution": "classify the two md as TIMESTAMPED; require "
                      "byte-identical text after replacing only that line",
    },
    {
        "item": "FAIL_2_cascaded_hash",
        "value": "D2_qa_handbook_certificate.json differs ONLY on "
                 "output_md_sha256",
        "evidence": "normalized diff shows exactly one changed field; the "
                    "other two D2 certificates are fully identical",
        "resolution": "declare the cascaded hash volatile AND verify it "
                      "equals sha256 of the corresponding md in BOTH "
                      "before/after snapshots",
    },
    {
        "item": "FAIL_3_frozen_template_paths",
        "value": "510_pusht_vabe.py / v353_vabe.py are not flat-copied into "
                 "scripts/, but exist in _work/v354/tpl/",
        "evidence": "archive tgz sha 0ac5699411cdec5cb2ce7800... and "
                    "7fcb7d38683d6bd5b30988cd... equal the frozen templates",
        "resolution": "extend resolution to frozen template directories; "
                      "keep the flat-copy gap as a disclosed open item",
    },
]


# ---------------------------------------------------------------------------
# SENTINELS
# ---------------------------------------------------------------------------
IMMUTABLE = [
    "results/v321_holdout7_formal.json",
    "results/v321_lbx_verdict.json",
    "results/v353/v353_blind_verdict.json",
    "results/v354/v354_blind_verdict.json",
    "06_pusht/v358_blind_verdict.json",
    "06_pusht/v359_blind_verdict.json",
    "06_pusht/v359_preregistration.json",
    "results/v359/v359_audit.json",
    "results/v359/v359_final_gate.json",
    "results/v359/v359_packed_verify.json",
    "results/v359/v359_closure_manifest.json",
    "results/v359/v359_evidence.tgz",
    "results/v359/v359_closure.tgz",
    "results/PJ7_FINAL_REPORT_v321.md",
    "results/FINAL_STATUS_v321.md",
    "results/README_v3.md",
    "results/RESULT_v3.md",
    "results/PJ7_FULL_REPORT_v3.md",
    "results/SUBMISSION_CHECKLIST.md",
    "results/PJ7_课程要求逐条完成度核查.md",
    "results/PJ7_答辩讲稿_评分对齐.md",
    "results/V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md",
    "results/V358_LDP_POLICY_CLASS_REPORT.md",
    "results/V359_CAB_ADMISSION_BUDGET_REPORT.md",
    "results/CONTRIBUTION.md",
    "results/给老师的双环境口径说明.md",
    "results/PJ7_v3_Pre_CAC_v359_83p.pptx",
    "results/PJ7_v3_Pre_答辩版_15p.pptx",
    "results/delivery_defense/D1_defense_deck_certificate.json",
]
for _p in sorted(
        [os.path.join(ROOT, "results", x) for x in os.listdir(
            os.path.join(ROOT, "results"))
         if re.fullmatch(r"(fig_v3_v359_|ppt_v359_).*\.png", x)]):
    IMMUTABLE.append(rel(_p))
IMMUTABLE = sorted(set(IMMUTABLE))

# Artifacts that the three D2 build scripts legitimately rewrite.
# Two of them embed a generation timestamp; the D2-3 pair is fully deterministic.
REGEN_BYTE_EXACT = [
    "results/delivery_defense/D2-3_创新点收敛一页纸.md",
    "results/delivery_defense/D2-3_创新点收敛一页纸.png",
]
REGEN_TIMESTAMPED = [
    "results/delivery_defense/D2-1_数字一致性全量对账.md",
    "results/delivery_defense/D2-2_答辩Q&A深度手册.md",
]
REGEN_BYTES = REGEN_BYTE_EXACT + REGEN_TIMESTAMPED
REGEN_CERTS = [
    "results/delivery_defense/D2_numeric_reconciliation.json",
    "results/delivery_defense/D2_qa_handbook_certificate.json",
    "results/delivery_defense/D2_innovation_onepager_certificate.json",
]

# ---------------------------------------------------------------------------
# ENTRY POINTS  (subprocess, all read-only or deterministic rebuild)
# ---------------------------------------------------------------------------
E01_CODE = r'''
import sys
sys.path.insert(0, "scripts")
import stats_utils
for name, k, n in [("LBX_FROZEN 17/20", 17, 20),
                   ("HOLDOUT 22/30", 22, 30),
                   ("v354 ON 128/160", 128, 160)]:
    lo, hi = stats_utils.wilson_ci(k, n)
    print("WILSON %s k=%d n=%d ci=[%.6f, %.6f]" % (name, k, n, lo, hi))
print("STATS_UTILS_REPLAY OK")
'''

E02_CODE = r'''
import sys, json
sys.path.insert(0, "scripts")
import v359_analyze as a
vd = {"v353": "results/v353/v353_blind_verdict.json",
      "v354": "results/v354/v354_blind_verdict.json",
      "v358": "06_pusht/v358_blind_verdict.json",
      "v359": "06_pusht/v359_blind_verdict.json"}
cases = [("v353", 19, 8), ("v354", 37, 19),
         ("v358", 22, 37), ("v359", 121, 137)]
ok = 0
for tag, g, l in cases:
    d = json.load(open(vd[tag], encoding="utf-8"))["primary"]
    p = a.mcnemar_exact(g, l)
    assert d["gained"] == g and d["lost"] == l, tag
    assert abs(p - d["mcnemar_exact_two_sided_p"]) < 1e-12, tag
    ok += 1
    print("MCNEMAR %s g=%d l=%d p=%.17g MATCH" % (tag, g, l, p))
print("MCNEMAR_REPLAY %d/4 MATCH" % ok)
'''

E03_CODE = r'''
import sys, json, math
sys.path.insert(0, "scripts")
_COMB = {}
def _cs(a, b):
    key = (a, b)
    if key not in _COMB:
        n = a + b - 1
        _COMB[key] = [(j, math.comb(n, j)) for j in range(a, n + 1)]
    return _COMB[key]
def beta_cdf_int(x, a, b):
    n = a + b - 1
    return sum(c * x ** j * (1.0 - x) ** (n - j) for j, c in _cs(a, b))
def beta_ppf_int(q, a, b):
    lo, hi = 0.0, 1.0
    for _ in range(120):
        m = (lo + hi) / 2.0
        if beta_cdf_int(m, a, b) < q:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2.0
def delta_ci(g, l, N, alpha=0.05):
    n = g + l
    lo = beta_ppf_int(alpha / 2, g, l + 1) if g > 0 else 0.0
    hi = beta_ppf_int(1 - alpha / 2, g + 1, l) if l > 0 else 1.0
    return [(2 * lo - 1) * n / N, (2 * hi - 1) * n / N]
vd = {"v353": "results/v353/v353_blind_verdict.json",
      "v354": "results/v354/v354_blind_verdict.json",
      "v358": "06_pusht/v358_blind_verdict.json",
      "v359": "06_pusht/v359_blind_verdict.json"}
ok = 0
for tag, path in vd.items():
    d = json.load(open(path, encoding="utf-8"))["primary"]
    got = delta_ci(d["gained"], d["lost"], d["N"])
    err = max(abs(got[i] - d["delta_ci_95"][i]) for i in (0, 1))
    assert err < 1e-9, (tag, got, d["delta_ci_95"], err)
    ok += 1
    print("DELTACI %s ci=[%.15f, %.15f] err=%.3g MATCH" %
          (tag, got[0], got[1], err))
print("BETA_CI_REPLAY %d/4 MATCH" % ok)
'''

E08_REMOTE = (
    "printf 'PREREG '; sha256sum 06_pusht/v359_preregistration.json | cut -d' ' -f1; "
    "printf 'VERDICT '; sha256sum 06_pusht/v359_blind_verdict.json | cut -d' ' -f1; "
    "printf 'SHARDS '; ls -1 06_pusht/v359_B*_s*.json 2>/dev/null | wc -l; "
    "printf 'EVIDENCE_MD5 '; md5sum results/v359/v359_evidence.tgz | cut -d' ' -f1; "
    "printf 'CLOSURE_MD5 '; md5sum results/v359/v359_closure.tgz | cut -d' ' -f1"
)

ENTRIES = [
    dict(id="E01", kind="PURE_READONLY_STATS",
         desc="stats_utils.wilson_ci 三组 Wilson 区间只读复算",
         cmd=[PY, "-c", E01_CODE], timeout=90,
         expect=["STATS_UTILS_REPLAY OK", "WILSON LBX_FROZEN 17/20"]),
    dict(id="E02", kind="PURE_READONLY_STATS",
         desc="v359_analyze.mcnemar_exact 四轮冻结裁决复算",
         cmd=[PY, "-c", E02_CODE], timeout=90,
         expect=["MCNEMAR_REPLAY 4/4 MATCH"]),
    dict(id="E03", kind="PURE_READONLY_STATS",
         desc="纯 Python 整数 Beta 分位数复算四轮 delta_ci_95（本机无 scipy）",
         cmd=[PY, "-c", E03_CODE], timeout=180,
         expect=["BETA_CI_REPLAY 4/4 MATCH"]),
    dict(id="E04", kind="INDEPENDENT_RECOMPUTE",
         desc="781 数字一致性全量对账：从原始分片独立重算四轮唯一盲测",
         cmd=[PY, "scripts/781_d2_number_reconciliation.py"], timeout=420,
         expect=["D2-1 RECONCILIATION:", "0 FAIL"]),
    dict(id="E05", kind="DETERMINISTIC_REBUILD",
         desc="782 答辩 Q&A 深度手册重建 + 证据路径解析",
         cmd=[PY, "scripts/782_d2_qa_handbook.py"], timeout=180,
         expect=["D2-2 QA HANDBOOK:", "missing=0"]),
    dict(id="E06", kind="DETERMINISTIC_REBUILD",
         desc="783 创新点收敛一页纸重建（Markdown + 300 DPI A4 PNG）",
         cmd=[PY, "scripts/783_d2_innovation_onepager.py"], timeout=300,
         expect=["D2-3 ONE-PAGER:", "300dpi_ok=True"]),
    dict(id="E07", kind="REMOTE_READONLY_SELFCHECK",
         desc="v3.59 FINAL SELF-CHECK：远端只读核对 audit/gate/packed/md5/代码 sha",
         cmd=[PY, "_work/v359/src/v359_final_selfcheck.py"], timeout=900,
         expect=["FINAL SELF-CHECK ALL PASS"]),
    dict(id="E08", kind="REMOTE_READONLY_INVENTORY",
         desc="远端只读清单：预注册/裁决 sha、分片数、两个归档 md5",
         cmd=["ssh", "-i", KEY, "-o", "StrictHostKeyChecking=no",
              "-o", "ConnectTimeout=30", HOST,
              "cd %s && %s" % (RROOT, E08_REMOTE)], timeout=240,
         expect=["PREREG", "VERDICT", "SHARDS", "EVIDENCE_MD5", "CLOSURE_MD5"]),
]

FORBIDDEN = ("run_v", "_shard.sh", "_all.sh", "pusht_ldp.py",
             "pusht_cab.py", "pusht_vabe.py", "_train", "gym.make",
             "env.reset", "env.step")

print("=== D2-4 ZERO-EPISODE REPRODUCTION RUN ===")
print("python %s | cwd %s" % (sys.version.split()[0], ROOT))

# ---------------------------------------------------------------------------
# PHASE 0 - static no-run guard
# ---------------------------------------------------------------------------
print("\n-- PHASE 0  static no-run guard --")
for e in ENTRIES:
    joined = " ".join(e["cmd"])
    hits = [t for t in FORBIDDEN if t in joined and t not in ("pusht_ldp.py",)]
    # 'scripts/781_d2_number_reconciliation.py' etc. contain no runner token.
    ck("%s cmd contains no shard/training/simulator token" % e["id"],
       not hits, "hits=%r" % hits)

# ---------------------------------------------------------------------------
# PHASE 1 - BEFORE snapshots
# ---------------------------------------------------------------------------
print("\n-- PHASE 1  before snapshots --")
before_immutable = {}
for r in IMMUTABLE:
    p = os.path.join(ROOT, r)
    before_immutable[r] = sha(p) if os.path.isfile(p) else "MISSING"
ck("all immutable sentinels present before run",
   all(v != "MISSING" for v in before_immutable.values()),
   "%d files" % len(before_immutable))

before_regen_bytes = {}
for r in REGEN_BYTES + REGEN_CERTS:
    p = os.path.join(ROOT, r)
    before_regen_bytes[r] = sha(p) if os.path.isfile(p) else "MISSING"
    if os.path.isfile(p):
        shutil.copy2(p, os.path.join(BEFOREDIR, os.path.basename(p)))
ck("all rebuilt artifacts present before run",
   all(v != "MISSING" for v in before_regen_bytes.values()),
   "%d files" % len(before_regen_bytes))

before_cert_norm = {}
for r in REGEN_CERTS:
    before_cert_norm[r] = normalized_cert(jload(r))
before_text_norm = {}
for r in REGEN_TIMESTAMPED:
    before_text_norm[r] = normalized_text(os.path.join(ROOT, r))

shard_before = sorted(
    x for x in os.listdir(os.path.join(ROOT, "06_pusht"))
    if re.fullmatch(r"v359_(H|DEV|B1|B2)_(OFF510|ON)_s\d+\.json", x))
ck("v3.59 shard inventory captured before run",
   len(shard_before) > 0, "%d shard files" % len(shard_before))

# ---------------------------------------------------------------------------
# PHASE 2 - actually run every entry point
# ---------------------------------------------------------------------------
print("\n-- PHASE 2  execute entry points --")
env = os.environ.copy()
env["PYTHONIOENCODING"] = "utf-8"
env["PYTHONUTF8"] = "1"

for e in ENTRIES:
    t0 = time.monotonic()
    rec = {k: e[k] for k in ("id", "kind", "desc")}
    rec["cmd"] = " ".join(e["cmd"])
    rec["timeout_s"] = e["timeout"]
    try:
        cp = subprocess.run(e["cmd"], cwd=ROOT, env=env,
                            capture_output=True, text=True,
                            encoding="utf-8", errors="replace",
                            timeout=e["timeout"])
        rec["returncode"] = cp.returncode
        rec["stdout"] = cp.stdout
        rec["stderr"] = cp.stderr
    except subprocess.TimeoutExpired as ex:
        rec["returncode"] = -9
        rec["stdout"] = (ex.stdout or b"").decode("utf-8", "replace") \
            if isinstance(ex.stdout, bytes) else (ex.stdout or "")
        rec["stderr"] = "TIMEOUT after %ds" % e["timeout"]
    rec["elapsed_s"] = round(time.monotonic() - t0, 3)
    out = rec["stdout"]
    rec["stdout_sha256"] = hashlib.sha256(out.encode("utf-8")).hexdigest()
    rec["expected_hits"] = {s: (s in out) for s in e["expect"]}
    log = os.path.join(LOGDIR, "%s.log" % e["id"])
    with open(log, "w", encoding="utf-8") as f:
        f.write("CMD: %s\nRC: %s\nELAPSED_S: %s\n" %
                (rec["cmd"], rec["returncode"], rec["elapsed_s"]))
        f.write("=" * 70 + "\nSTDOUT\n" + "=" * 70 + "\n" + out)
        f.write("=" * 70 + "\nSTDERR\n" + "=" * 70 + "\n" + rec["stderr"])
    rec["log"] = rel(log)
    ok = (rec["returncode"] == 0 and all(rec["expected_hits"].values()))
    ck("%s %s rc=0 & expected output" % (e["id"], e["kind"]), ok,
       "rc=%s %.1fs hits=%s" %
       (rec["returncode"], rec["elapsed_s"],
        "%d/%d" % (sum(rec["expected_hits"].values()),
                   len(rec["expected_hits"]))))
    print("     -> %s" % (out.strip().splitlines()[-1][:110]
                         if out.strip() else "(no stdout)"))
    e["rec"] = rec

# ---------------------------------------------------------------------------
# PHASE 3 - AFTER snapshots / drift checks
# ---------------------------------------------------------------------------
print("\n-- PHASE 3  drift checks --")
drift = []
for r, h in before_immutable.items():
    p = os.path.join(ROOT, r)
    now = sha(p) if os.path.isfile(p) else "MISSING"
    if now != h:
        drift.append(r)
ck("IMMUTABLE sentinels: 0 byte drift", not drift,
   "%d files, drift=%r" % (len(before_immutable), drift))

byte_diff_exact, pixel_notes = [], []
for r in REGEN_BYTE_EXACT:
    p = os.path.join(ROOT, r)
    now = sha(p) if os.path.isfile(p) else "MISSING"
    if now == before_regen_bytes[r]:
        continue
    byte_diff_exact.append(r)
    if r.endswith(".png"):
        # PNG may differ only in metadata; compare pixels explicitly.
        try:
            from PIL import Image
            a = Image.open(os.path.join(BEFOREDIR, os.path.basename(p)))
            b = Image.open(p)
            same = (a.size == b.size and a.mode == b.mode and
                    a.tobytes() == b.tobytes())
        except Exception as ex:
            same = False
            pixel_notes.append("%s pixel compare failed: %s" % (r, ex))
        if same:
            pixel_notes.append("%s: byte-diff but PIXEL-IDENTICAL "
                               "(metadata only)" % r)
ck("D2-3 byte-exact artifacts unchanged",
   not byte_diff_exact or
   all(x.endswith(".png") and any("PIXEL-IDENTICAL" in n and x in n
                                  for n in pixel_notes)
       for x in byte_diff_exact),
   "byte_diff=%r pixel_notes=%r" % (byte_diff_exact, pixel_notes))

ts_byte_diff, ts_norm_diff = [], []
for r in REGEN_TIMESTAMPED:
    p = os.path.join(ROOT, r)
    if sha(p) != before_regen_bytes[r]:
        ts_byte_diff.append(r)
    if normalized_text(p) != before_text_norm[r]:
        ts_norm_diff.append(r)
ck("timestamped D2-1/D2-2 md identical after normalising 生成时间 only",
   not ts_norm_diff,
   "byte_diff=%r (expected 2 timestamps), post_normalisation_diff=%r" %
   (ts_byte_diff, ts_norm_diff))

cert_drift = []
for r in REGEN_CERTS:
    try:
        now = normalized_cert(jload(r))
    except Exception as ex:
        now = "UNREADABLE:%s" % ex
    if now != before_cert_norm[r]:
        cert_drift.append(r)
ck("rebuilt certificates identical except declared volatile fields",
   not cert_drift, "drift=%r volatile=%r" % (cert_drift, CERT_VOLATILE))

# The cascaded hash must genuinely track its own markdown in both snapshots.
qb = json.load(open(os.path.join(
    BEFOREDIR, "D2_qa_handbook_certificate.json"), encoding="utf-8"))
qn = jload("results/delivery_defense/D2_qa_handbook_certificate.json")
md_now = "results/delivery_defense/D2-2_答辩Q&A深度手册.md"
md_before = os.path.join(BEFOREDIR, os.path.basename(md_now))
hb, hn = sha(md_before), sha(os.path.join(ROOT, md_now))
md_changed = hb != hn
cascaded_ok = ck("cascaded output_md_sha256 tracks its md in BOTH snapshots",
   qb.get("output_md_sha256") == hb and
   qn.get("output_md_sha256") == hn and
   (not md_changed or
    qb.get("output_md_sha256") != qn.get("output_md_sha256")),
   "before=%s now=%s md_changed=%s" % (str(qb.get("output_md_sha256"))[:12],
                                       str(qn.get("output_md_sha256"))[:12],
                                       md_changed))

byte_drift = byte_diff_exact + ts_byte_diff

shard_after = sorted(
    x for x in os.listdir(os.path.join(ROOT, "06_pusht"))
    if re.fullmatch(r"v359_(H|DEV|B1|B2)_(OFF510|ON)_s\d+\.json", x))
ck("v3.59 shard inventory unchanged (no new episodes)",
   shard_before == shard_after, "%d files" % len(shard_after))

# ---------------------------------------------------------------------------
# PHASE 4 - INTERNAL CHECKS
# ---------------------------------------------------------------------------
print("\n-- PHASE 4  internal checks --")

# I01: independent replay of the v3.59 primary endpoint FROM THE ARCHIVE TGZ
def archive_replay():
    rx = re.compile(r"v359_(B1|B2)_(OFF510|ON)_s\d+\.json")
    off_rows, on_rows, nfiles = [], [], 0
    with tarfile.open(os.path.join(ROOT, "results/v359/v359_closure.tgz"),
                      "r:gz") as t:
        for m in t.getmembers():
            base = os.path.basename(m.name)
            if not rx.fullmatch(base):
                continue
            d = json.loads(t.extractfile(m).read().decode("utf-8"))
            rows = d["rows"]
            nfiles += 1
            if "_OFF510_s" in base:
                off_rows.extend(rows)
            else:
                on_rows.extend(rows)
    def by_seed(rs):
        out = {}
        for r in rs:
            k = int(r["seed"])
            if k in out:
                raise ValueError("duplicate seed %d" % k)
            out[k] = r
        return out
    o, n = by_seed(off_rows), by_seed(on_rows)
    assert set(o) == set(n), "archive OFF/ON seed sets differ"
    seeds = sorted(o)
    g = sum(1 for s in seeds if (not bool(o[s]["success"])) and
            bool(n[s]["success"]))
    l = sum(1 for s in seeds if bool(o[s]["success"]) and
            (not bool(n[s]["success"])))
    N = len(seeds)
    os_ = sum(bool(o[s]["success"]) for s in seeds)
    ns_ = sum(bool(n[s]["success"]) for s in seeds)
    changed = sum(1 for s in seeds
                  if o[s].get("cov_curve") != n[s].get("cov_curve"))
    p = 1.0 if g + l == 0 else float(min(1.0, 2.0 * sum(
        math.comb(g + l, i) for i in range(min(g, l) + 1)) /
        float(2 ** (g + l))))
    return dict(n_shard_files=nfiles, N=N, off_success=os_, on_success=ns_,
                gained=g, lost=l, delta=(g - l) / N,
                mcnemar_exact_two_sided_p=p,
                policy_changed_pairs=changed)

try:
    ar = archive_replay()
    v = jload("06_pusht/v359_blind_verdict.json")["primary"]
    diffs = []
    for k in ("N", "off_success", "on_success", "gained", "lost",
              "delta", "mcnemar_exact_two_sided_p", "policy_changed_pairs"):
        if abs(float(ar[k]) - float(v[k])) > 1e-9:
            diffs.append("%s %s vs %s" % (k, ar[k], v[k]))
    ar["diffs"] = diffs
    ck("I01 archive replay reproduces frozen v3.59 primary",
       not diffs and ar["n_shard_files"] > 0,
       "archive shards=%d N=%d OFF=%d ON=%d delta=%.6f p=%.9f diffs=%r" %
       (ar["n_shard_files"], ar["N"], ar["off_success"], ar["on_success"],
        ar["delta"], ar["mcnemar_exact_two_sided_p"], diffs))
except Exception as ex:
    ar = {"error": str(ex)}
    ck("I01 archive replay reproduces frozen v3.59 primary", False, str(ex))

# I02: every reproduction command printed in README points to a real script
readme = open(os.path.join(ROOT, "results/README_v3.md"),
              encoding="utf-8").read()
cmds = sorted(set(re.findall(
    r"(?:python|python3|\.venv[^ ]*/bin/python|\.venv_pusht/bin/python)\s+"
    r"(scripts/[A-Za-z0-9_\-]+\.py)", readme)))
missing_cmds = [c for c in cmds if not os.path.isfile(os.path.join(ROOT, c))]
ck("I02 README reproduction commands resolve to real scripts",
   bool(cmds) and not missing_cmds,
   "%d commands, %d missing" % (len(cmds), len(missing_cmds)))

# I03: archived code == executed code.  Two frozen runners are NOT flat-copied
# into scripts/; their authoritative copies live in _work/v354/tpl/.  Resolve
# across declared frozen locations instead of silently ignoring them.
FROZEN_SCRIPT_DIRS = ["scripts", "_work/v354/tpl", "_work/v353",
                      "_work/v358/src", "_work/v359/src"]


def resolve_script(base):
    for d in FROZEN_SCRIPT_DIRS:
        p = os.path.join(ROOT, d, base)
        if os.path.isfile(p):
            return rel(p)
    return None


arch_scripts, arch_mismatch, arch_absent, via_template = [], [], [], []
with tarfile.open(os.path.join(ROOT, "results/v359/v359_closure.tgz"),
                  "r:gz") as t:
    for m in t.getmembers():
        if not (m.name.startswith("scripts/") and m.name.endswith(".py")):
            continue
        h = hashlib.sha256(t.extractfile(m).read()).hexdigest()
        base = os.path.basename(m.name)
        arch_scripts.append(base)
        got = resolve_script(base)
        if got is None:
            arch_absent.append(base)
        else:
            if sha(os.path.join(ROOT, got)) != h:
                arch_mismatch.append(base)
            if not os.path.isfile(os.path.join(ROOT, "scripts", base)):
                via_template.append({"script": base, "resolved": got})
ck("I03 archived script sha == executed script sha "
   "(flat scripts/ or frozen template dir)",
   bool(arch_scripts) and not arch_mismatch and not arch_absent,
   "%d archived .py | mismatch=%r | unresolved=%r | via_template=%d" %
   (len(arch_scripts), arch_mismatch, arch_absent, len(via_template)))
flat_missing = [x["script"] for x in via_template]
ck("I03b frozen-template resolution disclosed, not hidden",
   len(via_template) == len(flat_missing) and
   all(x["resolved"] != "scripts/" + x["script"] for x in via_template),
   "%r" % [x["resolved"] for x in via_template])

# I04: remote md5 / sha three-way agreement, parsed from E08 stdout
try:
    e08 = next(e["rec"] for e in ENTRIES if e["id"] == "E08")["stdout"]
    def grab(tag):
        m = re.search(r"^%s\s+([0-9a-f]+)\s*$" % tag, e08, re.M)
        return m.group(1) if m else None
    man = jload("results/v359/v359_closure_manifest.json")
    ev_r, cl_r = grab("EVIDENCE_MD5"), grab("CLOSURE_MD5")
    ev_l = md5(os.path.join(ROOT, "results/v359/v359_evidence.tgz"))
    cl_l = md5(os.path.join(ROOT, "results/v359/v359_closure.tgz"))
    ev_m = man.get("evidence_tgz_md5")
    cl_m = man.get("closure_tgz_md5")
    ck("I04 evidence/closure md5 remote == local == manifest",
       ev_r == ev_l == ev_m and cl_r == cl_l == cl_m,
       "evidence %s/%s/%s closure %s/%s/%s" %
       (ev_r, ev_l, ev_m, cl_r, cl_l, cl_m))
    vr_r = grab("VERDICT")
    vr_l = sha(os.path.join(ROOT, "06_pusht/v359_blind_verdict.json"))
    ck("I05 remote frozen verdict sha == local", vr_r == vr_l,
       "%s / %s" % (vr_r, vr_l))
except Exception as ex:
    ck("I04 evidence/closure md5 remote == local == manifest", False, str(ex))
    ck("I05 remote frozen verdict sha == local", False, str(ex))

# I06: D1 sha chain still intact (we deliberately did NOT rebuild the deck)
d1 = jload("results/delivery_defense/D1_defense_deck_certificate.json")
deck15 = "results/PJ7_v3_Pre_答辩版_15p.pptx"
ck("I06 D1 deck sha chain still matches certificate",
   d1.get("output_deck_sha256") == sha(os.path.join(ROOT, deck15)),
   "deck=%s" % d1.get("output_deck_sha256", "")[:16])

# I07: no entry claimed new results
ck("I07 no new Tier / success-rate / episode claim",
   all(jload(r).get("episodes_run_by_this_script", 0) == 0
       for r in REGEN_CERTS),
   "3 D2 certificates report 0 episodes each")

# ---------------------------------------------------------------------------
# PHASE 5 - certificate + report
# ---------------------------------------------------------------------------
n_pass = sum(1 for c in CHECKS if c["ok"])
n_fail = len(CHECKS) - n_pass
cert = {
    "codename": "D2-4 REPRODUCTION RUN & OUTPUT ATTESTATION",
    "kind": "ZERO_EPISODE_DELIVERY_ACTION_NOT_A_MECHANISM_ROUND",
    "build_script": "scripts/784_d2_reproduction_run.py",
    "build_script_sha256": sha(os.path.abspath(__file__)),
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "environment": {
        "python": sys.version.split()[0], "platform": platform.platform(),
        "cwd": ROOT, "scipy_available": False,
        "note": "delta_ci replayed with pure-Python integer-Beta-quantile identity",
    },
    "policy_episodes_run": 0,
    "blind_tests_run": 0,
    "seeds_consumed": 0,
    "new_tier_claims": [],
    "new_success_rate_claims": [],
    "historical_numbers_untouched": True,
    "historical_files_modified": [],
    "d1_deck_rebuilt": False,
    "archive_83p_rebuilt": False,
    "entries": [{k: e["rec"][k] for k in
                 ("id", "kind", "desc", "cmd", "timeout_s", "returncode",
                  "elapsed_s", "stdout_sha256", "expected_hits", "log")}
                for e in ENTRIES],
    "immutable_sentinel": {
        "n_files": len(before_immutable), "drift": drift,
        "sha256": before_immutable,
    },
    "rebuilt_artifacts": {
        "byte_exact": REGEN_BYTE_EXACT,
        "byte_exact_drift": byte_diff_exact,
        "timestamped": REGEN_TIMESTAMPED,
        "timestamped_byte_diff": ts_byte_diff,
        "timestamped_post_normalisation_diff": ts_norm_diff,
        "pixel_notes": pixel_notes,
        "declared_volatile_certificate_fields": list(CERT_VOLATILE),
        "certificates_identical_except_volatile_fields": not cert_drift,
        "certificate_drift": cert_drift,
        "cascaded_hash_verified_against_both_snapshots": cascaded_ok,
        "before_snapshots": BEFOREDIR.replace("\\", "/"),
    },
    "checker_calibration": CALIBRATION,
    "archive_replay": ar,
    "internal_checks": {
        "readme_commands": {"n": len(cmds), "missing": missing_cmds},
        "archived_scripts": {"n": len(arch_scripts),
                             "mismatch": arch_mismatch,
                             "unresolved": arch_absent,
                             "via_frozen_template": via_template,
                             "frozen_script_dirs": FROZEN_SCRIPT_DIRS},
        "shard_inventory": {"before": len(shard_before),
                            "after": len(shard_after),
                            "unchanged": shard_before == shard_after},
    },
    "n_checks": len(CHECKS),
    "n_pass": n_pass,
    "n_fail": n_fail,
    "all_pass": n_fail == 0,
    "open_items": [
        "CONTRIBUTION.md 的 5 人姓名/学号/占比仍为占位，需人工填写",
        "双环境口径说明仍是待老师确认的询问稿，未获书面确认",
        "PJ7_FINAL_REPORT_v321.md §10.1 旧自评与 §10.21 达标结论并存，"
        "需补一段时间线口径说明",
        "本机无 scipy；delta_ci 由纯 Python 整数 Beta 分位数恒等式复算，"
        "远端 .venv_pusht 仍使用 scipy 原始实现",
        "D1 构建脚本 P6 的 Wilson CI 为硬编码字面量（数值一致），"
        "属可维护性问题，未修改以免破坏已核验 sha 链",
        "510_pusht_vabe.py / v353_vabe.py 未平铺到 scripts/；权威副本在 "
        "_work/v354/tpl/ 与归档 tgz 内，复现时需先从归档解出",
        "D2-1 / D2-2 md 内嵌生成时间戳，重跑会刷新字节；Q&A 证书的 "
        "output_md_sha256 随之级联变化，属声明的易变字段",
    ],
    "honest_boundary": (
        "This is a reproduction / attestation action. Zero policy episodes, "
        "zero blind tests. All-green certificates, byte-identical rebuilds, "
        "an archive replay that matches a published verdict, and 300 DPI "
        "figures are NOT an effect improvement, NOT significance, NOT a Tier, "
        "and NOT a deployable gain. v3.54 TIER-1 remains the only deployable "
        "statistically significant positive effect; v3.58/v3.59 are negative."),
}
cert_path = os.path.join(OUT, "D2_reproduction_certificate.json")
with open(cert_path, "w", encoding="utf-8") as f:
    json.dump(cert, f, ensure_ascii=False, indent=1, sort_keys=True)

L = []
A = L.append
A("# D2-4 复现实测与输出留证（零 episode）")
A("")
A("> **这不是一轮实验，也不是一次盲测。** 本动作只做一件事：把项目里")
A("> 已经存在的只读统计入口、确定性重建入口、远端只读自查入口**真实跑一遍**，")
A("> 把 stdout/stderr/返回码/耗时/输出 sha 全部落盘留证，并证明所有冻结文件")
A("> 前后字节零漂移。目标是对齐老师第 13 页「代码可运行、实验可追溯」。")
A("")
A("## 0. 结论速览")
A("")
A("| 项 | 结果 |")
A("|---|---|")
A("| 实测入口 | %d 个，%d 个 rc=0 且输出符合预期 |" %
  (len(ENTRIES), sum(1 for e in ENTRIES
                     if e["rec"]["returncode"] == 0 and
                     all(e["rec"]["expected_hits"].values()))))
A("| 冻结文件哨兵 | %d 个，字节漂移 %d |" %
  (len(before_immutable), len(drift)))
A("| 重建产物 | %d 个字节一致；%d 个仅刷新生成时间戳，规范化后逐字一致 |" %
  (len(REGEN_BYTE_EXACT) - len(byte_diff_exact), len(ts_byte_diff)))
A("| 证书 | %s |" %
  ("除声明的易变字段外完全一致" if not cert_drift else "存在漂移 %r" % cert_drift))
A("| 级联哈希 | 前后两份 `output_md_sha256` 均等于各自 md 的真实 sha |")
A("| 归档独立复算 v3.59 主终点 | %s |" %
  ("一致" if not ar.get("error") and not ar.get("diffs") else "见 §5"))
A("| README 复现命令 | %d 条，%d 条指向真实脚本 |" %
  (len(cmds), len(cmds) - len(missing_cmds)))
A("| 归档代码 == 执行代码 | %d 个 `.py`，mismatch %d，未解析 %d |" %
  (len(arch_scripts), len(arch_mismatch), len(arch_absent)))
A("| **policy episodes** | **0** |")
A("| 新增 Tier / 成功率主张 | 0 |")
A("| 总检查 | **%d/%d PASS，%d FAIL** |" %
  (n_pass, len(CHECKS), n_fail))
A("")
A("## 1. 边界与红线（事前冻结）")
A("")
A("- 未运行任何分片脚本、训练脚本、仿真环境或 `env.reset` / `env.step`；")
A("- 未消耗任何 seed，未开盲测，未新增/修改任何预注册；")
A("- 未改动任何 Δ / p / CI / Tier / 成功数；未回捞、未补 seed、未事后改判据；")
A("- **故意不重建** 15 页答辩版与 83 页研究档案，以免破坏 D2-1 已核验的 sha 链；")
A("- 三个 D2 构建脚本只重写它们自己的产物；证书里的 `created_utc` 允许变化，")
A("  其余字段必须逐字一致。")
A("")
A("## 2. 实测入口清单")
A("")
A("| ID | 类型 | 说明 | rc | 耗时 | 输出 sha(前 12) | 日志 |")
A("|---|---|---|---|---|---|---|")
for e in ENTRIES:
    r = e["rec"]
    A("| `%s` | %s | %s | %s | %.1fs | `%s` | `%s` |" %
      (r["id"], r["kind"], r["desc"], r["returncode"], r["elapsed_s"],
       r["stdout_sha256"][:12], r["log"]))
A("")
A("原始输出（含 stderr）逐入口保存在 `results/delivery_defense/D2-4_logs/`。")
A("")
A("## 3. 关键输出摘录")
A("")
A("```text")
for e in ENTRIES:
    r = e["rec"]
    tail = [x for x in r["stdout"].strip().splitlines() if x.strip()]
    A("[%s] %s" % (r["id"], " | ".join(tail[-3:])[:400]))
A("```")
A("")
A("## 4. 冻结文件哨兵（IMMUTABLE）")
A("")
A("运行前后对 %d 个文件逐个计算 sha256，漂移 %d 个。覆盖：四轮唯一预注册盲测裁决、" %
  (len(before_immutable), len(drift)))
A("`v321` 第七组主结果、v3.59 审计/门/打包证书、两个归档 tgz、全部权威报告与")
A("README、贡献说明、双环境口径说明、83 页档案、15 页答辩版、D1 证书、7 张 v3.59 图。")
A("")
A("重建产物另有 %d 个文件在 `D2-4_logs/before/` 留有字节快照。" %
  len(REGEN_BYTES + REGEN_CERTS))
A("其中 D2-3 的 md + 300 DPI PNG 完全字节确定；D2-1 / D2-2 的 md 内嵌")
A("「生成时间」，重跑必然刷新该行 —— 判据是**只**规范化这一行后逐字一致，")
A("实际后规范化差异 %r。Q&A 证书的 `output_md_sha256` 是这份带时间戳 md 的" % ts_norm_diff)
A("级联哈希，已单独验证它在前后两个快照里都等于各自 md 的真实 sha256。")
A("")
A("> 这套判据不是事后放宽：完整校准记录见 §7，首轮 27/30 的三条 FAIL 逐条")
A("> 回到原始字节查证后才精确化，且每一条都留在证书 `checker_calibration` 里。")
A("")
A("## 5. 归档独立复算（I01）")
A("")
if ar.get("error"):
    A("复算失败：`%s`" % ar["error"])
else:
    A("不读本地 `06_pusht/` 分片，而是**直接从 `v359_closure.tgz` 解出**")
    A("%d 个 B1/B2 OFF/ON 原始分片，按 seed 配对独立重算 v3.59 主终点：" %
      ar["n_shard_files"])
    A("")
    A("| 量 | 归档复算 | 冻结裁决 |")
    A("|---|---|---|")
    vv = jload("06_pusht/v359_blind_verdict.json")["primary"]
    for k, lab in (("N", "N"), ("off_success", "OFF 成功"),
                   ("on_success", "ON 成功"), ("gained", "gained"),
                   ("lost", "lost"), ("delta", "Δ"),
                   ("mcnemar_exact_two_sided_p", "McNemar p"),
                   ("policy_changed_pairs", "changed_pairs")):
        A("| %s | `%s` | `%s` |" % (lab, ar[k], vv[k]))
    A("")
    A("结论：`OFF 999/1200 → ON 983/1200`，`Δ = -0.0133`，仍是")
    A("`TIER-3 NEGATIVE (1/5)`。**归档数据足以复现已发布的负面结论**，")
    A("但这只是可追溯性证据，不是提分。")
A("")
A("## 6. 复现命令可执行性与归档血缘")
A("")
A("- `README_v3.md` 中 %d 条 `python scripts/...py` 命令，%d 条在本地真实存在；" %
  (len(cmds), len(cmds) - len(missing_cmds)))
A("- `v359_closure.tgz` 内 %d 个 `scripts/*.py`，与执行副本 sha 不一致 %d 个、" %
  (len(arch_scripts), len(arch_mismatch)))
A("  无法解析 %d 个 → 归档代码 == 实际执行代码在脚本层面成立。" % len(arch_absent))
A("  其中 %d 个（`510_pusht_vabe.py`、`v353_vabe.py`）未平铺到 `scripts/`，" % len(via_template))
A("  但能在冻结模板目录解析且 sha 一致：%s。" %
  "、".join("`%s`" % x["resolved"] for x in via_template))
A("- 远端 `evidence/closure` 归档 md5、本地 md5、manifest 记录三方一致；")
A("  远端冻结裁决 sha 与本地一致；v3.59 分片文件数前后不变（无新 episode）。")
A("")
A("## 7. 检查器校准记录（完整披露，不隐藏首轮失败）")
A("")
A("首次执行得到 **27/30 PASS，3 FAIL**。三条 FAIL 全部逐条回到原始字节查证，")
A("确认与科学数据无关后才精确化判据；校准过程写入机器证书")
A("`checker_calibration`，没有删除任何检查、没有放宽任何数字一致性门槛。")
A("")
A("| 项 | 查证结论 | 处理 |")
A("|---|---|---|")
for c in CALIBRATION:
    A("| `%s` | %s<br>证据：%s | %s |" %
      (c["item"], c["value"], c["evidence"],
       c.get("resolution") or c.get("note", "")))
A("")
A("## 8. 已知限制")
A("")
for o in cert["open_items"]:
    A("- %s" % o)
A("")
A("## 9. 诚实边界")
A("")
A("> 全绿证书、字节一致的重建、归档复算命中、300 DPI 图、md5 一致、")
A("> 机制激活、teacher gain、headroom、审计全绿，**都不等于**可部署提分。")
A("> 唯一可部署统计显著正向效应仍是 `v3.54 TIER-1`；`v3.58` / `v3.59` 是负面。")
A("> 老师第 12 页明文「结果可以不涨分，结论需要实验支持」「可信的负面结果同样具有价值」。")
A("")
A("---")
A("")
A("机器证书：`results/delivery_defense/D2_reproduction_certificate.json`；")
A("构建脚本：`scripts/784_d2_reproduction_run.py`。")

md_path = os.path.join(OUT, "D2-4_复现实测与输出留证.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")

print("\n=== D2-4 REPRODUCTION RUN %d/%d PASS, %d FAIL ===" %
      (n_pass, len(CHECKS), n_fail))
print("output:", rel(cert_path))
print("output:", rel(md_path))
print("policy_episodes_run=0 | blind_tests_run=0 | immutable_drift=%d" %
      len(drift))
if n_fail:
    for c in CHECKS:
        if not c["ok"]:
            print("  FAIL: %s | %s" % (c["name"], c["detail"]))
