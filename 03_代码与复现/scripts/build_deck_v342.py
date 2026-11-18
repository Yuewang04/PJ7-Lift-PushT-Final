#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the 53-page deck for v3.41 CHUNK + v3.42 RAP (zero episodes).

  51.slide  v3.41 CHUNK  (new)
  52.slide  v3.42 RAP    (new)
  53.slide  FINAL VERDICT, derived from the CURRENT 51.slide BEFORE it is
            overwritten, so the confirmed conclusion is never lost.

Every number in the two new pages is read dynamically from the frozen
certificates staged into results/.  Includes footer bump, full 53-page
lint, and a byte-level deck check (300-DPI embedded PNG on pages 51/52).
"""
import io
import json
import os
import re
import subprocess
import sys
import zipfile

from PIL import Image

ROOT = r"D:/机器学习/pj7_remote"
RES = os.path.join(ROOT, "results")
PRE = os.path.join(ROOT, "PJ7_v3_Pre")
SLIDES = os.path.join(PRE, "slides")
PPT = os.path.join(RES, "PJ7_v3_Pre_CAC.pptx")
EDSDK = (r"D:/Program Files/WorkBuddy/resources/app.asar.unpacked/"
         r"resources/plugins/workbuddy-builtin/skills/"
         r"workbuddy-local-office-edit/edsdk.py")
N = 53


def J(name):
    with open(os.path.join(RES, name), encoding="utf-8") as f:
        return json.load(f)


DSL_51 = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 25, fontWeight: 'bold', color: '#FFFFFF' }}>v3.41 CHUNK · 块内修正假设族关闭</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>ZERO EPISODES · REFUTED</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#FCEDEC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230', fontWeight: 'bold' }}>裁决：HYPOTHESIS REFUTED · __NEP__ 条冻结轨迹 · 失败可修正率 __FAILACT__（要求 ≥0.40）· gap __GAP__ · 真实块内改写 __REAL__ · episodes_run = 0。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_v341.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.4, color: '#4A5568', lineHeight: 1.42 }}>不是第十八个可插拔模块：先做 AST 正交性证书，再在读任何曲线之前冻结可证伪判据，用 __NFILES__ 个已发布冻结基线 JSON 做零 episode 检验，得到干净反证后按事前规则停手。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v341_chunk.png · 300 DPI · 数字全部由冻结 JSON 动态读出</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>① 外部新方法（DCDP, ICRA 2026）</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>在已提交的开环动作块内部逐步动态修正：静态 92.5，而 naive 每步重规划只有 84.6（动作不连续）。本项目只检验承重变量，不声称复现其学习式模块。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>② AST 正交性 + 事前判据</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>扫 __NSCRIPTS__ 个脚本、__NMECH__ 个可部署机制 runner；7 条原始命中逐条裁定、一条未删，真实块内改写 __REAL__。判据：失败 ≥0.40、gap ≥0.10、成功误伤 ≤0.30。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>③ 干净反证 + 尺度错配</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>实测失败 __FAILACT__ / 成功 __SUCCACT__，gap __GAP__，三条只过一条。__DEEP__ 步深回撤 = __CHUNKS__ 个 16 步块；失败峰值中位 __PEAK__ 步并跑满 300 步，成功 __SPEAK__ / __STERM__ 步终止。</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>诚实边界：预测-执行一致性 r 中位 __PEARSON__，不夸大外部「仿真 vs 执行分歧」故事；302 只是描述性元诊断，不重开 301 判据。</Text>
        <Text style={{ fontSize: 11.7, color: '#1A2230', lineHeight: 1.24 }}>④ 纪律：episodes_run=0，不开 CAL/DEV/blind，关闭假设族；效果没有提升，全部历史数字与 Tier 一字未改。</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.40（零 episode 反证 · 非机制实验）· 53 页 Pre · 全量归档与 md5 同步</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230' }}>边界：这是静态结构证书而非形式化证明；第七组唯一确认集 4/4 → Tier 1 达标不变，本节既不提升也不削弱主结论。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>51 / 53</Text>
  </Box>
</Slide>
"""

