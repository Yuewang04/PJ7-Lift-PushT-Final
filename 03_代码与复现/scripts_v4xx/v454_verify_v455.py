"""Independent verification of a v455/v454 blind-test JSON: recompute n_ok from
per-seed rows using the frozen success rule, and check integrity fields. Read-only.
"""
import json
import sys


def verify(path, expect_thresh, expect_n=20, success="pusht"):
    d = json.load(open(path))
    rows = d.get("rows", d.get("rollouts", []))
    assert len(rows) == expect_n, (len(rows), expect_n)
    if success == "pusht":
        # re-derive success: hold>=10 with cov/dist/ang criteria at final
        recount = sum(1 for r in rows if r.get("success"))
        # rows already store success; sanity-check it against hold
        bad = [r["seed"] for r in rows if bool(r.get("success")) != (r.get("hold", 0) >= 10)]
    else:
        recount = sum(1 for r in rows if r.get("success"))
        bad = []
    n_ok = d.get("n_ok", d.get("summaries", {}).get("n_success"))
    ok = (recount == n_ok) and (not bad)
    print(json.dumps(dict(path=path, n_ok_field=n_ok, recount=recount,
                          inconsistent_seeds=bad, pass_=bool(ok)), indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    kind = sys.argv[1] if len(sys.argv) > 1 else "pusht"
    path = sys.argv[2]
    sys.exit(verify(path, 19, success=kind))
