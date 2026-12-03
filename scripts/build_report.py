#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the flow/diffusion x quantum survey report (HTML, then printed to PDF)."""
import html
import json
import os
import re
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = html.escape

DEEP = json.load(open(os.path.join(ROOT, "data/deep_final.json")))["notes"]
QUICK = json.load(open(os.path.join(ROOT, "data/quick_final.json")))["papers"]
GLOSSARY = json.load(open(os.path.join(ROOT, "data/glossary.json")))
FIGS = json.load(open(os.path.join(ROOT, "figures/manifest.json")))["figures"]
SURVEY = open(os.path.join(ROOT, "data/survey_body.html"), encoding="utf-8").read()

FIG_BY_ID = defaultdict(list)
for f in FIGS:
    FIG_BY_ID[f["id"]].append(f)

CAT_ORDER = ["T1-theory", "T2-states", "T3-circuits", "T4-quantum-hardware"]
CAT_NAME = {
    "T1-theory": "T1 · 理论根基：随机量子化、路径积分与薛定谔桥",
    "T2-states": "T2 · 量子态、波函数与层析",
    "T3-circuits": "T3 · 量子电路合成、编译与纠错",
    "T4-quantum-hardware": "T4 · 量子硬件上的扩散与流模型",
}
CAT_SHORT = {"T1-theory": "理论根基", "T2-states": "量子态/层析",
             "T3-circuits": "电路/纠错", "T4-quantum-hardware": "量子硬件生成"}
CAT_CLASS = {"T1-theory": "c-T1", "T2-states": "c-T2",
             "T3-circuits": "c-T3", "T4-quantum-hardware": "c-T4"}

QCAT_NAME = {
    "T1": "T1 理论根基：随机量子化 · 路径积分 · 薛定谔桥",
    "T2": "T2 量子态、波函数与神经量子态",
    "T3": "T3 多体物理与晶格场论",
    "T4": "T4 量子电路合成、编译与优化",
    "T5": "T5 量子纠错、解码与噪声缓解",
    "T6": "T6 层析、表征与控制",
    "T7": "T7 量子硬件上的生成模型（全量子 / IQP / Born 机）",
    "T8": "T8 混合量子-经典生成模型与应用",
    "T9": "T9 量子流模型、单步采样与整流流",
    "T10": "T10 量子优势、可训练性与理论边界",
}
QCAT_ORDER = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10"]


def qcat_key(x):
    return x["_cat"].split()[0]


assert set(CAT_ORDER) == {m["category"] for m in DEEP}, set(m["category"] for m in DEEP)
assert all(qcat_key(x) in QCAT_NAME for x in QUICK), "unknown quick category"


def badge(imp):
    if imp >= 9:
        c, lab = "#c62828", "里程碑"
    elif imp >= 8:
        c, lab = "#ef6c00", "重要进展"
    elif imp >= 7:
        c, lab = "#455a64", "扎实工作"
    else:
        c, lab = "#78909c", "早期探索"
    return f'<span class="badge" style="background:{c}">{imp:g}&#9733; {lab}</span>'


SUP_E = re.compile(r"e\^\{([^{}]*)\}")
SUP_N = re.compile(r"(?<![\w>])(\d+)\^(\d+)")
SET_L = re.compile(r"\{0,1\}\^L")
SUB_M = re.compile(r"(?<![\w>])([A-Za-zΑ-ωΨψℓ]+)_([A-Za-z0-9Α-ωΨψℓᾱ]+)")


def mathify(s):
    """Escape text, then turn e^{-S} / S_DM / 10^7 into sup/sub HTML."""
    s = E(str(s))
    s = SUP_E.sub(r"e<sup>\1</sup>", s)
    s = SET_L.sub(r"0/1<sup>L</sup>", s)
    s = SUP_N.sub(r"\1<sup>\2</sup>", s)
    s = SUB_M.sub(r"\1<sub>\2</sub>", s)
    return s


def figs_html(pid):
    parts = []
    for f in FIG_BY_ID.get(pid, []):
        rel = "figures/" + f["png"]
        parts.append(
            f'<figure><a href="{rel}" target="_blank"><img loading="lazy" src="{rel}" '
            f'alt="{pid} Figure {f["fig"]}"></a>'
            f'<figcaption>论文原文 Figure {f["fig"]}（第 {f["page"]} 页裁剪）</figcaption></figure>')
    if not parts:
        return ('<p class="nofig">该论文为纯理论推导，无自有插图'
                '（文中图号均为引用他文），故本卡不配图。</p>')
    return '<div class="figs">' + "".join(parts) + "</div>"