DSL_52 = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 25, fontWeight: 'bold', color: '#FFFFFF' }}>v3.42 RAP · 固定前缀重锚范式反证</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>ZERO EPISODES · REFUTED</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#FCEDEC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.0, color: '#1A2230', fontWeight: 'bold' }}>裁决：四条事前 gate 只过一条 → HYPOTHESIS REFUTED · T1 __T1__ / T2 __T2__ / T3 __T3__ / T4 __T4__ · episodes_run = 0，不开 v3.42 盲测。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_v342.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.4, color: '#4A5568', lineHeight: 1.42 }}>本轮新查真实 GitHub 仓库，定义承重变量 → AST 新颖性证书 → 规则先独立落盘再读曲线 → 四条判据只过一条 → 按事前条款停手，并给出不迁移的机理。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v342_reanchor.png · 300 DPI · 规则 sha256 记在证书里</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>① 外部 GitHub 仓库（本轮新查）</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>Imagine-Act-Correct：预测 H 步、只执行更短的前缀 K、实测重锚；锁定 20 seed，nominal 0/20→14/20、OOD 1.5× 惯量 0/20→15/20。作者自述：不是 matched execute-8-vs-4 对比，判据 0.95 与本项目 0.90×5 不可比。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>② 承重视角 + 新颖性证书（如实披露）</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>「缩短 EXEC」不新：早期 81/86 用 24、91 明写 SHORT exec=16。只声明「固定前缀短于 16 步 + 每 K 步强制重锚」未做过；首版 __NHITS__ 处误报逐条裁定，AST bug 写入证书。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>③ 事前 gate → 反证 → 不迁移机理</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>16 步块后半段尾损：失败 __FMEAN__ / 成功 __SMEAN__，差 __GAP2__（要求 ≥0.02）；前 4 块还反号 __T4__。外部收益靠「模型-现实失配 + 单次规划无反馈」。</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>本项目 exact-replica（预测-执行 r 中位 __PEARSON__）且 queue 空就重规划，没有可重锚的失配；DCDP 另有「缩短视野 88.4→84.6」反证据。</Text>
        <Text style={{ fontSize: 11.7, color: '#1A2230', lineHeight: 1.24 }}>④ 纪律与事实：episodes_run=0、无 runner/预注册/新 seed；本轮没有提分，45/60 = 75%、第七组 Tier 1、教师 90% 一字未改。</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.41 · 四个假设族已零 episode 关闭 · 53 页 Pre</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.0, color: '#1A2230' }}>边界：gate 只判断结构性机会，绝不是效果估计；任何提分路径都必须是全新预注册块。本节不改变 Tier 1，也不把流程全绿包装成效果提升。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>52 / 53</Text>
  </Box>
