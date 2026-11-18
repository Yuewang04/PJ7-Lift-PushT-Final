#!/usr/bin/env python
"""765 - v3.59 H/DEV DESCRIPTIVE-ONLY development screen. ZERO episodes here.

COMPUTED ONLY AFTER ALL 256 SHARDS HAVE FINISHED. It was NOT a stopping rule,
was NOT used to choose B / architecture / checkpoint / N / criteria / Tier,
and is NEVER pooled into the primary effect. It exists solely so the
development pools are reported rather than silently discarded.
"""
import os
import sys
import json
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v359_analyze import D, sha, arm, paired, dump, shard_files  # noqa: E402

OUT = os.path.join(D, "v359_dev_screen.json")
PREREG = os.path.join(D, "v359_preregistration.json")
pre = json.load(open(PREREG, encoding="utf-8"))
assert pre["status"] == "FROZEN BEFORE THE FIRST BLIND EPISODE"
RULE = pre["rule"]

# completeness: all 256 shards must exist BEFORE anything is read here
fs = shard_files()
assert len(fs) == 256, "expected 256 finished shards, found %d" % len(fs)
for pool, nsh in (("H", 4), ("DEV", 4), ("B1", 60), ("B2", 60)):
    for tag in ("OFF510", "ON"):
        for i in range(nsh):
            p = os.path.join(D, "v359_%s_%s_s%d.json" % (pool, tag, i))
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
max_picks = 0
blocked = 0
admitted = 0
cap_ok = True
for r in arm("ON", "H") + arm("ON", "DEV"):
    fp = r.get("family_picks", {}) or {}
    k = int(fp.get("LDP", 0))
    if k > 0:
        act += 1
        picks += k
    max_picks = max(max_picks, k)
    if k > 3:
        cap_ok = False
    blocked += int(r.get("cab_blocked", 0) or 0)
    admitted += int(r.get("cab_admitted", 0) or 0)

out = dict(
    certificate="V359 H/DEV DESCRIPTIVE-ONLY DEVELOPMENT SCREEN",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    preregistration_sha256=sha(PREREG),
    prereg_rule_sha256=pre["rule_sha256"],
    computed_after_all_256_shards=True,
    total_shards=len(fs),
    total_episodes_run=RULE["shard_layout"]["total_episodes"],
    status="DESCRIPTIVE ONLY - NOT A STOPPING RULE",
    pools=res,
    mechanism_activation=dict(
        budget_B=RULE["mechanism"]["budget_B_FROZEN"],
        on_episodes_with_LDP_picks=act,
        total_LDP_picks=picks,
        max_LDP_picks_per_episode=max_picks,
        cap_never_exceeded=cap_ok,
        total_cab_blocked_replans=blocked,
        total_cab_admitted_replans=admitted,
        disclosure="Mechanism activation, cap enforcement and blocked "
                   "replans are NOT effect improvements, NOT significance "
                   "and NOT a Tier. They only prove the derived runner "
                   "actually enforces the frozen admission budget."),
    honest_boundary=(
        "H and DEV are DESCRIPTIVE ONLY. They were submitted in the SAME "
        "one-batch job as B1/B2 with no intermediate inspection, so they "
        "cannot have influenced the blind test. Their deltas are NOT pooled "
        "into the primary endpoint, are NOT used to select B, a checkpoint, "
        "architecture, hyperparameters, N, criteria or Tier, and are NOT a "
        "stopping rule. Positive or negative, they do not change the unique "
        "pre-registered blind verdict."),
    episodes_run_by_this_script=0,
)
dump(out, OUT)
print("=== V359 H/DEV DESCRIPTIVE SCREEN (post-hoc, non-decisional) ===")
for k, v in res.items():
    print("%s N=%d OFF=%d ON=%d delta=%+.4f p=%.6g"
          % (k, v["N"], v["off_success"], v["on_success"],
             v["delta"], v["mcnemar_exact_two_sided_p"]))
print("LDP activation episodes %d / 80 | picks %d | max/ep %d | cap_ok %s"
      % (act, picks, max_picks, cap_ok))
print("CAB blocked replans %d | admitted replans %d" % (blocked, admitted))
