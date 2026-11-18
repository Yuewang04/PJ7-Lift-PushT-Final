#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.16 READ-ONLY stall / complementarity diagnosis.

ZERO environment steps are executed here.  This script only reads frozen
JSON artefacts produced by earlier runs and derives a diagnosis from them.
It never resets an environment, never steps a simulator and never re-scores
any historical result.

Purpose
-------
1. Quantify the "stall plateau" phenomenon: how much of a failed episode is
   spent with a literally unchanged reward curve, and whether the last part
   of the episode is dead.
2. Quantify per-seed complementarity between the v3.15 frozen deployable
   winner (UAP_ROTGAIN), the v3.15 privileged teacher (UAP_TEACHER) and the
   v3.16 ACE variants, on EXACTLY the same 16 DEV seeds.
3. Record which seeds ACE solves that UAP_ROTGAIN does not (genuine new
   coverage) and which seeds it loses (regressions), so the next mechanism
   can be designed against evidence rather than intuition.

Output: 06_pusht/v316_stall_diagnosis.json
"""
import json
import os
import hashlib
import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "06_pusht")


def jload(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def flat_stats(curve, tol=1e-4):
    """(longest_flat_run, tail_flat_run, n_changes, last_change_index)."""
    if not curve:
        return 0, 0, 0, -1
    best = cur = 1
    n_change = 0
    last_change = 0
    for i in range(1, len(curve)):
        if abs(curve[i] - curve[i - 1]) <= tol:
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 1
            n_change += 1
            last_change = i
    tail = 1
    for i in range(len(curve) - 1, 0, -1):
        if abs(curve[i] - curve[i - 1]) <= tol:
            tail += 1
        else:
            break
    return best, tail, n_change, last_change


def probe_rows(path):
    d = jload(path)
    return d, {int(r["seed"]): r for r in d.get("rows", [])}


def spec_rows(path):
    d = jload(path)
    out = {}
    for name, c in d["conditions"].items():
        out[name] = {int(r["seed"]): r for r in c.get("rows", [])}
    return d, out


def solved(rows, seeds):
    return sorted(s for s in seeds
                  if s in rows and bool(rows[s].get("success")))


def stall_table(rows, seeds, label):
    tab = []
    for s in seeds:
        r = rows.get(s)
        if r is None:
            continue
        cv = r.get("cov_curve") or []
        best, tail, nchg, last = flat_stats(cv)
        tab.append(dict(
            seed=s, success=bool(r.get("success")),
            max_reward=round(float(r.get("max_coverage", 0.0)), 4),
            steps=int(r.get("steps", 0)), n_plans=int(r.get("n_plans", 0)),
            n_escapes=int(r.get("n_escapes", 0)),
            n_parks=int(r.get("n_parks", 0)),
            curve_len=len(cv), longest_flat=best, tail_flat=tail,
            n_changes=nchg, last_change=last,
            tail_fraction=round(tail / max(1, len(cv)), 4),
            change_rate=round(nchg / max(1, len(cv)), 4),
        ))
    ok = [t for t in tab if t["success"]]
    bad = [t for t in tab if not t["success"]]

    def agg(xs, key):
        return round(sum(x[key] for x in xs) / len(xs), 4) if xs else None

    return dict(
        label=label, n=len(tab), n_success=len(ok), n_fail=len(bad),
        success_mean=dict(tail_fraction=agg(ok, "tail_fraction"),
                          change_rate=agg(ok, "change_rate"),
                          longest_flat=agg(ok, "longest_flat"),
                          n_changes=agg(ok, "n_changes")),
        fail_mean=dict(tail_fraction=agg(bad, "tail_fraction"),
                       change_rate=agg(bad, "change_rate"),
                       longest_flat=agg(bad, "longest_flat"),
                       n_changes=agg(bad, "n_changes")),
        fail_with_tail_flat_ge_50=sum(1 for t in bad if t["tail_flat"] >= 50),
        fail_with_tail_flat_ge_100=sum(1 for t in bad if t["tail_flat"] >= 100),
        rows=tab,
    )


def main():
    dev = jload(os.path.join(P, "v315_dev_formal.json"))
    spec, spec_by_cond = spec_rows(os.path.join(P, "v315_dev_formal.json"))
    gap = jload(os.path.join(P, "v316_gap_diagnosis.json"))

    ace_files = sorted(os.path.join(P, f)
                       for f in os.listdir(P)
                       if f.startswith("v316_probe_ace") and f.endswith(".json"))
    ace = {}
    for f in ace_files:
        d, rows = probe_rows(f)
        ace[d.get("label", os.path.basename(f))] = dict(
            file=os.path.basename(f), sha=sha(f), doc=d, rows=rows)

    # The 16-seed ACE probe pool, taken from the ACE_FULL artefact itself.
    ref = ace.get("ACE_FULL")
    if ref is None:
        raise SystemExit("ACE_FULL probe missing; nothing to diagnose")
    seeds = sorted(int(s) for s in ref["doc"]["dev_seeds"])
    if len(seeds) == 2:  # JSON may store [first, last] as a range decl
        pass
    # dev_seeds is a full list in practice; keep only seeds present in rows
    seeds = sorted(ref["rows"].keys())

    out = dict(
        version="v3.16",
        script="scripts/100_pusht_stall_diag.py",
        kind="READ-ONLY diagnosis; ZERO environment steps executed",
        generated_at=datetime.datetime.now().isoformat(timespec="seconds"),
        seeds=seeds,
        n_seeds=len(seeds),
        sources=dict(
            v315_dev=dict(file="v315_dev_formal.json",
                          sha=sha(os.path.join(P, "v315_dev_formal.json"))),
            gap=dict(file="v316_gap_diagnosis.json",
                     sha=sha(os.path.join(P, "v316_gap_diagnosis.json"))),
            ace=[dict(label=k, **{kk: v[kk] for kk in ("file", "sha")})
                 for k, v in ace.items()],
        ),
        honesty=dict(
            no_environment_steps=True,
            historical_results_not_modified=True,
            teacher_never_used_as_deployable=True,
            no_new_seed_consumed=True,
            note="Complementarity unions are DEV-pool diagnostics ONLY. "
                 "A union is not a deployable policy: no runtime selector "
                 "may look at an episode outcome before choosing a method.",
        ),
    )

    # ---- stall quantification -------------------------------------------
    out["stall"] = []
    out["stall"].append(stall_table(spec_by_cond["UAP_ROTGAIN"], seeds,
                                    "UAP_ROTGAIN (frozen v3.15 deployable)"))
    out["stall"].append(stall_table(spec_by_cond["UAP_TEACHER"], seeds,
                                    "UAP_TEACHER (privileged upper bound)"))
    for label, v in ace.items():
        out["stall"].append(stall_table(v["rows"], seeds, label))

    # ---- complementarity -------------------------------------------------
    cond_names = ["UAP_FULL", "UAP_NO_ROT", "UAP_NO_CP", "UAP_ROTGAIN",
                  "UAP_TEACHER", "OCVC_10_DRBH"]
    sol = {c: set(solved(spec_by_cond[c], seeds)) for c in cond_names
           if c in spec_by_cond}
    for label, v in ace.items():
        sol[label] = set(solved(v["rows"], seeds))

    comp = dict(per_condition={k: dict(n=len(v), seeds=sorted(v))
                               for k, v in sol.items()},
                pairs=[])
    keys = list(sol)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            comp["pairs"].append(dict(a=a, b=b,
                                     a_only=len(sol[a] - sol[b]),
                                     b_only=len(sol[b] - sol[a]),
                                     union=len(sol[a] | sol[b]),
                                     intersection=len(sol[a] & sol[b])))
    comp["all_deployable_union"] = sorted(
        set().union(*[sol[k] for k in keys if "TEACHER" not in k]))
    comp["all_deployable_union_n"] = len(comp["all_deployable_union"])
    comp["teacher_union_n"] = len(
        set().union(*[sol[k] for k in keys]))
    comp["teacher_n"] = len(sol.get("UAP_TEACHER", set()))
    comp["ace_solves_not_uap_rg"] = sorted(
        sol.get("ACE_FULL", set()) - sol.get("UAP_ROTGAIN", set()))
    comp["ace_loses_vs_uap_rg"] = sorted(
        sol.get("UAP_ROTGAIN", set()) - sol.get("ACE_FULL", set()))
    comp["notd_solves_not_uap_rg"] = sorted(
        sol.get("ACE_NOTD", set()) - sol.get("UAP_ROTGAIN", set()))
    out["complementarity"] = comp

    # ---- ACE component read-out -----------------------------------------
    out["ace_components"] = []
    for label, v in ace.items():
        d = v["doc"]
        rows = v["rows"]
        accs = [r.get("diagnosis", {}).get("pi_branch_accuracy")
                for r in rows.values()
                if isinstance(r.get("diagnosis"), dict)]
        accs = [a for a in accs if isinstance(a, (int, float))]
        switches = [r.get("n_flip_switches", 0) for r in rows.values()]
        out["ace_components"].append(dict(
            label=label, n=d.get("n"), n_success=d.get("n_success"),
            success_rate=d.get("success_rate"),
            mean_max_reward=d.get("mean_max_reward"),
            mean_pi_branch_accuracy=d.get("mean_pi_branch_accuracy"),
            pi_acc_per_seed=round(sum(accs) / len(accs), 4) if accs else None,
            mean_flip_switches=round(sum(switches) / len(switches), 4)
            if switches else None,
            config=d.get("config"),
        ))

    # ---- gap cross-reference --------------------------------------------
    gap_seeds = set(int(s) for s in gap["teacher_only_gap_seeds"])
    out["gap_crossref"] = dict(
        teacher_only_gap_in_probe=sorted(gap_seeds & set(seeds)),
        ace_full_solves_gap=sorted(sol.get("ACE_FULL", set()) & gap_seeds),
        notd_solves_gap=sorted(sol.get("ACE_NOTD", set()) & gap_seeds),
        uap_rg_solves_gap=sorted(sol.get("UAP_ROTGAIN", set()) & gap_seeds),
    )

    path = os.path.join(P, "v316_stall_diagnosis.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("wrote", path)

    # ---- console summary -------------------------------------------------
    for st in out["stall"]:
        print("[stall] %-42s succ=%2d/%2d  fail_tail_frac=%s  "
              "fail_chg_rate=%s  tail>=100:%d"
              % (st["label"], st["n_success"], st["n"],
                 st["fail_mean"]["tail_fraction"],
                 st["fail_mean"]["change_rate"],
                 st["fail_with_tail_flat_ge_100"]))
    print("--- complementarity on %d DEV seeds ---" % len(seeds))
    for k, v in comp["per_condition"].items():
        print("  %-24s %2d  %s" % (k, v["n"], v["seeds"]))
    print("  ALL DEPLOYABLE UNION", comp["all_deployable_union_n"],
          comp["all_deployable_union"])
    print("  TEACHER", comp["teacher_n"],
          "ALL+TEACHER UNION", comp["teacher_union_n"])
    print("  ACE_FULL solves not UAP_RG", comp["ace_solves_not_uap_rg"])
    print("  ACE_FULL loses vs UAP_RG", comp["ace_loses_vs_uap_rg"])
    print("  gap seeds in probe", out["gap_crossref"]["teacher_only_gap_in_probe"])
    for a in out["ace_components"]:
        print("[ace] %-12s %s/%s mmr=%s pi=%s flips=%s"
              % (a["label"], a["n_success"], a["n"], a["mean_max_reward"],
                 a["mean_pi_branch_accuracy"], a["mean_flip_switches"]))


if __name__ == "__main__":
    main()
