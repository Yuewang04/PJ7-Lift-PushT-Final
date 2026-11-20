"""v458 PushT cross-checkpoint action ensemble FROZEN preregistration.

No retraining. Two authoritative checkpoints with complementary failure sets:
v448 (temporal agentview H=2) fixed seed 10017, published 19/20 (fails 10005);
v455 (dual-camera 6ch) fixed 10005 but seesaw to 18/20 (fails 10004, 10011).
Inference-time blending of their normalized action chunks is a new axis.
"""
import hashlib
import json
import os
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"

FILES = {
    "ensemble_eval": "scripts_v454/eval_pusht_ensemble.py",
    "act_model": "scripts/act_model.py",
    "common": "scripts/common.py",
    "common_single": "single_env_rebuild/common_single.py",
    "pusht_single_env": "single_env_rebuild/pusht_single_env.py",
    "ckpt_v448": "final_submission/03_代码与复现/single_env_rebuild/act_pusht_v448_temp2_48k_h2.pt",
    "ckpt_v455": "results/v455/pusht_cam_s2222.pt",
}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    hashes = {}
    for k, rel in FILES.items():
        p = os.path.join(ROOT, rel)
        assert os.path.exists(p), "missing " + p
        hashes[rel] = sha(p)

    dev_band = list(range(59600096, 59600128))   # fresh; disjoint from v453p/v455/v457 DEV and TEST
    test_band = list(range(10000, 10020))

    prereg = {
        "round": "v458",
        "kind": "PUSHT CROSS-CHECKPOINT ACTION ENSEMBLE FROZEN PREREGISTRATION",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "single_dof": ("inference action blend alpha * v448(normalized chunk) + "
                       "(1-alpha) * v455(normalized chunk); no retraining, no new data"),
        "composition_rationale": ("v448 published 19/20, fails only 10005; v455 dual-camera 18/20, "
                                  "fixes 10005 but breaks 10004/10011. Their successful seeds are "
                                  "complementary; action-level blending may keep both fixes."),
        "feasibility": {
            "norm_identical": "state/action mean and std byte-identical between v448 and v455 (max diff 0)",
            "input": "one env with both cameras; v448 consumes agentview H=2, v455 consumes agentview+wrist current frame",
            "replan": "both models replan at the same cadence; chunk index t % replan",
        },
        "fixed": {
            "success_rule": {"cov": 0.85, "dist": 0.025, "ang": 0.25, "hold": 10},
            "max_steps": 250, "cam_size": 84, "workers": 8,
            "ckpt448": FILES["ckpt_v448"], "ckpt455": FILES["ckpt_v455"],
        },
        "arms": {
            "ENS_a025": {"alpha": 0.25, "role": "ensemble candidate"},
            "ENS_a050": {"alpha": 0.50, "role": "ensemble candidate"},
            "ENS_a075": {"alpha": 0.75, "role": "ensemble candidate"},
            "ANCHOR_v455": {"alpha": 0.00, "role": "descriptive anchor only (pure v455)"},
            "ANCHOR_v448": {"alpha": 1.00, "role": "descriptive anchor only (pure v448)"},
        },
        "dev": {
            "band": dev_band, "n_episodes": len(dev_band),
            "alphas_for_selection": [0.25, 0.50, 0.75],
            "replan_modes": [1, 32],
            "selection_rule": ("only ENS_* arms eligible; max n_ok, tie -> max mean_max_cov, "
                               "tie -> lower alpha, tie -> lower replan"),
            "use": "descriptive screen only; anchors cannot win",
            "note": "fresh band, disjoint from v453p(..31), v455(32..63), v457(64..95) and TEST",
        },
        "test": {
            "band": test_band, "one_shot": True,
            "run_condition": "only after a single alpha/replan winner is frozen from DEV",
            "threshold": {"improvement": "n_ok > 19", "tie": "n_ok == 19 (keep published)",
                          "negative": "n_ok < 19"},
        },
        "decision": {
            "integrate": "only if TEST n_ok > 19 and independent verify all_pass; append-only",
            "else": "honest negative; published facade stays PushT 19/20 (v448)",
            "boundary": ("n=20 fixed test set; Wilson CI wide; observed-on-this-set only; "
                         "capability_claim=False; no test-set tuning; no best-of-N; no retrain after TEST"),
        },
        "source_sha256": hashes,
    }

    out = os.path.join(ROOT, "results/v458/v458_frozen_preregistration.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(prereg, f, indent=2, ensure_ascii=False)
    with open(out + ".sha", "w") as f:
        f.write(sha(out))
    print("FROZEN", out)
    print("PREREG_SHA", sha(out))


if __name__ == "__main__":
    main()
