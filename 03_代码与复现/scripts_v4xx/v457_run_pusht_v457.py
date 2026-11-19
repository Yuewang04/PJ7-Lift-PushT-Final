"""v457 PushT dual-camera+H2 12ch: DEV screen -> freeze winner -> one-shot TEST."""
import argparse
import json
import os
import subprocess

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PY = os.path.join(ROOT, ".venv/bin/python")
EVAL = os.path.join(ROOT, "scripts_v454/eval_pusht_wrist_temp.py")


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
    args = ap.parse_args()

    prereg = json.load(open(os.path.join(ROOT, "results/v457/v457_frozen_preregistration.json")))
    arms = {k: v for k, v in prereg["arms"].items() if k.startswith("CAMH2")}

    if args.phase == "dev":
        band = prereg["dev"]["band"]
        results = {}
        for name, spec in arms.items():
            ckpt = os.path.join(ROOT, spec["ckpt"])
            for rp in prereg["dev"]["replan_modes"]:
                out = os.path.join(ROOT, "results/v457/dev_%s_rp%d.json" % (name, rp))
                r = run_eval(ckpt, out, band, args.device, rp)
                results["%s/rp%d" % (name, rp)] = dict(
                    ckpt=spec["ckpt"], replan=rp, n_ok=r["n_ok"],
                    mean_max_cov=r["mean_max_cov"])
                print("DEV %s/rp%d = %d/%d cov=%.4f" % (
                    name, rp, r["n_ok"], r["n_total"], r["mean_max_cov"]), flush=True)
        order = [("%s/rp%d" % (k, rp)) for k in arms for rp in prereg["dev"]["replan_modes"]]
        winner = max(order, key=lambda key: (results[key]["n_ok"],
                                             results[key]["mean_max_cov"],
                                             -order.index(key)))
        decision = dict(dev_results=results, winner=winner,
                        winner_ckpt=results[winner]["ckpt"],
                        winner_replan=results[winner]["replan"],
                        selection_rule=prereg["dev"]["selection_rule"],
                        note="frozen from prereg; TEST not yet run")
        outp = os.path.join(ROOT, "results/v457/v457_dev_winner.json")
        with open(outp, "w") as f:
            json.dump(decision, f, indent=2, ensure_ascii=False)
        print("WINNER", winner, results[winner]["ckpt"], "n_ok", results[winner]["n_ok"])
        print("DEV_DONE ->", outp)

    else:
        dec = json.load(open(os.path.join(ROOT, "results/v457/v457_dev_winner.json")))
        ckpt = os.path.join(ROOT, dec["winner_ckpt"])
        rp = dec["winner_replan"]
        band = prereg["test"]["band"]
        out = os.path.join(ROOT, "results/v457/v457_blind_test.json")
        r = run_eval(ckpt, out, band, args.device, rp)
        n_ok = r["n_ok"]
        verdict = ("IMPROVEMENT_OBSERVED" if n_ok > 19 else
                   "NO_REGRESSION_TIE" if n_ok == 19 else "NEGATIVE")
        rec = dict(winner=dec["winner"], ckpt=dec["winner_ckpt"], replan=rp,
                   n_ok=n_ok, n_total=r["n_total"],
                   mean_max_cov=r["mean_max_cov"], verdict=verdict,
                   facade_action="integrate" if n_ok > 19 else "keep v448 19/20",
                   one_shot=True, test_untouched_before_selection=True,
                   capability_claim=False, rollouts=r["rows"])
        with open(os.path.join(ROOT, "results/v457/v457_final_verdict.json"), "w") as f:
            json.dump(rec, f, indent=2, ensure_ascii=False)
        print("TEST_DONE n_ok=%d/%d verdict=%s" % (n_ok, r["n_total"], verdict))


if __name__ == "__main__":
    main()
