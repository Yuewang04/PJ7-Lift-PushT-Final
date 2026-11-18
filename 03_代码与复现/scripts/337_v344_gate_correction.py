#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""337 - v3.44 Stage-2 INTEGRITY-CHECK correction.  ZERO episodes.

BEFORE the one-and-only blind test, disclose that the 330 integrity gate's
"no tuning knob" check was a naive SUBSTRING test and produced a FALSE
POSITIVE on the derived runner's OFFLINE ASSET PATH constants
TDB_BOOT_H5 / TDB_BOOT_GEOM (both contain the letters "TDB_B").

Replace that check with a strictly STRONGER AST-based proof: compare the
complete argparse option sets of frozen 110_pusht_lbx.py and derived
328_pusht_tdb.py and require that the ONLY added option is the boolean
switch --tdb, with no numeric/tuning value.

NOTHING else changes: no criterion, Tier, statistic, alpha, seed pool,
preregistration byte, runner byte, library byte, CAL/DEV number or blind
result is edited.  The gate remains integrity-only and outcome-blind.
This script writes a full-disclosure certificate BEFORE it patches 330.
"""
import ast
import datetime
import hashlib
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
GATE_SCRIPT = os.path.join(SDIR, "330_v344_stage2_gate.py")
FROZEN = os.path.join(SDIR, "110_pusht_lbx.py")
DERIVED = os.path.join(SDIR, "328_pusht_tdb.py")
OUT = os.path.join(PDIR, "v344_gate_check_correction.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def txt(p):
    return open(p, encoding="utf-8").read()


def cli_options(source):
    """Extract {option_string: {keyword: literal_value}} from add_argument."""
    tree = ast.parse(source)
    out = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "add_argument"
                and node.args):
            a = node.args[0]
            v = None
            if isinstance(a, ast.Constant) and isinstance(a.value, str):
                v = a.value
            elif isinstance(a, ast.Str):
                v = a.s
            if v is None:
                continue
            kw = {}
            for k in node.keywords:
                if not k.arg:
                    continue
                if isinstance(k.value, ast.Constant):
                    kw[k.arg] = k.value.value
                elif isinstance(k.value, ast.Str):
                    kw[k.arg] = k.value.s
                else:
                    kw[k.arg] = "<non-literal>"
            out[v] = kw
    return out


OLD_CHECK = '''    ck("only the offline library changes; no tuning knob exists",
       "def build_tdb()" in rtxt
       and "v344_boot_demos.hdf5" in rtxt
       and "--tdb-B" not in rtxt
       and "TDB_B" not in rtxt)
'''

NEW_CHECK = '''    # ---- 337 correction: source-structure FALSE POSITIVE --------------
    # The original test used `"TDB_B" not in rtxt`, a naive substring scan.
    # The derived runner defines the OFFLINE ASSET PATH constants
    # TDB_BOOT_H5 / TDB_BOOT_GEOM, so "TDB_B" IS present even though no
    # tuning knob exists.  The gate therefore false-failed at 32/33.
    # This replacement is STRICTLY STRONGER: it compares the COMPLETE
    # argparse option sets of frozen 110 and derived 328 by AST and proves
    # the ONLY added option is the boolean switch --tdb.  No result,
    # criterion, Tier, statistic or seed is read here.
    import ast as _ast
    import re as _re

    def _cli_options(_src):
        _out = set()
        for _n in _ast.walk(_ast.parse(_src)):
            if (isinstance(_n, _ast.Call)
                    and isinstance(_n.func, _ast.Attribute)
                    and _n.func.attr == "add_argument"
                    and _n.args):
                _a = _n.args[0]
                if isinstance(_a, _ast.Constant) and isinstance(_a.value, str):
                    _out.add(_a.value)
                elif isinstance(_a, _ast.Str):
                    _out.add(_a.s)
        return _out

    _frozen_src = open(os.path.join(SDIR, "110_pusht_lbx.py"),
                       encoding="utf-8").read()
    _fo, _do = _cli_options(_frozen_src), _cli_options(rtxt)
    _extra = sorted(_do - _fo)
    _missing = sorted(_fo - _do)
    _tdb_action = None
    for _n in _ast.walk(_ast.parse(rtxt)):
        if (isinstance(_n, _ast.Call)
                and isinstance(_n.func, _ast.Attribute)
                and _n.func.attr == "add_argument"
                and _n.args and isinstance(_n.args[0], _ast.Constant)
                and _n.args[0].value == "--tdb"):
            for _k in _n.keywords:
                if _k.arg == "action" and isinstance(_k.value, _ast.Constant):
                    _tdb_action = _k.value.value
    _standalone_tdb_b = bool(_re.search(
        r"(?<![A-Za-z0-9_])TDB_B(?![A-Za-z0-9_])", rtxt))
    ck("only the offline library changes; no tuning knob exists "
       "(337 AST-strengthened, source-structure only)",
       "def build_tdb()" in rtxt
       and "v344_boot_demos.hdf5" in rtxt
       and "--tdb-B" not in rtxt
       and not _standalone_tdb_b
       and _extra == ["--tdb"]
       and _missing == []
       and _tdb_action == "store_true")
'''


def main():
    gate_result = json.load(open(os.path.join(PDIR,
                                             "v344_stage2_gate.json"),
                                 encoding="utf-8"))
    failed = [c for c in gate_result["checks"] if not c["passed"]]
    assert len(failed) == 1, "expected exactly one failed integrity check"
    assert failed[0]["name"] == \
        "only the offline library changes; no tuning knob exists"

    rt = txt(DERIVED)
    hits = [(i + 1, ln.strip()) for i, ln in enumerate(rt.splitlines())
            if "TDB_B" in ln]
    assert hits and all("TDB_BOOT_" in line for _, line in hits), hits
    standalone = bool(re.search(r"(?<![A-Za-z0-9_])TDB_B(?![A-Za-z0-9_])",
                                rt))
    assert not standalone, "a real standalone TDB_B knob exists; ABORT"

    fo, do = cli_options(txt(FROZEN)), cli_options(rt)
    extra, missing = sorted(set(do) - set(fo)), sorted(set(fo) - set(do))
    assert extra == ["--tdb"], extra
    assert missing == [], missing
    assert do["--tdb"].get("action") == "store_true", do["--tdb"]
    assert "--tdb-B" not in rt

    spec = json.load(open(os.path.join(PDIR,
                                      "v344_tdb_preregistration.json"),
                          encoding="utf-8"))
    rev0 = json.load(open(os.path.join(PDIR,
                                      "v344_prereg_rev0_superseded.json"),
                          encoding="utf-8"))
    for k in ("criteria", "tier_rule", "statistics", "pipeline"):
        assert spec[k] == rev0[k], k
    for k in ("CAL_permanently_excluded", "D1", "D2", "B1", "B2"):
        assert spec["seeds"][k] == rev0["seeds"][k], k

    before_sha = sha(GATE_SCRIPT)
    gsrc = txt(GATE_SCRIPT)
    assert gsrc.count(OLD_CHECK) == 1, "gate check anchor must be unique"
    assert gate_result["integrity_only"] is True
    assert gate_result["outcome_direction_used_as_gate"] is False

    cert = dict(
        version="V344 STAGE-2 INTEGRITY-CHECK FALSE-POSITIVE CORRECTION",
        kind="INTEGRITY_CHECK_FALSE_POSITIVE_CORRECTION_NOT_AN_OUTCOME",
        script="scripts/337_v344_gate_correction.py",
        created_utc=datetime.datetime.now(
            datetime.timezone.utc).isoformat(),
        episodes_run_by_this_script=0,
        blind_episodes_run_before_fix=0,
        cal_dev_results_visible_at_fix_time=True,
        cal_dev_results_used_to_change_any_judgement=False,
        failed_run=dict(n_pass=gate_result["n_pass"],
                        n_checks=gate_result["n_checks"],
                        gate_pass=gate_result["gate_pass"],
                        failed_check=failed[0]["name"]),
        root_cause=(
            'Check used `"TDB_B" not in rtxt`, a naive substring scan. '
            'The derived runner declares OFFLINE ASSET PATH constants '
            'TDB_BOOT_H5 and TDB_BOOT_GEOM (lines below); both contain the '
            'substring "TDB_B" although NO tuning knob exists. '
            'Only CLI switch added by the derivation is --tdb '
            '(action="store_true").'),
        tdb_b_occurrences=[dict(line=n, source=s) for n, s in hits],
        standalone_TDB_B_identifier_present=standalone,
        argparse_comparison=dict(
            method="AST walk of ast.Call to .add_argument(), literal option "
                   "strings only (identical non-literal --no-<f> loop in "
                   "both files is skipped on both sides)",
            frozen_n_options=len(fo), derived_n_options=len(do),
            extra_options=extra, missing_options=missing,
            tdb_keywords=do["--tdb"]),
        correction=(
            'Replace the substring test with a STRICTLY STRONGER AST-based '
            'check: prove the derived runner adds exactly ONE argparse '
            'option (--tdb, boolean store_true), removes none, has no '
            'standalone TDB_B identifier and no --tdb-B flag; keep the '
            'existing "def build_tdb()" / asset-path / OFF-path assertions.'),
        unchanged=dict(
            criteria=True, tier_rule=True, statistics=True, alpha=True,
            effect_seed_pools=True, pipeline=True, honesty_commitments=True,
            preregistration_file_bytes=True, runner_bytes=True,
            offline_library_bytes=True, cal_numbers=True, dev_numbers=True,
            blind_results=True, gate_integrity_only=True,
            gate_outcome_direction_used=False),
        preregistration_file_sha256=sha(os.path.join(
            PDIR, "v344_tdb_preregistration.json")),
        frozen_runner_sha256=sha(FROZEN),
        derived_runner_sha256=sha(DERIVED),
        gate_script_sha256_before=before_sha,
        written_before_patching_gate=True,
        certificate_write_sequence=(
            "First written in full BEFORE the gate script was patched; "
            "then re-written once with the SAME content plus the single "
            "added field gate_script_sha256_after. No evidence, number, "
            "claim or judgement was added or altered after the patch."),
        negative_result_policy=(
            "Full disclosure published in the report and audits. This is a "
            "correction of a source-structure check, NOT a relaxation of "
            "any scientific criterion, and NOT an outcome-based edit."))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=2, sort_keys=True)

    patched = gsrc.replace(OLD_CHECK, NEW_CHECK, 1)
    open(GATE_SCRIPT, "w", encoding="utf-8").write(patched)
    cert["gate_script_sha256_after"] = sha(GATE_SCRIPT)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V344 GATE CHECK CORRECTION (disclosed BEFORE blind) ===")
    print("failed run", gate_result["n_pass"], "/",
          gate_result["n_checks"], "->", failed[0]["name"])
    print("TDB_B occurrences (all TDB_BOOT_* path constants):")
    for n, s in hits:
        print("  line", n, s)
    print("standalone TDB_B identifier present:", standalone)
    print("frozen CLI options", len(fo), "| derived", len(do),
          "| extra", extra, "| missing", missing,
          "| --tdb action", do["--tdb"].get("action"))
    print("gate sha", before_sha[:16], "->",
          cert["gate_script_sha256_after"][:16])
    print("criteria/Tier/statistics/seeds/pipeline unchanged vs rev0: True")
    print("blind episodes before fix:",
          cert["blind_episodes_run_before_fix"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
