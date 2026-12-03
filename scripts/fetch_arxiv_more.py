#!/usr/bin/env python3
"""Second pass: fetch the older pages truncated by the 300-result cap, plus
targeted title queries for canonical works, merging into arxiv_raw.json."""
import json
import subprocess
import time
from pathlib import Path
from urllib.parse import quote_plus
import xml.etree.ElementTree as ET
import re

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "arxiv_raw.json"
API = "https://export.arxiv.org/api/query"
NS = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
DATE = "submittedDate:[202206010000 TO 202612312359]"

# (query, tag, start_from, cap)
CONTINUE = [
    ('abs:"text-to-3D"', "3d_text", 300, 600),
    ('abs:"image-to-3D"', "3d_image", 300, 950),
    ('abs:"3D generation" AND abs:diffusion', "3d_diffusion", 300, 500),
    ('abs:"3D Gaussian Splatting" AND abs:generation', "3dgs_gen", 300, 1000),
    ('abs:"3D asset generation" OR abs:"mesh generation"', "3d_asset", 300, 400),
    ('abs:"3D content generation" OR abs:"generative 3D"', "3d_content", 300, 1000),
]
EXTRA = [
    ('ti:"DreamFusion" OR ti:"Magic3D" OR ti:"SyncDreamer" OR ti:"GaussianDreamer" OR ti:"GSGen" OR ti:"Shape-E" OR ti:"Point-E"', "classic_3d"),
    ('ti:"One-2-3-45" OR ti:"TripoSR" OR ti:"TRELLIS" OR ti:"Clay" OR ti:"XCube" OR ti:"GaussianCube" OR ti:"ReconFusion"', "classic_3d2"),
    ('ti:"Text2Room" OR ti:"CityDreamer" OR ti:"Holodeck" OR ti:"LayoutGPT" OR ti:"Get3D" OR ti:"EVA3D" OR ti:"DreamAvatar"', "classic_3d3"),
    ('ti:"SC-GS" OR ti:"Dream-in-4D" OR ti:"DG4D" OR ti:"HexPlane" OR ti:"K-Planes" OR ti:"Nerfies" OR ti:"Spacetime Gaussian"', "classic_4d"),
    ('ti:"Animatable Gaussians" OR ti:"AvatarBooth" OR ti:"SplattingAvatar" OR ti:"Champ" OR ti:"MagicAnimate" OR ti:"AnimateAnyone" OR ti:"AnimateDiff"', "classic_human"),
    ('abs:"dynamic NeRF" AND abs:generation', "dyn_nerf_gen"),
    ('abs:"text-driven" AND abs:"3D"', "text_driven_3d"),
    ('abs:"3D human" AND abs:generation', "human3d_gen"),
    ('abs:"scene generation" AND abs:"3D"', "scene3d_gen"),
    ('abs:"world model" AND abs:"3D"', "world3d"),
]


def curl(url):
    r = subprocess.run(["curl", "-sS", "-m", "60", "--socks5-hostname", "127.0.0.1:1083", url],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:200])
    return r.stdout


def parse(xml_text):
    root = ET.fromstring(xml_text)
    t = root.find("{http://a9.com/-/spec/opensearch/1.1/}totalResults")
    total = int(t.text) if t is not None else 0
    out = []
    for e in root.findall("a:entry", NS):
        aid = e.find("a:id", NS).text.strip()
        m = re.search(r"abs/([0-9]{4}\.[0-9]{4,5})v?(\d*)", aid)
        if not m:
            continue
        cm = e.find("arxiv:comment", NS)
        jm = e.find("arxiv:journal_ref", NS)
        out.append({
            "id": m.group(1),
            "title": " ".join(e.find("a:title", NS).text.split()),
            "abstract": " ".join(e.find("a:summary", NS).text.split()),
            "published": e.find("a:published", NS).text.strip(),
            "updated": e.find("a:updated", NS).text.strip(),
            "authors": [a.find("a:name", NS).text.strip() for a in e.findall("a:author", NS)],
            "categories": [c.get("term") for c in e.findall("a:category", NS)],
            "comment": " ".join(cm.text.split()) if cm is not None and cm.text else "",
            "journal_ref": " ".join(jm.text.split()) if jm is not None and jm.text else "",
            "doi": "",
        })
    return total, out


def main():
    data = json.loads(RAW.read_text())
    db = {p["id"]: p for p in data["papers"]}
    before = len(db)
    jobs = CONTINUE + [(q, tag, 0, 300) for q, tag in EXTRA]
    for q, tag, start0, cap in jobs:
        query = f"({q}) AND {DATE}" if tag not in ("classic_3d", "classic_3d2", "classic_3d3", "classic_4d", "classic_human") else q
        start = start0
        while True:
            url = (f"{API}?search_query={quote_plus(query)}&start={start}&max_results=100"
                   f"&sortBy=submittedDate&sortOrder=descending")
            try:
                total, entries = parse(curl(url))
            except Exception as exc:
                print(f"[{tag}] start={start} FAIL {exc}", flush=True)
                break
            for e in entries:
                if e["id"] in db:
                    if tag not in db[e["id"]].get("query_tags", []):
                        db[e["id"]].setdefault("query_tags", []).append(tag)
                else:
                    e["query_tags"] = [tag]
                    db[e["id"]] = e
            print(f"[{tag}] start={start} got={len(entries)} total={total} db={len(db)}", flush=True)
            start += 100
            if start >= total or not entries or start >= cap:
                break
            time.sleep(2.5)
        time.sleep(2.5)

    data["papers"] = list(db.values())
    data["stats"]["second_pass"] = {"before": before, "after": len(db)}
    RAW.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"WROTE db {before} -> {len(db)}")


if __name__ == "__main__":
    main()
