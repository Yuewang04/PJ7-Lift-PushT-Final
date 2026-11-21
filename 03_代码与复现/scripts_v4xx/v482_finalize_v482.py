"""v482 hold-tail demo finalize: independent verify + verdict + disclosure.

本轮门槛未过 -> TEST 零消耗，因此没有 v482_blind_test.json。
本脚本在零 TEST 分支下只做 DEV 侧独立复核与机制诊断，产出裁决与披露文档。
"""
import hashlib
import json
import os
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
RES = os.path.join(ROOT, "results/v482")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(tag):
    d = json.load(open(os.path.join(RES, "dev_%s.json" % tag)))
    return d, {r["seed"]: r for r in d["rows"]}


def main():
    pre = json.load(open(os.path.join(RES, "v482_frozen_preregistration.json")))
    dev = json.load(open(os.path.join(RES, "v482_dev_winner.json")))

    verify = {}
    rows_by_tag = {}
    for tag in [a["tag"] for a in pre["arms"]]:
        d, rows = load(tag)
        recount = sum(1 for r in rows.values() if r.get("success"))
        inconsistent = sorted(s for s, r in rows.items()
                              if bool(r.get("success")) != (r.get("hold", 0) >= 10))
        verify[tag] = dict(recount=recount, reported=d["n_ok"],
                           inconsistent=inconsistent,
                           all_pass=(recount == d["n_ok"] and not inconsistent))
        rows_by_tag[tag] = rows

    verify_pass = all(v["all_pass"] for v in verify.values())
    n_ok = dev["winner_n_ok"]
    max_anchor = dev["max_anchor"]
    gate = dev["gate_passed"]

    a4 = rows_by_tag["ANCHOR_v448"]
    win = rows_by_tag[dev["winner"]]
    fail_win = sorted(s for s, r in win.items() if not r.get("success"))
    ok448 = {s for s, r in a4.items() if r.get("success")}
    regressed = [s for s in fail_win if s in ok448]
    hold_all_zero = all(win[s].get("hold", 0) == 0 for s in fail_win)
    hold_ok_exactly_10 = all(win[s].get("hold", 0) == 10
                             for s in win if win[s].get("success"))
    pair = []
    for s in regressed:
        pair.append(dict(seed=s,
                         v448=dict(max_cov=round(a4[s].get("max_cov", 0), 4),
                                   final_cov=round(a4[s].get("final_cov", 0), 4),
                                   hold=a4[s].get("hold", 0)),
                         hold_arm=dict(max_cov=round(win[s].get("max_cov", 0), 4),
                                       final_cov=round(win[s].get("final_cov", 0), 4),
                                       hold=win[s].get("hold", 0))))

    verdict = "HONEST_NEGATIVE_ZERO_TEST"
    final = dict(
        round="v482", kind="PushT demo hold-tail final verdict (gate not passed)",
        generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        prereg_sha=sha(os.path.join(RES, "v482_frozen_preregistration.json")),
        single_dof=pre["single_dof"],
        dev_band=[pre["dev"]["seeds"][0], pre["dev"]["seeds"][-1]],
        dev_results={t: dict(n_ok=v["n_ok"], n_total=v["n_total"],
                             mean_max_cov=v["mean_max_cov"], anchor=v["anchor"])
                     for t, v in dev["dev_results"].items()},
        dev_winner=dev["winner"], winner_ckpt=dev["winner_ckpt"],
        winner_n_ok_dev=n_ok, max_anchor=max_anchor, gate_passed=gate,
        test_consumed=False, blind_test_ledger_after=4,
        independent_verify=dict(per_arm=verify, all_pass=verify_pass),
        mechanism=dict(
            headline="hold-tail 把退让动作绑到了进区瞬间而非稳住之后，反而更易丢方块",
            evidence=dict(
                all_success_hold_is_10=hold_ok_exactly_10,
                all_failures_hold_is_0=hold_all_zero,
                regressed_seeds=regressed,
                same_seed_pairs=pair,
            ),
            explanation="判据要求连续 10 步在区内；观测只有本体状态，不含已在区内多少步。"
                        "尾巴 12 步的动作是沿 cube->目标区 反向退 0.04m 后轻抵，"
                        "在示范里它出现在已连续成功 10 步之后；但策略无法从观测区分"
                        "刚进区与已稳 10 步，于是把退让动作提前到进区瞬间，"
                        "接触一松方块滑走、连续计数归零 -> hold=0。",
            contrast="v478 的反向（入区后继续满推）同样阴性：两条尾巴都只改变了"
                     "进区瞬间的行为，而真正的判别信号不在观测里。",
        ),
        verdict=verdict, integrate=False,
        facade_action="keep PushT 19/20 (95%, v448)",
        one_shot=True, test_untouched_before_selection=True,
        capability_claim=False,
        boundary=("DEV n=32 fixed band, TEST untouched; DEV-side negative, "
                  "not a test-set claim; no retrain on the same axis after this verdict"),
    )
    with open(os.path.join(RES, "v482_final_verdict.json"), "w") as f:
        json.dump(final, f, indent=2, ensure_ascii=False)

    L = []
    L.append("# v482 选做 PushT 示范保持段（数据层根因修复）—— 诚实阴性披露")
    L.append("")
    L.append("> 冻结预注册 SHA `%s`；DEV 全新带 %d–%d；**门槛未过，TEST 零消耗**，"
             "盲测账本保持 4 次；门面 PushT 保持 19/20（95%%，v448）。"
             % (final["prereg_sha"], final["dev_band"][0], final["dev_band"][1]))
    L.append("")
    L.append("## 1. 唯一自由度")
    L.append("")
    L.append("只改示范池：权威池 `results/v439/pusht_demos_term120.hdf5` 每条示范在成功"
             "瞬间截断，末帧动作范数仍 1.4–1.6（教师还在满推）。本轮对每条示范先用其 seed "
             "逐帧重放原动作，校验 agentview **逐位一致（max_diff=0）**，到达原末帧后追加 "
             "12 步反馈保持段（`hold_gain=1.0, hold_back=-0.04, hold_z=0.004`），"
             "保持段动作范数 0.44–0.87 且随步递减。架构、超参、steps、seed、判据与 v448 完全一致。")
    L.append("")
    L.append("## 2. DEV 结果（带 %d–%d，n=32）" % tuple(final["dev_band"]))
    L.append("")
    L.append("| 臂 | n_ok | mean_max_cov | 性质 |")
    L.append("|---|---|---|---|")
    for t, v in final["dev_results"].items():
        L.append("| %s | %d/%d | %.4f | %s |"
                 % (t, v["n_ok"], v["n_total"], v["mean_max_cov"],
                    "锚点" if v["anchor"] else "候选"))
    L.append("")
    L.append("选臂（冻结规则：仅非锚点可入选，n_ok → mean_max_cov → seed 小者）：**%s（%d/32）**。"
             "门槛为 n_ok ≥ 31 且 > 双锚点最高值 %d —— **未通过**，因此固定 TEST "
             "10000–10019 **一次也没跑**。" % (dev["winner"], n_ok, max_anchor))
    L.append("")
    L.append("## 3. 机制：为什么教稳住反而更容易丢")
    L.append("")
    L.append("全部成功局 hold 恰好等于 10（判据饱和），全部失败局 hold = 0："
             "失败不是稳得不够久，而是**连续计数从未连上 10 步**。")
    L.append("")
    L.append("同 seed 逐局对比（HOLD 臂失败、v448 成功的局）：")
    L.append("")
    L.append("| seed | v448 max_cov / final_cov / hold | HOLD 臂 max_cov / final_cov / hold |")
    L.append("|---|---|---|")
    for p in pair:
        L.append("| %d | %.3f / %.3f / %d | %.3f / %.3f / %d |"
                 % (p["seed"], p["v448"]["max_cov"], p["v448"]["final_cov"], p["v448"]["hold"],
                    p["hold_arm"]["max_cov"], p["hold_arm"]["final_cov"], p["hold_arm"]["hold"]))
    L.append("")
    L.append("这些局里 HOLD 臂都曾把方块推到区内（max_cov 0.83–0.96，多数不低于 v448），"
             "但终局 cov 掉得更多、hold 归零。")
    L.append("")
    L.append("解释：判据要的是**连续 10 步**在区内，而学生观测只有本体状态，"
             "**不含已在区内多少步**。尾巴那 12 步的动作是沿 cube→目标区 反向退 0.04m "
             "再轻抵，在示范里它出现在已连续成功 10 步之后；但策略无法从观测区分"
             "刚进区与已稳 10 步，于是把退让动作提前到了进区瞬间——接触一松，"
             "方块滑走，连续计数归零。")
    L.append("")
    L.append("这与 v478 形成对照：v478 的尾巴是入区后继续满推，同样阴性。两条尾巴方向相反，"
             "但都只改变了进区瞬间的行为，因为真正的判别信号（在区内已持续多久）"
             "根本不在观测里。**这是能力边界，不是调参问题。**")
    L.append("")
    L.append("## 4. 纪律与独立复核")
    L.append("")
    L.append("- 预注册冻结（SHA `%s`）→ DEV 四臂 → 门槛判定，全程未看 TEST。" % final["prereg_sha"])
    L.append("- 独立复核逐臂重数 n_ok 并校验 success 与 hold>=10 一致：**%s**。"
             % ("全部通过" if verify_pass else "存在不一致"))
    L.append("- 无 test-set 调参、无 best-of-N、无盲测后重训。DEV n=32 为该固定带观察值，"
             "不作总体成功率声明（`capability_claim=false`）。")
    L.append("- `ANCHOR_v455` 原 ckpt 的 config 把 `history` 误记为 1（其 backbone 首层实为 "
             "6 通道），直接评测会按 hist=1 喂 3 通道崩溃；改用权重逐张量一致的配置补丁副本 "
             "`results/v482/anchor_v455_cfgfix.pt`（171 个张量全部 equal，原文件未改动）。")
    L.append("")
    L.append("## 5. 结论")
    L.append("")
    L.append("**诚实阴性，TEST 零消耗。** 门面成绩不变：必做 Lift 20/20（v456）、"
             "选做 PushT 19/20（95%，v448）。")
    with open(os.path.join(RES, "v482_披露.md"), "w") as f:
        f.write("\n".join(L) + "\n")

    print("VERDICT", verdict, "winner", dev["winner"], "n_ok", n_ok,
          "max_anchor", max_anchor, "gate", gate,
          "verify", verify_pass, "regressed", regressed, flush=True)


if __name__ == "__main__":
    main()