def deep_card(m, rank):
    i = m["id"]
    cat = m["category"]
    method = m.get("method") or []
    if isinstance(method, list):
        method = "；".join(method)
    rows = [
        ("problem", "问题"), ("method", "方法/机制"), ("training", "训练"),
        ("data", "数据"), ("results", "核心结果"), ("limitations", "不足"),
        ("related", "关联论文"), ("open_source", "开源"),
    ]
    body = "".join(
        f'<tr><th>{lab}</th><td>{mathify(m.get(k, ""))}</td></tr>'
        for k, lab in rows if m.get(k)
    )
    head = (f'<div class="card-head"><span class="rank">#{rank}</span>{badge(m["importance"])}'
            f'<span class="cat {CAT_CLASS[cat]}">{CAT_SHORT[cat]}</span>'
            f'<span class="venue">{E(m["venue"])}</span></div>')
    title = (f'<h3><a href="{m["arxiv_url"]}" target="_blank">{E(m["title"])}</a>'
             f'<span class="zh">{E(m["title_zh"])}</span></h3>')
    authors = m.get("authors") or []
    if authors:
        au = ", ".join(authors[:3]) + (" et al." if len(authors) > 3 else "")
    else:
        au = ""
    meta = (f'<div class="meta">{E(au)} · arXiv <a href="{m["arxiv_url"]}" target="_blank">{i}</a> · '
            f'<a href="{m["pdf_url"]}" target="_blank">PDF</a> · {E(m["inst"])}</div>')
    one = f'<p class="one"><b>一句话：</b>{mathify(m["one_line"])}</p>'
    idea = f'<div class="idea"><b>核心思想：</b>{mathify(m["core_idea"])}</div>'
    return (f'<article class="card" id="{i}">{head}{title}{meta}{one}{idea}'
            f'{figs_html(i)}<table class="detail">{body}</table></article>')


def quick_row(x):
    return (f'<tr><td><a href="https://arxiv.org/abs/{x["id"]}" target="_blank">{E(x["title"][:96])}</a>'
            f'<div class="qid">arXiv {x["id"]}</div></td>'
            f'<td>{x["published"][:7]}<br><span class="qv">{E(x["venue"] or "预印本")}</span></td>'
            f'<td>{E(x["one_line"])}</td></tr>')


