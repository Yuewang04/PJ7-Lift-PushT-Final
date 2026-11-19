"""v454 Lift dual-camera FROZEN preregistration.

Single DOF = adding wrist-camera as a 6th input channel (agentview 3ch + wrist 3ch).
Everything else frozen to the v450 cal3 authoritative regimen. This file must be
created (and its SHA recorded) BEFORE any arm training or any DEV/TEST result.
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

    dev_band = list(range(9180, 9212))       # 32 fresh seeds; disjoint from v449/v450 DEV and TEST
    test_band = list(range(9000, 9020))      # project-fixed TEST; run ONCE only after winner selected

    prereg = {
        "round": "v454",
        "kind": "LIFT DUAL-CAMERA (agentview + robot0_eye_in_hand) FROZEN PREREGISTRATION",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "single_dof": "image input = agentview(3ch) + wrist(3ch) concatenated = 6ch; all trainer/evaluator constants frozen to v450 cal3",
        "hypothesis": ("Lift residual failures 9003/9010 are 'grasp-empty': end-effector reaches cube "
                       "(final_grasp_dist 0.0098/0.0113) but gripper never closes (gw stuck ~0.058). "
                       "A wrist camera gives a close-range view of cube-vs-fingers, supplying the "
                       "closure-timing signal that the 84x84 agentview lacks."),
        "invariants": {
            "demo_pool_replay": "wrist frames backfilled by deterministic replay; agentview verified bit-identical (max diff 0) for all 60 demos",
            "no_object_state_at_infer": "inference reads only 16-dim proprioception + cal3 visual-goal feature; wrist is RGB only",
            "test_untouched": "TEST 9000-9019 not run, not inspected, not used for any selection",
            "capability_claim": False,
        },
        "fixed": {
            "n_demos": 50, "steps": 4000, "batch": 32, "lr": 3e-4,
            "kl_weight": 1e-2, "chunk_len": 32, "state": "state_cal3 (16+3)",
            "cam_size": 84, "img_channels": 6, "gripper_action": "unchanged 7-dim OSC delta",
            "seed_modes": [1],
            "success_rule": {"lift_margin": 0.10, "hold_steps": 10, "max_steps": 250},
        },
        "arms": {
            "CAM_s1111": {"seed": 1111, "ckpt": "results/v454/lift_cam_s1111.pt", "role": "dual-camera primary"},
            "CAM_s2222": {"seed": 2222, "ckpt": "results/v454/lift_cam_s2222.pt", "role": "dual-camera seed replicate"},
            "CAM_s3333": {"seed": 3333, "ckpt": "results/v454/lift_cam_s3333.pt", "role": "dual-camera seed replicate"},
            "ANCHOR_v450": {"ckpt": "03_act/act_v450_cal3_n50_seed1111_s4000.pt", "role": "published 18/20 checkpoint, reused unchanged; 3ch single-camera (different harness, reference only)"},
        },
        "dev": {
            "band": dev_band, "n_episodes": len(dev_band),
            "replan_modes": [1, 32],
            "selection_rule": "max n_ok; tie -> max mean_max_lift; tie -> lower arm order; only dual-camera arms eligible to win",
            "use": "descriptive screen only; ANCHOR shown but not eligible (different input harness)",
            "note": "fresh band, disjoint from v449 9100-9131, v450 9140-9171 and TEST 9000-9019",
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

    out = os.path.join(ROOT, "results/v454/v454_frozen_preregistration.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(prereg, f, indent=2, ensure_ascii=False)
    with open(out + ".sha", "w") as f:
        f.write(sha(out))
    print("FROZEN", out)
    print("PREREG_SHA", sha(out))
    print(json.dumps({k: v[:12] for k, v in hashes.items()}, indent=2))


if __name__ == "__main__":
    main()
