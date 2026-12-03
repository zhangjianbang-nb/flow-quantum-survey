#!/usr/bin/env python3
"""Programmatic acceptance checks for the quantum survey PDF/HTML (no numpy/pymupdf)."""
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "REPORT_QUANTUM.pdf"
HTML = ROOT / "REPORT_QUANTUM.html"
INDEX = ROOT / "index.html"
STANDALONE = ROOT / "REPORT_QUANTUM_standalone.html"
DEEP = json.load(open(ROOT / "data/deep_final.json"))["notes"]
QUICK = json.load(open(ROOT / "data/quick_final.json"))["papers"]
FIGS = json.load(open(ROOT / "figures/manifest.json"))["figures"]
GLOSSARY = json.load(open(ROOT / "data/glossary.json"))

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" | " + detail) if detail else ""))
    if not ok:
        fails.append(name)


def pdf_pages():
    r = subprocess.run(["pdfinfo", str(PDF)], capture_output=True, text=True)
    m = re.search(r"Pages:\s+(\d+)", r.stdout)
    return int(m.group(1)) if m else 0


def page_text(pno):
    r = subprocess.run(["pdftotext", "-f", str(pno), "-l", str(pno), str(PDF), "-"],
                       capture_output=True, text=True)
    return r.stdout


def main():
    check("pdf exists", PDF.exists(),
          f"{PDF.stat().st_size/1e6:.1f} MB" if PDF.exists() else "")
    if not PDF.exists():
        print("\nFAILS:", len(fails), fails)
        sys.exit(1)
    n = pdf_pages()
    check("page count >= 40", n >= 40, f"pages={n}")

    p1 = page_text(1).replace("\n", "")
    p2 = page_text(2)
    check("cover has title", "扩散、流与量子" in p1)
    check("cover has stats", "461" in p1 and "39" in p1 and "138" in p1 and "76" in p1)
    check("page2 starts glossary", "术语表" in p2[:200], repr(p2[:60]))

    full = "".join(page_text(i) for i in range(1, n + 1))
    for kw in ["评级方法", "深度解读", "速览表", "领域综述", "阅读路线", "报告完",
               "本报告的边界与口径", "开放问题"]:
        check(f"contains {kw}", kw in full)

    miss = [m["id"] for m in DEEP if m["id"] not in full]
    check("all 39 deep ids present", not miss, str(miss[:5]))
    qmiss = [x["id"] for x in QUICK if x["id"] not in full]
    check("all 138 quick ids present", not qmiss, str(qmiss[:5]))

    figcap = full.count("论文原文 Figure")
    check("76 figure captions", figcap == len(FIGS), f"found={figcap} expected={len(FIGS)}")
    nofig = full.count("该论文为纯理论推导")
    check("1 no-figure note", nofig == 1, f"found={nofig}")

    r = subprocess.run(["pdfimages", "-list", str(PDF)], capture_output=True, text=True)
    n_img = max(0, len([l for l in r.stdout.splitlines()[2:] if l.strip()]))
    check("embedded images >= 70", n_img >= 70, f"images={n_img}")

    # text inside page bounds
    r = subprocess.run(["pdftotext", "-bbox-layout", str(PDF), "-"],
                       capture_output=True, text=True)
    oob = []
    for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)"(.*?)</page>', r.stdout, re.S):
        W, H = float(pm.group(1)), float(pm.group(2))
        for wm in re.finditer(r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)"', pm.group(3)):
            x0, y0, x1, y1 = map(float, wm.groups())
            if x0 < -2 or y0 < -2 or x1 > W + 2 or y1 > H + 2:
                oob.append([round(v) for v in (x0, y0, x1, y1)])
                break
        if len(oob) > 5:
            break
    check("no text out of page bounds", not oob, str(oob[:5]))

    # blank pages (render at 24 dpi)
    tmp = ROOT / "tmp_pages"
    tmp.mkdir(exist_ok=True)
    subprocess.run(["pdftoppm", "-r", "24", "-png", str(PDF), str(tmp / "p")], check=True)
    pages = sorted(tmp.glob("p-*.png"))
    blank = []
    inks = []
    for f in pages:
        a = Image.open(f).convert("L")
        hist = a.histogram()
        ink = sum(hist[:245]) / (a.width * a.height)
        inks.append(ink)
        if ink < 0.004:
            blank.append((f.name, round(ink, 4)))
    check("no blank pages", not blank, str(blank[:6]))
    check("cover is visually dense", inks and inks[0] > 0.3, f"{inks[0]:.3f}" if inks else "")

    # HTML checks
    h = HTML.read_text(encoding="utf-8")
    body = re.sub(r"<style>.*?</style>", "", h, flags=re.S)
    tokens = ["{n_deep}", "{n_quick}", "{n_fig}", "{CSS}", "{pdf}", "{label}", "{rows}"]
    left = [t for t in tokens if t in body]
    check("html has no unresolved template token", not left,
          f"left={left} braces={body.count('{')}")
    refs = re.findall(r'<img[^>]+src="([^"]+)"', h)
    missing = [r for r in refs if not (ROOT / r).exists()]
    check("html img refs all exist", refs and not missing,
          f"refs={len(refs)} missing={missing[:3]}")
    check("39 deep cards in html", h.count('<article class="card"') == len(DEEP),
          f"cards={h.count('<article class=\"card\"')}")
    check("138 quick rows in html", h.count('class="qid"') == len(QUICK),
          f"rows={h.count('class=\"qid\"')}")
    gm = re.search(r'<table class="gloss">(.*?)</table>', h, re.S)
    n_gloss = len(re.findall(r"<tr><th>", gm.group(1))) if gm else 0
    check("37 glossary rows", n_gloss == len(GLOSSARY),
          f"rows={n_gloss} expected={len(GLOSSARY)}")
    check("survey sections s0-s7", all(f'id="s{i}"' in h for i in range(8)))
    check("index.html exists with 39 cards",
          INDEX.exists() and INDEX.read_text(encoding="utf-8").count('<article class="card"') == len(DEEP))
    check("standalone exists and self-contained",
          STANDALONE.exists() and 'src="figures/' not in STANDALONE.read_text(encoding="utf-8"))

    print("\nFAILS:", len(fails))
    if fails:
        print(fails)
        sys.exit(1)


if __name__ == "__main__":
    main()
