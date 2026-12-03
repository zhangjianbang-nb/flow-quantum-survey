#!/usr/bin/env python3
"""Download arXiv PDFs through the local socks5 tunnel with resume + rate limit."""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "pdfs"


def download(arxiv_id):
    out = PDF_DIR / f"{arxiv_id}.pdf"
    if out.exists() and out.stat().st_size > 20000:
        return "skip", out.stat().st_size
    url = f"https://arxiv.org/pdf/{arxiv_id}"
    cmd = ["curl", "-sSL", "-m", "120", "--socks5-hostname", "127.0.0.1:1083",
           "-o", str(out), url]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        return "fail", r.stderr[:120]
    size = out.stat().st_size if out.exists() else 0
    if size < 20000:
        return "small", size
    return "ok", size


def main():
    ids_file = Path(sys.argv[1])
    raw = ids_file.read_text()
    try:
        ids = json.loads(raw)
        if isinstance(ids, dict):
            ids = ids["ids"]
    except json.JSONDecodeError:
        ids = [l.strip() for l in raw.splitlines() if l.strip() and not l.startswith("#")]
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    ok = skip = fail = 0
    for i, aid in enumerate(ids, 1):
        status, info = download(aid)
        if status in ("ok", "skip"):
            ok += 1
        else:
            fail += 1
            print(f"[{i}/{len(ids)}] {aid} {status} {info}", flush=True)
            continue
        print(f"[{i}/{len(ids)}] {aid} {status} {info}", flush=True)
        if status == "ok":
            time.sleep(2.0)
    print(f"DONE ok={ok} fail={fail} total={len(ids)}")


if __name__ == "__main__":
    main()
