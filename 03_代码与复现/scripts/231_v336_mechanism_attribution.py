#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""231 - v3.36 ZERO-EPISODE MECHANISM-FAILURE ATTRIBUTION.

FULL DISCLOSURE UP FRONT: this is an EXPLORATORY, POST-HOC, DESCRIPTIVE
readout.  It was NOT pre-registered, it cannot change any clause,
statistic, Tier or verdict, and it is NOT a confirmatory test.  Its only
purpose is to say WHERE the negative result came from so that a future
mechanism (if ever attempted) has a falsifiable target.

The frozen blind verdict is TIER-3 NEGATIVE (0/4): OFF 67/80, PAM 64/80,
gained 8, lost 11.  Two descriptive hypotheses are stated here BEFORE
the numbers are computed in the code below, and both are reported
regardless of whether they look favourable:

  H-A  PAM's losses are mostly seeds where OFF ALREADY SATISFIED the
       project judge (the memory perturbs trajectories that had already
       reached the 5-step hold band), rather than seeds that never
       reached reward 0.90.

  H-B  The pool with the HIGHER OFF baseline (B2, 35/40) loses more than
       the lower-baseline pool (B1, 32/40) -- i.e. damage grows with how
       often the frozen policy was already succeeding.

With only two pools H-B is a description, NOT an inference; no p-value,
no pooling, no cross-block significance test is produced.

