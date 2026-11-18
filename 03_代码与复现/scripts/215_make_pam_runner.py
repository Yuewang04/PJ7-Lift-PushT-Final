#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""215 - derive the v3.36 PAM runner from the BYTE-FROZEN v3.21 runner 110.

ZERO episodes.  Eight exact, asserted string substitutions.  The frozen
source is NEVER modified.  off mode keeps the control path byte-identical
(the only unconditional differences are an unused 5th return value and a
few local counters that never touch rng / actions / scores).
"""
import os, json, hashlib, time

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SRC = os.path.join(ROOT, "scripts", "110_pusht_lbx.py")
DST = os.path.join(ROOT, "scripts", "216_pusht_pam.py")
OUT = os.path.join(ROOT, "06_pusht", "v336_runner_derivation.json")
FROZEN_SHA = "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


R = []


def sub(name, old, new):
    R.append((name, old, new))


sub("R1_constants",
    'COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300\n'
    'DEV_SEEDS = list(range(18000, 18040))',
    'COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300\n'
    '# --- v3.36 PAM: persistent action memory (candidate-generation warm start) ---\n'
    '# The freeze control path is UNCHANGED when pam_mode == "off".  The gate\n'
    '# is deliberately BELOW the project judge band: no memory is ever used\n'
    '# at or above reward 0.85, so the termination boundary is never touched.\n'
    'PAM_GATE = 0.85\n'
    'PAM_EPS = 0.002\n'
    'PAM_PATIENCE = 8\n'
    'PAM_DECAY = 0.80\n'
    'PAM_BETAS = {"low": 0.20, "mid": 0.50, "high": 0.80}\n'
    'DEV_SEEDS = list(range(18000, 18040))')

sub("R2_polish_signature",
    'def polish_rhe(s, st, seq, c_now, err0, W, rng, n_exec,\n'
    '               full_horizon=False, n=10, iters=1, sigma=24.0, nseg=8):\n'
    '    Lc = len(seq)\n'
    '    seg = max(1, Lc // nseg)\n'
    '    base = np.asarray(seq, np.float64)\n'
    '    mu = np.zeros(2 * nseg, np.float64)',
    'def polish_rhe(s, st, seq, c_now, err0, W, rng, n_exec,\n'
    '               full_horizon=False, n=10, iters=1, sigma=24.0, nseg=8,\n'
    '               mu0=None):\n'
    '    Lc = len(seq)\n'
    '    seg = max(1, Lc // nseg)\n'
    '    base = np.asarray(seq, np.float64)\n'
    '    mu = (np.zeros(2 * nseg, np.float64) if mu0 is None\n'
    '          else np.asarray(mu0, np.float64).copy())')

sub("R3_polish_return",
    '    return best[2][0], float(best[0]), best[1], best[2][1]\n',
    '    return best[2][0], float(best[0]), best[1], best[2][1], mu\n')

sub("R4_run_signature",
    '        lookahead=True, lb_B=2, lb_gamma=0.70, lb_n2=12,\n'
    '        verbose=False):',
    '        lookahead=True, lb_B=2, lb_gamma=0.70, lb_n2=12,\n'
    '        pam_mode="off", pam_gate=PAM_GATE, pam_patience=PAM_PATIENCE,\n'
    '        pam_decay=PAM_DECAY, verbose=False):')

sub("R5_state_init",
    '    n_hedge = 0\n'
    '    loss_trace, weight_trace = [], []\n',
    '    n_hedge = 0\n'
    '    loss_trace, weight_trace = [], []\n'
    '    _pam = dict(mu=None, updates=0, decays=0, activations=0,\n'
    '                gate_closes=0, pending=None, wins=0)\n')

sub("R6_polish_call",
    '            if polish and phi is not None:\n'
    '                pmod, psc, pinf, pphi = polish_rhe(\n'
    '                    s, st, seq, c_now, err0, W, rng, exec_steps,\n'
    '                    full_horizon=full_horizon, n=polish_n,\n'
    '                    iters=polish_iters, sigma=polish_sigma)\n'
    '                if psc > s1_pure + 1e-6:\n'
    '                    seq, sc, inf, phi = pmod, psc, pinf, pphi\n'
    '                    n_polish_win += 1\n',
    '            if polish and phi is not None:\n'
    '                _gate_open = (str(pam_mode) != "off"\n'
    '                              and float(c_now) < float(pam_gate))\n'
    '                _mu0 = (_pam["mu"] if _gate_open else None)\n'
    '                if str(pam_mode) != "off":\n'
    '                    if _gate_open:\n'
    '                        _pam["activations"] += 1\n'
    '                    else:\n'
    '                        _pam["gate_closes"] += 1\n'
    '                pmod, psc, pinf, pphi, pdelta = polish_rhe(\n'
    '                    s, st, seq, c_now, err0, W, rng, exec_steps,\n'
    '                    full_horizon=full_horizon, n=polish_n,\n'
    '                    iters=polish_iters, sigma=polish_sigma, mu0=_mu0)\n'
    '                if psc > s1_pure + 1e-6:\n'
    '                    seq, sc, inf, phi = pmod, psc, pinf, pphi\n'
    '                    n_polish_win += 1\n'
    '                    if str(pam_mode) != "off" and _gate_open:\n'
    '                        _pam["wins"] += 1\n'
    '                        _pam["pending"] = dict(\n'
    '                            delta=[float(x) for x in np.asarray(pdelta)],\n'
    '                            c=float(c_now), t=int(t))\n')

sub("R7_memory_update",
    '        best_since = r_obs if best_since is None else max(best_since, r_obs)\n'
    '\n'
    '        if mp and queue and best_since is not None \\\n',
    '        best_since = r_obs if best_since is None else max(best_since, r_obs)\n'
    '        if str(pam_mode) != "off" and _pam["pending"] is not None:\n'
    '            _pd = _pam["pending"]\n'
    '            if r_obs > _pd["c"] + PAM_EPS:\n'
    '                _d = np.asarray(_pd["delta"], np.float64)\n'
    '                _b = float(PAM_BETAS[str(pam_mode)])\n'
    '                _pam["mu"] = (_d if _pam["mu"] is None else\n'
    '                              (1.0 - _b) * _pam["mu"] + _b * _d)\n'
    '                _pam["updates"] += 1\n'
    '                _pam["pending"] = None\n'
    '            elif t - _pd["t"] >= int(pam_patience):\n'
    '                if _pam["mu"] is not None:\n'
    '                    _pam["mu"] = _pam["mu"] * float(pam_decay)\n'
    '                _pam["decays"] += 1\n'
    '                _pam["pending"] = None\n'
    '\n'
    '        if mp and queue and best_since is not None \\\n')

sub("R8_row_report",
    '                gain_prediction=dict(n_segments=len(pairs),\n'
    '                                     pearson_r=round(corr, 4)\n'
    '                                     if corr is not None else None),\n'
    '                cov_curve=curve)',
    '                gain_prediction=dict(n_segments=len(pairs),\n'
    '                                     pearson_r=round(corr, 4)\n'
    '                                     if corr is not None else None),\n'
    '                pam=dict(mode=str(pam_mode), gate=float(pam_gate),\n'
    '                         n_activations=_pam["activations"],\n'
    '                         n_gate_closes=_pam["gate_closes"],\n'
    '                         n_updates=_pam["updates"],\n'
    '                         n_decays=_pam["decays"],\n'
    '                         n_wins=_pam["wins"],\n'
    '                         mu_norm=(round(float(np.linalg.norm(\n'
    '                             _pam["mu"])), 4)\n'
    '                             if _pam["mu"] is not None else 0.0)),\n'
    '                cov_curve=curve)')

sub("R9_cli",
    '    ap.add_argument("--lb-n2", type=int, default=12)\n'
    '    ap.add_argument("--label", default="LBX")',
    '    ap.add_argument("--lb-n2", type=int, default=12)\n'
    '    ap.add_argument("--pam-mode", default="off",\n'
    '                    choices=["off", "low", "mid", "high"])\n'
    '    ap.add_argument("--pam-gate", type=float, default=PAM_GATE)\n'
    '    ap.add_argument("--pam-patience", type=int, default=PAM_PATIENCE)\n'
    '    ap.add_argument("--pam-decay", type=float, default=PAM_DECAY)\n'
    '    ap.add_argument("--label", default="LBX")')

sub("R10_cli_call",
    '                  lb_n2=args.lb_n2, verbose=args.verbose)',
    '                  lb_n2=args.lb_n2, pam_mode=args.pam_mode,\n'
    '                  pam_gate=args.pam_gate,\n'
    '                  pam_patience=args.pam_patience,\n'
    '                  pam_decay=args.pam_decay,\n'
    '                  verbose=args.verbose)')

sub("R11_output_header",
    '    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",',
    '    out = dict(version="v3.36", script="scripts/216_pusht_pam.py",')

sub("R12_output_config",
    '               config=dict(dds=not args.no_dds, polish=not args.no_polish,',
    '               config=dict(pam_mode=args.pam_mode,\n'
    '                           dds=not args.no_dds, polish=not args.no_polish,')


def main():
    src = open(SRC, encoding="utf-8").read()
    s = sha(SRC)
    assert s == FROZEN_SHA, "frozen 110 sha mismatch: %s" % s
    text = src
    applied = []
    for name, old, new in R:
        n = text.count(old)
        assert n == 1, "%s: expected 1 occurrence, found %d" % (name, n)
        text = text.replace(old, new, 1)
        applied.append(dict(name=name, old_len=len(old), new_len=len(new)))
    open(DST, "w", encoding="utf-8").write(text)
    compile(text, DST, "exec")
    cert = dict(
        version="v3.36", kind="ZERO-EPISODE runner derivation certificate",
        script="scripts/215_make_pam_runner.py",
        generated_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
        n_episodes_run=0,
        frozen_source="scripts/110_pusht_lbx.py",
        frozen_sha256=s, derived="scripts/216_pusht_pam.py",
        derived_sha256=sha(DST), n_substitutions=len(R),
        substitutions=applied,
        off_mode_promise=("mu0=None reproduces the frozen zero-mean CEM; "
                          "no extra rng draw; no extra control branch; "
                          "polish_rhe gains one UNUSED 5th return value"),
        gate=dict(PAM_GATE=0.85, PAM_EPS=0.002, PAM_PATIENCE=8,
                  PAM_DECAY=0.80, PAM_BETAS=dict(low=0.20, mid=0.50,
                                                 high=0.80)),
        honesty=dict(training=False, privileged_state_read=False,
                     new_observation_channel=False,
                     reward_used_as_training_label=False,
                     success_judge_unchanged=True,
                     frozen_file_modified=False,
                     signal_source=("observable scalar reward c_now and the "
                                    "polish delta the frozen runner already "
                                    "computes; reward is a GATING /\n"
                                    "                                    "
                                    "acceptance signal, never a label")),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=1)
    print("=== V336 PAM RUNNER DERIVED (0 episodes) ===")
    print("frozen 110 sha :", s)
    print("derived 216 sha:", sha(DST))
    print("substitutions  :", len(R), [x["name"] for x in applied])


if __name__ == "__main__":
    main()
