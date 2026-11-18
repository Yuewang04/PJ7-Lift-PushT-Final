"""快速打印全部关键结果 (供核对 / 答辩前速查)。"""
import os
import json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def J(p):
    try:
        with open(os.path.join(ROOT, p)) as f:
            return json.load(f)
    except Exception as e:
        print(f"[missing] {p}: {e}")
        return {}


def main():
    ev = J("04_eval/eval_summary.json")
    if ev:
        print("=== LIFT: closed-loop success rate (20 fixed initial states) ===")
        for k, v in sorted(ev["summaries"].items(),
                           key=lambda x: (x[0] != "oracle", x[0])):
            print(f"  {k:26s} {v['n_success']:2d}/{v['n_episodes']:2d} "
                  f"= {v['success_rate']:.3f}  mean_max_lift={v['mean_max_lift']:.3f}")
        print(f"  elapsed {round(ev.get('elapsed_sec', 0))}s")
    iv = J("04_eval/intervention.json")
    if iv:
        print("\n=== CONTROLLED INTERVENTION (VGE goal features) ===")
        for k, v in iv["results"].items():
            t = iv["paired_tests_vs_none"].get(k, {})
            print(f"  {k:12s} {v['k']:2d}/{v['n']} = {v['rate']:.3f} "
                  f"CI={v['ci95']}  p_vs_none={t.get('p_value', '—')}")
        print(f"  elapsed {round(iv.get('elapsed_sec', 0))}s")
    st = J("05_report/stats.json")
    if st:
        print("\n=== PAIRED McNemar TESTS ===")
        for t in st.get("paired_tests", []):
            print(f"  {t['comparison']}: {t['rate_a']:.3f} -> {t['rate_b']:.3f} "
                  f"discordant={t['n_discordant']} p={t['p_value']}")
    pt = J("06_pusht/eval_pusht.json")
    if pt:
        print("\n=== PUSHT (optional advanced task) ===")
        for k, v in pt["summaries"].items():
            print(f"  {k:26s} {v['n_success']:2d}/{v['n_episodes']:2d} "
                  f"= {v['success_rate']:.3f}  max_cov={v['mean_max_coverage']:.3f} "
                  f"final_cov={v['mean_final_coverage']:.3f}  cov80={v['coverage80_rate']:.3f}")
        print(f"  elapsed {round(pt.get('elapsed_sec', 0))}s")


if __name__ == "__main__":
    main()
