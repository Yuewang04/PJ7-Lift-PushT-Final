#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.44 archive collection-glob defect fix (ZERO effect episodes).

Root cause
----------
make_v321_archive.py PATS collects "06_pusht/*.json", "06_pusht/*.csv",
"06_pusht/*.npz" but NOT "*.hdf5".  V344_KEYS (added by 334) hard-requires

    06_pusht/v344_boot_demos.hdf5
    06_pusht/v344_teacher_demos.hdf5

Both files EXIST on disk with sha256 matching their frozen certificates,
so archive #1 aborted with "archive incomplete: 2 missing", leaving a
STALE manifest/tarball and causing 4 cascading FAILs in 336
(manifest/tarball/evidence/paired-results).  Those 4 were consequences
of the aborted archive run, not independent compliance defects.

Fix
---
Add exactly those two paths to PATS.  Use EXACT paths, NOT a "*.hdf5"
glob, so the large official pusht_demos.hdf5 stays out of the course
deliverable (same convention as the existing v338_pose_net.pt entry).
Both archive copies (root + scripts/) are patched byte-identically.

Discipline (hard red lines)
---------------------------
This is a pure ARCHIVE-COMPLETENESS fix performed AFTER the single
pre-registered blind test.  It runs ZERO episodes, adds ZERO seeds, and
changes NO criterion, Tier, statistic, number, result file, runner byte
or document text.  The two offline assets are VERIFIED (sha256 against
their frozen certificates) and then merely referenced; their bytes are
untouched.  A disclosure certificate records all of this.

