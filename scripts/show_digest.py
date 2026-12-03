#!/usr/bin/env python3
"""Print compact digest views for deep-read note writing (one paper at a time)."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIG = ROOT / "data" / "digests"


def section(text, name):
    m = re.search(rf"## {re.escape(name)}(.*?)(?=\n## |\Z)", text, re.S)
    return (m.group(1).strip() if m else "")


def main():
    ids = sys.argv[1:]
    for aid in ids:
        p = DIG / f"{aid}.md"
        if not p.exists():
            print(f"### {aid} NO DIGEST")
            continue
        t = p.read_text()
        head = t.split("\n## ABSTRACT")[0]
        abstract = section(t, "ABSTRACT (arXiv)")
        page1 = section(t, "PAGE 1 (title/abstract/intro start)")
        method = section(t, "METHOD SECTION HEAD")
        results = section(t, "RESULTS SECTION HEAD")
        concl = section(t, "CONCLUSION")
        mid = section(t, "MID PAGE (method body sample)")
        print("=" * 100)
        print(head)
        print("\n[ABSTRACT]", re.sub(r"\s+", " ", abstract)[:1500])
        print("\n[PAGE1]", re.sub(r"\s+", " ", page1)[:1400])
        print("\n[MID]", re.sub(r"\s+", " ", mid)[:1100])
        print("\n[METHOD]", re.sub(r"\s+", " ", method)[:900])
        print("\n[RESULTS]", re.sub(r"\s+", " ", results)[:800])
        print("\n[CONCL]", re.sub(r"\s+", " ", concl)[:600])


if __name__ == "__main__":
    main()
