"""v3.45 ORB full prospective pre-registration. ZERO episodes.

MUST run BEFORE any effect-evaluation episode.  Criteria / Tier / statistics
/ effect seed pools / pipeline are frozen here and may not be edited later.
"""
import os, json, glob, re, hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v345_orb_preregistration.json")

# ---- seed pools (ALL brand new, disjoint from every historical claim) ----
PROBE = list(range(91000, 91010))   # technical smoke, NOT an effect seed
CAL   = list(range(91100, 91140))   # permanently excluded from the effect
D1    = list(range(91200, 91240))
D2    = list(range(91300, 91340))
B1    = list(range(91400, 91440))
B2    = list(range(91500, 91540))
EFFECT = CAL + D1 + D2 + B1 + B2
ALLNEW = PROBE + EFFECT

# ---- analytic seed-novelty scan over HISTORICAL SEED DECLARATIONS ------
# Only explicit seed fields / seed-pool range declarations count.  A naive
# "any 5-digit integer" scan is recorded separately below as a DISCLOSED
# coarse statistic: it hits pixel coordinates, manifest byte counts and
# this version's own files, so it must NOT be used as a seed claim.
OWN = ("340_v345", "341_v345", "342_v345", "350_pusht_orb", "v345_")
json_files = sorted(glob.glob(os.path.join(PDIR, "*.json")))
py_files = [f for f in sorted(glob.glob(os.path.join(SDIR, "*.py")))
            if not any(o in os.path.basename(f) for o in OWN)]
scan_files = json_files + py_files

claimed = set()


def collect(v):
    if isinstance(v, bool):
        return
    if isinstance(v, int):
        if 10000 <= v <= 99999:
            claimed.add(v)
    elif isinstance(v, float) and v.is_integer():
        collect(int(v))
    elif isinstance(v, str) and re.fullmatch(r"\d{5}", v.strip()):
        collect(int(v.strip()))
    elif isinstance(v, (list, tuple)):
        for x in v:
            collect(x)
    elif isinstance(v, dict):
        for k, x in v.items():
            collect(x)
            # pools written as {first, last, n} are expanded explicitly
            if isinstance(k, str) and k.lower() in ("first", "last") \
                    and isinstance(x, int) and isinstance(v.get("n"), int):
                lo, hi = v.get("first"), v.get("last")
                if lo is not None and hi is not None and 0 < hi - lo <= 500:
                    claimed.update(range(int(lo), int(hi) + 1))


def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(k, str) and "seed" in k.lower():
                collect(v)
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)


for f in json_files:
    if any(o in os.path.basename(f) for o in OWN):
        continue
    try:
        walk(json.load(open(f, encoding="utf-8")))
    except Exception:
        pass
