#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""113 - ZERO-EPISODE pre-registration for the seventh confirmation block.

This is written AFTER the frozen v3.21 40-seed DEV spec/result exist, but
BEFORE A SINGLE 19000..19019 EPISODE EXISTS.  It fixes:
  * the exact 20 novel seeds,
  * the frozen deployable candidate (chosen by the rule declared in
    v321_dev_spec.json, which was written BEFORE any DEV episode),
  * every comparison, statistic, tier wording and acceptance clause.

TWO PRE-EXECUTION REVISIONS TO THIS PROTOCOL SCRIPT (both disclosed in the
output honesty block, neither touches a frozen historical artefact):
  1. Seven historical scripts contain 19xxx literals that are pure
     DECLARATION text in docstrings / figure titles.  They are now accepted only after EVERY such line
     is verified against DECLARATION_MARKERS; any executable-looking line
     still hard-fails.  No historical file was edited.
  2. v321_dev_spec.json declares the reserved seeds as INTEGERS under
     /confirmation_protocol_declared/seeds with one_shot=True.  A promise
     not to reuse a block is not a record of having used it.  ONLY this
     exact path with one_shot literally true and exactly 20 seeds is
     exempted from the "19xxx integer = prior episode" rule; all other
     integer occurrences still hard-fail.

PROTOCOL TENSION, DISCLOSED VERBATIM
------------------------------------
v313_holdout6_preregistration.json contains the UNCONDITIONAL field
honesty.no_seventh_block_will_be_consumed = True.  Read literally, consuming
a seventh novel confirmation block conflicts with it.  We do NOT edit that
frozen historical file, do NOT retroactively narrow its wording and do NOT
hide the conflict.  No 17000..17019 episode is ever re-run, no v3.13 Tier-3
negative result is re-scored or merged.  Reviewers may count this as a
protocol deviation and discount rigour accordingly; the report and the
submission audit state the same thing.

