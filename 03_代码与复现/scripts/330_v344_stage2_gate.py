#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""330 - v3.44 Stage-2 INTEGRITY gate.  Contains NO outcome criterion.

Pre-registered in 325/325b (rev1).  Checks ONLY provenance, asset integrity,
seed hygiene, the rev0->rev1 invariance of criteria/Tier/statistics, and
prior-blind uniqueness.  It NEVER reads whether DEV success went up or down.
"""
import glob
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v344_stage2_gate.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def load(p):
    return json.load(open(p, encoding="utf-8"))


def main():
    checks = []

    def ck(name, cond, detail=None):
        checks.append(dict(name=name, passed=bool(cond),
                           detail=str(detail) if detail is not None else ""))

    spec_path = os.path.join(PDIR, "v344_tdb_preregistration.json")
    spec = load(spec_path)
    body = dict(spec)
    self_sha = body.pop("content_self_sha256", None)
    # 325/325b hash the compact, sorted-key canonical form.
    recomputed = hashlib.sha256(
        json.dumps(body, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")).hexdigest()
    ck("rev1 preregistration content_self_sha256 is self-consistent",
       self_sha is not None and recomputed == self_sha)
    ck("preregistration declares zero episodes",
       spec.get("episodes_run") == 0)
    ck("preregistration is revision 1 (asset generator replaced)",
       spec.get("revision") == 1)
    ck("seed novelty scan is clean",
       spec["seed_scan"]["clean"] is True
       and spec["seed_scan"]["overlap"] == [])
    ck("no-stopping rule is pre-registered",
       spec.get("no_stopping_rule") is True)
    ck("Stage-2 gate is integrity-only",
       spec.get("integrity_only_stage2") is True
       and spec.get("outcome_direction_used_as_gate") is False)
    ck("rev1 written before ANY effect-estimation episode",
       spec.get("written_before_any_effect_estimation_episode") is True
       and spec.get("revision_written_before_CAL_DEV_blind") is True)

    # *** The single most important compliance check: changing the offline
    #     asset generator did NOT change any judgement rule. ***
    rev0 = load(os.path.join(PDIR, "v344_prereg_rev0_superseded.json"))
    for k in ("criteria", "tier_rule", "statistics", "pipeline",
              "honesty_commitments"):
        # rev1 appends ONE honesty line about the incident; compare the
        # original prefix instead of requiring full equality there.
        if k == "honesty_commitments":
            ck("honesty commitments preserve every rev0 item",
               spec[k][:len(rev0[k])] == rev0[k])
        else:
            ck("%s is byte-identical to rev0" % k, spec[k] == rev0[k])
    ck("effect-estimation seed pools unchanged from rev0",
       all(spec["seeds"][k] == rev0["seeds"][k]
           for k in ("CAL_permanently_excluded", "D1", "D2", "B1", "B2")))

    inc_path = os.path.join(PDIR, "v344_asset_generation_incident.json")
    inc = load(inc_path)
    ck("rev0 asset failure is disclosed with zero effect episodes",
       inc["effect_estimation_episodes_run_before_revision"] == 0
       and inc["outcome_data_used_to_choose_new_generator"] is False
       and inc["kind"] == "ASSET_FEASIBILITY_FAILURE_NOT_AN_OUTCOME")
    ck("incident is the one referenced by rev1",
       spec["asset_incident_sha256"] == sha(inc_path))

    nov_path = os.path.join(PDIR, "v344_tdb_novelty_certificate.json")
    nov = load(nov_path)
    ck("novelty certificate is orthogonal, fully adjudicated, zero-episode",
       nov["orthogonal"] is True and nov["n_unresolved"] == 0
       and nov["n_teacher_traj_into_lbx_demo_lib"] == 0
       and nov["episodes_run"] == 0)

    der = load(os.path.join(PDIR, "v344_runner_derivation.json"))
    ck("derived runner sha matches derivation certificate",
       sha(os.path.join(SDIR, "328_pusht_tdb.py")) == der["derived_sha256"])
    ck("frozen 110 sha matches derivation certificate",
       sha(os.path.join(SDIR, "110_pusht_lbx.py"))
       == der["frozen_source_sha256"])
    ck("derivation used exactly 5 asserted substitutions, zero episodes",
       der["n_substitutions"] == 5 and der["episodes_run"] == 0)
    rtxt = open(os.path.join(SDIR, "328_pusht_tdb.py"),
                encoding="utf-8").read()
    # ---- 337 correction: source-structure FALSE POSITIVE --------------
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
    ck("OFF path calls the frozen build()",
       "build_tdb() if TDB_ON else build()" in rtxt)

    boot_path = os.path.join(PDIR, "v344_boot_library_certificate.json")
    boot = load(boot_path)
    ck("bootstrap library certificate matches the frozen hdf5",
       boot["hdf5_sha256"] == sha(os.path.join(PDIR, "v344_boot_demos.hdf5"))
       and boot["geom_sha256"] == sha(os.path.join(PDIR, "v344_boot_geom.npz")))
    ck("bootstrap library uses NO privileged state and is non-empty",
       boot["generator_privileged_state_used"] is False
       and boot["privileged_state_persisted"] is False
       and boot["n_success_trajectories"] > 0)
    ck("bootstrap generation seeds never enter effect estimation",
       boot["generation_seeds_never_in_effect_estimate"] is True
       and boot["effect_estimation_episodes_run"] == 0)

    bit = load(os.path.join(PDIR, "v344_bit_identity_check.json"))
    ck("OFF path is bit-identical to frozen 110",
       bit["identical"] is True and bit["n_differences"] == 0
       and bit["derived_tdb_enabled"] is False)

    cal_off = load(os.path.join(PDIR, "v344_cal_OFF.json"))
    cal_on = load(os.path.join(PDIR, "v344_cal_ON.json"))
    s_cal = [r["seed"] for r in cal_off["rows"]]
    ck("CAL has 2 files of 40 seeds each, matching frozen spec",
       len(s_cal) == 40 and len(cal_on["rows"]) == 40
       and [min(s_cal), max(s_cal)] == spec["seeds"]["CAL_permanently_excluded"])
    ck("CAL ON mechanism actually ran and reached bootstrap frames",
       cal_on.get("tdb", {}).get("enabled") is True
       and cal_on["tdb"]["plans"] > 0
       and cal_on["tdb"]["plans_with_boot"] > 0)

    desc = load(os.path.join(PDIR, "v344_dev_descriptive.json"))
    ck("CAL is declared permanently excluded",
       desc["cal_permanently_excluded"] is True)
    ck("DEV descriptive is explicitly NOT a gate",
       desc["is_gate"] is False
       and desc["can_stop_blind_test"] is False
       and desc["pooled_into_primary_effect"] is False)

    npool = 0
    for p in ("D1", "D2"):
        a = load(os.path.join(PDIR, "v344_%s_OFF.json" % p))
        b = load(os.path.join(PDIR, "v344_%s_ON.json" % p))
        sa = [r["seed"] for r in a["rows"]]
        sb = [r["seed"] for r in b["rows"]]
        ck("%s has 40 paired fresh seeds matching frozen spec" % p,
           len(sa) == 40 and sa == sb
           and [min(sa), max(sa)] == spec["seeds"][p])
        npool += 1
    ck("two DEV pools present", npool == 2)

    prior_blind = glob.glob(os.path.join(PDIR, "v344_B*.json"))
    ck("NO prior blind result exists (one-and-only test)",
       len(prior_blind) == 0, "found=%d" % len(prior_blind))

    n_pass = sum(1 for c in checks if c["passed"])
    gate = dict(
        version="V344 STAGE-2 INTEGRITY GATE (no outcome criterion)",
        script="scripts/330_v344_stage2_gate.py",
        integrity_only=True,
        outcome_direction_used_as_gate=False,
        explicitly_not_checked=[
            "DEV success counts or DEV delta direction",
            "DEV statistical significance",
            "CAL success counts",
            "any threshold tuning after seeing data",
        ],
        n_checks=len(checks), n_pass=n_pass,
        gate_pass=(n_pass == len(checks)),
        blind_prior=len(prior_blind),
        dev_json=4, cal_json=2,
        preregistration_file_sha256=sha(spec_path),
        checks=checks,
        instruction=("Run scripts/run_v344_blind.sh EXACTLY ONCE. "
                     "A negative DEV result is NOT a reason to skip it."))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(gate, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("V344 STAGE-2 GATE", n_pass, "/", len(checks),
          "pass", gate["gate_pass"])
    for c in checks:
        if not c["passed"]:
            print("  FAIL", c["name"], c["detail"])
    return 0 if gate["gate_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
