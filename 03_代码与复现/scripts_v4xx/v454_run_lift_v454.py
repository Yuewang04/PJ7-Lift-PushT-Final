"""v454 Lift dual-camera: DEV screen -> freeze winner -> one-shot TEST.

Run DEV on all dual-camera arms over the frozen DEV band (replan {1,32}),
apply the frozen selection rule, write the frozen winner, then run TEST ONCE.
This script does the selection deterministically from the prereg rule, no hand tuning.
"""
import argparse
import json
import os
import subprocess
import sys

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PY = os.path.join(ROOT, ".venv/bin/python")
EVAL = os.path.join(ROOT, "scripts_v454/eval_lift_wrist.py")


def run_eval(ckpt, out, seeds, device, replan, workers=8):
    cmd = [PY, EVAL, "--ckpt", ckpt, "--out", out,
           "--device", device, "--replan", str(replan),
           "--seeds", ",".join(str(s) for s in seeds),
           "--workers", str(workers)]
    print("RUN", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=ROOT)
    return json.load(open(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["dev", "test"], required=True)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--winner", default="", help="for test phase: the frozen winner ckpt")
    args = ap.parse_args()

    prereg = json.load(open(os.path.join(ROOT, "results/v454/v454_frozen_preregistration.json")))
    arms = {k: v for k, v in prereg["arms"].items() if k.startswith("CAM_")}

    if args.phase == "dev":
        band = prereg["dev"]["band"]
        results = {}
        for name, spec in arms.items():
            ckpt = os.path.join(ROOT, spec["ckpt"])
            for rp in prereg["dev"]["replan_modes"]:
                out = os.path.join(ROOT, "results/v454/dev_%s_rp%d.json" % (name, rp))
                r = run_eval(ckpt, out, band, args.device, rp)
                s = r["summaries"]
                results["%s/rp%d" % (name, rp)] = dict(
                    ckpt=spec["ckpt"], replan=rp, n_ok=s["n_success"],
                    mean_max_lift=s["mean_max_lift"],
                    failure_counts=s["failure_counts"])
                print("DEV %s/rp%d = %d/%d lift=%.4f" % (
                    name, rp, s["n_success"], s["n_episodes"], s["mean_max_lift"]), flush=True)
        # frozen selection rule: max n_ok; tie max mean_max_lift; tie lower arm order
        order = [("%s/rp%d" % (k, rp)) for k in arms for rp in prereg["dev"]["replan_modes"]]
        winner = max(order, key=lambda key: (results[key]["n_ok"],
                                             results[key]["mean_max_lift"],
                                             -order.index(key)))
        decision = dict(dev_results=results, winner=winner,
                        winner_ckpt=results[winner]["ckpt"],
                        winner_replan=results[winner]["replan"],
                        selection_rule=prereg["dev"]["selection_rule"],
                        note="frozen from prereg; TEST not yet run")
        outp = os.path.join(ROOT, "results/v454/v454_dev_winner.json")
        with open(outp, "w") as f:
            json.dump(decision, f, indent=2, ensure_ascii=False)
        print("WINNER", winner, results[winner]["ckpt"], "n_ok", results[winner]["n_ok"])
        print("DEV_DONE ->", outp)

    else:  # test
        dec = json.load(open(os.path.join(ROOT, "results/v454/v454_dev_winner.json")))
        ckpt = os.path.join(ROOT, dec["winner_ckpt"])
        rp = dec["winner_replan"]
        band = prereg["test"]["band"]
        out = os.path.join(ROOT, "results/v454/v454_blind_test.json")
        r = run_eval(ckpt, out, band, args.device, rp)
        s = r["summaries"]
        n_ok = s["n_success"]
        verdict = ("IMPROVEMENT_OBSERVED" if n_ok > 18 else
                   "NO_REGRESSION_TIE" if n_ok == 18 else "NEGATIVE")
        rec = dict(winner=dec["winner"], ckpt=dec["winner_ckpt"], replan=rp,
                   n_ok=n_ok, n_total=s["n_episodes"], success_rate=s["success_rate"],
                   failure_counts=s["failure_counts"], verdict=verdict,
                   facade_action="integrate" if n_ok > 18 else "keep v450 18/20",
                   one_shot=True, test_untouched_before_selection=True,
                   capability_claim=False, rollouts=r["rollouts"])
        with open(os.path.join(ROOT, "results/v454/v454_final_verdict.json"), "w") as f:
            json.dump(rec, f, indent=2, ensure_ascii=False)
        print("TEST_DONE n_ok=%d/%d verdict=%s" % (n_ok, s["n_episodes"], verdict))


if __name__ == "__main__":
    main()
