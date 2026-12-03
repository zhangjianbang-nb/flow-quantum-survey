#!/usr/bin/env python3
"""Crop Figure bodies (caption + graphic region) from deep-card PDFs.

Strategy: locate caption blocks ("Figure N: ..."), then union the image/drawing
rectangles sitting directly above the caption within the same column, and render
that region at 3x zoom. Output: figures/<id>_fig<N>.png + figures/manifest.json
"""
import json
import re
import sys
from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "pdfs"
OUT_DIR = ROOT / "figures"
CAP_RE = re.compile(r"^(?:Figure|Fig\.)\s*(\d+)\s*[:.\-—]?", re.I)


def graphic_rects(page):
    rects = []
    for info in page.get_images(full=True):
        try:
            r = page.get_image_bbox(info)
        except Exception:
            continue
        if r.width > 20 and r.height > 20:
            rects.append(fitz.Rect(r))
    for d in page.get_drawings():
        r = fitz.Rect(d["rect"])
        if r.width > 30 and r.height > 30:
            rects.append(r)
    return rects


def crop_one(pdf_path, max_figs=2):
    doc = fitz.open(pdf_path)
    pid = pdf_path.stem
    results = []
    for pno in range(min(doc.page_count, 12)):
        page = doc[pno]
        W, H = page.rect.width, page.rect.height
        caps = []
        for b in page.get_text("blocks"):
            text = b[4].strip().replace("\n", " ")
            m = CAP_RE.match(text)
            if m and len(text) > 45:
                caps.append((int(m.group(1)), fitz.Rect(b[:4]), text))
        if not caps:
            continue
        rects = graphic_rects(page)
        for num, cap, text in caps:
            if len(results) >= max_figs:
                break
            # same column test: caption center x decides
            cx = (cap.x0 + cap.x1) / 2
            cands = []
            for r in rects:
                if r.y1 > cap.y0 + 6:          # must be above caption
                    continue
                if r.y0 < 30 or r.y1 < 60:
                    continue
                gap = cap.y0 - r.y1
                if gap > 320:                   # too far above
                    continue
                # horizontal relation: overlap with caption or centered near caption center
                ov = max(0, min(r.x1, cap.x1) - max(r.x0, cap.x0))
                if ov < 0.25 * min(r.width, cap.width) and abs((r.x0 + r.x1) / 2 - cx) > 0.35 * W:
                    continue
                cands.append((gap, r))
            if not cands:
                continue
            cands.sort(key=lambda t: t[0])
            # union all rects within the closest vertical band (same figure cluster)
            best_gap, best = cands[0]
            band = [r for g, r in cands if abs(g - best_gap) < 60]
            u = fitz.Rect(best)
            for r in band:
                u |= r
            u |= cap
            u = fitz.Rect(u.x0 - 6, u.y0 - 6, u.x1 + 6, u.y1 + 6)
            u &= page.rect
            if u.width < 80 or u.height < 60:
                continue
            pix = page.get_pixmap(clip=u, matrix=fitz.Matrix(3, 3), alpha=False)
            out = OUT_DIR / f"{pid}_fig{num}.png"
            pix.save(out)
            results.append({
                "id": pid, "fig": num, "page": pno + 1,
                "png": out.name, "w": pix.width, "h": pix.height,
                "bbox": [round(v, 1) for v in u],
                "caption": text[:180],
            })
    doc.close()
    return results


def main():
    OUT_DIR.mkdir(exist_ok=True)
    manifest = []
    ids = [l.strip() for l in (ROOT / "data/deep_ids.txt").read_text().splitlines()
           if l.strip() and not l.startswith("#")]
    for pid in ids:
        pdf = PDF_DIR / f"{pid}.pdf"
        if not pdf.exists():
            print("MISSING PDF", pid, file=sys.stderr)
            continue
        try:
            res = crop_one(pdf)
        except Exception as e:
            print("FAIL", pid, e, file=sys.stderr)
            continue
        manifest += res
        print(pid, len(res), [r["fig"] for r in res])
    json.dump({"figures": manifest}, open(OUT_DIR / "manifest.json", "w"),
              ensure_ascii=False, indent=1)
    print("total figures:", len(manifest))


if __name__ == "__main__":
    main()