CSS = """
body{font-family:"Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif;
  margin:0;background:#f4f6f8;color:#1f2328;line-height:1.7}
.wrap{max-width:1080px;margin:0 auto;padding:24px 18px 70px}
.cover{background:linear-gradient(150deg,#07131f 0%,#0d2233 38%,#123a4d 72%,#1e6f7a 100%);
  color:#fff;border-radius:16px;padding:58px 52px 40px;margin:0 0 26px;position:relative;
  overflow:hidden;page-break-after:always;break-after:page;min-height:calc(100vh - 120px);
  display:flex;flex-direction:column}
.cover:after{content:"";position:absolute;right:-90px;top:-90px;width:320px;height:320px;
  border-radius:50%;background:rgba(255,255,255,.05)}
.cover .kicker{letter-spacing:.32em;font-size:12.5px;opacity:.72;margin-bottom:22px}
.cover h1{font-size:37px;line-height:1.32;margin:0 0 16px;font-weight:800;letter-spacing:.01em}
.cover .sub{font-size:15.5px;opacity:.9;margin:0 0 26px;line-height:1.85}
.cover .rule{width:70px;height:4px;background:#ffb300;border-radius:2px;margin:0 0 28px}
.cover .stats{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:30px}
.cover .stat{background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.20);
  border-radius:12px;padding:12px 18px;min-width:132px}
.cover .stat b{display:block;font-size:24px;font-weight:800}
.cover .stat span{font-size:11.5px;opacity:.82}
.cover .meta-block{margin-top:auto;font-size:12.5px;opacity:.86;line-height:1.95}
.cover .meta-block b{opacity:1}
.cover .cover-date{position:absolute;top:34px;right:44px;font-size:12.5px;opacity:.72}
.toc{background:#fff;border-radius:12px;padding:16px 22px;margin-bottom:20px;
  box-shadow:0 1px 3px rgba(0,0,0,.07);font-size:13.5px}
.toc a{color:#0d4f5c;text-decoration:none;margin-right:14px;white-space:nowrap}
h2.sec{margin:30px 0 12px;padding-left:10px;border-left:5px solid #0d4f5c;font-size:20px}
.card{background:#fff;border-radius:12px;padding:20px 24px;margin:16px 0;
  box-shadow:0 1px 3px rgba(0,0,0,.07)}
.card-head{display:flex;align-items:center;gap:9px;flex-wrap:wrap;margin-bottom:5px}
.rank{font-weight:700;color:#90a4ae}
.badge{color:#fff;border-radius:10px;padding:2px 9px;font-size:11.5px;white-space:nowrap}
.cat{color:#fff;border-radius:10px;padding:2px 9px;font-size:11.5px;white-space:nowrap}
.c-T1{background:#00695c}.c-T2{background:#1565c0}.c-T3{background:#6a1b9a}.c-T4{background:#b71c1c}
.venue{color:#546e7a;font-size:12.5px}
.card h3{margin:5px 0 3px;font-size:17px;line-height:1.5}
.card h3 a{color:#0d2233;text-decoration:none}
.card h3 .zh{display:block;font-size:14px;color:#37474f;font-weight:600;margin-top:2px}
.meta{font-size:11.5px;color:#78909c;margin-bottom:7px}
.meta a{color:#00695c}
.one{background:#fff8e1;border-left:4px solid #ffb300;padding:8px 12px;border-radius:4px;
  font-size:13.5px;margin:9px 0}
.idea{background:#e0f2f1;border-left:4px solid #00695c;padding:9px 12px;border-radius:4px;
  font-size:13.5px;margin:9px 0}
.figs{display:flex;gap:10px;flex-wrap:wrap;margin:10px 0}
.figs figure{margin:0;flex:1 1 46%;max-width:49%}
.figs img{width:100%;border:1px solid #e0e0e0;border-radius:6px;display:block}
.figs figcaption{font-size:10.5px;color:#90a4ae;text-align:center;margin-top:2px}
.nofig{font-size:12px;color:#90a4ae;background:#fafafa;border:1px dashed #cfd8dc;
  border-radius:6px;padding:8px 10px;margin:8px 0}
table.detail{width:100%;border-collapse:collapse;font-size:12.8px;margin-top:6px}
table.detail th{width:74px;text-align:left;color:#fff;background:#0d4f5c;padding:6px 8px;
  vertical-align:top;white-space:nowrap}
table.detail td{padding:6px 10px;border-bottom:1px solid #eceff1;word-break:break-word}
h3.grp{margin:24px 0 4px;padding:9px 14px;background:#e0f2f1;border-radius:8px;
  color:#0d2233;font-size:16px;page-break-after:avoid;break-after:avoid}
table.lo{width:100%;border-collapse:collapse;font-size:11.8px;background:#fff;
  border-radius:8px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.07)}
table.lo th{background:#0d4f5c;color:#fff;padding:7px 8px;text-align:left;font-size:12px}
table.lo td{padding:6px 8px;border-bottom:1px solid #eceff1;vertical-align:top;word-break:break-word}
table.lo tr:hover{background:#eef7f7}
.qid{color:#90a4ae;font-size:10.5px}
.qv{color:#607d8b;font-size:10.5px}
.survey{background:#fff;border-radius:12px;padding:24px 30px;box-shadow:0 1px 3px rgba(0,0,0,.07);
  font-size:13.8px}
.survey h2{color:#0d2233;border-bottom:1px solid #e0f2f1;padding-bottom:4px;margin-top:26px;font-size:18px}
.survey h3{color:#00695c;font-size:15px;margin:18px 0 6px}
.survey h4{color:#0d4f5c;font-size:14px;margin:14px 0 4px}
.survey table{border-collapse:collapse;width:100%;font-size:12.5px;margin:10px 0}
.survey table th{background:#e0f2f1;padding:6px 8px;text-align:left}
.survey table td{border-bottom:1px solid #eceff1;padding:6px 8px;vertical-align:top}
.survey ol,.survey ul{padding-left:22px}
.survey sup{font-size:9px}
.rating-note{margin:0 0 8px;font-size:12.8px;color:#455a64;padding:14px 22px}
.endblock{text-align:center;margin-top:44px;padding:26px 20px;background:#fff;border-radius:12px;
  box-shadow:0 1px 3px rgba(0,0,0,.07)}
.endline{font-size:16px;font-weight:700;color:#0d2233;letter-spacing:.2em;margin-bottom:6px}
.endnote{font-size:11.8px;color:#78909c;line-height:1.8}
footer{text-align:center;color:#90a4ae;font-size:11.5px;margin-top:34px}
@media print{
  body{background:#fff}
  .wrap{max-width:none;padding:0}
  .cover{height:238mm;min-height:0;border-radius:0;margin:0;padding:40px 46px 26px;overflow:hidden}
  .figs figure,table.detail tr{page-break-inside:avoid;break-inside:avoid}
  h3.grp.deep{page-break-before:always;break-before:page}
  h2.sec{page-break-after:avoid}
  table.lo{font-size:10.6px}
  table.lo tr{page-break-inside:avoid;break-inside:avoid}
  .survey{font-size:12.6px;padding:16px 20px}
  .figs img{max-height:62mm;object-fit:contain;width:auto;max-width:100%}
}
"""


