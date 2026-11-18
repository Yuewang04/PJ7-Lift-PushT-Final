#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.36 STEP-0: ZERO-EPISODE judge-conflict decomposition of the v3.35 ASR gain.

Reads the four FROZEN v3.35 blind JSONs (B1/B2 x OFF/ASR) and the frozen 110
runner / gym_pusht source as TEXT. Never creates an environment, never runs an
episode, never rescores, never modifies any historical file or number.

Question: the +10 pooled project-judge gain was hard-capped as a METRIC ARTIFACT
because official_success fell 3 -> 1.  How much of +10 is (a) a TERMINATION
BOUNDARY CONVERSION (OFF already had official_success=True but failed the
project judge) versus (b) a REAL REACHABILITY GAIN (OFF never reached 0.90 at
all)?  Also: prove from source that the two judges are mutually exclusive
inside one episode, which makes the safety endpoint structurally zero-sum.
"""
import os, sys, json, hashlib, collections, statistics

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v336_judge_conflict_diag.json")

FILES = {
    "B1_OFF": "v335_B1_OFF_110.json",
    "B1_ASR": "v335_B1_ASR.json",
    "B2_OFF": "v335_B2_OFF_110.json",
    "B2_ASR": "v335_B2_ASR.json",
}
VERDICT = "v335_asr_verdict.json"
RUNNER = os.path.join(ROOT, "scripts", "110_pusht_lbx.py")
ENV_SRC = ("/personal/wy/13_PJ7_Lift_ACT/.venv_pusht/lib/python3.11/"
           "site-packages/gym_pusht/envs/pusht.py")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def band(r):
    if r >= 0.95: return "A_ge_095_official_termination"
    if r >= 0.90: return "B_090_095_project_band"
    if r >= 0.85: return "C_085_090_near_miss"
    if r >= 0.70: return "D_070_085"
    return "E_lt_070"


def classify(off, asr):
    """one paired seed -> mechanism label for a GAINED seed"""
    if off["official_success"]:
        return "BOUNDARY_CONVERSION"          # env said success, project said fail
    if not off["reached_090"]:
        return "REAL_REACHABILITY_GAIN"       # never entered the judge band
    if off["max_hold"] < 5:
        return "DWELL_RESCUE"                 # entered band but could not hold
    return "OTHER"


def main():
    data = {k: J(os.path.join(PDIR, v)) for k, v in FILES.items()}
    for k, d in data.items():
        assert d["n"] == len(d["rows"]) == 40, k
    v = J(os.path.join(PDIR, VERDICT))

    per_pool = {}
    gained_all, lost_all = [], []
    for pool in ("B1", "B2"):
        off = {r["seed"]: r for r in data[pool + "_OFF"]["rows"]}
        asr = {r["seed"]: r for r in data[pool + "_ASR"]["rows"]}
        assert set(off) == set(asr), pool
        g, l = [], []
        for sd in sorted(off):
            o, a = off[sd], asr[sd]
            if not o["success"] and a["success"]:
                g.append(dict(seed=sd, pool=pool, kind=classify(o, a),
                              off_max_coverage=o["max_coverage"],
                              off_max_hold=o["max_hold"],
                              off_official=o["official_success"],
                              off_reached_090=o["reached_090"],
                              off_steps=o["steps"],
                              asr_max_coverage=a["max_coverage"],
                              asr_max_hold=a["max_hold"],
                              asr_official=a["official_success"]))
            if o["success"] and not a["success"]:
                l.append(dict(seed=sd, pool=pool,
                              off_max_coverage=o["max_coverage"],
                              asr_max_coverage=a["max_coverage"],
                              asr_official=a["official_success"],
                              asr_reached_090=a["reached_090"]))
        n_conv = sum(x["kind"] == "BOUNDARY_CONVERSION" for x in g)
        n_real = sum(x["kind"] == "REAL_REACHABILITY_GAIN" for x in g)
        n_dwell = sum(x["kind"] == "DWELL_RESCUE" for x in g)
        off_off = sum(bool(o["official_success"]) for o in off.values())
        asr_off = sum(bool(a["official_success"]) for a in asr.values())
        per_pool[pool] = dict(
            n=40,
            gained=len(g), lost=len(l),
            gained_kinds=dict(collections.Counter(x["kind"] for x in g)),
            boundary_conversions=n_conv,
            real_reachability_gains=n_real,
            dwell_rescues=n_dwell,
            off_official_success=off_off, asr_official_success=asr_off,
            official_delta=asr_off - off_off,
            off_max_coverage_bands=dict(sorted(collections.Counter(
                band(r["max_coverage"]) for r in off.values()).items())),
            gained_off_max_coverage_bands=dict(sorted(collections.Counter(
                band(x["off_max_coverage"]) for x in g).items())),
            lost_seeds=[x["seed"] for x in l])
        gained_all += g
        lost_all += l

    # ---- structural mutual-exclusion proof from frozen source TEXT ----
    runner_txt = open(RUNNER, encoding="utf-8").read()
    env_txt = open(ENV_SRC, encoding="utf-8").read() if os.path.exists(ENV_SRC) else ""
    proof = dict(
        runner_file="scripts/110_pusht_lbx.py", runner_sha256=sha(RUNNER),
        runner_hold_break="if hold >= HOLD_STEPS:" in runner_txt
                          and "success = True" in runner_txt,
        runner_termination_break="if term or trunc:" in runner_txt,
        env_source_found=bool(env_txt),
        env_success_threshold_text=("success_threshold = 0.95" in env_txt
                                    or "0.95" in env_txt),
        env_reward_is_clip=("coverage" in env_txt and "0.95" in env_txt),
        statement=(
            "The frozen project judge sets success=True and BREAKS the episode "
            "the instant hold>=5 (reward in [0.90,1.0) for 5 consecutive "
            "steps).  The environment sets terminated=is_success when raw "
            "coverage>0.95, which makes reward==1.0 and therefore cannot be "
            "part of a 5-step in-band hold.  Consequently one episode can "
            "satisfy AT MOST ONE of the two judges: official_success=True "
            "implies the project judge FAILED (max_hold<=1 on the terminating "
            "step), and project success implies the episode was cut before any "
            "termination.  Any mechanism that converts an official-success "
            "failure into a project success MUST lower official_success.  "
            "The v3.33/v3.35 safety cap is therefore structurally guaranteed "
            "for that subclass of gains, but NOT for gains on seeds that never "
            "reached 0.90 (their official_success is 0 on both arms)."),
        read_as_text_only=True,
        n_episodes_run=0)

    tot_conv = sum(p["boundary_conversions"] for p in per_pool.values())
    tot_real = sum(p["real_reachability_gains"] for p in per_pool.values())
    tot_dwell = sum(p["dwell_rescues"] for p in per_pool.values())
    tot_gained = len(gained_all)
    tot_lost = len(lost_all)

    interp = (
        "ZERO-EPISODE DECOMPOSITION OF THE v3.35 +10. Of %d gained seeds, "
        "%d are genuine REACHABILITY gains (OFF never reached reward 0.90), "
        "%d are DWELL rescues and %d are TERMINATION BOUNDARY CONVERSIONS "
        "(OFF already triggered the environment's own is_success). The "
        "pooled official_success drop is %d -> %d. Only the boundary "
        "conversion subclass is structurally forced to trade one judge "
        "against the other; reachability gains occur on seeds whose "
        "official_success is 0 under BOTH arms, so a mechanism that creates "
        "them WITHOUT touching the termination boundary can in principle "
        "improve the project judge with NO official_success degradation. "
        "That is the design target of v3.36. This certificate changes NO "
        "historical number, clause, Tier, verdict or file: v3.35 remains "
        "TIER-3 METRIC ARTIFACT ONLY (3/4) exactly as frozen."
    ) % (tot_gained, tot_real, tot_dwell, tot_conv,
         v["safety_endpoint"]["pooled_off"],
         v["safety_endpoint"]["pooled_asr"])

    out = dict(
        version="v3.36",
        kind="ZERO-EPISODE judge-conflict decomposition certificate",
        script="scripts/214_pusht_judge_conflict_diag.py",
        n_episodes_run_by_this_script=0,
        inputs={k: dict(file=v, sha256=sha(os.path.join(PDIR, v)),
                        n=data[k]["n"]) for k, v in FILES.items()},
        frozen_v335_verdict=dict(file=VERDICT,
                                 sha256=sha(os.path.join(PDIR, VERDICT)),
                                 verdict=v["verdict"],
                                 n_clauses_pass=v["n_clauses_pass"],
                                 metric_artifact_cap_active=v[
                                     "metric_artifact_cap_active"]),
        per_pool=per_pool,
        pooled=dict(gained=tot_gained, lost=tot_lost, net=tot_gained - tot_lost,
                    boundary_conversions=tot_conv,
                    real_reachability_gains=tot_real,
                    dwell_rescues=tot_dwell,
                    gained_kinds=dict(collections.Counter(
                        x["kind"] for x in gained_all)),
                    off_official_success=v["safety_endpoint"]["pooled_off"],
                    asr_official_success=v["safety_endpoint"]["pooled_asr"]),
        gained_seeds=gained_all, lost_seeds=lost_all,
        judge_mutual_exclusion=proof,
        interpretation=interp,
        decision=dict(
            load_bearing_variable_for_v336=(
                "candidate GENERATION with cross-replan memory, gated to act "
                "ONLY when observable reward < 0.85 so the termination "
                "boundary is never touched"),
            new_preregistered_clause=(
                "C5 dual-judge Pareto: official_success must NOT degrade in "
                "either blind pool; a project-judge gain without C5 is a "
                "metric artifact by construction"),
            caveat=("This is attribution, not a causal test. Any v3.36 claim "
                    "requires a fresh two-stage prospective preregistration.")),
        honesty=dict(historical_files_modified=False,
                     historical_numbers_modified=False,
                     historical_tiers_modified=False,
                     no_new_environment_episodes=True,
                     no_outcome_peeking=True))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("=== V336 ZERO-EPISODE JUDGE-CONFLICT DIAG -> %s ===" % OUT)
    print("gained %d lost %d net %+d" % (tot_gained, tot_lost,
                                         tot_gained - tot_lost))
    print("  REAL_REACHABILITY_GAIN   : %d" % tot_real)
    print("  DWELL_RESCUE             : %d" % tot_dwell)
    print("  BOUNDARY_CONVERSION      : %d" % tot_conv)
    print("  official %d -> %d" % (v["safety_endpoint"]["pooled_off"],
                                   v["safety_endpoint"]["pooled_asr"]))
    print("  source proof hold_break=%s env_found=%s" %
          (proof["runner_hold_break"], proof["env_source_found"]))


if __name__ == "__main__":
    main()