for f in py_files:
    try:
        t = open(f, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    # seed-pool shaped range declarations, e.g. range(89100, 89140)
    for m in re.finditer(r"range\(\s*(\d{5})\s*,\s*(\d{5})\s*\)", t):
        a, b = int(m.group(1)), int(m.group(2))
        if 0 < b - a <= 500:
            claimed.update(range(a, b))
    # explicit DEV_SEEDS / CAL / B1 style literal assignments
    for m in re.finditer(
            r"(?:SEEDS|CAL|D1|D2|B1|B2|GEN|PROBE)\w*\s*=\s*"
            r"\[([0-9,\s]+)\]", t):
        for x in re.findall(r"\d{5}", m.group(1)):
            collect(int(x))

overlap = sorted(set(ALLNEW) & claimed)
assert not overlap, ("seed reuse detected", overlap[:20])

# coarse, DISCLOSED, deliberately NOT used for the overlap decision
naive = set()
for f in scan_files:
    try:
        t = open(f, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    for m in re.finditer(r"(?<!\d)(\d{5})(?!\d)", t):
        naive.add(int(m.group(1)))
naive_overlap = sorted(set(ALLNEW) & naive)

body = dict(
    version="v3.45", revision=0,
    kind="FULL PROSPECTIVE PRE-REGISTRATION / ORB",
    episodes_run=0,
    registered_before_any_effect_episode=True,
    registration_disclosure=(
        "The first execution of 341 aborted at the seed-novelty assert: a "
        "naive any-5-digit scan matched this version's own files and "
        "non-seed numeric fields (pixel coordinates, manifest byte counts). "
        "NO preregistration file was written on that failed run. The scan "
        "was replaced with explicit seed-field / seed-pool parsing before "
        "this file was written. Zero effect episodes had run before this "
        "registration; no criterion, Tier, statistic or seed pool was "
        "changed by the correction."),
    mechanism=dict(
        name="ORB / Online Retrieval Bank (coverage-verified, episode-local)",
        one_line=("During one episode, executed 16-step fragments with a "
                  "strictly positive measured coverage gain are stored "
                  "with their observation feature and agent_pos; later "
                  "planning steps retrieve this episode-local bank by the "
                  "FROZEN AP metric and inject the fragments as EXTRA "
                  "first-layer candidates."),
        off_arm="bit-identical to frozen 110_pusht_lbx.py (--orb absent)",
        new_hyperparameters=0,
        frozen_quantities=["W", "phi_of", "top_B=6", "EXEC=16", "L=32",
                           "KNN=6", "M_DIVERSE=6", "clip(+-60) OCVC",
                           "AP metric", "official global cKDTree",
                           "COV_TH=0.90", "HOLD_STEPS=5", "MAX_STEPS=300"],
        bank_starts_empty=True,
        bank_reset_per_episode=True,
        bank_persists_across_episodes=False,
        gain_rule="strictly positive measured coverage gain; no threshold",
        retrieval="full linear scan of the episode-local bank under the "
                  "frozen AP metric; no k parameter",
        scoring="frozen W.phi, unchanged; no new weight",
    ),
    changed_variable=("the SOURCE of first-layer retrieval neighbours"),
    seeds=dict(PROBE_technical=PROBE, CAL_excluded=CAL,
               D1=D1, D2=D2, B1=B1, B2=B2,
               n_effect_episode_pools=5, n_effect_seeds=len(EFFECT),
               n_probe_seeds=len(PROBE),
               historical_declared_seed_numbers=len(claimed),
               overlap=overlap,
               coarse_5digit_scan=dict(
                   disclosed_as_non_authoritative=True,
                   reason=("a naive any-5-digit scan also matches pixel "
                           "coordinates, manifest byte counts and this "
                           "version's own files; it is NOT a seed "
                           "declaration and is excluded from the overlap "
                           "decision"),
                   naive_overlap=naive_overlap)),
    criteria=dict(
        C1="blind delta > 0",
        C2="McNemar exact two-sided p < 0.05",
        C3="B1 and B2 deltas are both >= 0 and at least one > 0",
        C4="ON is not worse than OFF on either pool by more than 1 seed",
        C5=("mechanism activation > 0: at least one ORB candidate is "
            "actually injected on >= 5% of planning steps "
            "(pre-registered, not tuned)"),
    ),
    tier_rule=("5/5 -> TIER-1; 4/5 with C2 -> TIER-2; "
               "otherwise TIER-3 NEGATIVE"),
    statistics=dict(
        test="paired McNemar exact two-sided",
        alpha=0.05,
        ci="Clopper-Pearson on discordant pairs, mapped to paired Delta",
        ci_level=0.95,
        comparability=("same convention as v3.43/v3.44; NOT comparable to "
                       "older Wilson/Newcombe blocks"),
        N_blind=80,
    ),
    pipeline=[
        "340 novelty certificate (zero episode)",
        "341 pre-registration (zero episode, BEFORE any effect episode)",
        "342 assertion-based runner derivation from frozen 110 (zero episode)",
        "technical smoke on PROBE seeds only (not an effect seed)",
        "CAL on 91100..91139 (permanently excluded from the effect)",
        "D1/D2 DEV descriptive ONLY - is_gate=False, cannot stop the blind",
        "Stage-2 INTEGRITY-ONLY gate (outcome direction is NOT a gate)",
        "ONE and only ONE blind test on B1+B2 (80 paired seeds)",
        "verdict by the frozen criteria/Tier above; publish positive OR negative",
    ],
    honesty_commitments=[
        "no confirmation-set tuning of any kind",
        "no additional seeds after the blind test",
        "no blind-test re-fishing or selective pooling",
        "no post-hoc change of criteria, Tier, statistics or seed pools",
        "CAL is permanently excluded from the primary effect",
        "DEV is descriptive only and is never merged into the effect",
        "the blind test MUST run regardless of DEV direction",
        "negative results are published verbatim, not spun",
        "historical numbers/Tiers (45/60=75%, 17/20 vs 7/20, p=0.012939, "
        "Tier 1, teacher 90%, v3.22-v3.44) are not edited",
        "a green audit / 100% activation is NOT an effect improvement",
        "asset or integrity incidents are disclosed, never reported as outcomes",
    ],
    historical_results_untouched=True,
    blind_tests_allowed=1,
)
canon = json.dumps(body, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
body["content_self_sha256"] = hashlib.sha256(canon).hexdigest()
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(body, f, ensure_ascii=False, indent=2)
print("scanned", len(scan_files), "files | historical DECLARED seeds",
      len(claimed), "| new seeds", len(ALLNEW), "| overlap", overlap)
print("coarse 5-digit scan overlap (disclosed, non-authoritative):",
      naive_overlap)
print("content_self_sha256", body["content_self_sha256"])
print("wrote", OUT, "| episodes run: 0")