Reads the four frozen blind JSONs only.  Writes one certificate plus a
markdown fragment for 232.  Zero episodes.
"""
import datetime
import json
import os

import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v336_mechanism_attribution.json")


def J(p):
    return json.load(open(p, encoding="utf-8"))


def off_class(r):
    if r["success"]:
        return "OFF_PROJECT_SUCCESS"
    if r["official_success"]:
        return "OFF_ENV_SUCCESS_BOUNDARY"
    if r["reached_090"]:
        return "OFF_REACHED_BUT_NO_HOLD"
    return "OFF_NEVER_REACHED_090"


def mean(xs):
    return round(float(np.mean(xs)), 3) if xs else 0.0


def main():
    files = dict(
        B1_OFF="v336_B1_OFF_110.json", B1_PAM="v336_B1_PAM.json",
        B2_OFF="v336_B2_OFF_110.json", B2_PAM="v336_B2_PAM.json")
    D = {k: J(os.path.join(PDIR, v)) for k, v in files.items()}
    R = {k: {int(r["seed"]): r for r in d["rows"]}
         for k, d in D.items()}
    v = J(os.path.join(PDIR, "v336_pam_verdict.json"))
    gained = v["primary"]["gained_seeds"]
    lost = v["primary"]["lost_seeds"]

    gained_cls, lost_cls = {}, {}
    for sd in gained:
        src = R["B1_OFF"] if sd < 61000 else R["B2_OFF"]
        gained_cls[str(sd)] = off_class(src[sd])
    for sd in lost:
        src = R["B1_OFF"] if sd < 61000 else R["B2_OFF"]
        lost_cls[str(sd)] = off_class(src[sd])

    def counts(cls):
        return {k: sum(1 for x in cls.values() if x == k)
                for k in ("OFF_PROJECT_SUCCESS",
                          "OFF_ENV_SUCCESS_BOUNDARY",
                          "OFF_REACHED_BUT_NO_HOLD",
                          "OFF_NEVER_REACHED_090")}

    # PAM activity on the DIFFERENT outcome groups (descriptive only)
    groups = dict(gained=[], lost=[], both_ok=[], both_fail=[])
    for pool in ("B1", "B2"):
        bo, bp = R[pool + "_OFF"], R[pool + "_PAM"]
        for sd in sorted(bo):
            a, b = bool(bo[sd]["success"]), bool(bp[sd]["success"])
            key = ("both_ok" if a and b else
                   "both_fail" if not a and not b else
                   "gained" if b else "lost")
            groups[key].append(bp[sd])
    activity = {}
    for key, rows in groups.items():
        pams = [r["pam"] for r in rows if "pam" in r]
        offs = [R["B1_OFF" if k < 61000 else "B2_OFF"][k]
                for k in [int(r["seed"]) for r in rows]]
        activity[key] = dict(
            n=len(rows),
            mean_pam_updates=mean([p["n_updates"] for p in pams]),
            mean_pam_activations=mean([p["n_activations"] for p in pams]),
            mean_pam_wins=mean([p["n_wins"] for p in pams]),
            mean_mu_norm=mean([p["mu_norm"] for p in pams]),
            mean_off_max_coverage=mean(
                [r["max_coverage"] for r in offs]),
            mean_off_max_hold=mean([r["max_hold"] for r in offs]))

    # per-pool heterogeneity
    pools = {}
    for pool in ("B1", "B2"):
        bo, bp = R[pool + "_OFF"], R[pool + "_PAM"]
        ks = sum(1 for r in bo.values() if r["success"])
        kp = sum(1 for r in bp.values() if r["success"])
        ng = sum(1 for r in bo.values()
                 if not r["success"] and bp[int(r["seed"])]["success"])
        nl = sum(1 for r in bo.values()
                 if r["success"] and not bp[int(r["seed"])]["success"])
        pools[pool] = dict(off=ks, pam=kp, net=kp - ks,
                           gained=ng, lost=nl,
                           off_reached_090=sum(
                               1 for r in bo.values() if r["reached_090"]),
                           pam_reached_090=sum(
                               1 for r in bp.values() if r["reached_090"]),
                           official_off=sum(
                               1 for r in bo.values()
                               if r["official_success"]),
                           official_pam=sum(
                               1 for r in bp.values()
                               if r["official_success"]))

    n_lost_from_success = counts(lost_cls)["OFF_PROJECT_SUCCESS"]
    h_a = bool(n_lost_from_success >= 0.5 * len(lost))
    h_b = bool(pools["B2"]["off"] > pools["B1"]["off"]
               and pools["B2"]["net"] < pools["B1"]["net"])

    out = dict(
        kind="EXPLORATORY POST-HOC ZERO-EPISODE MECHANISM-FAILURE ATTRIBUTION",
        script="scripts/231_v336_mechanism_attribution.py",
        generated_at=datetime.datetime.now().isoformat(),
        episodes_run_by_this_script=0,
        exploratory_post_hoc=True,
        not_pre_registered=True,
        cannot_change_any_clause_statistic_or_tier=True,
        verdict_unchanged=v["verdict"],
        statement=(
            "A negative result is only useful if it localises the failure. "
            "This readout describes WHERE the 11 lost seeds came from and "
            "how much PAM memory activity the different outcome groups "
            "received.  It is NOT a confirmatory test and is published "
            "regardless of sign."),
        hypotheses=dict(
            H_A=dict(
                statement="losses concentrate on OFF-project-success seeds",
                n_lost_from_off_project_success=n_lost_from_success,
                n_lost_total=len(lost),
                fraction=round(n_lost_from_success / max(1, len(lost)), 3),
                descriptive_support=h_a,
                caveat="descriptive count only; no significance test"),
            H_B=dict(
                statement="the higher-OFF-baseline pool loses more",
                B1=pools["B1"], B2=pools["B2"],
                descriptive_support=h_b,
                caveat="TWO pools only; this is a description, NOT an "
                       "inference, no p-value, no pooling")),
        gained_seed_off_classes=counts(gained_cls),
        lost_seed_off_classes=counts(lost_cls),
        gained_seed_classes=gained_cls,
        lost_seed_classes=lost_cls,
        pam_activity_by_outcome_group=activity,
        per_pool=pools,
        disclosure_markdown=md(v, counts(gained_cls), counts(lost_cls),
                               activity, pools, h_a, h_b,
                               n_lost_from_success, len(lost)))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print("gained", len(gained), counts(gained_cls))
    print("lost  ", len(lost), counts(lost_cls))
    print("H-A descriptive support", h_a,
          "| H-B descriptive support", h_b)
    print("B1", pools["B1"], "B2", pools["B2"])
    print("wrote", OUT)
    return 0


def md(v, gc, lc, activity, pools, h_a, h_b, n_succ_loss, n_lost):
    return """### 10.35.13 负面结果的机制归因（**事后探索性，不改任何结论**）

