"""v458 cross-checkpoint ensemble: DEV screen -> freeze winner -> one-shot TEST."""
import argparse
import json
import os
import subprocess

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PY = os.path.join(ROOT, ".venv/bin/python")
EVAL = os.path.join(ROOT, "scripts_v454/eval_pusht_ensemble.py")
CK448 = "final_submission/03_代码与复现/single_env_rebuild/act_pusht_v448_temp2_48k_h2.pt"
CK455 = "results/v455/pusht_cam_s2222.pt"


def run_eval(alpha, out, seeds, device, replan, workers=8):
    cmd = [PY, EVAL,
           "--ckpt448", os.path.join(ROOT, CK448),
           "--ckpt455", os.path.join(ROOT, CK455),
           "--alpha", "%.4f" % alpha, "--out", out,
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

    prereg = json.load(open(os.path.join(ROOT, "results/v458/v458_frozen_preregistration.json")))
    alpha_of = {k: v["alpha"] for k, v in prereg["arms"].items()}

    if args.phase == "dev":
        band = prereg["dev"]["band"]
        results = {}
        for name, alpha in alpha_of.items():
            for rp in prereg["dev"]["replan_modes"]:
                out = os.path.join(ROOT, "results/v458/dev_%s_rp%d.json" % (name, rp))
                r = run_eval(alpha, out, band, args.device, rp)
                results["%s/rp%d" % (name, rp)] = dict(
                    name=name, alpha=alpha, replan=rp,
                    n_ok=r["n_ok"], mean_max_cov=r["mean_max_cov"])
                print("DEV %s/rp%d alpha=%.2f = %d/%d cov=%.4f" % (
                    name, rp, alpha, r["n_ok"], r["n_total"], r["mean_max_cov"]), flush=True)
        eligible = [("ENS_a%03d" % round(a * 100)) + "/rp%d" % rp
                    for a in prereg["dev"]["alphas_for_selection"]
                    for rp in prereg["dev"]["replan_modes"]]
        eligible = [k for k in eligible if k in results]
        winner = max(eligible, key=lambda key: (results[key]["n_ok"],
                                                results[key]["mean_max_cov"],
                                                -results[key]["alpha"],
                                                -results[key]["replan"]))
        decision = dict(dev_results=results, winner=winner,
                        winner_alpha=results[winner]["alpha"],
                        winner_replan=results[winner]["replan"],
                        ckpt448=CK448, ckpt455=CK455,
                        selection_rule=prereg["dev"]["selection_rule"],
                        note="frozen from prereg; TEST not yet run")
        outp = os.path.join(ROOT, "results/v458/v458_dev_winner.json")
        with open(outp, "w") as f:
            json.dump(decision, f, indent=2, ensure_ascii=False)
        print("WINNER", winner, "alpha", decision["winner_alpha"],
              "replan", decision["winner_replan"], "n_ok", results[winner]["n_ok"])
        print("DEV_DONE ->", outp)

    else:
        dec = json.load(open(os.path.join(ROOT, "results/v458/v458_dev_winner.json")))
        band = prereg["test"]["band"]
        out = os.path.join(ROOT, "results/v458/v458_blind_test.json")
        r = run_eval(dec["winner_alpha"], out, band, args.device, dec["winner_replan"])
        n_ok = r["n_ok"]
        verdict = ("IMPROVEMENT_OBSERVED" if n_ok > 19 else
                   "NO_REGRESSION_TIE" if n_ok == 19 else "NEGATIVE")
        rec = dict(winner=dec["winner"], alpha=dec["winner_alpha"],
                   replan=dec["winner_replan"], n_ok=n_ok, n_total=r["n_total"],
                   mean_max_cov=r["mean_max_cov"], verdict=verdict,
                   facade_action="integrate" if n_ok > 19 else "keep v448 19/20",
                   one_shot=True, test_untouched_before_selection=True,
                   capability_claim=False, rollouts=r["rows"])
        with open(os.path.join(ROOT, "results/v458/v458_final_verdict.json"), "w") as f:
            json.dump(rec, f, indent=2, ensure_ascii=False)
        print("TEST_DONE n_ok=%d/%d verdict=%s" % (n_ok, r["n_total"], verdict))


if __name__ == "__main__":
    main()
