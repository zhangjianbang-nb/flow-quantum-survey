#!/usr/bin/env python3
"""Make lite digests: abstract + introduction chunk + conclusion chunk."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIG = ROOT / "data" / "digests"
LITE = ROOT / "data" / "digests_lite"
META = ROOT / "data" / "arxiv_raw.json"


def section(text, name):
    """Match '## NAME ...' header with optional suffix."""
    m = re.search(rf"## {name}[^\n]*\n(.*?)(?=\n## |\Z)", text, re.S)
    return m.group(1).strip() if m else ""


def spaced(word):
    return r"\s*".join(word)


def grab_after(text, word, span):
    m = re.search(spaced(word), text, re.I)
    return text[m.end():m.end() + span].strip() if m else ""


def main():
    LITE.mkdir(exist_ok=True)
    meta = {p["id"]: p for p in json.loads(META.read_text())["papers"]}
    for f in sorted(DIG.glob("*.md")):
        aid = f.stem
        t = f.read_text()
        abstract = meta.get(aid, {}).get("abstract", "")
        p1 = section(t, "PAGE 1")
        p2 = section(t, "PAGE 2")
        intro = grab_after(p1, "INTRODUCTION", 1500)
        if len(intro) < 300:
            intro = p2[:1500]
        if len(intro) < 300:
            intro = section(t, "MID PAGE")[:1500]
        last = section(t, "LAST PAGE")
        concl = grab_after(last + "\n" + section(t, "MID PAGE"), "CONCLUSION", 800)
        if len(concl) < 150:
            concl = section(t, "CONCLUSION")[:800]
        if len(concl) < 150:
            concl = last[-800:]
        lite = f"""# {aid} {meta.get(aid, {}).get('title','')}
published {meta.get(aid, {}).get('published','')[:10]} | {meta.get(aid, {}).get('comment','')[:100]}

ABSTRACT: {abstract}

INTRO: {intro}

CONCLUSION: {concl}
"""
        (LITE / f"{aid}.md").write_text(lite)
    sizes = [len(p.read_text()) for p in LITE.glob("*.md")]
    print("lite files:", len(sizes), "min/avg/max chars:", min(sizes), sum(sizes)//len(sizes), max(sizes))


if __name__ == "__main__":
    main()
