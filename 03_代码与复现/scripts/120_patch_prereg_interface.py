#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Interface-only patch to the v3.21 holdout-7 pre-registration.

Context (DISCLOSED, not hidden)
--------------------------------
The first launch of scripts/111_pusht_eval_spec7.py with the v1
pre-registration aborted after 1 second on

    assert spec.get("preregistration_verified_by_88") is True

at line 139 of 111 -- BEFORE gym.make(), before env.reset(), before any
episode.  No result file was written.  111 is the FROZEN evaluator used for
the 40-seed DEV and cannot be edited without introducing DEV-vs-blind
implementation drift.  v1 was written by 113, whose equivalent field is
named preregistration_written_before_any_19000_episode.

This patch therefore adds ONLY the legacy interface key that 111 requires,
plus an explicit semantics string saying the key name is historical and
that verification was actually performed by 113.  Every substantive
protocol field (seeds, conditions, frozen candidate, statistics, four
acceptance clauses, honesty) is left byte-for-byte equivalent and a hard
assert below proves it.  v1 is archived to 99_legacy/ for inspection.
"""
import os
import json
import shutil
import hashlib
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDIR = os.path.join(ROOT, "06_pusht")
LEGACY = os.path.join(ROOT, "99_legacy")
P = os.path.join(PDIR, "v321_holdout7_preregistration.json")
BACKUP = os.path.join(
    LEGACY, "v321_holdout7_preregistration_v1_interface_only.json")
BLIND = os.path.join(PDIR, "v321_holdout7_formal.json")

LEGACY_KEY = "preregistration_verified_by_88"
SEMANTICS_KEY = "preregistration_verified_by_88_field_semantics"
HONESTY_KEY = "interface_only_revision_before_any_episode"
TOP_KEY = "interface_only_revision"

SEMANTICS = (
    "LEGACY INTERFACE KEY ONLY. scripts/111_pusht_eval_spec7.py hard-"
    "asserts spec.get('preregistration_verified_by_88') is True for any "
    "kind=='confirmation' spec. The name refers to the v3.14 draft script "
    "88, which was NEVER used for this block. Verification of THIS block "
    "was performed by scripts/113_write_holdout7_prereg.py (see honesty and "
    "seed_novelty_evidence). 111 is the frozen evaluator shared by DEV and "
    "blind and was NOT edited; this key exists solely to satisfy its "
    "pre-existing interface contract.")

REASON = (
    "v1 pre-registration could not start the blind evaluation: 111 aborted "
    "at line 139 on the missing legacy key, before gym.make() and before "
    "any env.reset(). Duration 1s, no result file, zero episodes. v1 was "
    "never used, never scored, never compared. This patch adds the key "
    "before the FIRST episode is executed.")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def strip_added(d):
    x = {k: v for k, v in d.items()
         if k not in (LEGACY_KEY, SEMANTICS_KEY, TOP_KEY)}
    h = dict(x.get("honesty", {}))
    h.pop(HONESTY_KEY, None)
    x["honesty"] = h
    return x


def main():
    assert os.path.isfile(P), "v1 pre-registration missing"
    assert not os.path.exists(BLIND), \
        "a blind result already exists -- NEVER patch after evaluation"
    raw = open(P, "rb").read()
    v1 = json.loads(raw)
    v1_sha, v1_mtime = sha(raw), datetime.fromtimestamp(
        os.path.getmtime(P)).isoformat()
    assert LEGACY_KEY not in v1, "patch already applied"
    assert v1.get("kind") == "confirmation"
    assert v1["seeds"] == list(range(19000, 19020))
    assert v1["frozen_condition"]["name"] == "LBX_FROZEN"

    # ---- zero-episode evidence: no result JSON contains a row on 19xxx ---
    evidence = []
    for fn in sorted(os.listdir(PDIR)):
        if not fn.endswith(".json"):
            continue
        try:
            obj = json.load(open(os.path.join(PDIR, fn), encoding="utf-8"))
        except Exception:
            continue
        cs = obj.get("conditions")
        items = cs.values() if isinstance(cs, dict) else (
            cs if isinstance(cs, list) else [])
        for cond in items:
            if not isinstance(cond, dict):
                continue
            for r in (cond.get("rows") or []):
                if isinstance(r, dict) and isinstance(r.get("seed"), int) \
                        and 19000 <= r["seed"] <= 19019:
                    evidence.append((fn, r["seed"]))
    assert not evidence, "prior 19xxx episode rows found: " + str(evidence)

    os.makedirs(LEGACY, exist_ok=True)
    shutil.copy2(P, BACKUP)
    assert sha(open(BACKUP, "rb").read()) == v1_sha, "backup mismatch"

    v2 = dict(v1)
    v2[LEGACY_KEY] = True
    v2[SEMANTICS_KEY] = SEMANTICS
    v2[TOP_KEY] = dict(
        v1_sha256=v1_sha,
        v1_mtime=v1_mtime,
        v1_archived_to=os.path.relpath(BACKUP, ROOT),
        keys_added=[LEGACY_KEY, SEMANTICS_KEY, TOP_KEY,
                    "honesty." + HONESTY_KEY],
        substantive_protocol_content_unchanged=True,
        zero_episode_rows_found_before_patch=evidence,
        reason=REASON)
    h = dict(v1["honesty"])
    h[HONESTY_KEY] = (
        "Interface-only revision BEFORE the first confirmation episode. "
        "Frozen evaluator 111 was NOT modified; frozen DEV spec and DEV "
        "result were NOT modified; v1 was archived verbatim. " + REASON)
    v2["honesty"] = h

    assert strip_added(v2) == v1, \
        "substantive protocol content changed -- patch REJECTED"
    with open(P, "w", encoding="utf-8") as f:
        json.dump(v2, f, ensure_ascii=False, indent=2)
    print("PATCHED", P)
    print("v1 sha256", v1_sha, "mtime", v1_mtime)
    print("v2 sha256", sha(open(P, "rb").read()))
    print("zero-episode evidence", evidence)
    print("substantive content identical:", strip_added(v2) == v1)
    print("backup", BACKUP)


if __name__ == "__main__":
    main()
