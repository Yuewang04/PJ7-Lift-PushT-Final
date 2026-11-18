#!/usr/bin/env python
"""745 - v3.58 H/DEV DESCRIPTIVE-ONLY development screen. ZERO episodes here.

COMPUTED ONLY AFTER ALL 76 SHARDS HAVE FINISHED. It was NOT a stopping rule,
was NOT used to choose architecture / checkpoint / N / criteria / Tier, and
is NEVER pooled into the primary effect. It exists solely so the development
pools are reported rather than silently discarded.
"""
import os
import sys
import json
import glob
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v358_analyze import D, sha, arm, paired, dump, shard_files  # noqa: E402

OUT = os.path.join(D, "v358_dev_screen.json")
PREREG = os.path.join(D, "v358_preregistration.json")
pre = json.load(open(PREREG, encoding="utf-8"))
assert pre["status"] == "FROZEN BEFORE THE FIRST BLIND EPISODE"
RULE = pre["rule"]

# completeness: all 76 shards must exist BEFORE anything is read here
fs = shard_files()
assert len(fs) == 76, "expected 76 finished shards, found %d" % len(fs)
for pool, nsh in (("H", 4), ("DEV", 4), ("B1", 15), ("B2", 15)):
    for tag in ("OFF510", "ON"):
        for i in range(nsh):
            p = os.path.join(D, "v358_%s_%s_s%d.json" % (pool, tag, i))
            assert os.path.isfile(p), "missing " + p

res = {}
for pool in ("H", "DEV"):
    off = arm("OFF510", pool)
    on = arm("ON", pool)
    assert len(off) == len(on) == 40
    q = paired(off, on, "%s DESCRIPTIVE ONLY: OFF510 vs ON" % pool)
    q.pop("per_pool", None)
    res[pool] = q

# mechanism activation is reported, NEVER counted as an effect improvement
act = 0
picks = 0
for r in arm("ON", "H") + arm("ON", "DEV"):
    fp = r.get("family_picks", {}) or {}
    if fp.get("LDP", 0) > 0:
        act += 1
        picks += int(fp["LDP"])

out = dict(
    certificate="V358 H/DEV DESCRIPTIVE-ONLY DEVELOPMENT SCREEN",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    preregistration_sha256=sha(PREREG),
    prereg_rule_sha256=pre["rule_sha256"],
    computed_after_all_76_shards=True,
    total_shards=len(fs),
    total_episodes_run=RULE["shard_layout"]["total_episodes"],
    status="DESCRIPTIVE ONLY - NOT A STOPPING RULE",
    pools=res,
    mechanism_activation=dict(
        on_episodes_with_LDP_picks=act,
        total_LDP_picks=picks,
        disclosure="Mechanism activation is NOT an effect improvement, NOT "
                   "significance and NOT a Tier. It only proves the trained "
                   "chunks were actually selected by the frozen verifier."),
    honest_boundary=(
        "H and DEV are DESCRIPTIVE ONLY. They were submitted in the SAME "
        "one-batch job as B1/B2 with no intermediate inspection, so they "
        "cannot have influenced the blind test. Their deltas are NOT pooled "
        "into the primary endpoint, are NOT used to select a checkpoint, "
        "architecture, hyperparameters, N, criteria or Tier, and are NOT a "
        "stopping rule. Positive or negative, they do not change the unique "
        "pre-registered blind verdict."),
    episodes_run_by_this_script=0,
)
dump(out, OUT)
print("=== V358 H/DEV DESCRIPTIVE SCREEN (post-hoc, non-decisional) ===")
for k, v in res.items():
    print("%s N=%d OFF=%d ON=%d delta=%+.4f p=%.6g"
          % (k, v["N"], v["off_success"], v["on_success"],
             v["delta"], v["mcnemar_exact_two_sided_p"]))
print("LDP activation episodes %d / 80, total picks %d" % (act, picks))
