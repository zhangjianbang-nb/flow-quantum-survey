#!/usr/bin/env python3
"""Trim stray body-text columns accidentally included at figure-crop margins."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"


def content_bounds(gray):
    ink = (gray < 200)
    h, w = gray.shape
    prof = ink.mean(axis=0)
    # smooth over 15px
    k = np.ones(15) / 15
    sm = np.convolve(prof, k, mode="same")

    def first_content(arr):
        for i, v in enumerate(arr):
            if v > 0.04:
                return i
        return len(arr) - 1

    left = first_content(sm)
    right = w - 1 - first_content(sm[::-1])
    return left, right, prof


def main():
    man = json.load(open(FIG / "manifest.json"))["figures"]
    trimmed = []
    for m in man:
        p = FIG / m["png"]
        im = Image.open(p).convert("RGB")
        a = np.asarray(im.convert("L"))
        h, w = a.shape
        left, right, prof = content_bounds(a)
        # only trim when there is a real gap (>2.5% width) and margin has ink (text)
        ltrim = left > 0.025 * w and prof[:left].mean() > 0.02
        rtrim = (w - 1 - right) > 0.025 * w and prof[right:].mean() > 0.02
        x0 = max(0, left - 4) if ltrim else 0
        x1 = min(w, right + 5) if rtrim else w
        if ltrim or rtrim:
            im.crop((x0, 0, x1, h)).save(p)
            m["w"], m["h"] = x1 - x0, h
            m["trim"] = [int(x0), int(x1)]
            trimmed.append((m["png"], int(x0), int(x1), w))
    json.dump({"figures": man}, open(FIG / "manifest.json", "w"),
              ensure_ascii=False, indent=1)
    print("trimmed", len(trimmed))
    for t in trimmed:
        print(t)


if __name__ == "__main__":
    main()
