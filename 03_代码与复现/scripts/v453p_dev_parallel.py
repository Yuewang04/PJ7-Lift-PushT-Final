#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v453p CPU-parallel DEV screen: ANCHOR (v448 TEMP2_48K) + HOLD2_24K/48K,
replan {1,32} x 32 frozen DEV seeds (59600000..59600031).  Structure copied
from v448_dev_parallel.py; only arms and band change."""
import concurrent.futures
import datetime
import hashlib
import importlib.util
import json
import os
import time

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SE = os.path.join(ROOT, "single_env_rebuild")
OUT = os.path.join(ROOT, "results", "v453p")
PRE = os.path.join(OUT, "v453p_frozen_preregistration.json")
DEVF = os.path.join(OUT, "v453p_dev_screen.json")
EVAL = os.path.join(SE, "eval_pusht_temporal.py")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
assert not os.path.exists(DEVF), "dev screen already exists"
assert sha(PRE) + "  v453p_frozen_preregistration.json\n" == \
    open(os.path.join(OUT, "v453p_frozen_preregistration_SHA256.txt")).read(), "PREREG DRIFT"

D = json.load(open(PRE, encoding="utf-8"))
ARMS = ("ANCHOR", "HOLD2_24K", "HOLD2_48K")
CK = {a: os.path.join(ROOT, c["ckpt"]) for a, c in D["arms"].items()}
for p in CK.values():
    assert os.path.exists(p), "missing ckpt " + p

spec = importlib.util.spec_from_file_location("eval_temp", EVAL)
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)
from common_single import make_pusht_env
import torch

torch.set_num_threads(1)
device = "cpu"
seeds = list(range(59600000, 59600032))
assert len(seeds) == 32 and all(s < 10000 or s > 10019 for s in seeds)


def unit(task):
    arm, replan = task
    env = make_pusht_env()
    m, n, _, h = ev.load_model(CK[arm], device)
    rows = []
    try:
        for s in seeds:
            r = ev.run(env, s, m, n, device, h, replan=replan)
            r.update(arm=arm, replan=replan, stage="DEV")
            rows.append(r)
    finally:
        if hasattr(env, "close"):
            env.close()
    print("DEV %s H=%d replan=%d done" % (arm, h, replan), flush=True)
    return rows


REPLANS = (1, 32)  # same as v448 fixed replan_modes
tasks = [(a, rp) for a in ARMS for rp in REPLANS]
t0 = time.time()
with concurrent.futures.ProcessPoolExecutor(max_workers=8) as pool:
    chunks = list(pool.map(unit, tasks))
rows = [r for chunk in chunks for r in chunk]
assert len(rows) == 192
# per-arm summaries
summ = {}
for a in ARMS:
    for rp in (1, 32):
        sub = [r for r in rows if r["arm"] == a and r["replan"] == rp]
        n_ok = sum(1 for r in sub if r["success"])
        mc = float(sum(r["max_cov"] for r in sub) / len(sub))
        summ["%s/r%d" % (a, rp)] = dict(n_ok=n_ok, n=len(sub), mean_max_cov=round(mc, 4),
                                        fails=sorted(r["seed"] for r in sub if not r["success"]))
out = dict(kind="V453P DEV SCREEN (DESCRIPTIVE ONLY)", prereg_sha256=sha(PRE),
           created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
           dev_band=[59600000, 59600031], n_episodes=len(rows),
           eval_sha256=sha(EVAL), pool_sha256=sha(os.path.join(
               ROOT, "results/v453p/pusht_demos_hold150.hdf5")),
           elapsed_sec=round(time.time() - t0, 1),
           summaries=summ, rows=rows)
json.dump(out, open(DEVF, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
for k, v in sorted(summ.items()):
    print("DEV %s %d/%d cov=%.4f" % (k, v["n_ok"], v["n"], v["mean_max_cov"]), flush=True)
print("V453P DEV DONE n=%d elapsed=%.0fs" % (len(rows), out["elapsed_sec"]), flush=True)