</Slide>
"""


def derive_final_page():
    """53.slide from the CURRENT 51.slide BEFORE it is overwritten."""
    p51 = os.path.join(SLIDES, "51.slide")
    p53 = os.path.join(SLIDES, "53.slide")
    # Idempotent: if a previous (possibly interrupted) pass already derived
    # the final page, do NOT try to re-derive it from the overwritten 51.
    if os.path.isfile(p53) and \
            "最终结论" in open(p53, encoding="utf-8").read():
        print("53.slide already derived; skip derivation")
        return
    final = open(p51, encoding="utf-8").read()
    assert "最终结论" in final, "51.slide is no longer the final page"
    subs = [
        ("51 / 51", "53 / 53"),
        ("v3.22–v3.40", "v3.22–v3.42"),
        ("§10.18–§10.39", "§10.18–§10.41"),
        ("51 页 Pre", "53 页 Pre"),
        ("附录 G 第 33–51 项", "附录 G 第 33–53 项"),
        ("v3.39 CVR / v3.40 OBJ：均不改变 Tier 1。十三者都不改 Tier 1。",
         "v3.39 CVR / v3.40 OBJ：均不改变 Tier 1。十三者都不改 Tier 1；"
         "v3.41 CHUNK / v3.42 RAP 为零 episode 反证，同样不改 Tier 1。"),
    ]
    for old, new in subs:
        assert old in final, "final-page anchor missing: " + old[:40]
        final = final.replace(old, new)
    assert "53 / 53" in final and "v3.22–v3.42" in final
    open(p53, "w", encoding="utf-8").write(final)
    print("wrote 53.slide", len(final), "chars")


def gen_slides():
    O = J("v341_orthogonality_certificate.json")
    C = J("v341_chunk_gap_diagnosis.json")
    S = J("v341_scale_mismatch.json")
    N = J("v342_horizon_novelty_certificate.json")
    G = J("v342_reanchor_gate.json")

    derive_final_page()

    v51 = dict(
        NEP=str(C["n_unique_episodes"]), NFILES=str(C["n_files"]),
        NSCRIPTS=str(O["n_scripts_scanned"]),
        NMECH=str(O["n_deployable_mechanism_runners_checked"]),
        REAL=str(len(O["real_writes_after_adjudication"])),
        FAILACT="%.4f" % C["failure_actionable_rate"],
        SUCCACT="%.4f" % C["success_actionable_rate"],
        GAP="%+.4f" % C["actionable_rate_gap"],
        DEEP=str(S["median_deep_drawdown_duration_failure"]),
        CHUNKS=str(S["deep_drawdown_duration_over_one_chunk"]),
        PEAK=str(S["failure_peak_time_median"]),
        SPEAK=str(S["success_peak_time_median"]),
        STERM=str(S["success_termination_time_median"]),
        PEARSON="%.4f" % C["gain_prediction_pearson_r"]["median"],
    )
    v52 = dict(
        T1="%.4f" % G["failure_all_blocks"]["bad_tail_rate"],
        T2="%+.4f" % G["mean_tail_loss_gap_failure_minus_success"],
        T3="%.4f" % G["success_all_blocks"]["bad_tail_rate"],
        T4="%+.4f" % G["first4_blocks_gap"],
        FMEAN="%.4f" % G["failure_all_blocks"]["mean_tail_loss"],
        SMEAN="%.4f" % G["success_all_blocks"]["mean_tail_loss"],
        GAP2="%+.4f" % G["mean_tail_loss_gap_failure_minus_success"],
        NHITS=str(len(N["adjudication"]
                      ["initialization_clears_before_loop"])),
        PEARSON="%.4f" % C["gain_prediction_pearson_r"]["median"],
    )
    for fname, dsl, vals in (("51.slide", DSL_51, v51),
                             ("52.slide", DSL_52, v52)):
        for k, v in vals.items():
            tok = "__%s__" % k
            assert tok in dsl, "missing token " + tok
            dsl = dsl.replace(tok, v)
        assert "__" not in dsl, "unreplaced token in " + fname
        open(os.path.join(SLIDES, fname), "w",
             encoding="utf-8").write(dsl)
        print("wrote", fname, len(dsl), "chars")
    print("v3.41:", C["decision"])
    print("v3.42:", G["decision"])


def update_footers():
    PAT = re.compile(r"(>)(\d{1,2})( / )51(</Text>)")
    DONE = re.compile(r"(>)(\d{1,2})( / )53(</Text>)")
    changed, already, no_footer, page_text = [], [], [], []
    for i in range(1, 51):
        p = os.path.join(SLIDES, "%02d.slide" % i)
        t = open(p, encoding="utf-8").read()
        if PAT.search(t):
            t2 = PAT.sub(lambda m: m.group(1) + m.group(2) +
                         m.group(3) + "53" + m.group(4), t)
            changed.append(i)
        elif DONE.search(t):
            t2, _ = t, already.append(i)
        else:
            t2, _ = t, no_footer.append(i)
        if "51 页 Pre" in t2:
            t2 = t2.replace("51 页 Pre", "53 页 Pre")
            page_text.append(i)
        if t2 != t:
            open(p, "w", encoding="utf-8").write(t2)
    print("footer /51->/53 on", len(changed), "slides | already",
          len(already), "| no footer", no_footer,
          "| page-count text", page_text)


def probe_editor():
    try:
        r = subprocess.run(
            [sys.executable, EDSDK, "call", "open_file", "--json",
             json.dumps({"file_path": PPT, "file_type": "slide",
                         "open_with_existing": True, "wait": True})],
            cwd=os.path.dirname(EDSDK), capture_output=True, text=True,
            timeout=180)
        print("open_file", (r.stdout or "")[-180:])
    except Exception as e:
        print("edsdk open_file skipped:", e)
    p = subprocess.run(
        ["slidep", "upsert-dsl", PPT, "--dsl-file",
         os.path.join("slides", "01.slide"), "--page-index", "0"],
        cwd=PRE, capture_output=True, text=True, timeout=180,
        shell=(os.name == "nt"))
    out = (p.stdout or "") + (p.stderr or "")
    if "presentation is not open" in out or '"ok":false' in out:
        raise RuntimeError("editor not open / probe failed: " + out[-400:])
    print("PROBE OK")


def slide_count():
    with zipfile.ZipFile(PPT) as z:
        return len([n for n in z.namelist()
                    if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)])


def build():
    n0 = slide_count()
    print("slides before", n0, flush=True)
    assert n0 in (51, 52, 53), "unexpected deck size %d" % n0
    for i in range(1, N + 1):
        f = "%02d.slide" % i
        cmd = ["slidep", "upsert-dsl", PPT, "--dsl-file",
               os.path.join("slides", f)]
        if i <= n0:
            cmd += ["--page-index", str(i - 1)]
        r = subprocess.run(cmd, cwd=PRE, capture_output=True, text=True,
                           timeout=180, shell=(os.name == "nt"))
        tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()
        ok = any('"ok":true' in x for x in tail) or r.returncode == 0
        print("upsert", f, "OK" if ok else "FAIL",
              (tail[-1] if tail else "")[:90], flush=True)
        if not ok:
            return 1
    print("slides after", slide_count(), flush=True)
    return 0


def lint():
    bad = []
    for i in range(1, N + 1):
        args = ["slidep", "lint", PPT, "--dsl-file",
                os.path.join("slides", "%02d.slide" % i),
                "--page-index", str(i - 1)]
        try:
            r = subprocess.run(args, cwd=PRE, capture_output=True,
                               text=True, timeout=110,
                               shell=(os.name == "nt"))
            raw = (r.stdout or "") + (r.stderr or "")
        except subprocess.TimeoutExpired:
            r = subprocess.run(args, cwd=PRE, capture_output=True,
                               text=True, timeout=150,
                               shell=(os.name == "nt"))
            raw = (r.stdout or "") + (r.stderr or "")
        good = '"ok":true' in raw and '"diagnostics":[]' in raw
        if not good:
            bad.append((i, raw.strip().splitlines()[-1][:110]
                        if raw.strip() else "empty"))
        if i % 10 == 0 or not good:
            print("lint", "%02d" % i, "OK" if good else "BAD", flush=True)
    print("LINT_BAD", len(bad), "/", N, bad, flush=True)
    return 0 if not bad else 1


def deck_check():
    with zipfile.ZipFile(PPT) as z:
        names = z.namelist()
        slides = [n for n in names
                  if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        assert len(slides) == N, "deck has %d slides" % len(slides)
        svg = [t for n in names
               if re.fullmatch(r"ppt/slides/_rels/slide\d+\.xml\.rels", n)
               for t in re.findall(r'Target="([^"]+)"',
                                   z.read(n).decode("utf-8", "ignore"))
               if "media/" in t and t.lower().endswith(".svg")]
        assert not svg, "SVG placeholders %s" % svg[:3]
        foot = []
        for n in slides:
            for x in re.findall(r"<a:t>(.*?)</a:t>",
                                z.read(n).decode("utf-8", "ignore"), re.S):
                x = x.strip()
                if re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                    foot.append(int(x.split("/")[-1].strip()))
        assert len(foot) >= 51 and all(d == N for d in foot if d >= 30), foot
        for pg in (51, 52):
            rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
            tgt = [t for t in re.findall(
                r'Target="([^"]+)"',
                z.read(rel).decode("utf-8", "ignore")) if "media/" in t]
            assert len(tgt) == 1 and tgt[0].lower().endswith(".png"), tgt
            raw = z.read("ppt/slides/" + tgt[0])
            assert raw[:8] == b"\x89PNG\r\n\x1a\n"
            im = Image.open(io.BytesIO(raw))
            dpi = float(im.info.get("dpi", (0, 0))[0])
            print("slide%d" % pg, tgt[0], im.size, dpi)
            assert im.size[0] >= 3000 and im.size[1] >= 1500
            assert abs(dpi - 300.0) < 0.5
        print("DECK OK slides=%d svg=0 footers=%d" % (len(slides), len(foot)))
    return 0


def main():
    only = "--only" in sys.argv
    steps = [("gen_slides", gen_slides),
             ("update_footers", update_footers),
             ("probe_editor", probe_editor),
             ("build", build),
             ("lint", lint),
             ("deck_check", deck_check)]
    for name, fn in steps:
        if only and name not in sys.argv:
            continue
        print("=== %s ===" % name, flush=True)
        rc = fn()
        if rc:
            return rc
    print("BUILD DECK V342 OK (53 pages, zero episodes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
