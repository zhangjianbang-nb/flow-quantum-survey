#!/usr/bin/env python3
"""Re-download PDFs that fail pdfinfo validation, with long timeout + retries."""
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "pdfs"


def pages(path):
    r = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True)
    m = re.search(r"Pages:\s+(\d+)", r.stdout)
    return int(m.group(1)) if m else 0


def main():
    ids = sys.argv[1:]
    for aid in ids:
        out = PDF_DIR / f"{aid}.pdf"
        for attempt in range(1, 4):
            tmp = PDF_DIR / f"{aid}.tmp"
            cmd = ["curl", "-sSL", "-m", "900", "--socks5-hostname", "127.0.0.1:1083",
                   "-o", str(tmp), f"https://arxiv.org/pdf/{aid}"]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0:
                print(f"{aid} attempt{attempt} curl rc={r.returncode} {r.stderr.strip()[:120]}", flush=True)
                time.sleep(5)
                continue
            n = pages(tmp)
            if n > 0:
                tmp.replace(out)
                print(f"{aid} OK pages={n} size={out.stat().st_size}", flush=True)
                break
            print(f"{aid} attempt{attempt} INVALID pages=0 size={tmp.stat().st_size}", flush=True)
            tmp.unlink(missing_ok=True)
            time.sleep(5)
        else:
            print(f"{aid} FAILED after 3 attempts", flush=True)


if __name__ == "__main__":
    main()