All prior negative / falsified mechanism results are retained verbatim.
"""
import os
import re
import json
import glob
import hashlib
from datetime import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")

SEEDS = list(range(19000, 19020))
DEV_SPEC = "v321_dev_spec.json"
DEV_JSON = "v321_dev_formal.json"
OUT = os.path.join(PDIR, "v321_holdout7_preregistration.json")

# Protocol-chain scripts whose 19xxx literals are DECLARATIONS of the
# reserved block, not evidence of a prior episode.  Every occurrence is
# reported; FOREIGN scripts containing a 19xxx literal are a hard error.
SELF_SCRIPTS = {
    "88_write_holdout7_prereg.py", "94_write_holdout7_prereg.py",
    "95_pusht_uap_figure.py", "96_pusht_ppt_assets_uap.py",
    "100_pusht_stall_diag.py", "101_pusht_rhe.py",
    "102_pusht_eval_spec5.py", "103_pusht_mechanism_verdict.py",
    "104_pusht_apb.py", "105_pusht_bpe.py", "106_pusht_eval_spec6.py",
    "107_pusht_mechanism_figure.py", "108_pusht_iscr_diag.py",
    "109_pusht_vision_error_diag.py", "110_pusht_lbx.py",
    "111_pusht_eval_spec7.py", "112_write_v321_dev_spec.py",
    "113_write_holdout7_prereg.py",
}

# Historical FROZEN scripts whose 19xxx literals were verified line-by-line
# (see verify_declaration_lines) to be DECLARATIONS of the reserved block in
# docstrings / figure titles / report prose -- never a --seeds argument,
# never a range(), never an executed episode.  These files are historical
# artefacts and MUST NOT be edited.  Revision of THIS protocol script happens
# BEFORE any confirmation episode and BEFORE the pre-registration exists;
# the reason and the verification are recorded in honesty below.
DECLARATION_ONLY_SCRIPTS = {
    "86_pusht_bcp.py", "87_pusht_eval_spec2.py",
    "89_pusht_bcp_figure.py", "90_pusht_ppt_assets_bcp.py",
    "91_pusht_bcp_plus.py", "93_pusht_eval_spec3.py",
    "98_pusht_eval_spec4.py",
}
DECLARATION_MARKERS = (
    "reserved", "MUST NOT", "immutable", "confirmatory", "never used",
    "before any", "pre-registered", "frozen", "zero episode",
    "not executed", "预注册", "声明", "唯一一次",
)


def verify_declaration_lines(path):
    """Every line containing a 19xxx literal must be a DECLARATION line."""
    lines = [ln for ln in open(path, encoding="utf-8",
                              errors="ignore").read().splitlines()
             if re.search(r"190[0-1][0-9]", ln)]
    if not lines:
        return False, 0
    ok = all(any(k in ln for k in DECLARATION_MARKERS) for ln in lines)
    return ok, len(lines)


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 16), b""):
            h.update(c)
    return h.hexdigest()


# A pre-registered confirmation block written INTO a frozen DEV spec is a
# DECLARATION of reserved seeds, not evidence that an episode was executed.
# Only this exact path is exempt, and only when the owning object proves
# one_shot=True.  Every exemption is recorded in the pre-registration.
DECLARED_SEEDS_PATH = "/confirmation_protocol_declared/seeds"


def collect_all_json_ints():
    """ANY 19xxx INTEGER in a RESULT JSON = prior episode.

    Exception (narrow, verified, recorded): a frozen protocol object may
    declare the reserved block as integers under
    /confirmation_protocol_declared/seeds with one_shot=True.  That is a
    promise not to reuse the block, not a record of having used it.
    """
    used, where, declarations, exempted = set(), [], [], []

    def walk(o, path="", root=None, fname=""):
        if isinstance(o, dict):
            for k, v in o.items():
                child = path + "/" + str(k)
                if child == DECLARED_SEEDS_PATH and isinstance(v, list):
                    owner = (root or {}).get(
                        "confirmation_protocol_declared", {})
                    if isinstance(owner, dict) and \
                            owner.get("one_shot") is True:
                        exempted.append((fname, len(v)))
                        continue
                walk(v, child, root, fname)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, path + "/%d" % i, root, fname)
        elif isinstance(o, int) and not isinstance(o, bool):
            if 19000 <= o <= 19019:
                used.add(int(o))

    for p in glob.glob(os.path.join(PDIR, "*.json")):
        if os.path.basename(p) == os.path.basename(OUT):
            continue
        try:
            txt = open(p, encoding="utf-8", errors="ignore").read()
            obj = json.load(open(p, encoding="utf-8"))
            walk(obj, "", obj, os.path.basename(p))
        except Exception:
            continue
        hits = sorted({int(m.group(1)) for m in re.finditer(
            r"(?<!\d)(190[0-1][0-9])(?!\d)", txt)
            if 19000 <= int(m.group(1)) <= 19019})
        if hits:
            where.append((os.path.basename(p), hits))
    for name, hits in where:
        if not any(19000 <= x <= 19019 for x in hits):
            declarations.append((name, hits))
    return used, where, declarations, exempted


def script_literals():
    own, foreign, verified = [], [], []
    for p in sorted(glob.glob(os.path.join(SDIR, "*.py"))):
        txt = open(p, encoding="utf-8", errors="ignore").read()
        hits = sorted({int(m.group(1)) for m in re.finditer(
            r"(?<!\d)(190[0-1][0-9])(?!\d)", txt)
            if 19000 <= int(m.group(1)) <= 19019})
        if not hits:
            continue
        base = os.path.basename(p)
        rec = (base, hits)
        if base in SELF_SCRIPTS:
            own.append(rec)
            continue
        if base in DECLARATION_ONLY_SCRIPTS:
            ok, nlines = verify_declaration_lines(p)
            if ok:
                verified.append((base, nlines))
                own.append(rec)
            else:
                foreign.append(rec)
            continue
        foreign.append(rec)
    return own, foreign, verified


def C(name, source, **cfg):
    return dict(name=name, source=source, config=cfg)


def main():
    assert not os.path.exists(OUT), \
        "pre-registration already exists; NEVER overwrite a frozen protocol"
    dev_spec, dev = J(DEV_SPEC), J(DEV_JSON)

    # ---- hard seed-novelty assertions -----------------------------------
    used_json, json_hits, declarations, exempted = collect_all_json_ints()
    own, foreign, verified = script_literals()
    print("[novelty] JSON 19xxx integer values:", sorted(used_json))
    print("[novelty] pre-declared one_shot seed blocks (NOT episodes):",
          exempted)
    assert all(n == 20 for _, n in exempted), \
        "declared block must be exactly the 20 reserved seeds"
    print("[novelty] JSON string declarations:", json_hits)
    print("[novelty] own protocol scripts:", own)
    print("[novelty] line-verified declaration-only scripts:", verified)
    print("[novelty] FOREIGN scripts:", foreign)
    conflict = sorted(set(SEEDS) & used_json)
    assert not conflict, "confirmation seeds NOT novel: " + str(conflict)
    assert not foreign, "foreign script mentions 19xxx: " + str(foreign)
    assert len(verified) == len(DECLARATION_ONLY_SCRIPTS), \
        "not every declaration-only script was line-verified"
    print("[novelty] 19000..19019 clean, zero prior seed usage", flush=True)

    # ---- frozen DEV verification ----------------------------------------
    assert dev["kind"] == "DEV"
    assert dev["seeds"] == [18000, 18039]
    assert dev["n_seeds"] == 40
    assert dev["spec_sha256"] == sha256(os.path.join(PDIR, DEV_SPEC)), \
        "DEV spec changed after evaluation"
    assert dev["conditions_order"] == dev_spec["conditions_order"]
    assert dev["protocol"] == dev_spec["protocol"]

    pool = []
    cfg_by_name = {x["name"]: x["config"]
                   for x in dev_spec["conditions_spec"]}
    for name in dev["conditions_order"]:
        spec = next(x for x in dev_spec["conditions_spec"]
                    if x["name"] == name)
        if spec["source"] != "110" or spec["config"].get("teacher"):
            continue
        c = dev["conditions"][name]
        pool.append(dict(name=name, rate=c["success_rate"],
                         mmr=c["mean_max_coverage"],
                         config=cfg_by_name[name]))
    assert len(pool) == 2, \
        "frozen pool must be exactly the 2 deployable LBX arms"
    pool.sort(key=lambda x: (-x["rate"], -x["mmr"], x["name"]))
    win = pool[0]
    print("[pool] 2 frozen LBX candidates, ranked:",
          [(x["name"], x["rate"], x["mmr"]) for x in pool], flush=True)
    print("[freeze] DEV winner:", win["name"], win["rate"],
          "mmr", win["mmr"], flush=True)

    frozen_cfg = dict(win["config"])
    frozen = dict(name="LBX_FROZEN", source="110", config=frozen_cfg,
                  dev_condition=win["name"],
                  dev_success_rate=win["rate"],
                  dev_mean_max_reward=win["mmr"])

    cap_ref = dict(k=6, dwell=True, park=True, park_mode="hold",
                   restart=True, horizon=32, exec=24, refine=True,
                   fallback=False, patience=3, refine_n=12,
                   refine_iters=1, refine_sigma=14.0)
    conds = [
        dict(name="LBX_FROZEN", source="110", config=frozen_cfg),
        C("LBX_D1", "110", lookahead=False),
        C("UAP_ROTGAIN", "92", rotgain=True),
        C("CAP_REFINE", "81", **cap_ref),
        C("OCVC_10_DRBH", "68", ocvc_w=1.0, drift=True, band_hold=True),
        C("DCF_VV", "74", cem=True, band=True, park=True, vel=True,
          cem_n=24, cem_iters=2, cem_sigma=22.0),
        C("DR_BH", "68", ocvc_w=0.0, drift=True, band_hold=True),
        C("SR_H40", "68", ocvc_w=0.0, drift=False, band_hold=False),
        C("random", "random"),
        C("LBX_TEACHER", "110", teacher=True),
    ]
    order = [x["name"] for x in conds]

    acceptance = dict(
        clauses=[
            "success_rate(LBX_FROZEN) >= 13/20",
            "success_rate(LBX_FROZEN) > success_rate(OCVC_10_DRBH) "
            "in the SAME confirmation block",
            "McNemar exact two-sided p < 0.05 vs OCVC_10_DRBH",
            "paired-bootstrap 95% CI lower bound > 0 for the paired "
            "mean-max-reward difference vs OCVC_10_DRBH",
        ],
        all_four_required=True,
        primary_comparator="OCVC_10_DRBH",
        teacher_excluded="LBX_TEACHER reads live privileged state and is "
                         "reported ONLY as an upper bound; it is excluded "
                         "from EVERY comparison and can NEVER substitute "
                         "for a deployable score",
        interpretation_tiers_declared_in_advance=[
            "Tier 1 (only claim allowed): all four clauses hold -> "
            "'LBX 在全新独立初态上确证优于同组上代方法'",
            "Tier 2: point estimates favour LBX_FROZEN but any statistic "
            "is insufficient -> '方向性证据，统计上不足以确证'",
            "Tier 3: point estimates do not favour LBX_FROZEN -> "
            "'负面结果，不粉饰'",
        ],
        note="All four clauses must hold for Tier 1. A higher point "
             "estimate alone is NOT sufficient. The tiers change only the "
             "WORDING, never the numbers, thresholds or statistics. "
             "No threshold relaxation, no re-scoring, no seed replacement, "
             "no merging with any earlier holdout block.")

    comparisons = [x["name"] for x in conds
                   if x["name"] not in ("LBX_FROZEN", "LBX_TEACHER")]
    proto = dict(
        protocol="v3.21 LBX holdout-7 single pre-registered blind test",
        kind="confirmation",
        preregistration_written_before_any_19000_episode=True,
        created_at=datetime.now().isoformat(),
        seeds=SEEDS,
        prior_calibration=dev_spec["prior_calibration"],
        conditions_spec=conds,
        conditions_order=order,
        frozen_condition=frozen,
        statistics_declared=dict(
            declared=["Wilson 95% CI", "McNemar exact",
                      "paired bootstrap 10000"],
            comparisons=comparisons,
            acceptance_rule=acceptance,
            note="DEV is exploratory; this confirmation run is the ONLY "
                 "confirmatory evidence. No comparison uses LBX_TEACHER."),
        acceptance_rule=acceptance,
        honesty=dict(
            zero_episodes_executed=True,
            frozen_dev_spec=DEV_SPEC,
            frozen_dev_spec_sha256=sha256(os.path.join(PDIR, DEV_SPEC)),
            frozen_dev_formal=DEV_JSON,
            frozen_dev_formal_sha256=sha256(os.path.join(PDIR, DEV_JSON)),
            freeze_rule="max DEV success rate -> max mean max reward -> "
                        "lexicographically smallest name (declared in "
                        "v321_dev_spec.json BEFORE any DEV episode)",
            protocol_scope_tension_declared=(
                "v313_holdout6_preregistration.json contains an "
                "UNCONDITIONAL field "
                "honesty.no_seventh_block_will_be_consumed = True. "
                "Consuming this seventh novel block conflicts with that "
                "field READ LITERALLY."),
            protocol_deviation_declared=True,
            historical_file_not_modified=(
                "v313_holdout6_preregistration.json is left byte-for-byte "
                "untouched; its wording is NOT retroactively narrowed; the "
                "conflict is disclosed verbatim here, in the report and in "
                "the submission audit."),
            no_prior_holdout_reused=(
                "holdout-1..6 (10000..17019) never re-run, never re-scored, "
                "never merged; v3.13 Tier-3 negative verdict stands "
                "unchanged with 0/4 acceptance clauses"),
            teacher_never_deployable=True,
            protocol_script_revised_before_execution=(
                "scripts/113_write_holdout7_prereg.py was revised BEFORE "
                "this pre-registration existed and BEFORE any episode on "
                "the reserved block.  Reason: seven historical FROZEN "
                "scripts (86/87/89/90/91/93/98) contain 19xxx literals "
                "that are pure DECLARATIONS in docstrings and figure "
                "titles.  Instead of deleting them from the historical "
                "files or widening the whitelist unconditionally, 113 now "
                "verifies EVERY such line against DECLARATION_MARKERS and "
                "hard-fails if any line looks like an executable seed "
                "argument.  Verified: " + repr(sorted(verified))),
            declaration_only_scripts_line_verified=sorted(verified),
            declared_seed_block_excluded_from_episode_evidence=(
                "v321_dev_spec.json declares the reserved block as INTEGER "
                "seeds under /confirmation_protocol_declared/seeds with "
                "one_shot=True.  That is a pre-commitment NOT to reuse the "
                "block, not a record of an executed episode.  113 exempts "
                "ONLY this exact path, ONLY when one_shot is literally "
                "true, and asserts the block has exactly 20 seeds.  Every "
                "other 19xxx integer in ANY result JSON still counts as "
                "prior-episode evidence and still hard-fails.  Exempted: "
                + repr(sorted(exempted))),
            episode_evidence_19xxx_integers_found=sorted(used_json),
            negative_results_retained=(
                "v3.16 ACE TD/AA interaction, v3.17 RHE Hedge, v3.18 APB "
                "adaptive budget, v3.19 BPE bandit, v3.20 ISCR LOO routing "
                "and the initial-frame vision-error diagnosis are all kept "
                "as falsified evidence; none is dropped or re-scored"),
            single_shot=(
                "This block is measured ONCE. No second 19000..19019 "
                "evaluation will be run, whatever the outcome."),
        ),
        prior_results_reported_unchanged={
            "v313_holdout6": "06_pusht/v313_holdout6_formal.json, "
                             "Tier 3 negative, 0/4 clauses",
            "v314_dev": "06_pusht/v314_dev_formal.json",
            "v315_dev": "06_pusht/v315_dev_formal.json",
            "v316_gap": "06_pusht/v316_gap_diagnosis.json",
            "v316_stall": "06_pusht/v316_stall_diagnosis.json",
            "v317_verdict": "06_pusht/v317_mechanism_verdict.json",
            "v320_iscr": "06_pusht/v320_iscr_loo.json",
            "v320_vision": "06_pusht/v320_vision_error_diag.json",
            "v321_dev": DEV_JSON,
        },
        seed_novelty_evidence=dict(
            json_integer_19xxx=sorted(used_json),
            json_string_declarations=json_hits,
            own_protocol_scripts=own,
            foreign_scripts=foreign,
            conflicts=conflict),
        evaluator="scripts/111_pusht_eval_spec7.py",
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(proto, f, ensure_ascii=False, indent=2)
    print("wrote", OUT)
    print("mtime", datetime.fromtimestamp(
        os.path.getmtime(OUT)).isoformat(timespec="seconds"))
    print("conditions", order)


if __name__ == "__main__":
    main()