"流程全绿 / 归档完整" does NOT mean the effect improved.  The published
verdict stays TIER-3 NEGATIVE (1/5).
"""
import glob
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
# On the remote this script lives in <ROOT>/scripts/, so the project root is
# the parent directory.  Allow an explicit override for local dry-runs.
PROJ = os.environ.get("PJ7_ROOT", os.path.dirname(ROOT))
PDIR = os.path.join(PROJ, "06_pusht")
SDIR = os.path.join(PROJ, "scripts")

ARCHIVES = [os.path.join(PROJ, "make_v321_archive.py"),
            os.path.join(SDIR, "make_v321_archive.py")]

ANCHOR = '    "06_pusht/*.json", "06_pusht/*.csv", "06_pusht/*.npz",\n'
MARKER = "# v3.44 TDB offline libraries: exact paths, NOT \"*.hdf5\" glob"
ADD = (ANCHOR +
       "    " + MARKER + "\n"
       "    # (a glob would also pull the large official pusht_demos.hdf5)\n"
       '    "06_pusht/v344_boot_demos.hdf5",\n'
       '    "06_pusht/v344_teacher_demos.hdf5",\n')


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def main():
    # ---- 0. frozen verdict must already exist (blind test done BEFORE fix)
    vp = os.path.join(PDIR, "v344_verdict.json")
    assert os.path.isfile(vp), "blind verdict missing: fix must come AFTER blind"
    V = J("v344_verdict.json")
    tier = V["criteria"]["tier"]
    delta = V["primary"]["delta"]
    assert "NEGATIVE" in tier, "unexpected tier %s" % tier

    # ---- 1. verify the two offline assets against frozen certificates
    boot = J("v344_boot_library_certificate.json")
    teach = J("v344_teacher_library_certificate.json")
    assets = {}
    for cert, key in ((boot, "hdf5_sha256"), (teach, "hdf5_sha256")):
        rel = cert["hdf5"].split("06_pusht/")[-1]
        p = os.path.join(PDIR, rel)
        assert os.path.isfile(p), "asset missing on disk: " + p
        got = sha(p)
        assert got == cert[key], ("asset sha mismatch", p, got, cert[key])
        assets[rel] = got
    print("assets verified (bytes UNCHANGED):", sorted(assets))

    # ---- 2. read both archive copies, require byte identity BEFORE patch
    texts = [open(p, encoding="utf-8").read() for p in ARCHIVES]
    assert texts[0] == texts[1], "archive copies differ BEFORE fix"
    assert "V344_KEYS" in texts[0] and "logs/v344_" in texts[0], \
        "334 patch missing"
    assert '"06_pusht/v344_final_gate.json"' not in texts[0], \
        "cyclic hard key present"

    patched = 0
    out = []
    for t in texts:
        if MARKER in t:
            print("already patched; idempotent skip")
            out.append(t)
            continue
        assert t.count(ANCHOR) == 1, "PATS anchor not unique"
        assert '"06_pusht/v344_boot_demos.hdf5",' in t, \
            "V344_KEYS asset key missing"
        t2 = t.replace(ANCHOR, ADD, 1)
        out.append(t2)
        patched += 1
    print("patched copies:", patched)

    # ---- 3. structural assertions on the patched source
    for t in out:
        assert MARKER in t
        assert t.count('"06_pusht/v344_boot_demos.hdf5",') == 2, \
            "expected exactly one PATS entry + one V344_KEYS entry"
        assert t.count('"06_pusht/v344_teacher_demos.hdf5",') == 2
        # Only the PATS glob entry is forbidden; our explanatory comment
        # legitimately contains the literal "*.hdf5" text.
        assert '"06_pusht/*.hdf5",' not in t, "accidental hdf5 PATS glob"
        assert "V344_KEYS" in t and "logs/v344_" in t
        assert '"06_pusht/v344_final_gate.json"' not in t
        compile(t, "make_v321_archive.py", "exec")  # syntax check, no exec
    assert out[0] == out[1], "archive copies differ AFTER fix"

    for p, t in zip(ARCHIVES, out):
        with open(p, "w", encoding="utf-8") as f:
            f.write(t)
    assert open(ARCHIVES[0], "rb").read() == open(ARCHIVES[1], "rb").read()
    print("both archive copies byte-identical after fix")

    # ---- 4. prove the two hdf5 now enter the collected file set
    for rel in assets:
        assert "06_pusht/" + rel in out[0], "PATS entry missing for " + rel
    # The official demo library must stay OUT of PATS (exact-path convention).
    assert '"06_pusht/pusht_demos.hdf5"' not in out[0], \
        "official demo library accidentally added to PATS"
    # Emulate the archive's collection glob for the two exact paths.
    for rel in assets:
        p = os.path.join(PROJ, "06_pusht", rel)
        assert os.path.isfile(p) and glob.glob(p) == [p], \
            "exact PATS path does not resolve: " + rel
    print("both exact PATS paths resolve to real files; official hdf5 excluded")

    # ---- 5. append-only disclosure certificate (zero episodes)
    cert = {
        "version": "V344 ARCHIVE COLLECTION GLOB FIX",
        "kind": "ARCHIVE_COMPLETENESS_FIX_NOT_AN_OUTCOME",
        "script": "scripts/339_v344_archive_fix.py",
        "episodes_run_by_this_script": 0,
        "effect_estimation_episodes_run": 0,
        "blind_test_completed_before_fix": True,
        "blind_test_n_paired_seeds": V["primary"]["N"],
        "published_verdict_tier": tier,
        "published_verdict_delta": delta,
        "root_cause": (
            "make_v321_archive.py PATS collected 06_pusht/*.json, *.csv, "
            "*.npz but not *.hdf5, while V344_KEYS hard-required the two "
            "v3.44 offline libraries. archive #1 aborted with 2 missing, "
            "leaving a stale manifest/tarball; 336 then reported 4 "
            "consequential FAILs (19/23)."),
        "fix": (
            "Added the two EXACT paths to PATS (not a *.hdf5 glob, so the "
            "large official pusht_demos.hdf5 stays out). Both archive "
            "copies patched byte-identically. Asset sha256 verified "
            "against frozen certificates; asset bytes untouched."),
        "asset_sha256_verified": assets,
        "archive_copies_byte_identical": True,
        "unchanged": {
            "criteria": True,
            "tier_rule": True,
            "statistics": True,
            "effect_seed_pools": True,
            "cal_numbers": True,
            "dev_numbers": True,
            "blind_results": True,
            "verdict_numbers": True,
            "tier": True,
            "preregistration_bytes": True,
            "runner_bytes": True,
            "document_text": True,
        },
        "honesty_note": (
            "This fixes an archive-collection defect, NOT an outcome. "
            "流程全绿 / 归档完整 不等于效果提升；"
            "the verdict remains TIER-3 NEGATIVE (1/5), "
            "and no blind seed was re-fished, appended, or re-judged."),
    }
    cp = os.path.join(PDIR, "v344_archive_hdf5_fix_certificate.json")
    assert not os.path.isfile(cp), "disclosure certificate already exists"
    with open(cp, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("disclosure certificate written:", os.path.basename(cp))
    print("V344 ARCHIVE FIX OK | episodes run: 0 | tier unchanged:", tier)
    return 0


if __name__ == "__main__":
    sys.exit(main())
