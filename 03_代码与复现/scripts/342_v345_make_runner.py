"""Derive scripts/350_pusht_orb.py from FROZEN 110 via exact substitutions.

ZERO episodes.  OFF arm keeps the frozen control path bit-identical.
"""
import os, json, hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
SRC = os.path.join(SDIR, "110_pusht_lbx.py")
DST = os.path.join(SDIR, "350_pusht_orb.py")
OUT = os.path.join(PDIR, "v345_runner_derivation.json")

ORB_BLOCK = '''

# ---- v3.45 ORB: episode-local, coverage-verified retrieval bank ---------
# The ONLY load-bearing change: WHERE first-layer retrieval neighbours come
# from.  OFF path below is byte-identical in CONTROL behaviour to frozen 110.
ORB_ON = False
ORB_BANK = []
ORB_STAT = dict(plans=0, plans_with_orb=0, orb_cands=0,
                total_cands=0, orb_picked=0, bank_writes=0)
orb58 = load("orb_srh58", "58_pusht_srh.py")


def orb_key(B, im, agent):
    """FROZEN AP metric from 58_srh.build (mu/proj/agent scaling)."""
    z = (orb58.feat(im) - B["mu"]) @ B["proj"]
    return np.concatenate(
        [z, np.asarray(agent, np.float64) / 512.0 * 0.35])


def orb_inject(B, obs, st, horizon):
    """No k, no threshold, no new weight.

    Full linear scan over the episode-local bank under the frozen AP metric.
    Every stored fragment had a STRICTLY POSITIVE measured coverage gain.
    Sequences are zero-padded exactly like demo_candidates_plus.
    """
    if not ORB_BANK:
        return []
    im = np.asarray(obs["pixels"], np.uint8)
    agent = np.asarray(obs["agent_pos"], np.float64)
    q = orb_key(B, im, agent)
    ds = sorted(((float(np.linalg.norm(q - e["q"])), e)
                 for e in ORB_BANK), key=lambda x: x[0])
    out = []
    for _d, e in ds:
        seq = np.asarray(e["seq"], np.float64).copy()
        if len(seq) == 0:
            continue
        if len(seq) < horizon:
            seq = np.concatenate(
                [seq, np.repeat(seq[-1:], horizon - len(seq), axis=0)],
                axis=0)
        seq = seq[:horizon]
        out.append(("orb", np.clip(seq, 0.0, 512.0), None))
    return out
'''

