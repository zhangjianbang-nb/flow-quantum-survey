#!/usr/bin/env python3
"""Merge notes/batch*.json into data/deep_final.json and validate coverage/schema."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"

REQUIRED = ["id", "title", "title_zh", "inst", "year", "venue", "category", "importance",
            "one_line", "core_idea", "problem", "method", "training", "data", "results",
            "limitations", "related", "open_source", "authors", "published", "abstract",
            "arxiv_url", "pdf_url"]


def main():
    ids = [l.strip() for l in (ROOT / "data" / "deep_ids.txt").read_text().splitlines()
           if l.strip() and not l.startswith("#")]
    merged = {}
    for p in sorted(NOTES.glob("batch*.json")):
        for n in json.loads(p.read_text())["notes"]:
            if n["id"] in merged:
                print(f"DUP {n['id']} in {p.name}")
            merged[n["id"]] = n
    missing = [i for i in ids if i not in merged]
    extra = [i for i in merged if i not in ids]
    print(f"ids={len(ids)} merged={len(merged)} missing={missing} extra={extra}")
    bad = []
    for i in ids:
        if i not in merged:
            continue
        n = merged[i]
        for f in REQUIRED:
            v = n.get(f)
            if v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, list) and not v):
                bad.append(f"{i}:{f}")
        if not re.match(r"^T[1-4]-", n.get("category", "")):
            bad.append(f"{i}:category={n.get('category')}")
        if not (isinstance(n.get("importance"), int) and 1 <= n["importance"] <= 10):
            bad.append(f"{i}:importance={n.get('importance')}")
        if len(n.get("method", [])) < 3:
            bad.append(f"{i}:method<3")
    print(f"schema problems: {len(bad)}")
    for b in bad[:40]:
        print("  ", b)
    cats = {}
    for n in merged.values():
        cats[n["category"]] = cats.get(n["category"], 0) + 1
    print("category counts:", cats)
    out = [merged[i] for i in ids if i in merged]
    (ROOT / "data" / "deep_final.json").write_text(json.dumps({"notes": out}, ensure_ascii=False, indent=1))
    print(f"wrote data/deep_final.json ({len(out)} notes)")


if __name__ == "__main__":
    main()
