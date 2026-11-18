"""149 - ZERO-EPISODE verdict for the v3.28 CPE precision extension.

Reads only frozen JSON. Runs no environment, scores no episode, changes no
historical number.  Implements exactly the statistics and the four clauses
that were frozen in 06_pusht/v328_cpe_preregistration.json at 14:13:50,
BEFORE any 23000..23039 episode existed.
"""
import os
import json
import math
import hashlib
from datetime import datetime

import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v328_cpe_preregistration.json")
PRIMARY = os.path.join(PDIR, "v321_holdout7_formal.json")
FORMAL = os.path.join(PDIR, "v328_cpe_formal.json")
OUT = os.path.join(PDIR, "v328_cpe_verdict.json")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1.0 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, ctr - half), min(1.0, ctr + half))


def mcnemar_exact(n01, n10):
    from scipy.stats import binom
    n = n01 + n10
    if n == 0:
        return 1.0
    return float(min(1.0, 2.0 * binom.cdf(min(n01, n10), n, 0.5)))


def paired_diff(conds, a, b):
    ra = [r["max_coverage"] for r in conds[a]["rows"]]
    rb = [r["max_coverage"] for r in conds[b]["rows"]]
    assert len(ra) == len(rb)
    return np.asarray(ra, dtype=float) - np.asarray(rb, dtype=float)


def stratified_bootstrap(d7, de, B, seed):
    rng = np.random.default_rng(seed)
    means = np.empty(B, dtype=float)
    for i in range(B):
        i7 = rng.integers(0, len(d7), len(d7))
        ie = rng.integers(0, len(de), len(de))
        means[i] = np.concatenate((d7[i7], de[ie])).mean()
    lo, hi = np.percentile(means, [2.5, 97.5])
    return dict(
        B=B, seed=seed,
        pooled_delta=float(np.concatenate((d7, de)).mean()),
        ci95=[float(lo), float(hi)],
        p_delta_gt_0=float((means > 0).mean()),
    )


def gap_certificate(conds, tag):
    lbx = {r["seed"]: r for r in conds["LBX_FROZEN"]["rows"]}
    tea = {r["seed"]: r for r in conds["LBX_TEACHER"]["rows"]}
    assert set(lbx) == set(tea), "%s seed sets differ" % tag
    failed = sorted(s for s, r in lbx.items() if not r["success"])
    teacher_solves = [s for s in failed if tea[s]["success"]]
    both_fail = [s for s in failed if not tea[s]["success"]]
    lbx_only = sorted(s for s, r in lbx.items()
                      if r["success"] and not tea[s]["success"])
    return dict(
        block=tag,
        n_seeds=len(lbx),
        lbx_n_success=sum(bool(r["success"]) for r in lbx.values()),
        teacher_n_success=sum(bool(r["success"]) for r in tea.values()),
        lbx_failed_seeds=failed,
        teacher_solves_those=teacher_solves,
        both_fail=both_fail,
        lbx_only_solvable=lbx_only,
        failed_seed_max_hold=[lbx[s].get("max_hold") for s in failed],
        fraction_of_failures_teacher_solvable=(
            round(len(teacher_solves) / len(failed), 6) if failed else None),
        task_intrinsically_unsolved_seeds=both_fail,
        reading=(
            "Every LBX failure lies inside the region the privileged "
            "teacher can already solve" if failed and not both_fail else
            "Some LBX failures are ALSO unsolved by the privileged teacher"),
        caveat=(
            "This localises the REMAINING headroom to the deployability "
            "gap (no privileged state -> vision/estimation/planning). It "
            "is a diagnostic, NOT a claim that the gap is closable, and "
            "NOT permission to tune on these seeds."),
    )


