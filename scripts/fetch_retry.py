#!/usr/bin/env python3
"""Retry-with-backoff fetch for missing landmark IDs + ambiguous title queries."""
import json
import subprocess
import time
from pathlib import Path
from urllib.parse import quote_plus
import xml.etree.ElementTree as ET
import re

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "arxiv_raw.json"
NS = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
API = "https://export.arxiv.org/api/query"

IDS = """2303.11328 2403.02151 2412.01506 2501.12202 2303.05195 2303.13514 2309.00610
2205.12910 2301.09632 2312.06741 2312.12337 2312.03801 2311.18735 2403.15584
2406.05054 2210.04885 2402.13232 2311.16043 2403.14621 2402.05054 2311.18159
2301.13808 2212.08751 2309.03453 2310.15008 2310.08529 2406.13897 2311.07885
2311.06214 2304.06710 2311.16498 2307.04725 2403.12008""".split()

TITLE_QUERIES = [
    'ti:"Animatable Gaussians"',
    'ti:"SC-GS"',
    'ti:"HexPlane"',
    'ti:"K-Planes"',
    'ti:"Dream-in-4D"',
    'ti:"DG4D"',
    'ti:"Spacetime Gaussian"',
    'ti:"GaussianDreamer"',
    'ti:"Clay"',
    'ti:"Text2Room"',
    'ti:"CityDreamer"',
    'ti:"EVA3D"',
    'ti:"PhysDreamer"',
    'ti:"SplattingAvatar"',
]


def curl(url):
    r = subprocess.run(["curl", "-sS", "-m", "60", "--socks5-hostname", "127.0.0.1:1083",
                        "-w", "\n%{http_code}", url], capture_output=True, text=True)
    if r.returncode != 0:
        return None, r.stderr[:120]
    body, _, code = r.stdout.rpartition("\n")
    return (body if code == "200" and body.strip() else None), f"http={code} size={len(body)}"


def parse(xml_text):
    root = ET.fromstring(xml_text)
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
    return out


def fetch_with_retry(url, tag, max_tries=8):
    delay = 45
    for attempt in range(1, max_tries + 1):
        body, info = curl(url)
        if body:
            try:
                return parse(body)
            except Exception as exc:
                print(f"[{tag}] parse fail {exc}", flush=True)
        print(f"[{tag}] attempt {attempt} {info}; backoff {delay}s", flush=True)
        time.sleep(delay)
        delay = min(delay * 1.6, 240)
    return []


def main():
    data = json.loads(RAW.read_text())
    db = {p["id"]: p for p in data["papers"]}
    before = len(db)
    # 1) id_list batch
    entries = fetch_with_retry(f"{API}?id_list={','.join(IDS)}&max_results=100", "idlist")
    for e in entries:
        e.setdefault("query_tags", []).append("idlist")
        if e["id"] in db:
            db[e["id"]].setdefault("query_tags", []).append("idlist")
        else:
            db[e["id"]] = e
    print(f"idlist entries={len(entries)} db={len(db)}", flush=True)
    time.sleep(20)
    # 2) title queries
    for q in TITLE_QUERIES:
        entries = fetch_with_retry(f"{API}?search_query={quote_plus(q)}&max_results=10", q)
        for e in entries:
            e.setdefault("query_tags", []).append("title_q")
            if e["id"] in db:
                db[e["id"]].setdefault("query_tags", []).append("title_q")
            else:
                db[e["id"]] = e
        print(f"[{q}] entries={len(entries)} db={len(db)}", flush=True)
        time.sleep(15)
    data["papers"] = list(db.values())
    data["stats"]["retry_pass"] = {"before": before, "after": len(db)}
    RAW.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"WROTE db {before} -> {len(db)}")


if __name__ == "__main__":
    main()
