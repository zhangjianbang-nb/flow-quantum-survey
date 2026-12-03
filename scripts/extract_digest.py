#!/usr/bin/env python3
"""Build a compact per-paper digest from PDF text: abstract + intro + method +
results + conclusion, so the deep-read can be done without loading full papers."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "pdfs"
DIG_DIR = ROOT / "data" / "digests"
META = ROOT / "data" / "arxiv_raw.json"


def pdf_text(path, first=None, last=None):
    cmd = ["pdftotext", "-layout"]
    if first:
        cmd += ["-f", str(first), "-l", str(first)]
    if last:
        cmd += ["-f", str(last)]
    cmd += [str(path), "-"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def page_count(path):
    r = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True)
    m = re.search(r"Pages:\s+(\d+)", r.stdout)
    return int(m.group(1)) if m else 8


def clean(t):
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def find_section(text, names, span=1400):
    for name in names:
        m = re.search(rf"\n\s*\d?(?:\.\d+)?\s*{name}\b", text, re.I)
        if m:
            return clean(text[m.start():m.start() + span])
    return ""


def main():
    meta = {p["id"]: p for p in json.loads(META.read_text())["papers"]}
    DIG_DIR.mkdir(parents=True, exist_ok=True)
    ids = [l.strip() for l in (ROOT / "data" / "deep_ids.txt").read_text().splitlines() if l.strip()]
    index = []
    for aid in ids:
        pdf = PDF_DIR / f"{aid}.pdf"
        if not pdf.exists() or pdf.stat().st_size < 20000:
            print(f"{aid} MISSING (skipped)", flush=True)
            continue
        n = page_count(pdf)
        head = clean(pdf_text(pdf, first=1))[:2600]
        body_pages = clean(pdf_text(pdf, first=2))[:2600] if n >= 2 else ""
        mid = clean(pdf_text(pdf, first=max(3, n // 3)))[:2400]
        tail = clean(pdf_text(pdf, first=n))[:1600]
        full = clean(pdf_text(pdf))
        method = find_section(full, ["Method", "Methodology", "Approach", "Our Method", "Technical Approach"])
        results = find_section(full, ["Experiments", "Experimental Results", "Results", "Evaluation"])
        concl = find_section(full, ["Conclusion", "Conclusions", "Discussion and Conclusion"], span=900)
        digest = f"""# {aid} | {meta.get(aid, {}).get('title', '')}
published: {meta.get(aid, {}).get('published', '')[:10]} | comment: {meta.get(aid, {}).get('comment', '')[:120]}
authors: {', '.join(meta.get(aid, {}).get('authors', [])[:6])}

## ABSTRACT (arXiv)
{meta.get(aid, {}).get('abstract', '')}

## PAGE 1 (title/abstract/intro start)
{head}

## PAGE 2 (intro)
{body_pages}

## MID PAGE (method body sample)
{mid}

## METHOD SECTION HEAD
{method}

## RESULTS SECTION HEAD
{results}

## CONCLUSION
{concl}

## LAST PAGE
{tail}
"""
        (DIG_DIR / f"{aid}.md").write_text(digest)
        index.append({"id": aid, "title": meta.get(aid, {}).get("title", ""), "pages": n,
                      "digest_chars": len(digest)})
        print(f"{aid} pages={n} digest={len(digest)}")
    (DIG_DIR / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
