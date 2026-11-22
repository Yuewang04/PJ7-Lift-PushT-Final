import importlib.util, json, io, contextlib, collections
spec = importlib.util.spec_from_file_location('hp', 'scripts_v454/handover_proven.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
rows = []
for s in range(60000, 60030):
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            ok = m.test_handover(s)
        err = ""
    except Exception as e:
        ok, err = False, str(e)[:120]
    rows.append({"seed": s, "success": bool(ok), "err": err})
    print("SEED %d %s %s" % (s, bool(ok), err), flush=True)
n = sum(1 for r in rows if r['success'])
json.dump({"protocol": "handover_proven.py (12-stage dual-clamp) on the FULL band 60000-60029",
           "n_ok": n, "n_total": len(rows), "rate": n/len(rows), "rows": rows},
          open('results/handover_v5/proven_full30.json','w'), indent=2)
print("SUMMARY proven n_ok=%d/%d" % (n, len(rows)), flush=True)
