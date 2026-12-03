#!/usr/bin/env python3
"""Select ~130 quick-look papers with topic quotas, excluding the 36 deep cards."""
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "arxiv_raw.json"
DEEP = {l.strip() for l in (ROOT / "data" / "deep_ids.txt").read_text().splitlines() if l.strip()}
OUT = ROOT / "data" / "quick.json"

EXCLUDE = re.compile(
    r"\b(4D[- ]flow|4D[- ]CT|4D[- ]MRI|radiotherapy|3D print|3D printing|additive manufactur|"
    r"protein|molecul|crystal|drug discovery|weather|climate|fluid simulation|turbulence|"
    r"SLAM|odometry|pose estimation|LiDAR|panoptic|autonomous driving perception|medical image|"
    r"segmentation|compression|watermark|steganograph|attack|adversarial|federated)\b", re.I)
GEN = re.compile(r"(generat|synthes|text-to-3d|text-to-4d|image-to-3d|image-to-4d|video-to-4d|"
                 r"diffusion|score distillation|gaussian splatting|avatar|animatable|mesh)", re.I)

CATS = [
    ("3d_sds", re.compile(r"score distillation|text-to-3d|dreamfusion|sds", re.I)),
    ("3d_mv", re.compile(r"multi-?view diffusion|novel view synthesis.*3d|zero-?1-?to-?3|single image to 3d", re.I)),
    ("3d_ff", re.compile(r"reconstruction model|feed-?forward|large 3d|instant|triplane", re.I)),
    ("3d_native", re.compile(r"autoregressive|mesh generation|voxel|primitive|3d latent|structured 3d", re.I)),
    ("3d_scene", re.compile(r"scene generation|3d scene|city|layout|world generation|room", re.I)),
    ("4d_repr", re.compile(r"4d gaussian|dynamic gaussian|hexplane|k-planes|deformation field|spacetime|4d representation", re.I)),
    ("4d_sds", re.compile(r"text-to-4d|image-to-4d|4d generation|4d content|4d synthesis|4d scene generation", re.I)),
    ("4d_video", re.compile(r"video diffusion|multi-view video|video-to-4d|4d reconstruction|dynamic 3d reconstruction", re.I)),
    ("4d_human", re.compile(r"avatar|animatable|human generation|human.*gaussian|pose-dependent", re.I)),
    ("4d_physics", re.compile(r"physic|simulat|interaction|dynamics", re.I)),
]
QUOTA = {"3d_sds": 10, "3d_mv": 10, "3d_ff": 14, "3d_native": 12, "3d_scene": 14,
         "4d_repr": 14, "4d_sds": 16, "4d_video": 16, "4d_human": 16, "4d_physics": 8}
TARGET = 130


def cat_of(p):
    text = p["title"] + " " + p["abstract"]
    for name, rx in CATS:
        if rx.search(text):
            return name
    return None


def quality(p):
    text = (p["title"] + " " + p["abstract"] + " " + p["comment"]).lower()
    s = 0.0
    if re.search(r"\b(cvpr|iccv|eccv|neurips|iclr|icml|siggraph|tpami|tog|3dv)\b", text):
        s += 3
    if re.search(r"github\.com/", text):
        s += 1.5
    if re.search(r"\b(state-of-the-art|sota|first)\b", text):
        s += 1
    s += {"2022": 0.2, "2023": 0.6, "2024": 1.0, "2025": 1.4, "2026": 1.2}.get(p["published"][:4], 0)
    if len(p["abstract"]) > 800:
        s += 0.3
    return s


def main():
    papers = json.loads(RAW.read_text())["papers"]
    pool = [p for p in papers if p["id"] not in DEEP and GEN.search(p["title"] + " " + p["abstract"])
            and not EXCLUDE.search(p["title"] + " " + p["abstract"])]
    buckets = defaultdict(list)
    for p in pool:
        c = cat_of(p)
        if c:
            p["_cat"] = c
            p["_q"] = quality(p)
            buckets[c].append(p)
    picked, seen = [], set()
    for cat, quota in QUOTA.items():
        arr = sorted(buckets[cat], key=lambda x: -x["_q"])
        # diversify by year: at most 60% from 2025-2026 per bucket
        recent = [p for p in arr if p["published"][:4] in ("2025", "2026")]
        older = [p for p in arr if p["published"][:4] not in ("2025", "2026")]
        take = []
        n_recent = min(len(recent), int(quota * 0.6))
        take += recent[:n_recent]
        take += older[:quota - len(take)]
        if len(take) < quota:
            take += [p for p in arr if p not in take][:quota - len(take)]
        for p in take:
            if p["id"] not in seen:
                seen.add(p["id"])
                picked.append(p)
    if len(picked) < TARGET:
        rest = sorted([p for p in pool if p["id"] not in seen], key=lambda x: -quality(x))
        picked += rest[:TARGET - len(picked)]
    picked = picked[:TARGET]
    OUT.write_text(json.dumps({"count": len(picked), "papers": picked}, ensure_ascii=False, indent=1))
    by_cat = defaultdict(int)
    by_year = defaultdict(int)
    for p in picked:
        by_cat[p.get("_cat", "misc")] += 1
        by_year[p["published"][:4]] += 1
    print(f"pool={len(pool)} picked={len(picked)}")
    print("by_cat:", dict(by_cat))
    print("by_year:", dict(sorted(by_year.items())))


if __name__ == "__main__":
    main()
