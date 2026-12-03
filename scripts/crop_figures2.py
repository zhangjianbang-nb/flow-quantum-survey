#!/usr/bin/env python3
"""Crop figure regions from arXiv PDFs without PyMuPDF.

Uses `pdftotext -bbox-layout` for text-block geometry and `pdftoppm` for
rendering. For each "Figure N:" caption block, crops the band between the
nearest text block above and the caption, then trims blank margins by ink
profiling. Output: figures/<id>_fig<N>.png + figures/manifest.json.
"""
import json
import re
import subprocess
import sys

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "pdfs"
OUT_DIR = ROOT / "figures"
DPI = 200
CAP_RE = re.compile(r"^(?:Figure|Fig\.?|FIG\.?)\s*(\d+)\b", re.I)


def blocks_for_page(pdf, pno):
    r = subprocess.run(["pdftotext", "-bbox-layout", "-f", str(pno), "-l", str(pno), str(pdf), "-"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None, []
    m = re.search(r'<page width="([\d.]+)" height="([\d.]+)"', r.stdout)
    if not m:
        return None, []
    W, H = float(m.group(1)), float(m.group(2))
    out = []
    for bm in re.finditer(r"<block ([^>]*)>(.*?)</block>", r.stdout, re.S):
        attrs = dict(re.findall(r'(\w+)="([\d.]+)"', bm.group(1)))
        text = " ".join(re.findall(r"<word[^>]*>([^<]*)</word>", bm.group(2))).strip()
        if not text:
            text = re.sub(r"<[^>]+>", " ", bm.group(2))
            text = re.sub(r"\s+", " ", text).strip()
        out.append({
            "x0": float(attrs.get("xMin", 0)), "y0": float(attrs.get("yMin", 0)),
            "x1": float(attrs.get("xMax", 0)), "y1": float(attrs.get("yMax", 0)),
            "text": text,
        })
    return (W, H), out


def render_page(pdf, pno, tmp):
    r = subprocess.run(["pdftoppm", "-f", str(pno), "-l", str(pno), "-r", str(DPI),
                        "-png", "-singlefile", str(pdf), str(tmp)],
                       capture_output=True, text=True)
    png = Path(str(tmp) + ".png")
    if r.returncode != 0 or not png.exists():
        return None
    return Image.open(png).convert("RGB")


def ink_trim(im):
    bw = im.convert("L").point(lambda v: 255 if v < 200 else 0)
    box = bw.getbbox()
    if box is None:
        return im
    x0, y0, x1, y1 = box
    w, h = im.size
    return im.crop((max(0, x0 - 5), max(0, y0 - 5), min(w, x1 + 6), min(h, y1 + 6)))


def crop_one(pdf_path, max_figs=2):
    pid = pdf_path.stem
    results = []
    r = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True)
    m = re.search(r"Pages:\s+(\d+)", r.stdout)
    npages = int(m.group(1)) if m else 12
    for pno in range(1, min(npages, 20) + 1):
        wh, blocks = blocks_for_page(pdf_path, pno)
        if wh is None or not blocks:
            continue
        W, H = wh
        caps = []
        for b in blocks:
            m = CAP_RE.match(b["text"])
            if m and len(b["text"]) > 45:
                caps.append((int(m.group(1)), b))
        if not caps:
            continue
        page_im = None
        for num, cap in caps:
            if len(results) >= max_figs:
                break
            colw = cap["x1"] - cap["x0"]
            # nearest wide body-text block above the caption (skip figure labels)
            body = [b for b in blocks
                    if b is not cap and b["y1"] <= cap["y0"] - 1
                    and b["x1"] > cap["x0"] and b["x0"] < cap["x1"]
                    and (b["x1"] - b["x0"]) > 0.5 * colw
                    and len(b["text"]) > 60]
            body.sort(key=lambda b: b["y1"])
            if body:
                y_top = body[-1]["y1"] + 3
            else:
                y_top = max(0, cap["y0"] - 520)
            if cap["y0"] - y_top < 70:          # too thin: probably inline caption
                continue
            full_width = (cap["x1"] - cap["x0"]) > 0.72 * W
            x0 = 6 if full_width else max(0, cap["x0"] - 6)
            x1 = W - 6 if full_width else min(W, cap["x1"] + 6)
            if page_im is None:
                tmp = OUT_DIR / f"tmp_{pid}_{pno}"
                page_im = render_page(pdf_path, pno, tmp)
                if page_im is None:
                    break
            s = DPI / 72.0
            box = (int(x0 * s), int(y_top * s), int(x1 * s), int((cap["y1"] + 4) * s))
            box = (max(0, box[0]), max(0, box[1]),
                   min(page_im.width, box[2]), min(page_im.height, box[3]))
            if box[2] - box[0] < 120 or box[3] - box[1] < 90:
                continue
            crop = ink_trim(page_im.crop(box))
            out = OUT_DIR / f"{pid}_fig{num}.png"
            crop.save(out)
            results.append({
                "id": pid, "fig": num, "page": pno,
                "png": out.name, "w": crop.width, "h": crop.height,
                "bbox": [round(v, 1) for v in (x0, y_top, x1, cap["y1"] + 4)],
                "caption": cap["text"][:180],
            })
            print(f"  {pid} fig{num} p{pno} {crop.width}x{crop.height}", flush=True)
    return results


def main():
    OUT_DIR.mkdir(exist_ok=True)
    ids = [l.strip() for l in (ROOT / "data/deep_ids.txt").read_text().splitlines()
           if l.strip() and not l.startswith("#")]
    manifest = []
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
        print(pid, len(res), flush=True)
    for t in OUT_DIR.glob("tmp_*.png"):
        t.unlink(missing_ok=True)
    json.dump({"figures": manifest}, open(OUT_DIR / "manifest.json", "w"),
              ensure_ascii=False, indent=1)
    print("total figures:", len(manifest))


if __name__ == "__main__":
    main()
