"""v459 ensemble fine-alpha grid: DEV screen -> gate -> one-shot TEST (only if gate passes)."""
import argparse
import json
import os
import subprocess

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PY = os.path.join(ROOT, ".venv/bin/python")
EVAL = os.path.join(ROOT, "scripts_v454/eval_pusht_ensemble.py")
CK448 = "final_submission/03_代码与复现/single_env_rebuild/act_pusht_v448_temp2_48k_h2.pt"
CK455 = "results/v455/pusht_cam_s2222.pt"


def run_eval(alpha, out, seeds, device, workers=8):
    cmd = [PY, EVAL,
           "--ckpt448", os.path.join(ROOT, CK448),
           "--ckpt455", os.path.join(ROOT, CK455),
           "--alpha", "%.4f" % alpha, "--out", out,
           "--device", device, "--replan", "1",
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

    prereg = json.load(open(os.path.join(ROOT, "results/v459/v459_frozen_preregistration.json")))
    alpha_of = {k: v["alpha"] for k, v in prereg["arms"].items()}
    outdir = os.path.join(ROOT, "results/v459")

    if args.phase == "dev":
        band = prereg["dev"]["band"]
        results = {}
        for name in sorted(alpha_of, key=lambda k: alpha_of[k]):
            out = os.path.join(outdir, "dev_%s.json" % name)
            r = run_eval(alpha_of[name], out, band, args.device)
            results[name] = dict(name=name, alpha=alpha_of[name],
                                 n_ok=r["n_ok"], n_total=r["n_total"],
                                 mean_max_cov=r["mean_max_cov"])
            print("DEV %s alpha=%.2f = %d/%d cov=%.4f" % (
                name, alpha_of[name], r["n_ok"], r["n_total"], r["mean_max_cov"]), flush=True)

        ens = {k: v for k, v in results.items() if k.startswith("ENS_")}
        anchors = {k: v for k, v in results.items() if k.startswith("ANCHOR_")}
        winner = max(sorted(ens), key=lambda k: (ens[k]["n_ok"], ens[k]["mean_max_cov"],
                                                 -abs(ens[k]["alpha"] - 0.75)))
        gate = (ens[winner]["n_ok"] >= 31 and
                all(ens[winner]["n_ok"] > a["n_ok"] for a in anchors.values()))
        decision = dict(dev_results=results, winner=winner,
                        winner_alpha=ens[winner]["alpha"],
                        gate=dict(winner_n_ok=ens[winner]["n_ok"],
                                  anchor_n_ok={k: v["n_ok"] for k, v in anchors.items()},
                                  passed=gate),
                        ckpt448=CK448, ckpt455=CK455,
                        selection_rule=prereg["dev"]["selection_rule"],
                        test_gate=prereg["dev"]["test_gate"],
                        note="frozen from prereg; TEST only if gate passed")
        with open(os.path.join(outdir, "v459_dev_winner.json"), "w") as f:
            json.dump(decision, f, indent=2, ensure_ascii=False)
        print("WINNER %s alpha=%.2f n_ok=%d GATE=%s" % (
            winner, ens[winner]["alpha"], ens[winner]["n_ok"],
            "PASS" if gate else "FAIL"), flush=True)
        if gate:
            print("DEV_DONE gate=PASS -> run --phase test", flush=True)
        else:
            print("DEV_DONE gate=FAIL -> axis round 2 closes, zero TEST consumption", flush=True)
        return

    # test phase
    dev = json.load(open(os.path.join(outdir, "v459_dev_winner.json")))
    if not dev["gate"]["passed"]:
        raise SystemExit("GATE NOT PASSED: TEST forbidden by prereg")
    band = prereg["test"]["band"]
    r = run_eval(dev["winner_alpha"], os.path.join(outdir, "v459_blind_test.json"),
                 band, args.device)
    n_ok = r["n_ok"]
    verdict = "IMPROVEMENT_OBSERVED" if n_ok > 19 else "NO_REGRESSION_TIE" if n_ok == 19 else "NEGATIVE"
    print("TEST_DONE n_ok=%d/%d verdict=%s" % (n_ok, r["n_total"], verdict), flush=True)


if __name__ == "__main__":
    main()