def main():
    assert os.path.isfile(FORMAL), "extension formal not written yet"
    spec = json.load(open(SPEC, encoding="utf-8"))
    prim = json.load(open(PRIMARY, encoding="utf-8"))
    ext = json.load(open(FORMAL, encoding="utf-8"))

    # ---- integrity gates ------------------------------------------------
    assert ext["spec_sha256"] == sha256(SPEC), "spec drifted after freeze"
    assert os.path.getmtime(SPEC) < os.path.getmtime(FORMAL), \
        "spec must predate the formal result"
    assert spec["honesty"]["zero_episodes_executed"] is True
    assert spec["honesty"]["prior_extension_results"] == 0
    assert list(spec["seeds"]) == list(range(23000, 23040))
    assert ext["seeds"] == [23000, 23039] and ext["n_seeds"] == 40
    assert ext["conditions_order"] == spec["conditions_order"]
    assert prim["conditions"]["LBX_FROZEN"]["n_success"] == 17
    assert prim["conditions"]["OCVC_10_DRBH"]["n_success"] == 7
    assert prim["conditions"]["LBX_TEACHER"]["n_success"] == 18

    pc, ec = prim["conditions"], ext["conditions"]
    k7 = pc["LBX_FROZEN"]["n_success"]
    ke = ec["LBX_FROZEN"]["n_success"]
    b7 = pc["OCVC_10_DRBH"]["n_success"]
    be = ec["OCVC_10_DRBH"]["n_success"]
    te = ec["LBX_TEACHER"]["n_success"]

    w7 = [float(x) for x in pc["LBX_FROZEN"]["wilson95"]]
    we = wilson(ke, 40)
    wp = wilson(k7 + ke, 60)
    threshold = float(spec["acceptance_rule"]["E3"]["threshold"])

    # McNemar: cross-check the evaluator's value against a raw recount.
    r_lbx = [r["success"] for r in ec["LBX_FROZEN"]["rows"]]
    r_ocv = [r["success"] for r in ec["OCVC_10_DRBH"]["rows"]]
    n01 = sum(1 for x, y in zip(r_lbx, r_ocv) if x and not y)
    n10 = sum(1 for x, y in zip(r_lbx, r_ocv) if y and not x)
    p_ext = mcnemar_exact(n01, n10)
    p_eval = ext["statistics"]["mcnemar_OCVC_10_DRBH"][
        "p_exact_two_sided"]
    assert abs(p_ext - p_eval) < 1e-6, (p_ext, p_eval)

    d7 = paired_diff(pc, "LBX_FROZEN", "OCVC_10_DRBH")
    de = paired_diff(ec, "LBX_FROZEN", "OCVC_10_DRBH")
    boot = stratified_bootstrap(
        d7, de,
        spec["statistics_declared"]["stratified_paired_bootstrap"]["B"],
        spec["statistics_declared"]["stratified_paired_bootstrap"]["seed"])

    clauses = {
        "E1": dict(
            statement=spec["acceptance_rule"]["clauses"][0],
            value=round(we[0], 6), threshold=0.50,
            passed=bool(we[0] > 0.50)),
        "E2": dict(
            statement=spec["acceptance_rule"]["clauses"][1],
            lbx=ke, ocvc=be, mcnemar_p=round(p_ext, 6),
            a_only=n01, b_only=n10,
            passed=bool(ke > be and p_ext < 0.05)),
        "E3": dict(
            statement=spec["acceptance_rule"]["clauses"][2],
            value=round(wp[0], 6), threshold=threshold,
            passed=bool(wp[0] > threshold)),
        "E4": dict(
            statement=spec["acceptance_rule"]["clauses"][3],
            delta=round(boot["pooled_delta"], 6),
            ci_lower=round(boot["ci95"][0], 6),
            passed=bool(boot["pooled_delta"] > 0 and
                        boot["ci95"][0] > 0)),
    }
    npass = sum(bool(c["passed"]) for c in clauses.values())
    if npass == 4:
        verdict = "PRECISION CONFIRMED (4/4)"
    elif npass >= 2:
        verdict = "PARTIAL (%d/4)" % npass
    else:
        verdict = "NOT CONFIRMED (%d/4)" % npass

    width7 = w7[1] - w7[0]
    widthp = wp[1] - wp[0]
    precision = dict(
        primary_wilson95=[round(x, 6) for x in w7],
        primary_width=round(width7, 6),
        extension_wilson95=[round(x, 6) for x in we],
        pooled_k=k7 + ke, pooled_n=60,
        pooled_rate=round((k7 + ke) / 60, 6),
        pooled_wilson95=[round(x, 6) for x in wp],
        pooled_width=round(widthp, 6),
        width_reduction_absolute=round(width7 - widthp, 6),
        width_reduction_percent=round(100 * (width7 - widthp) / width7, 2),
        lower_bound_shift=round(wp[0] - w7[0], 6),
    )

    out = dict(
        protocol="v3.28 CPE zero-episode verdict",
        created_at=datetime.now().isoformat(),
        spec_file=os.path.relpath(SPEC, ROOT),
        spec_sha256=sha256(SPEC),
        formal_file=os.path.relpath(FORMAL, ROOT),
        formal_sha256=sha256(FORMAL),
        spec_predates_formal=True,
        zero_episodes_in_this_script=True,
        primary_immutable=dict(
            lbx="17/20", ocvc="7/20", teacher="18/20",
            mcnemar_p=0.012939, acceptance="4/4 -> Tier 1",
            verdict="UNCHANGED"),
        extension=dict(
            lbx="%d/40" % ke, ocvc="%d/40" % be, teacher="%d/40" % te,
            lbx_wilson95=[round(x, 6) for x in we],
            ocvc_wilson95=[round(x, 6) for x in wilson(be, 40)],
            teacher_wilson95=[round(x, 6) for x in wilson(te, 40)],
            mcnemar_p=round(p_ext, 6),
            paired_delta=round(float(de.mean()), 6),
        ),
        pooled=dict(
            lbx="%d/60" % (k7 + ke), ocvc="%d/60" % (b7 + be),
            teacher="%d/60" % (18 + te),
            stratified_paired_bootstrap=boot,
        ),
        precision=precision,
        clauses=clauses,
        n_pass=npass, all_four=bool(npass == 4), verdict=verdict,
        tier_wording=spec["acceptance_rule"]["tiers"][
            "4/4" if npass == 4 else ("2-3/4" if npass >= 2 else "0-1/4")],
        teacher_difficulty_check=dict(
            primary_teacher="18/20 (0.900)",
            extension_teacher="%d/40 (%.3f)" % (te, te / 40),
            primary_wilson95=[round(x, 4) for x in wilson(18, 20)],
            extension_wilson95=[round(x, 4) for x in wilson(te, 40)],
            reading="DESCRIPTIVE ONLY. Reported so that a harder/easier "
                    "extension block cannot silently inflate the pooled "
                    "estimate. No significance test is declared here.",
            teacher_excluded_from_all_clauses=True,
        ),
        deployability_gap_certificate=dict(
            primary=gap_certificate(pc, "19000..19019"),
            extension=gap_certificate(ec, "23000..23039"),
            note="Zero-episode read of frozen per-seed rows. The primary "
                 "block's remaining failures are checked against the "
                 "privileged teacher to separate a deployability gap from "
                 "an intrinsically unsolved task.",
        ),
        boundary=dict(
            primary_tier_1_unchanged=True,
            primary_numbers_unchanged=True,
            no_configuration_selected=True,
            no_new_mechanism=True,
            f3_component_caveat_unchanged=True,
            mandatory_publication_honoured=True,
            what_this_verdict_cannot_do=spec["acceptance_rule"][
                "what_this_rule_can_never_do"],
        ),
        honesty=dict(
            all_outcomes_published=True,
            no_seed_replacement=True,
            no_optional_stopping=True,
            no_metric_switch=True,
            negative_or_partial_result_not_renamed=True,
        ),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("[149] verdict =", verdict, flush=True)
    for k in ("E1", "E2", "E3", "E4"):
        c = clauses[k]
        print("     %s %-5s value=%s threshold=%s" %
              (k, "PASS" if c["passed"] else "FAIL",
               c.get("value", c.get("mcnemar_p", c.get("ci_lower"))),
               c.get("threshold", "")), flush=True)
    print("[149] primary Wilson [%.4f, %.4f] -> pooled [%.4f, %.4f] "
          "(width -%.1f%%)" %
          (w7[0], w7[1], wp[0], wp[1],
           precision["width_reduction_percent"]), flush=True)
    print("[149] extension LBX %d/40  OCVC %d/40  TEACHER %d/40" %
          (ke, be, te), flush=True)
    g = out["deployability_gap_certificate"]["primary"]
    print("[149] primary failed seeds %s ; teacher solves %s ; "
          "both-fail %s" %
          (g["lbx_failed_seeds"], g["teacher_solves_those"],
           g["both_fail"]), flush=True)
    print("[149] wrote", os.path.relpath(OUT, ROOT), flush=True)


if __name__ == "__main__":
    main()
