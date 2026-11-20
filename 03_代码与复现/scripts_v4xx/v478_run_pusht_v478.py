"""v478 closed-loop demo axis: DEV screen -> frozen winner -> gated one-shot TEST.

Uses scripts_v454/eval_pusht_avtemp.py (same 6ch av-temporal arch, same success
predicate as v448/v455). All arms read from the frozen preregistration.
"""
import argparse
import json
import os
import subprocess

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PY = os.path.join(ROOT, ".venv/bin/python")
EVAL = os.path.join(ROOT, "scripts_v454/eval_pusht_avtemp.py")
RES = os.path.join(ROOT, "results/v478")


def run_eval(ckpt, tag, seeds, device, replan, workers=8):
    out = os.path.join(RES, "dev_%s.json" % tag)
    cmd = [PY, EVAL, "--ckpt", os.path.join(ROOT, ckpt), "--out", out,
           "--device", device, "--replan", str(replan),
           "--seeds", ",".join(str(s) for s in seeds),
           "--workers", str(workers)]
    print("RUN", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=ROOT)
    return json.load(open(out)), out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["dev", "test"], required=True)
    ap.add_argument("--device", default="cuda:0")
    args = ap.parse_args()

    prereg = json.load(open(os.path.join(RES, "v478_frozen_preregistration.json")))
    arms = {a["tag"]: a for a in prereg["arms"]}

    if args.phase == "dev":
        band = prereg["dev"]["seeds"]
        results = {}
        for tag, a in arms.items():
            r, out = run_eval(a["ckpt"], tag, band, args.device, prereg["fixed"]["replan_eval"])
            results[tag] = dict(tag=tag, n_ok=r["n_ok"], mean_max_cov=r["mean_max_cov"],
                                anchor=bool(a.get("anchor")), ckpt=a["ckpt"])
            print("DEV %s = %d/%d cov=%.4f %s" % (
                tag, r["n_ok"], r["n_total"], r["mean_max_cov"],
                "[ANCHOR]" if a.get("anchor") else ""), flush=True)
        cand = [k for k, v in results.items() if not v["anchor"]]
        anch = [v["n_ok"] for k, v in results.items() if v["anchor"]]
        max_anchor = max(anch) if anch else -1
        winner = max(cand, key=lambda k: (results[k]["n_ok"],
                                          results[k]["mean_max_cov"],
                                          -int(results[k]["tag"][-4:])))
        gate = bool(results[winner]["n_ok"] >= 31 and results[winner]["n_ok"] > max_anchor)
        decision = dict(dev_results=results, winner=winner,
                        winner_ckpt=results[winner]["ckpt"],
                        winner_n_ok=results[winner]["n_ok"],
                        max_anchor=max_anchor, gate_passed=gate,
                        selection_rule=prereg["dev"]["selection"],
                        blind_gate=prereg["dev"]["blind_gate"],
                        note="frozen from prereg; TEST not run yet")
        with open(os.path.join(RES, "v478_dev_winner.json"), "w") as f:
            json.dump(decision, f, indent=2, ensure_ascii=False)
        print("WINNER", winner, "n_ok", results[winner]["n_ok"],
              "max_anchor", max_anchor, "GATE", gate, flush=True)
        print("DEV_DONE -> results/v478/v478_dev_winner.json", flush=True)

    else:
        dec = json.load(open(os.path.join(RES, "v478_dev_winner.json")))
        if not dec.get("gate_passed"):
            raise SystemExit("GATE NOT PASSED - refusing to consume TEST. "
                             "Dev winner=%s max_anchor=%s" %
                             (dec.get("winner_n_ok"), dec.get("max_anchor")))
        band = prereg["test"]["seeds"]
        out = os.path.join(RES, "v478_blind_test.json")
        cmd = [PY, EVAL, "--ckpt", os.path.join(ROOT, dec["winner_ckpt"]),
               "--out", out, "--device", args.device,
               "--replan", str(prereg["fixed"]["replan_eval"]),
               "--seeds", ",".join(str(s) for s in band), "--workers", "8"]
        print("TEST RUN", " ".join(cmd), flush=True)
        subprocess.run(cmd, check=True, cwd=ROOT)
        r = json.load(open(out))
        n_ok = r["n_ok"]
        verdict = ("IMPROVEMENT_OBSERVED" if n_ok > 19 else
                   "NO_REGRESSION_TIE" if n_ok == 19 else "NEGATIVE")
        print("TEST_DONE n_ok=%d/%d verdict=%s" % (n_ok, r["n_total"], verdict), flush=True)


if __name__ == "__main__":
    main()
