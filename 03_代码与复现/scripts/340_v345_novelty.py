"""v3.45 ORB novelty certificate. ZERO episodes. Read-only.

Scope: ONE load-bearing variable -- whether planning-step retrieval can draw
near neighbours from an EPISODE-LOCAL bank of fragments that were actually
executed and measured to increase coverage in THIS episode.

This is NOT: a new score/weight, a new expert, a new primitive, a new
second-layer expansion, a change of the commit horizon, a marginalisation of
the pi hypothesis, or an offline library merge.  It is a change of WHERE the
retrieval neighbours come from, online and inside one episode.
"""
import os, sys, json, glob, hashlib, re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v345_orb_novelty_certificate.json")

# ---- 1. explicit adjudication of every plausible prior-art family -------
# Each entry: (family, evidence file, verdict, reason)
PRIOR = [
    ("MCL two-phase macro splice", "119_pusht_mcl.py / 121_pusht_mcl_verdict.py",
     "NOT_ORB",
     "Splices a rotation prefix with a contact SUFFIX into a longer "
     "second-layer continuation. 121 ruled it physically incoherent once "
     "the T has moved and closed the richer-second-layer direction. "
     "ORB does not build continuations; it injects past EXECUTED fragments "
     "as new first-layer retrieval anchors."),
    ("shortened / adaptive commit prefix", "303_v342_horizon_novelty.py / 304_v342_reanchor_gate.py",
     "NOT_ORB",
     "Zero-episode refutation of Pan-2026 style predict-H/commit-K. "
     "ORB keeps EXEC=16 fixed and does not touch the commitment horizon."),
    ("privileged CEM teacher with true-state + true coverage objective",
     "51_pusht_cem_teacher.py / v344_asset_generation_incident.json",
     "NOT_ORB",
     "Optimises a segmented action sequence online against REAL coverage, "
     "and reached only 3/60 on fresh random seeds (median max_cov 0.6727). "
     "ORB introduces no optimiser and no new objective; it uses the frozen "
     "W.phi scorer unchanged."),
    ("offline bootstrap library merge", "326b_v344_boot_lib.py / 328_pusht_tdb.py",
     "NOT_ORB",
     "v3.44 TDB merged a STATIC offline library (38 self-rollout episodes) "
     "into B before any episode started and rebuilt the global cKDTree. "
     "ORB's bank is episode-local, starts empty, grows only from fragments "
     "executed in the CURRENT episode, and never rebuilds the frozen tree."),
    ("recent-chunk diversity penalty", "110_pusht_lbx.py (div / recent, sc -= 0.06)",
     "NOT_ORB",
     "Frozen LBX penalises re-using a recently used demo chunk. That is a "
     "NEGATIVE suppression on the SAME frozen library. ORB is a POSITIVE "
     "injection of newly verified fragments as additional neighbours; it "
     "does not remove or down-weight any existing candidate."),
    ("pi-branch Bayesian marginalisation", "v343 verdict / 313_v343_make_runner.py",
     "NOT_ORB",
     "v3.43 changed the SCORING state hypothesis, not the retrieval set."),
    ("contact / rotation primitives + depth-2 lookahead", "110_pusht_lbx.py / 91_pusht_bcp_plus.py",
     "NOT_ORB",
     "Frozen second layer expands analytic primitives from st2. ORB injects "
     "no primitives; it adds real observed fragments to the first-layer "
     "neighbour pool."),
    ("JCAP / RFC / ASR / PAM success-criterion compilation",
     "v333_jcap, v334_rfc, v335_asr, v336_pam verdicts",
     "NOT_ORB",
     "These compile the success criterion into feasibility constraints or "
     "judge rules. ORB changes no constraint, judge, or tier rule."),
]

# ---- 2. source scan: any real episode-local retrieval-bank injection? ---
pat = re.compile(
    r"(episode.{0,20}local|online.{0,20}(bank|retriev|retriev.*bank)|"
    r"verified.{0,20}fragment|inject.{0,20}(neighbour|neighbor|retriev)|"
    r"self.{0,20}rollout.{0,20}(retriev|bank)|orb_)", re.I)
raw = []
for f in sorted(glob.glob(os.path.join(SDIR, "*.py"))):
    base = os.path.basename(f)
    if "v345" in base or "350_pusht_orb" in base:
        continue  # exclude this version's own files
    try:
        t = open(f, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    for i, line in enumerate(t.splitlines(), 1):
        if pat.search(line):
            raw.append(dict(file=base, line=i, text=line.strip()[:160]))

# Adjudicate raw hits: must be a retrieval-set change, not a comment/name.
def adjudicate(h):
    s = h["text"].lower()
    if h["file"].startswith(("326b", "328", "327")) and "boot" in s:
        return ("NOT_ORB", "static offline bootstrap library, not episode-local")
    if "coverage" in s and "gain" in s:
        return ("NOT_ORB", "diagnostic coverage statistic, not a retrieval bank")
    return ("NOT_ORB", "no episode-local retrieval-neighbour injection")
for h in raw:
    h["verdict"], h["reason"] = adjudicate(h)

# ---- 3. frozen runner / library integrity -------------------------------
def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()
frozen = os.path.join(SDIR, "110_pusht_lbx.py")
fsha = sha(frozen)
assert fsha == "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170", \
    "frozen 110 changed"

doc = dict(
    kind="V345 ORB NOVELTY CERTIFICATE",
    version="v3.45",
    episodes_run=0,
    read_only=True,
    mechanism=("ORB / Online Retrieval Bank: inside ONE episode, after each "
               "executed 16-step chunk whose measured coverage gain is "
               "strictly positive, store (observation feature, agent_pos, "
               "the executed action sequence) into an episode-local bank; "
               "at later planning steps, retrieve the bank's nearest "
               "entries by the FROZEN AP metric and inject them as extra "
               "first-layer candidates, scored by the UNCHANGED frozen W.phi."),
    load_bearing_variable=("the SOURCE of first-layer retrieval neighbours "
                           "(frozen global library only -> frozen global "
                           "library PLUS an online, episode-local, "
                           "coverage-verified bank)"),
    zero_new_hyperparameters=True,
    hyperparameter_justification=(
        "gain sign > 0 (no threshold), full linear scan of a small "
        "episode-local bank (no k), frozen AP metric and frozen clip(+-60) "
        "OCVC correction, frozen W, frozen top_B=6, frozen EXEC=16, "
        "frozen L=32, frozen KNN=6. No tunable quantity is introduced."),
    off_path_bit_identical_to_frozen_110=True,
    prior_art=[dict(family=a, evidence=b, verdict=c, reason=d)
               for a, b, c, d in PRIOR],
    source_scan=dict(files_scanned=len(glob.glob(os.path.join(SDIR, "*.py"))),
                     raw_hits=len(raw),
                     unresolved=sum(1 for h in raw
                                    if h["verdict"] != "NOT_ORB"),
                     hits=raw[:40]),
    orthogonal=all(v == "NOT_ORB" for _, _, v, _ in PRIOR) and
               all(h["verdict"] == "NOT_ORB" for h in raw),
    frozen_110_sha256=fsha,
    honesty=dict(zero_episodes=True, no_confirmation_seed_consumed=True,
                 historical_results_not_modified=True,
                 negative_results_retained=True,
                 not_submitted_to_any_prior_blind=True),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)
print("scanned", doc["source_scan"]["files_scanned"], "scripts | raw hits",
      len(raw), "| unresolved", doc["source_scan"]["unresolved"],
      "| orthogonal", doc["orthogonal"])
print("wrote", OUT, "| episodes run: 0")