def build():
    n_deep = len(DEEP)
    n_quick = len(QUICK)
    n_fig = len(FIGS)
    years = Counter(m["year"] for m in DEEP)
    cats = Counter(m["category"] for m in DEEP)
    n_venue = sum(1 for x in QUICK if x["venue"] and x["venue"] != "预印本")

    parts = ['<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width,initial-scale=1">'
             '<title>扩散、流与量子：生成建模 × 量子物理双向全景（39 篇深读 + 138 篇速览）</title>'
             f'<style>{CSS}</style></head><body><div class="wrap">']

    parts.append(
        '<section class="cover">'
        '<div class="cover-date">2026 年 12 月 3 日</div>'
        '<div class="kicker">TECHNICAL RESEARCH REPORT</div>'
        '<h1>扩散、流与量子<br>生成建模 × 量子物理的双向全景</h1>'
        '<p class="sub">39 篇论文深度解读 · 138 篇速览 · 76 张论文原文插图<br>'
        '理论根基（随机量子化 / 路径积分 / 薛定谔桥）｜AI for Quantum（态 / 电路 / 纠错）｜'
        'Quantum for AI（全量子扩散 / 流匹配 / 量子优势）</p>'
        '<div class="rule"></div>'
        '<div class="stats">'
        '<div class="stat"><b>461</b><span>篇 arXiv 候选（27 组查询）</span></div>'
        f'<div class="stat"><b>{n_deep}</b><span>篇深度解读卡</span></div>'
        f'<div class="stat"><b>{n_quick}</b><span>篇速览条目（10 主题）</span></div>'
        f'<div class="stat"><b>{n_fig}</b><span>张论文原文插图</span></div>'
        '</div>'
        '<div class="meta-block">'
        '<b>摘要</b>　本报告覆盖 2023-01 至 2026-11 的「生成建模 × 量子物理」文献，'
        '按双向地图组织：理论根基梳理 Parisi–Wu 随机量子化与扩散模型的同构及 2026 年的等价性证明；'
        'AI for Quantum 覆盖波函数与密度矩阵生成、相空间层析、电路合成、纠错解码与量子码设计；'
        'Quantum for AI 覆盖全量子扩散谱系、条件化与混合架构、流匹配与单步采样、经典训练量子部署与生成量子优势。'
        '每篇深度卡给出核心思想、问题、方法、训练、数据、结果、不足与开源状态，并附论文原文插图。'
        '<br><b>排序</b>　按对象分四组（理论根基 → 量子态/层析 → 电路/纠错 → 量子硬件生成），'
        '组内按重要性排序；速览表按 10 个主题分组、组内按发表时间倒序。'
        '<br><b>口径</b>　importance 为 1-10 综合评分（原创性/影响力/可信度/工程价值/开源），'
        '9★=里程碑、8★=重要进展、7★=扎实工作；速度、规模与保真度数字均为论文作者报告，未经独立复现。'
        '</div></section>')

    parts.append('<div class="toc"><b>目录：</b>'
                 '<a href="#glossary">术语表（37 条）</a>'
                 '<a href="#rating">评级方法</a>'
                 f'<a href="#deep">深度解读（{n_deep} 篇）</a>'
                 f'<a href="#quick">速览表（{n_quick} 篇）</a>'
                 '<a href="#s0">领域综述</a>'
                 '<a href="#s6">阅读路线</a></div>')

    parts.append('<h2 class="sec" id="glossary">〇、术语表（37 条核心概念）</h2>')
    rows = "".join(f'<tr><th>{E(k)}</th><td>{mathify(v)}</td></tr>' for k, v in GLOSSARY)
    parts.append('<div class="survey"><p>报告正文大量使用领域缩写，首现处已带全称；'
                 '此处集中给出 37 条核心术语的中文解释，按「生成建模 — 量子表示 — 硬件与理论」'
                 '相关度排列。</p>'
                 f'<table class="gloss">{rows}</table></div>')

    parts.append('<div class="survey rating-note" id="rating"><b>评级方法</b>　importance 为 1-10 评分，'
                 '综合五个维度：技术原创性（是否提出新范式/新表示）、后续影响力（被引、复现、后续工作是否沿用）、'
                 '实验可信度（基准权威性与消融完整度）、工程参考价值（能否直接进入量子实验/编译/解码管线）、'
                 '开源程度（代码/权重/许可）。9★=里程碑（开创新范式或给出首个完整证据链），'
                 '8★=重要进展（显著 SOTA、广泛采用或严格理论结果），7★=扎实工作（可靠增量），'
                 '6★ 及以下为背景或早期探索。评分为逐篇全文精读后的主观综合判断，仅用于排序；'
                 '同一星级内按发表时间与实验完整度排序。</div>')

    parts.append(f'<h2 class="sec" id="deep">一、深度解读（{n_deep} 篇，按对象分四组）</h2>')
    rank = 0
    for cat in CAT_ORDER:
        group = [m for m in DEEP if m["category"] == cat]
        group.sort(key=lambda m: (-m["importance"], -m["year"]))
        parts.append(f'<h3 class="grp deep">{CAT_NAME[cat]}（{len(group)} 篇）</h3>')
        for m in group:
            rank += 1
            parts.append(deep_card(m, rank))

    parts.append(f'<h2 class="sec" id="quick">二、速览表（{n_quick} 篇，按 10 个主题分组）</h2>')
    parts.append('<p style="font-size:12.5px;color:#546e7a">速览表按 10 个主题分组、组内按发表时间倒序；'
                 f'venue 取自 arXiv comment/journal_ref（{n_venue} 篇可解析为正式出处），其余标注“预印本”。'
                 '一句话为中文提炼，完整摘要见 arXiv。</p>')
    for c in QCAT_ORDER:
        group = sorted([x for x in QUICK if qcat_key(x) == c],
                       key=lambda x: x["published"], reverse=True)
        parts.append(f'<h3 class="grp">{QCAT_NAME[c]}（{len(group)} 篇）</h3>')
        parts.append('<table class="lo"><tr><th style="width:44%">论文（点击到 arXiv）</th>'
                     '<th style="width:12%">时间 / 出处</th><th>一句话</th></tr>')
        for x in group:
            parts.append(quick_row(x))
        parts.append('</table>')

    parts.append('<h2 class="sec" id="s0">三、领域综述</h2>')
    parts.append('<div class="survey">' + SURVEY + '</div>')

    parts.append('<div class="endblock"><div class="endline">— 报告完 —</div>'
                 f'<div class="endnote">{n_deep} 篇精读笔记（data/deep_final.json）、'
                 f'{n_quick} 篇速览（data/quick_final.json）与 {n_fig} 张插图（figures/）可复用；'
                 '插图为论文原文裁剪，版权归原论文作者，引用请回源 arXiv。'
                 '</div></div>')
    parts.append(f'<footer>生成于 2026-12-03 · 基于逐篇全文精读 · 检索 461 篇 / 深读 {n_deep} 篇 / 速览 {n_quick} 篇</footer>')
    parts.append('</div></body></html>')

    out = os.path.join(ROOT, "REPORT_QUANTUM.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    print("written:", out, os.path.getsize(out), "bytes")
    print("deep:", n_deep, "quick:", n_quick, "figs:", n_fig)
    print("years:", dict(sorted(years.items())), "cats:", dict(cats))


if __name__ == "__main__":
    build()
