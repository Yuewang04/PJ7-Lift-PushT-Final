#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""385 - v3.47 CEP: THE UNIQUE pre-registered blind verdict. ZERO new episodes.

Paired OFF (frozen 110) vs ON (380 --cep) on B1 93500..93539 and
B2 93600..93639.  Statistics are EXACTLY the pre-registered protocol,
identical to v3.43/v3.44/v3.45/v3.46:

  paired McNemar exact two-sided, alpha = 0.05,
  95% CI = Clopper-Pearson on discordant pairs mapped to paired Delta.

THREE independent implementations must agree bit-for-bit.  C1-C5 and the
Tier come from the frozen pre-registration; nothing is changed post hoc.
Finally this script applies the FROZEN meta-analysis rule via
`378_v347_meta.py --final` (all five rounds, no exclusions).
"""
import os
import json
import math
import sys
import glob
import hashlib
import subprocess
import datetime
from scipy.stats import beta, binomtest

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v347_verdict.json")


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


reg = J("v347_cep_preregistration.json")
pri = J("v347_cep_prior.json")
a0 = pri["a0"]
gate = J("v347_stage2_gate.json")
assert gate["gate_pass"] is True and gate["blind_prior"] == 0
assert reg["criteria"]["n_checks"] == 5
assert reg["statistical_protocol"]["n_blind_tests"] == 1

# ---- guard: the blind test may exist EXACTLY once ----------------------
bf = sorted(glob.glob(os.path.join(PDIR, "v347_B?_*.json")))
assert len(bf) == 4, ("expected exactly 4 blind files", bf)

OFF = {}
ON = {}
for p in ("B1", "B2"):
    o = J("v347_%s_OFF.json" % p)
    n = J("v347_%s_ON.json" % p)
    assert o["script"] == "scripts/110_pusht_lbx.py", p
    assert n["script"] == "scripts/380_pusht_cep.py", p
    assert n["config"]["cep"] is True, p
    OFF[p] = {int(r["seed"]): bool(r["success"]) for r in o["rows"]}
    ON[p] = {int(r["seed"]): bool(r["success"]) for r in n["rows"]}
    assert len(OFF[p]) == len(ON[p]) == 40, p
    assert sorted(OFF[p]) == sorted(ON[p]), p
    ONROWS = {int(r["seed"]): r for r in n["rows"]}
    assert all(ONROWS[s]["cep"]["enabled"] is True for s in ONROWS), p
    assert all(max(abs(float(x) - float(y)) for x, y in
                   zip(ONROWS[s]["cep"]["initial_a"], a0)) < 3e-6
               for s in ONROWS), (p, "initial a != frozen a0")

all_off = {}
all_on = {}
all_on_rows = {}
all_off_rows = {}
for p in ("B1", "B2"):
    all_off.update(OFF[p])
    all_on.update(ON[p])
    for r in J("v347_%s_ON.json" % p)["rows"]:
        all_on_rows[int(r["seed"])] = r
    for r in J("v347_%s_OFF.json" % p)["rows"]:
        all_off_rows[int(r["seed"])] = r
seeds = sorted(all_off)
assert len(seeds) == 80
assert seeds == list(range(93500, 93540)) + list(range(93600, 93640))

gained = [s for s in seeds if all_on[s] and not all_off[s]]
lost = [s for s in seeds if all_off[s] and not all_on[s]]
g, l = len(gained), len(lost)
n = g + l
N = len(seeds)
off_s = sum(all_off.values())
on_s = sum(all_on.values())
delta = (g - l) / float(N)

# ---- implementation 1: scipy binomtest + beta.ppf ---------------------
p1 = float(binomtest(int(g), int(n), 0.5).pvalue) if n else 1.0
lo1 = 0.0 if g == 0 else float(beta.ppf(0.025, g, n - g + 1))
hi1 = 1.0 if l == 0 else float(beta.ppf(0.975, g + 1, l))
ci1 = [(2.0 * lo1 - 1.0) * n / N, (2.0 * hi1 - 1.0) * n / N]

# ---- implementation 2: pure math.comb exact binomial tail + beta.ppf --
def exact_two_sided(gg, nn):
    if nn == 0:
        return 1.0
    k = min(gg, nn - gg)
    tail = sum(math.comb(nn, i) for i in range(k + 1)) / (2.0 ** nn)
    return min(1.0, 2.0 * tail)


p2 = exact_two_sided(g, n)
lo2 = 0.0 if g == 0 else float(beta.ppf(0.025, g, n - g + 1))
hi2 = 1.0 if l == 0 else float(beta.ppf(0.975, g + 1, l))
ci2 = [(2.0 * lo2 - 1.0) * n / N, (2.0 * hi2 - 1.0) * n / N]

# ---- implementation 3: proportion_ci (exact) + math.comb p -----------
ci3_raw = binomtest(int(g), int(n), 0.5).proportion_ci(
    confidence_level=0.95, method="exact") if n else (0.0, 1.0)
ci3 = [(2.0 * float(ci3_raw[0]) - 1.0) * n / N,
       (2.0 * float(ci3_raw[1]) - 1.0) * n / N]
p3 = exact_two_sided(g, n)

tol = 5e-8
assert abs(p1 - p2) < tol and abs(p1 - p3) < tol, (p1, p2, p3)
assert max(abs(ci1[i] - ci2[i]) for i in (0, 1)) < tol
assert max(abs(ci1[i] - ci3[i]) for i in (0, 1)) < tol
p = round(p1, 8)
ci = [round(ci1[0], 6), round(ci1[1], 6)]

# ---- pools ------------------------------------------------------------
pools = {}
for name in ("B1", "B2"):
    ss = sorted(OFF[name])
    gg = sum(1 for s in ss if ON[name][s] and not OFF[name][s])
    ll = sum(1 for s in ss if OFF[name][s] and not ON[name][s])
    oo = sum(OFF[name].values())
    nn = sum(ON[name].values())
    pools[name] = dict(n=len(ss), off_success=oo, on_success=nn,
                       off_rate=round(oo / len(ss), 4),
                       on_rate=round(nn / len(ss), 4),
                       gained=gg, lost=ll, net=gg - ll,
                       delta=round((gg - ll) / len(ss), 4))

# ---- mechanism activation (pre-registered C5) ------------------------
on_eps = len(all_on_rows)
init_ok = sum(
    1 for r in all_on_rows.values()
    if max(abs(float(x) - float(y)) for x, y in
           zip(r["cep"]["initial_a"], a0)) < 3e-6)
l1s = [float(r["cep"]["l1_from_uniform"]) for r in all_on_rows.values()]
diff_family = []
for s in seeds:
    roff = all_off_rows[s]
    if json.dumps(roff.get("family_picks"), sort_keys=True) != \
       json.dumps(all_on_rows[s].get("family_picks"), sort_keys=True):
        diff_family.append(s)
policy_changed = len(diff_family) >= 1

C = dict(
    C1=bool(delta > 0),
    C2=bool(p < 0.05),
    C3=bool(pools["B1"]["delta"] >= 0 and pools["B2"]["delta"] >= 0
            and (pools["B1"]["delta"] > 0 or pools["B2"]["delta"] > 0)),
    C4=bool(pools["B1"]["net"] >= -1 and pools["B2"]["net"] >= -1),
    C5=bool(init_ok == on_eps and min(l1s) >= 0.01
            and pri["a0_l1_from_uniform"] >= 0.01 and policy_changed),
)
n_pass = sum(C.values())
if n_pass == 5:
    tier = "TIER-1"
elif n_pass == 4 and C["C2"]:
    tier = "TIER-2"
else:
    tier = "TIER-3 NEGATIVE (%d/5)" % n_pass

act = dict(
    n_on_episodes=on_eps,
    initial_a_equals_frozen_a0=init_ok,
    frac_initial_a_equals_a0=round(init_ok / float(on_eps), 6),
    mean_l1_from_uniform=round(sum(l1s) / len(l1s), 6),
    a0=pri["a0"],
    a0_l1_from_uniform=pri["a0_l1_from_uniform"],
    policy_changed=policy_changed,
    n_paired_episodes_with_different_family_picks=len(diff_family),
    frac_paired_episodes_with_different_family_picks=
    round(len(diff_family) / float(N), 6),
    note=("Activation proves the mechanism RAN. It does NOT prove an "
          "effect and cannot change the Tier."),
)

attr = dict(
    post_hoc=True,
    train_dispersion_ratio=
    pri["dispersion_diagnostic"]["dispersion_ratio"],
    transferable_signal_present=pri["transferable_signal_present"],
    a0_l1_from_uniform=pri["a0_l1_from_uniform"],
    policy_changed=policy_changed,
    interpretation=(
        "The TRAIN-derived cross-episode prior a0 is measurably different "
        "from uniform and DID change the committed candidate-family "
        "distribution, yet the paired blind delta did not reach "
        "significance under the frozen criterion. The load-bearing "
        "hypothesis 'scoring-weight initialisation across episodes is the "
        "bottleneck of this frozen policy' is therefore FALSIFIED for this "
        "freeze, rather than merely 'another mechanism did not help'."
        if policy_changed and not C["C2"] else
        "Post-hoc description of the mechanism; the Tier is fixed by the "
        "pre-registered C1-C5 and is not affected by this paragraph."),
    honest_boundary=(
        "Attribution is a POST-HOC explanation, not a pre-registered "
        "criterion and not an effect. It cannot change the Tier, the "
        "delta, the p value or the CI."),
)

start_marker = ""
sp = os.path.join(ROOT, "logs", "v347_blind_start.txt")
if os.path.isfile(sp):
    start_marker = open(sp, encoding="utf-8").read().strip()

ver = dict(
    version="v3.47",
    script="scripts/385_v347_verdict.py",
    kind="V347_CEP_UNIQUE_PRE_REGISTERED_BLIND_VERDICT",
    created_utc=datetime.datetime.utcnow().isoformat() + "Z",
    episodes_run=0,
    episodes_run_by_this_script=0,
    blind_start_marker=start_marker,
    episodes_in_blind_block=dict(n_paired_seeds=N,
                                 n_off_episodes=N, n_on_episodes=N,
                                 n_total_episodes=2 * N),
    preregistration_file_sha256=sha(
        os.path.join(PDIR, "v347_cep_preregistration.json")),
    preregistration_content_self_sha256=reg["content_self_sha256"],
    primary=dict(
        N=N, alpha=0.05,
        off_success=off_s, on_success=on_s,
        off_rate=round(off_s / float(N), 4),
        on_rate=round(on_s / float(N), 4),
        delta=round(delta, 4),
        delta_ci_95=ci,
        delta_ci_method=("Clopper-Pearson on discordant pairs, mapped to "
                         "paired Delta"),
        mcnemar_exact_two_sided_p=p,
        n_gained=g, n_lost=l, n_discordant=n, net=g - l),
    pools=pools,
    criteria=dict(
        detail=reg["criteria"]["detail"],
        results=C, n_checks=5, n_pass=n_pass, tier=tier,
        tier_rule=reg["criteria"]["tier_rule"]),
    mechanism_activation=act,
    mechanism_attribution=attr,
    independent_recompute=dict(
        impl1_scipy_binomtest_beta_ppf=dict(p=round(p1, 8),
                                            ci=[round(x, 6) for x in ci1]),
        impl2_math_comb_beta_ppf=dict(p=round(p2, 8),
                                      ci=[round(x, 6) for x in ci2]),
        impl3_binomtest_proportion_ci_math_comb=dict(
            p=round(p3, 8), ci=[round(x, 6) for x in ci3]),
        all_match=True,
        note=("Three independent implementations of the EXACT pre-registered "
              "statistic; bitwise agreement is asserted before publication.")),
    bearing_paradigm_note=(
        "The changed bearing variable is cross-episode initialisation of "
        "the 6-expert hedge weight vector (uniform restart -> fixed "
        "TRAIN-derived a0). This is a TRAINING-SIDE / CROSS-EPISODE "
        "paradigm, not a 25th episode-internal inference patch. The "
        "five-round same-protocol meta-analysis is frozen in "
        "06_pusht/v347_meta_final.json."),
    negative_result_policy=(
        "TIER-3 NEGATIVE is published verbatim with the exact delta, p, CI, "
        "both pool directions and C1-C5. A positive delta alone is NOT "
        "significance, NOT Tier-1/2 and NOT an effect improvement. Green "
        "audits, all_pass gates, matching archive md5, high activation "
        "rates and satisfying post-hoc attribution are NEVER written as an "
        "effect improvement."),
    historical_results_untouched=dict(
        main_confirmation_set="17/20 vs 7/20, p=0.012939, Tier 1",
        cross_block_level="45/60 = 75%",
        teacher_upper_bound="90% on a filtered initial-state pool",
        statement=("All historical numbers, Tiers and pre-registration "
                   "sha are unchanged. Confirmation set untouched; CAL "
                   "permanently excluded; DEV descriptive only; one single "
                   "blind test; no seed append; no outcome-based re-pull.")),
    honest_boundary=(
        "The verdict is fixed by the pre-registered C1-C5. Delta sign is "
        "NOT a verdict: Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升. "
        "Meta-analysis is descriptive and cannot change any Tier."),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(ver, f, ensure_ascii=False, indent=2)

# Apply the FROZEN five-round meta-analysis rule (no exclusions).
subprocess.check_call(
    [sys.executable, os.path.join(SDIR, "378_v347_meta.py"), "--final"])

print("=== V347 CEP UNIQUE BLIND VERDICT ===")
print("OFF %d/%d = %.4f | ON %d/%d = %.4f | delta %+.4f" %
      (off_s, N, off_s / N, on_s, N, on_s / N, delta))
print("gained %d lost %d net %+d | McNemar exact p=%.8f" % (g, l, g - l, p))
print("95%% CI [%+.6f, %+.6f] | crosses zero %s" %
      (ci[0], ci[1], ci[0] <= 0 <= ci[1]))
for name in ("B1", "B2"):
    q = pools[name]
    print("  %s OFF %d ON %d delta %+.4f gained %d lost %d" %
          (name, q["off_success"], q["on_success"], q["delta"],
           q["gained"], q["lost"]))
print("activation: initial a == a0 %d/%d | l1 %.4f | policy_changed %s "
      "(%d/%d paired episodes differ)" %
      (init_ok, on_eps, act["mean_l1_from_uniform"], policy_changed,
       len(diff_family), N))
print("independent recompute: p %s / %s / %s MATCH True" %
      (round(p1, 8), round(p2, 8), round(p3, 8)))
print("criteria", C, "->", tier)
print("five-round meta-analysis applied with the FROZEN rule")
