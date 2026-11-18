#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""325b - v3.44 preregistration REVISION 1 + full incident disclosure.

WHAT HAPPENED (must be published, not hidden)
--------------------------------------------
rev0 preregistered a CEM-teacher-distilled demonstration library.  Offline
generation on 60 fresh seeds produced only 3 successful trajectories
(520 frames, 2% of the 25650-frame official library); median teacher
max_coverage was 0.6727.  With such a tiny library the mechanism could
barely activate, so a blind test could not distinguish "the hypothesis is
false" from "the mechanism never ran".  That is an ASSET-FEASIBILITY
failure, not an outcome.

WHAT CHANGES
------------
Only the OFFLINE LIBRARY GENERATOR: frozen 110 LBX (the DEPLOYABLE vision
policy) self-rollouts replace the privileged CEM teacher.  This removes
privileged state entirely and yields a library whose visual distribution
matches deployment.  The load-bearing surface (offline action distribution)
is UNCHANGED, and so are C1-C5, Tier rule, statistics, effect-estimation
seed pools, pipeline and honesty commitments.

NO effect-estimation episode (CAL / DEV / blind) had been run at revision
time.  No outcome data of any kind was used to choose the new generator.
rev0 is preserved byte-for-byte as v344_prereg_rev0_superseded.json.
ZERO episodes are run by this script.
"""
import hashlib
import json
import os
import shutil
import sys
import time

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SDIR)

SPEC = os.path.join(PDIR, "v344_tdb_preregistration.json")
REV0_COPY = os.path.join(PDIR, "v344_prereg_rev0_superseded.json")
INCIDENT = os.path.join(PDIR, "v344_asset_generation_incident.json")
TEACHER_CERT = os.path.join(PDIR, "v344_teacher_library_certificate.json")

GEN1 = list(range(89600, 89660))          # NEW generation pool


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    assert os.path.isfile(SPEC), "rev0 preregistration missing"
    rev0_bytes = open(SPEC, "rb").read()
    rev0 = json.loads(rev0_bytes.decode("utf-8"))
    assert rev0["episodes_run"] == 0
    shutil.copyfile(SPEC, REV0_COPY)

    tc = json.load(open(TEACHER_CERT, encoding="utf-8"))
    rows = tc["teacher_rollout_rows"]
    mc = sorted(float(x["max_coverage"]) for x in rows)
    med = mc[len(mc) // 2] if len(mc) % 2 else (mc[len(mc)//2 - 1] +
                                                mc[len(mc)//2]) / 2
    n_ok = sum(1 for x in rows if x["success"])

    # no effect-estimation result may exist at revision time
    import glob
    prior = []
    for pat in ("v344_cal_*", "v344_D1_*", "v344_D2_*",
                "v344_B1_*", "v344_B2_*"):
        prior += glob.glob(os.path.join(PDIR, pat))
    assert not prior, "effect-estimation results already exist: %s" % prior

    incident = dict(
        version="V344 OFFLINE ASSET GENERATION INCIDENT (FULL DISCLOSURE)",
        kind="ASSET_FEASIBILITY_FAILURE_NOT_AN_OUTCOME",
        rev0_generator="51_pusht_cem_teacher.run (privileged CEM teacher)",
        rev0_generation_seeds=tc["generation_seeds"],
        n_attempted=tc["n_episodes_attempted"],
        n_success_trajectories=n_ok,
        success_rate=round(n_ok / tc["n_episodes_attempted"], 4),
        median_max_coverage=round(med, 4),
        n_frames_generated=tc["n_frames"],
        official_library_frames=25650,
        fraction_of_official=round(tc["n_frames"] / 25650.0, 4),
        rev0_hdf5_sha256=tc["hdf5_sha256"],
        rev0_geom_sha256=tc["geom_sha256"],
        why_asset_unusable=(
            "A 2% library share makes mechanism activation negligible; "
            "C5 (pre-registered) would almost certainly fail and the blind "
            "test could not separate a false hypothesis from an inert "
            "mechanism.  Proceeding would be scientifically uninformative."),
        historical_note=(
            "The historical 'teacher 90 percent' upper bound was measured "
            "on a specific screened initial-state pool "
            "(TEST_SEEDS 10000..10019); on 60 fresh random seeds this "
            "teacher reached only " + ("%.4f" % med) +
            " median max coverage.  The upper bound is pool-specific, not "
            "a universal property of random initial states."),
        effect_estimation_episodes_run_before_revision=0,
        outcome_data_used_to_choose_new_generator=False,
        what_changed=("ONLY the offline library generator; load-bearing "
                      "surface, C1-C5, Tier, statistics, effect seed pools, "
                      "pipeline and honesty commitments unchanged"),
        new_generator=("frozen 110_pusht_lbx.py DEPLOYABLE VISION policy "
                       "self-rollouts, successful trajectories only"),
        new_generator_privileged_state_used=False,
        rev0_prereg_sha256=sha(REV0_COPY),
        rev0_prereg_file=REV0_COPY,
        written_before_any_effect_estimation_episode=True,
        episodes_run=0,
        episodes_run_by_this_script=0,
    )
    with open(INCIDENT, "w", encoding="utf-8") as f:
        json.dump(incident, f, ensure_ascii=False, indent=2)

    # ---- rev1: copy rev0, change ONLY the asset generator ----
    from importlib import util as _util
    sp = _util.spec_from_file_location(
        "spec325", os.path.join(SDIR, "325_v344_spec.py"))
    m = _util.module_from_spec(sp)
    sp.loader.exec_module(m)
    files, hist = m.scan_historical_seeds()
    CAL, D1, D2, B1, B2 = m.CAL, m.D1, m.D2, m.B1, m.B2
    NEW = sorted(GEN1 + CAL + D1 + D2 + B1 + B2)
    overlap = sorted(set(NEW) & hist)

    doc = dict(rev0)
    doc.pop("content_self_sha256", None)
    doc["revision"] = 1
    doc["supersedes_prereg_sha256"] = sha(REV0_COPY)
    doc["supersedes_prereg_file"] = REV0_COPY
    doc["revision_reason"] = (
        "Offline CEM-teacher asset generation yielded only 3/60 successful "
        "trajectories (520 frames, 2% of the official library); asset could "
        "not activate the mechanism.  Generator replaced BEFORE any "
        "effect-estimation episode, with full incident disclosure.  No "
        "outcome data was consulted.")
    doc["mechanism"] = dict(rev0["mechanism"])
    doc["mechanism"]["name"] = "TDB (Trajectory-Distilled Bootstrap)"
    doc["mechanism"]["formula"] = (
        "B_aug = UNION(B_official_206_demos, B_self_bootstrap_success_traj); "
        "PCA proj + cKDTree rebuilt on the union; retrieve() and "
        "demo_candidates_plus() unchanged")
    doc["library_spec"] = dict(rev0["library_spec"])
    doc["library_spec"]["source"] = (
        "frozen 110_pusht_lbx.py DEPLOYABLE VISION policy self-rollouts")
    doc["library_spec"]["generation_seeds"] = dict(
        first=GEN1[0], last=GEN1[-1], n=len(GEN1))
    doc["library_spec"]["privileged_state_used_anywhere"] = False
    doc["library_spec"]["sha256_recorded_in"] = (
        "v344_boot_library_certificate.json")
    doc["library_spec"]["output_files"] = [
        "v344_boot_demos.hdf5", "v344_boot_geom.npz"]
    doc["library_spec"]["generator_deployable"] = True
    doc["seeds"] = dict(rev0["seeds"])
    doc["seeds"].pop("GEN_teacher_library", None)
    doc["seeds"]["GEN_bootstrap_library"] = dict(
        first=GEN1[0], last=GEN1[-1], n=len(GEN1), pool="89600-89659")
    doc["seed_scan"] = dict(
        n_files_scanned=len(files),
        n_historical_declared_seeds=len(hist),
        n_new_seeds=len(NEW),
        overlap=overlap,
        clean=(len(overlap) == 0),
        method=("AST constant range() calls + explicit regex ranges + "
                "seed-keyed JSON integers; all v344_* files excluded"),
    )
    assert doc["seed_scan"]["clean"], "new seeds overlap: %s" % overlap[:10]
    # honesty about what HAS run: offline asset generation only
    doc.pop("written_before_any_v344_episode", None)
    doc["written_before_any_effect_estimation_episode"] = True
    doc["offline_asset_generation_episodes_before_this_revision"] = 60
    doc["revision_written_before_CAL_DEV_blind"] = True
    doc["asset_incident_file"] = INCIDENT
    doc["asset_incident_sha256"] = sha(INCIDENT)
    doc["criteria"] = dict(rev0["criteria"])
    doc["tier_rule"] = rev0["tier_rule"]
    doc["statistics"] = dict(rev0["statistics"])
    doc["pipeline"] = list(rev0["pipeline"])
    doc["honesty_commitments"] = list(rev0["honesty_commitments"])
    doc["honesty_commitments"].append(
        "rev0 asset-generation failure is published in full; no outcome "
        "data was used to revise the generator")
    doc["episodes_run"] = 0
    doc["episodes_run_by_this_script"] = 0
    doc["revised_local"] = time.strftime("%Y-%m-%dT%H:%M:%S+08:00")

    body = json.dumps(doc, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    doc["content_self_sha256"] = hashlib.sha256(body).hexdigest()
    with open(SPEC, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("rev0 preserved ->", REV0_COPY, sha(REV0_COPY))
    print("incident: %d/%d success, median max_cov %.4f, %d frames (%.2f%%)" %
          (n_ok, tc["n_episodes_attempted"], med, tc["n_frames"],
           100.0 * tc["n_frames"] / 25650.0))
    print("rev1 scanned", len(files), "files,", len(hist),
          "historical seeds,", len(NEW), "new seeds, overlap", overlap)
    print("rev1 content_self_sha256", doc["content_self_sha256"])
    print("rev1 file sha256", sha(SPEC))
    print("criteria/tier/statistics unchanged:",
          doc["criteria"] == rev0["criteria"],
          doc["tier_rule"] == rev0["tier_rule"],
          doc["statistics"] == rev0["statistics"])
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
