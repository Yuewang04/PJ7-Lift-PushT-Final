"""v456 Lift dual-camera + LONG TRAINING FROZEN preregistration.

v454 diagnosis: 6ch dual-camera at 4000 steps degenerated (model ignored image,
DEV 0-1/32), while v450 3ch at the same 4000 steps converged. Hypothesis: the
6ch random-init backbone simply needs more optimizer steps to converge.

Single DOF = training steps 4000 -> 16000 (4x). Camera setup (6ch), demos, state,
all other constants frozen to v454. Must be frozen BEFORE any training/result.
"""
import hashlib
import json
import os
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"

FILES = {
    "train_lift_wrist.py": "scripts_v454/train_lift_wrist.py",
    "eval_lift_wrist.py": "scripts_v454/eval_lift_wrist.py",
    "act_model.py": "scripts/act_model.py",
    "v450_cal2.py": "scripts/v450_cal2.py",
    "common.py": "scripts/common.py",
    "backfill_script": "_backfill_lift_wrist.py",
    "demo_pool": "02_demos/lift_demos_cal3_wrist.hdf5",
    "ref_ckpt_v450": "03_act/act_v450_cal3_n50_seed1111_s4000.pt",
    "v454_prereg": "results/v454/v454_frozen_preregistration.json",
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

    dev_band = list(range(9220, 9252))       # 32 fresh seeds; disjoint from v449/v450/v454 DEV and TEST
    test_band = list(range(9000, 9020))      # project-fixed TEST; run ONCE only after winner selected

    prereg = {
        "round": "v456",
        "kind": "LIFT DUAL-CAMERA + LONG TRAINING FROZEN PREREGISTRATION",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "single_dof": "training steps 4000 -> 16000 (4x); camera setup (6ch agentview+wrist), demos, state and all other constants frozen to v454",
        "diagnosis_from_v454": ("v454 6ch dual-camera at 4000 steps degenerated: loss converged (0.046) "
                                "but model ignored image (grip -0.06 vs label -1), DEV 0-1/32. v450 3ch "
                                "at same 4000 steps converged fine. Root cause: 6ch random-init backbone "
                                "needs more optimizer steps."),
        "hypothesis": ("With 4x training steps (16000), the 6ch dual-camera backbone converges to a usable "
                       "grasp-closure policy, fixing residual grasp-empty seeds 9003/9010."),
        "invariants": {
            "demo_pool_replay": "same backfilled pool as v454; agentview bit-identical (max diff 0)",
            "no_object_state_at_infer": "inference reads only 16-dim proprioception + cal3 visual-goal feature; wrist is RGB only",
            "test_untouched": "TEST 9000-9019 not run, not inspected, not used for any selection",
            "capability_claim": False,
        },
        "fixed": {
            "n_demos": 50, "steps": 16000, "batch": 32, "lr": 3e-4,
            "kl_weight": 1e-2, "chunk_len": 32, "state": "state_cal3 (16+3)",
            "cam_size": 84, "img_channels": 6, "gripper_action": "unchanged 7-dim OSC delta",
            "seed_modes": [1],
            "success_rule": {"lift_margin": 0.10, "hold_steps": 10, "max_steps": 250},
        },
        "arms": {
            "CAM16K_s1111": {"seed": 1111, "ckpt": "results/v456/lift_cam16k_s1111.pt", "role": "dual-camera 16k primary"},
            "CAM16K_s2222": {"seed": 2222, "ckpt": "results/v456/lift_cam16k_s2222.pt", "role": "dual-camera 16k seed replicate"},
            "CAM16K_s3333": {"seed": 3333, "ckpt": "results/v456/lift_cam16k_s3333.pt", "role": "dual-camera 16k seed replicate"},
            "ANCHOR_v450": {"ckpt": "03_act/act_v450_cal3_n50_seed1111_s4000.pt", "role": "published 18/20 checkpoint (3ch), reference only"},
        },
        "dev": {
            "band": dev_band, "n_episodes": len(dev_band),
            "replan_modes": [1, 32],
            "selection_rule": "max n_ok; tie -> max mean_max_lift; tie -> lower arm order; only CAM16K arms eligible",
            "use": "descriptive screen only",
            "note": "fresh band, disjoint from v449 9100-9131, v450 9140-9171, v454 9180-9211 and TEST 9000-9019",
        },
        "test": {
            "band": test_band, "one_shot": True,
            "run_condition": "only after a single winner is frozen from DEV",
            "threshold": {"improvement": "n_ok > 18", "tie": "n_ok == 18 (no regression, keep published)",
                          "negative": "n_ok < 18"},
        },
        "decision": {
            "integrate": "only if TEST n_ok > 18 and independent verify all_pass; append-only",
            "else": "honest negative; published facade stays Lift 18/20 (v450)",
            "boundary": "n=20 fixed test set, Wilson CI wide; observed-on-this-set only; no test-set tuning; no best-of-N; no retrain after TEST",
        },
        "source_sha256": hashes,
    }

    out = os.path.join(ROOT, "results/v456/v456_frozen_preregistration.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(prereg, f, indent=2, ensure_ascii=False)
    with open(out + ".sha", "w") as f:
        f.write(sha(out))
    print("FROZEN", out)
    print("PREREG_SHA", sha(out))


if __name__ == "__main__":
    main()