> **口径声明**：`scripts/231_v336_mechanism_attribution.py` 是**未预注册的事后描述性读数**，
> 0 episode、只读四个冻结盲测 JSON，不能改变任何准则、统计量、Tier 或裁决。
> 它不是确认性检验，无论结论是否「好看」都照实发布。

裁决是 `%s`（OFF 67/80 → PAM 64/80，gained 8 / lost 11）。
只读地把每个 gained / lost seed 按 **OFF 基线的状态**分类：

| OFF 基线状态 | gained | lost |
| --- | --- | --- |
| OFF 已满足项目判据 | %d | %d |
| OFF 已触发环境 is_success（边界） | %d | %d |
| OFF 进过 0.90 但没保持 5 步 | %d | %d |
| OFF 从未到达 0.90 | %d | %d |

**H-A（描述性）**：11 个 lost 中有 **%d 个（%.0f%%）本来 OFF 已经成功**，
即跨重规划记忆主要**破坏已能达成 5 步保持的轨迹**，而不是去救「从未到达 0.90」的失败；
描述性支持 = `%s`。这与「机制在低 reward 区门控开启、却把扰动均值带进后续高 reward 段」
的直觉一致，但**只是相关性读数，不是因果证据**。

**H-B（描述性）**：B1 `OFF %d → PAM %d（net %+d）`、
B2 `OFF %d → PAM %d（net %+d）`；OFF 基线更高的 B2 退化更重，描述性支持 = `%s`。
**只有两个池，这是描述，不是推断**，没有 p 值、没有合并、没有跨块显著性检验。

按结果分组看 PAM 记忆活动（`n_updates` 均值）：
gained `%s`、lost `%s`、both-ok `%s`、both-fail `%s`；
OFF 侧 `max_coverage` 均值分别是 `%s / %s / %s / %s`。

> 这一节**不上调任何数字、不回捞、不改 Tier**，也不构成新机制的立项依据；
> 它只把「PAM 为什么失败」定位成一句可被下一次实验证伪的话：
> **候选生成的跨步记忆会污染已经进入保持带的轨迹**。
> 原始读数：`06_pusht/v336_mechanism_attribution.json`。

""" % (v["verdict"],
       gc["OFF_PROJECT_SUCCESS"], lc["OFF_PROJECT_SUCCESS"],
       gc["OFF_ENV_SUCCESS_BOUNDARY"], lc["OFF_ENV_SUCCESS_BOUNDARY"],
       gc["OFF_REACHED_BUT_NO_HOLD"], lc["OFF_REACHED_BUT_NO_HOLD"],
       gc["OFF_NEVER_REACHED_090"], lc["OFF_NEVER_REACHED_090"],
       n_succ_loss, 100.0 * n_succ_loss / max(1, n_lost), h_a,
       pools["B1"]["off"], pools["B1"]["pam"], pools["B1"]["net"],
       pools["B2"]["off"], pools["B2"]["pam"], pools["B2"]["net"], h_b,
       activity["gained"]["mean_pam_updates"],
       activity["lost"]["mean_pam_updates"],
       activity["both_ok"]["mean_pam_updates"],
       activity["both_fail"]["mean_pam_updates"],
       activity["gained"]["mean_off_max_coverage"],
       activity["lost"]["mean_off_max_coverage"],
       activity["both_ok"]["mean_off_max_coverage"],
       activity["both_fail"]["mean_off_max_coverage"])


if __name__ == "__main__":
    raise SystemExit(main())
