#!/usr/bin/env python3
"""Merge curated quick-look IDs with arXiv metadata and Chinese one-liners."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAND = {p["id"]: p for p in json.loads((ROOT / "data" / "candidates.json").read_text())["papers"]}
IDS = json.loads((ROOT / "data" / "quick_ids.json").read_text())
LINES = json.loads((ROOT / "data" / "quick_lines.json").read_text())

VENUE_PATTERNS = [
    (r"\b(PRL|Phys\.?\s*Rev\.?\s*Lett|Physical Review Letters)\b", "PRL"),
    (r"\b(PRX|Phys\.?\s*Rev\.?\s*X)\b", "PRX"),
    (r"\b(PRA|Phys\.?\s*Rev\.?\s*A)\b", "PRA"),
    (r"\b(PRB|Phys\.?\s*Rev\.?\s*B)\b", "PRB"),
    (r"\b(PRResearch|Phys\.?\s*Rev\.?\s*Research)\b", "PRResearch"),
    (r"\bPhysical Review\b", "Physical Review"),
    (r"\bNature Machine Intelligence\b", "Nature Machine Intelligence"),
    (r"\bNature Communications\b", "Nature Communications"),
    (r"\bNature Physics\b", "Nature Physics"),
    (r"\bNature\b", "Nature"),
    (r"\bnpj Quantum\b", "npj Quantum Information"),
    (r"\bQuantum Science and Technology\b|\bQuantum Sci\.?\s*Technol\.?", "Quantum Sci. Technol."),
    (r"\bQuantum\b(?!\s*(Sci|Mach|Inf))", "Quantum"),
    (r"\bNeurIPS\b|\bNIPS\b", "NeurIPS"),
    (r"\bICLR\b", "ICLR"),
    (r"\bICML\b", "ICML"),
    (r"\bAAAI\b", "AAAI"),
    (r"\bIJCAI\b", "IJCAI"),
    (r"\bCVPR\b", "CVPR"),
    (r"\bICCV\b", "ICCV"),
    (r"\bECCV\b", "ECCV"),
    (r"\bICPR\b", "ICPR"),
    (r"\bTPAMI\b|\bTransactions on Pattern Analysis", "IEEE TPAMI"),
    (r"\bTMLR\b", "TMLR"),
    (r"\bJMLR\b", "JMLR"),
    (r"\bMachine Learning: Science and Technology\b|\bMLST\b", "MLST"),
    (r"\bIEEE Quantum Week\b|\bQCE\b", "IEEE QCE"),
    (r"\bJ\.?\s*Phys\.?\s*Soc\.?\s*Jpn\b", "J. Phys. Soc. Jpn."),
    (r"\bPhysical Review A\b", "PRA"),
    (r"\bSciPost\b", "SciPost"),
    (r"\bJournal of Chemical Physics\b|\bJ\.?\s*Chem\.?\s*Phys\b", "J. Chem. Phys."),
]


def venue_of(p):
    text = (p.get("journal_ref") or "") + " " + (p.get("comment") or "")
    for rx, name in VENUE_PATTERNS:
        if re.search(rx, text, re.I):
            return name
    return "预印本"


def main():
    out = []
    missing = []
    for theme, ids in IDS.items():
        for aid in ids:
            p = CAND.get(aid)
            if not p:
                missing.append(aid)
                continue
            line = LINES.get(aid, "")
            if not line:
                missing.append(aid + " (no one_line)")
            q = dict(p)
            q["_cat"] = theme
            q["_q"] = p.get("score", 0.0)
            q["one_line"] = line
            q["venue"] = venue_of(p)
            q["venue_source"] = "arxiv comment/journal_ref"
            out.append(q)
    (ROOT / "data" / "quick_final.json").write_text(
        json.dumps({"count": len(out), "papers": out}, ensure_ascii=False, indent=1))
    print("quick:", len(out), "missing:", missing[:5])
    from collections import Counter
    print(Counter(x["venue"] for x in out).most_common(12))


if __name__ == "__main__":
    main()
