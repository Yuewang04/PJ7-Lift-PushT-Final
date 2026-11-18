#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v453p prefix check: HOLD150 demos must be byte-identical to TERM120
over the success-termination prefix (same seeds, same teacher, same env).
Any drift invalidates the single-DOF claim."""
import json, sys
import h5py
import numpy as np

TERM = "/personal/wy/13_PJ7_Lift_ACT/results/v439/pusht_demos_term120.hdf5"
HOLD = "/personal/wy/13_PJ7_Lift_ACT/results/v453p/pusht_demos_hold150.hdf5"

term = h5py.File(TERM, "r")
hold = h5py.File(HOLD, "r")
t_seeds = {term["data"][k].attrs["seed"]: k for k in term["data"].keys()}
h_seeds = {hold["data"][k].attrs["seed"]: k for k in hold["data"].keys()}
print("term demos:", len(t_seeds), "hold demos:", len(h_seeds))
assert set(t_seeds) == set(h_seeds), "SEED SET MISMATCH: %s" % (
    set(t_seeds) ^ set(h_seeds))
bad = []
report = []
for seed in sorted(t_seeds):
    tk, hk = t_seeds[seed], h_seeds[seed]
    ta = term["data"][tk]["actions"][()]
    ha = hold["data"][hk]["actions"][()]
    ti = term["data"][tk]["obs"]["agentview_image"][()]
    hi = hold["data"][hk]["obs"]["agentview_image"][()]
    ts = term["data"][tk]["obs"]["state"][()]
    hs = hold["data"][hk]["obs"]["state"][()]
    L = ta.shape[0]
    if not (ha.shape[0] == L + 30):
        bad.append((seed, "len", ha.shape[0], L)); continue
    if not (np.array_equal(ta, ha[:L]) and np.array_equal(ti, hi[:L])
            and np.array_equal(ts, hs[:L])):
        bad.append((seed, "prefix-drift")); continue
    report.append({"seed": int(seed), "term_len": L, "hold_len": L + 30})
print("checked:", len(report), "bad:", len(bad))
if bad:
    print("FAILURES:", bad[:10]); sys.exit(1)
out = {"kind": "V453P PREFIX CHECK", "n": len(report),
       "prefix_byte_identical": True, "tail_steps": 30,
       "demos": report}
json.dump(out, open("/personal/wy/13_PJ7_Lift_ACT/results/v453p/v453p_prefix_check.json", "w"), indent=1)
print("PREFIX_CHECK_PASS")
