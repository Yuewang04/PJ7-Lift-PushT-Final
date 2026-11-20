"""v459 finalize: gate-fail negative closure, no TEST consumed. No facade edits."""
import hashlib
import json
import os
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    pre = json.load(open(os.path.join(ROOT, "results/v459/v459_frozen_preregistration.json")))
    dev = json.load(open(os.path.join(ROOT, "results/v459/v459_dev_winner.json")))

    final = dict(
        round="v459", kind="PushT ensemble fine-alpha grid final verdict (axis round 2)",
        generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        prereg_sha=sha(os.path.join(ROOT, "results/v459/v459_frozen_preregistration.json")),
        dev_winner=dev["winner"], winner_alpha=dev["winner_alpha"],
        dev_results=dev["dev_results"],
        gate=dict(passed=dev["gate"]["passed"],
                  winner_n_ok=dev["gate"]["winner_n_ok"],
                  anchor_n_ok=dev["gate"]["anchor_n_ok"],
                  rule=pre["dev"]["test_gate"]),
        test_n_ok=None, test_consumed=False,
        verdict="NEGATIVE_GATED", integrate=False,
        facade_action="keep PushT 19/20 (95%, v448)",
        axis_closure=("ensemble axis closed after 2 preregistered rounds: v458 TIE 19/20 "
                      "(fixed 10005+10011, sole failure 10004 by cov margin 0.001) and "
                      "v459 fine-alpha DEV gate fail; no further ensemble blind tests"),
        capability_claim=False,
        blind_test_sha=None,
    )
    out = os.path.join(ROOT, "results/v459/v459_final_verdict.json")
    with open(out, "w") as f:
        json.dump(final, f, indent=2, ensure_ascii=False)

    lines = [
        "# v459 选做 PushT 集成细化 α 网格 —— 门槛阴性披露（零 TEST 消耗）",
        "",
        "## 结论",
        "",
        ("冻结预注册（SHA %s…）在新 DEV 带 59600128–59600131..59600159 上筛 6 个细化 α 臂"
         "（0.60–0.90，replan=1）。winner=**ENS_a085（α=0.85）29/32**，未达预注册 TEST 门槛"
         "（≥31/32 且严格超过两个纯模型锚点；v448 锚点同带 29/32）。**TEST 零消耗**，"
         "集成轴第 2 轮按预注册诚实阴性闭合，选做保持 **19/20（95%%，v448）**。" % final["prereg_sha"][:8]),
        "",
        "## DEV 各臂",
        "",
        "| 臂 | alpha | n_ok/32 | mean_max_cov |",
        "|---|---:|---:|---:|",
    ]
    for k, v in dev["dev_results"].items():
        lines.append("| %s | %.2f | %d | %.4f |" % (k, v["alpha"], v["n_ok"], v["mean_max_cov"]))
    lines += [
        "",
        "## 轴闭合理由",
        "",
        "- v458（第 1 轮）已证：动作层融合可同时修复两个互补失败（10005/10011），"
        "但 10004 以 max_cov 0.8490 差 0.001 失手 → TIE 19/20。",
        "- v459（第 2 轮）细化 α 在全新 DEV 带上无任何臂显著超过纯模型锚点；"
        "α 扰动只在 DEV 带间噪声范围内移动 n_ok，与历史各轴\"只移动失败点不减少失败数\"一致。",
        "- 门槛条款（winner≥31 且严格超锚点才允许盲测）生效，避免了对固定 TEST 带的又一次窥视；"
        "这是预注册纪律的预期行为。",
        "",
        "## 纪律",
        "",
        "- DEV 带 59600128–59600159 与 v453p/v455/v457/v458 DEV 及 TEST 带均不相交。",
        "- 无重训、无 TEST、无 best-of-N、capability_claim=False。",
        "- 多重比较披露：PushT TEST 带历史盲测次数保持 4 次（v448/v455/v457/v458），本轮未新增。",
    ]
    with open(os.path.join(ROOT, "results/v459/v459_披露.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(json.dumps({k: final[k] for k in
                      ["verdict", "test_consumed", "facade_action", "axis_closure"]},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
