"""v459 PushT ensemble fine-alpha grid FROZEN preregistration (round 2 of ensemble axis).

v458 closed NO_REGRESSION_TIE (19/20): fixed both 10005 (v448-only failure) and
10011 (v455-only failure); sole failure 10004 missed cov threshold by 0.001
(max_cov 0.8490 vs 0.85). Motivates a finer alpha grid around 0.75, gated TEST.
"""
import hashlib
import json
import os
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"

FILES = {
    "ensemble_eval": "scripts_v454/eval_pusht_ensemble.py",
    "runner": "scripts_v454/run_pusht_v459.py",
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

    dev_band = list(range(59600128, 59600160))   # fresh; disjoint from v453p/v455/v457/v458 DEV and TEST
    test_band = list(range(10000, 10020))

    prereg = {
        "round": "v459",
        "kind": "PUSHT ENSEMBLE FINE-ALPHA GRID FROZEN PREREGISTRATION (AXIS ROUND 2)",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "single_dof": ("same v448+v455 inference blend as v458; only the alpha grid is "
                       "refined around the v458 winner 0.75, replan fixed at 1"),
        "motivation": ("v458 winner ENS_a075/rp1 hit 19/20 TIE: fixed 10005 and 10011, sole "
                       "failure 10004 max_cov 0.8490 vs threshold 0.85 (margin 0.001). A "
                       "slightly different blend weight may cross the margin."),
        "fixed": {
            "success_rule": {"cov": 0.85, "dist": 0.025, "ang": 0.25, "hold": 10},
            "max_steps": 250, "cam_size": 84, "workers": 8, "replan": 1,
            "ckpt448": FILES["ckpt_v448"], "ckpt455": FILES["ckpt_v455"],
        },
        "arms": {
            "ENS_a060": {"alpha": 0.60, "role": "ensemble candidate"},
            "ENS_a065": {"alpha": 0.65, "role": "ensemble candidate"},
            "ENS_a070": {"alpha": 0.70, "role": "ensemble candidate"},
            "ENS_a080": {"alpha": 0.80, "role": "ensemble candidate"},
            "ENS_a085": {"alpha": 0.85, "role": "ensemble candidate"},
            "ENS_a090": {"alpha": 0.90, "role": "ensemble candidate"},
            "ANCHOR_v455": {"alpha": 0.00, "role": "descriptive anchor only"},
            "ANCHOR_v448": {"alpha": 1.00, "role": "descriptive anchor only"},
        },
        "dev": {
            "band": dev_band, "n_episodes": len(dev_band),
            "selection_rule": ("only ENS_* arms eligible; max n_ok, tie -> max mean_max_cov, "
                               "tie -> alpha closest to 0.75"),
            "test_gate": ("TEST is run ONLY IF winner n_ok >= 31/32 AND winner n_ok strictly "
                          "greater than BOTH anchors on this band; otherwise axis round 2 "
                          "closes as honest negative with zero TEST consumption"),
            "note": "fresh band, disjoint from v453p(..31) v455(32..63) v457(64..95) v458(96..127) and TEST",
        },
        "test": {
            "band": test_band, "one_shot": True,
            "threshold": {"improvement": "n_ok > 19 (i.e. 20/20)",
                          "tie_or_negative": "facade keeps 19/20 (v448)"},
        },
        "decision": {
            "integrate": "only if TEST n_ok == 20 and independent verify all_pass; append-only",
            "else": "honest negative; published facade stays PushT 19/20 (v448)",
            "boundary": ("n=20 fixed test set; Wilson CI wide; observed-on-this-set only; "
                         "capability_claim=False; no test-set tuning; no best-of-N"),
        },
        "multiplicity_disclosure": (
            "Blind test #2 on the ensemble axis; 5th overall look at PushT TEST band "
            "(v448 19/20, v455 18/20, v457 7/20, v458 19/20, this round). Any claimed "
            "improvement must clear n_ok=20 exactly and will be reported with this count."),
        "source_sha256": hashes,
    }

    out = os.path.join(ROOT, "results/v459/v459_frozen_preregistration.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(prereg, f, indent=2, ensure_ascii=False)
    with open(out + ".sha", "w") as f:
        f.write(sha(out))
    print("FROZEN", out)
    print("PREREG_SHA", sha(out))


if __name__ == "__main__":
    main()
