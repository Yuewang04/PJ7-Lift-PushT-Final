#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""377 - derive scripts/380_pusht_cep.py from FROZEN scripts/110_pusht_lbx.py.

ZERO episodes.  ASSERTED exact substitutions ONLY (every old anchor must
occur exactly once).  The OFF path (no --cep) is bit-identical to frozen 110
on every row field that the PROBE compares; the ON path changes ONE thing:
the initial value of the 6-expert hedge weight vector `a`.

The intra-episode hedge_update rule, all hyperparameters, candidate
generation, exact rollout scoring, depth-2 lookahead, polish, park/abort
logic and the frozen PushT success criterion are NOT touched.
"""
import os
import json
import hashlib
import py_compile

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
FROZEN = os.path.join(SDIR, "110_pusht_lbx.py")
DERIVED = os.path.join(SDIR, "380_pusht_cep.py")
EXPECT = "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


src = open(FROZEN, encoding="utf-8").read()
assert sha(FROZEN) == EXPECT, ("frozen 110 changed", sha(FROZEN))

SUBS = []

SUBS.append(dict(
    name="globals_and_cep_block",
    old="""HEDGE_WMIN = 0.02


def load(name, filename):""",
    new="""HEDGE_WMIN = 0.02

# --- v3.47 CEP: TRAIN-side cross-episode prior (OFF is INERT) ------------
# a0 is a FIXED 6-vector frozen in 06_pusht/v347_cep_prior.json by 381.
# It is read ONCE at process start. NO per-episode accumulation, NO online
# fitting, NO privileged state, NO new hyperparameter.
CEP_ON = False
CEP_A0 = None
CEP_PRIOR_PATH = None


def load(name, filename):"""))

SUBS.append(dict(
    name="expert_weight_initialisation",
    old="""    a = np.ones(M, np.float64) / M
    if random_weights:""",
    new="""    if CEP_ON:
        assert CEP_A0 is not None and len(CEP_A0) == M, \\
            "CEP prior length must match the active expert count"
        assert not random_weights, \\
            "CEP ON must not be combined with --random-weights"
        assert not teacher, "CEP ON must not be combined with --teacher"
        a = np.asarray(CEP_A0, np.float64).copy()
        a = a / a.sum()
    else:
        a = np.ones(M, np.float64) / M
    if random_weights:"""))

SUBS.append(dict(
    name="record_episode_initial_a",
    old="""    hedge_on = bool(hedge) and M > 1 and not teacher and not random_weights""",
    new="""    a_init = a.copy()
    hedge_on = bool(hedge) and M > 1 and not teacher and not random_weights"""))

SUBS.append(dict(
    name="result_field",
    old="""                final_flip=int(flip),
                diagnosis=dict(""",
    new="""                final_flip=int(flip),
                cep=dict(enabled=bool(CEP_ON),
                         prior_source=CEP_PRIOR_PATH,
                         initial_a=[round(float(x), 6) for x in a_init],
                         final_a=[round(float(x), 6) for x in a],
                         l1_from_uniform=round(float(np.abs(
                             np.asarray(a_init, np.float64) -
                             1.0 / M).sum()), 6)),
                diagnosis=dict("""))

SUBS.append(dict(
    name="main_global_declaration",
    old="""def main():
    ap = argparse.ArgumentParser()""",
    new="""def main():
    global CEP_ON, CEP_A0, CEP_PRIOR_PATH
    ap = argparse.ArgumentParser()"""))

SUBS.append(dict(
    name="cli_switch_and_prior_load",
    old="""    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()""",
    new="""    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--cep", action="store_true",
                    help="v3.47: initialise expert weights from the frozen "
                         "TRAIN-derived cross-episode prior")
    ap.add_argument("--cep-prior",
                    default=os.path.join(PDIR, "v347_cep_prior.json"))
    args = ap.parse_args()
    if args.cep:
        d = json.load(open(args.cep_prior, encoding="utf-8"))
        assert d.get("episodes_run_by_this_script") == 0
        CEP_A0 = [float(x) for x in d["a0"]]
        assert len(CEP_A0) == len(EXPERT_NAMES) and min(CEP_A0) > 0
        CEP_PRIOR_PATH = args.cep_prior
        CEP_ON = True"""))

SUBS.append(dict(
    name="config_field",
    old="""                           lb_n2=args.lb_n2),""",
    new="""                           lb_n2=args.lb_n2,
                           cep=bool(args.cep),
                           cep_prior=args.cep_prior if args.cep else None),"""))

SUBS.append(dict(
    name="metadata_version",
    old="""    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",""",
    new="""    out = dict(version="v3.47-CEP", script="scripts/380_pusht_cep.py","""))

out = src
applied = []
for s in SUBS:
    n = out.count(s["old"])
    assert n == 1, ("anchor count != 1", s["name"], n)
    out = out.replace(s["old"], s["new"], 1)
    applied.append(s["name"])

# Hard guarantees on the derived text.
assert "CEP_ON" in out and "CEP_A0" in out
assert "a = np.ones(M, np.float64) / M" in out  # OFF path preserved
assert "hedge_update(a, cur_phi, pr, cur_B, vs," in out
assert "COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300" in out
assert "L, EXEC, KNN, M_DIVERSE = 32, 16, 6, 6" in out
assert out.count("a_init = a.copy()") == 1

with open(DERIVED, "w", encoding="utf-8", newline="\n") as f:
    f.write(out)
py_compile.compile(DERIVED, doraise=True)

cert = dict(
    version="v3.47",
    kind="CEP_RUNNER_DERIVATION_CERTIFICATE",
    episodes_run=0,
    episodes_run_by_this_script=0,
    script="scripts/377_v347_make_runner.py",
    frozen_runner="scripts/110_pusht_lbx.py",
    frozen_runner_sha256=sha(FROZEN),
    derived_runner="scripts/380_pusht_cep.py",
    derived_runner_sha256=sha(DERIVED),
    n_substitutions=len(applied),
    substitutions=applied,
    compile_ok=True,
    off_path_guarantee=(
        "with no --cep, CEP_ON stays False and `a` is initialised by the "
        "ORIGINAL `a = np.ones(M) / M` line; every other line is either "
        "byte-identical to frozen 110 or an inert metadata/result field"),
    on_path_change=(
        "ONLY the initial value of `a`; the intra-episode hedge_update rule "
        "and every hyperparameter are unchanged"),
    honest_boundary=(
        "Derivation is a ZERO-EPISODE source transformation. It certifies "
        "no effect and no Tier."),
)
with open(os.path.join(PDIR, "v347_runner_derivation.json"), "w",
          encoding="utf-8") as f:
    json.dump(cert, f, ensure_ascii=False, indent=2)

print("=== V347 CEP RUNNER DERIVATION (ZERO EPISODES) ===")
print("frozen sha256", cert["frozen_runner_sha256"])
print("derived sha256", cert["derived_runner_sha256"])
print("substitutions", len(applied), applied)
print("compile OK ->", DERIVED)