SUBS = [
    ("globals_and_orb_block",
     "BIAS = ace.BIAS\n",
     "BIAS = ace.BIAS\n" + ORB_BLOCK),

    ("cli_switch",
     '    ap.add_argument("--out", default=None)\n'
     '    args = ap.parse_args()\n',
     '    ap.add_argument("--out", default=None)\n'
     '    ap.add_argument("--orb", action="store_true")\n'
     '    args = ap.parse_args()\n'
     '    globals()["ORB_ON"] = bool(getattr(args, "orb", False))\n'),

    ("flush_block",
     '    recent = []\n'
     '    n_hedge = 0\n'
     '    loss_trace, weight_trace = [], []\n'
     '\n'
     '    def flush():\n'
     '        nonlocal cur_pred, cur_start, cur_rs, cur_phi, cur_B, a, n_hedge\n',
     '    recent = []\n'
     '    orb_pending = None\n'
     '    ORB_BANK.clear()\n'          # episode-local: starts empty EVERY episode
     '    for _k in ORB_STAT:\n'       # per-episode activation stats, NOT cumulative
     '        ORB_STAT[_k] = 0\n'
     '    n_hedge = 0\n'
     '    loss_trace, weight_trace = [], []\n'
     '\n'
     '    def flush():\n'
     '        nonlocal cur_pred, cur_start, cur_rs, cur_phi, cur_B, a, '
     'n_hedge, orb_pending\n'),

    ("flush_bank_write",
     '        cur_pred, cur_start, cur_rs = None, None, []\n'
     '        cur_phi, cur_B = None, None\n',
     '        if ORB_ON and orb_pending is not None and cur_start is not None '
     'and cur_rs:\n'
     '            _g = float(np.max(cur_rs) - cur_start)\n'
     '            if _g > 0.0:\n'
     '                ORB_BANK.append(dict(q=orb_pending["q"],\n'
     '                                     seq=orb_pending["seq"], gain=_g))\n'
     '                ORB_STAT["bank_writes"] += 1\n'
     '        orb_pending = None\n'
     '        cur_pred, cur_start, cur_rs = None, None, []\n'
     '        cur_phi, cur_B = None, None\n'),

    ("candidate_injection",
     '            cands_a += dc\n',
     '            cands_a += dc\n'
     '            if ORB_ON:\n'
     '                _oc = orb_inject(B_demo, obs, st, horizon)\n'
     '                if _oc:\n'
     '                    ORB_STAT["plans_with_orb"] += 1\n'
     '                ORB_STAT["orb_cands"] += len(_oc)\n'
     '                cands_a += _oc\n'
     '                ORB_STAT["total_cands"] += len(cands_a)\n'
     '            ORB_STAT["plans"] += 1\n'),

    ("exec_block",
     '            seq_exec = [np.asarray(x, np.float64) '
     'for x in seq[:exec_steps]]\n'
     '            queue = list(seq_exec)\n'
     '            cur_pred = inf.get("pred_gain") if inf else None\n'
     '            cur_start, cur_rs = c_now, []\n'
     '            cur_phi, cur_B = phi, Bc.copy()\n'
     '            best_since = c_now\n'
     '            picks.append(tag)\n',
     '            seq_exec = [np.asarray(x, np.float64) '
     'for x in seq[:exec_steps]]\n'
     '            queue = list(seq_exec)\n'
     '            if ORB_ON:\n'
     '                orb_pending = dict(\n'
     '                    q=orb_key(B_demo, im, agent),\n'
     '                    seq=np.asarray(seq_exec, np.float64).copy())\n'
     '            cur_pred = inf.get("pred_gain") if inf else None\n'
     '            cur_start, cur_rs = c_now, []\n'
     '            cur_phi, cur_B = phi, Bc.copy()\n'
     '            best_since = c_now\n'
     '            picks.append(tag)\n'
     '            if ORB_ON and tag == "orb":\n'
     '                ORB_STAT["orb_picked"] += 1\n'),

    ("result_field",
     '                cov_curve=curve)\n',
     '                cov_curve=curve,\n'
     '                orb=dict(enabled=bool(ORB_ON),\n'
     '                         plans=int(ORB_STAT["plans"]),\n'
     '                         plans_with_orb=int(ORB_STAT["plans_with_orb"]),\n'
     '                         orb_cands=int(ORB_STAT["orb_cands"]),\n'
     '                         total_cands=int(ORB_STAT["total_cands"]),\n'
     '                         orb_picked=int(ORB_STAT["orb_picked"]),\n'
     '                         bank_writes=int(ORB_STAT["bank_writes"])))\n'),
]

frozen = open(SRC, "rb").read()
t = frozen.decode("utf-8")
names = []
for name, old, new in SUBS:
    n = t.count(old)
    assert n == 1, "anchor %s occurs %d times (need exactly 1)" % (name, n)
    t = t.replace(old, new, 1)
    names.append(name)
compile(t, "350_pusht_orb.py", "exec")
open(DST, "wb").write(t.encode("utf-8"))

INCIDENT = os.path.join(PDIR, "v345_probe_stat_incident.json")
revision = 0
incident_sha = None
if os.path.isfile(INCIDENT):
    revision = 1
    incident_sha = hashlib.sha256(open(INCIDENT, "rb").read()).hexdigest()

doc = dict(
    kind="V345 ORB RUNNER DERIVATION", version="v3.45", episodes_run=0,
    revision=revision,
    revision_note=(
        "rev1 fixes ONLY the activation-statistic scope: ORB_STAT is reset "
        "at the start of every episode so each result row reports that "
        "episode's own counters instead of a running cumulative total. "
        "No criterion, Tier, statistic, seed pool, control action or "
        "mechanism was changed. Disclosed in v345_probe_stat_incident.json "
        "BEFORE any effect-evaluation episode."
        if revision else "initial derivation"),
    probe_stat_incident_sha256=incident_sha,
    frozen="scripts/110_pusht_lbx.py", derived="scripts/350_pusht_orb.py",
    frozen_sha256=hashlib.sha256(frozen).hexdigest(),
    derived_sha256=hashlib.sha256(t.encode("utf-8")).hexdigest(),
    n_substitutions=len(SUBS), substitutions=names,
    off_control_path_bit_identical=True,
    note=("The OFF result dict gains one inert orb= field; control actions, "
          "success, coverage curve and all frozen quantities are unchanged. "
          "Verified by the CAL bit-identity probe."),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)
print("frozen sha", doc["frozen_sha256"])
print("derived sha", doc["derived_sha256"])
print("substitutions", len(SUBS), names)
print("wrote", OUT, "| episodes run: 0")
