#!/usr/bin/env python3
"""Build one contact sheet of key PDF pages for visual acceptance."""
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "REPORT_3D4D.pdf"
OUT = ROOT / "pages_sheet.jpg"
PAGES = [1, 2, 3, 4, 6, 12, 20, 30, 39, 49, 54]
DPI = 72

tmp = ROOT / "tmp_sheet"
tmp.mkdir(exist_ok=True)
files = []
for p in PAGES:
    pref = tmp / f"pg{p:02d}"
    subprocess.run(["pdftoppm", "-r", str(DPI), "-f", str(p), "-l", str(p),
                    "-png", "-singlefile", str(PDF), str(pref)], check=True)
    files.append(pref.with_suffix(".png"))

ims = [Image.open(f).convert("RGB") for f in files]
cw, ch = ims[0].size
cols, rows = 4, 3
LAB = 26
sheet = Image.new("RGB", (cols * cw, rows * (ch + LAB)), "white")
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
except OSError:
    font = ImageFont.load_default()
for i, (im, p) in enumerate(zip(ims, PAGES)):
    r, c = divmod(i, cols)
    x, y = c * cw, r * (ch + LAB)
    sheet.paste(im, (x, y + LAB))
    d.text((x + 6, y + 4), f"page {p}", fill="black", font=font)
sheet.save(OUT, quality=88)
print(OUT, sheet.size, f"{OUT.stat().st_size/1e6:.2f} MB")
