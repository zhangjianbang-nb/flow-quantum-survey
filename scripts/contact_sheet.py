#!/usr/bin/env python3
"""Build labeled contact sheets from figure crops (or arbitrary image lists)."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CELL_W, CELL_H = 620, 380
COLS, ROWS = 3, 3
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def build(files, out_path, cols=COLS, rows=ROWS):
    sheet = Image.new("RGB", (cols * CELL_W, rows * CELL_H + 24 * rows), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(FONT_PATH, 18)
    except Exception:
        font = ImageFont.load_default()
    for i, f in enumerate(files):
        r, c = divmod(i, cols)
        x0, y0 = c * CELL_W, r * (CELL_H + 24)
        label = Path(f).name
        draw.text((x0 + 6, y0 + 2), label, fill="black", font=font)
        im = Image.open(f).convert("RGB")
        im.thumbnail((CELL_W - 8, CELL_H - 8))
        ox = x0 + (CELL_W - im.width) // 2
        oy = y0 + 24 + (CELL_H - im.height) // 2
        sheet.paste(im, (ox, oy))
        draw.rectangle([x0, y0 + 24, x0 + CELL_W - 1, y0 + 24 + CELL_H - 1], outline="gray")
    sheet.save(out_path, quality=88)
    print(out_path, sheet.size)


def main():
    mode = sys.argv[1]
    outdir = ROOT / "figures"
    if mode == "figures":
        man = json.load(open(outdir / "manifest.json"))["figures"]
        files = [str(outdir / m["png"]) for m in man]
    else:
        files = sys.argv[2:]
    per = COLS * ROWS
    for i in range(0, len(files), per):
        build(files[i:i + per], outdir / f"sheet_{mode}_{i // per + 1}.jpg")


if __name__ == "__main__":
    main()
