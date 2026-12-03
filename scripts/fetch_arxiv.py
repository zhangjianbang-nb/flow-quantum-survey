#!/usr/bin/env python3
"""Fetch arXiv metadata for the flow/diffusion x quantum mechanics survey.

Runs curl through the local SSH socks5 tunnel (127.0.0.1:1083) because direct
HTTPS to export.arxiv.org is blocked on this host.
"""
import json
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote_plus

PROXY = "socks5h://127.0.0.1:1083"
API = "https://export.arxiv.org/api/query"
NS = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
OUT = Path(__file__).resolve().parent.parent / "data" / "arxiv_raw.json"

DATE = "submittedDate:[202001010000 TO 202612312359]"
QUERIES = [
    # ---- AI for quantum: generative modeling of quantum objects ----
    ('abs:"diffusion model" AND abs:quantum', "ai_diff_quantum"),
    ('abs:"diffusion models" AND abs:"quantum state"', "ai_diff_qstate"),
    ('abs:"generative model" AND abs:"quantum many-body"', "ai_gen_qmb"),
    ('abs:"neural quantum state" AND (abs:diffusion OR abs:flow)', "ai_nqs_gen"),
    ('abs:"flow matching" AND abs:quantum', "ai_fm_quantum"),
    ('abs:"normalizing flow" AND abs:quantum', "ai_nf_quantum"),
    ('abs:"Schrodinger bridge" AND abs:quantum', "ai_sb_quantum"),
    ('abs:"quantum circuit" AND (abs:diffusion OR abs:"generative model")', "ai_qc_gen"),
    ('abs:"quantum error correction" AND abs:diffusion', "ai_qec_diff"),
    ('abs:"quantum state tomography" AND abs:generative', "ai_tomo_gen"),
    ('abs:"quantum control" AND abs:diffusion', "ai_control_diff"),
    ('abs:"quantum chemistry" AND abs:diffusion', "ai_chem_diff"),
    ('abs:"wavefunction" AND abs:"generative model"', "ai_wave_gen"),
    ('abs:"quantum state generation" OR abs:"quantum state preparation" AND abs:generative', "ai_qstate_gen"),
    ('abs:"quantum compiling" OR abs:"quantum circuit synthesis" AND abs:learning', "ai_compile"),
    ('abs:"quantum" AND abs:"score-based"', "ai_score_quantum"),
    ('abs:"quantum" AND abs:"denoising diffusion"', "ai_dd_quantum"),
    ('abs:"quantum" AND abs:"rectified flow"', "ai_rf_quantum"),
    # ---- Quantum for AI: quantum generalizations / quantum-enhanced sampling ----
    ('abs:"quantum diffusion model" OR abs:"quantum diffusion models"', "q_diff_model"),
    ('abs:"quantum generative model" OR abs:"quantum generative models"', "q_gen_model"),
    ('abs:"quantum" AND abs:"flow model"', "q_flow_model"),
    ('abs:"quantum-enhanced" AND abs:"generative"', "q_enhanced_gen"),
    ('abs:"quantum" AND abs:"Boltzmann machine"', "q_boltzmann"),
    # ---- Theory: stochastic quantization / path integral / imaginary time ----
    ('abs:"stochastic quantization" AND abs:"generative"', "th_stoch_quant"),
    ('abs:"path integral" AND abs:"diffusion model"', "th_path_diff"),
    ('abs:"imaginary time" AND abs:"diffusion"', "th_imag_diff"),
    ('abs:"diffusion model" AND abs:"field theory"', "th_field_diff"),
]


def curl_xml(url):
    cmd = ["curl", "-sS", "-m", "60", "--socks5-hostname", "127.0.0.1:1083", url]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"curl failed rc={r.returncode}: {r.stderr[:200]}")
    return r.stdout


def parse_atom(xml_text):
    root = ET.fromstring(xml_text)
    total = root.find("{http://a9.com/-/spec/opensearch/1.1/}totalResults")
    total = int(total.text) if total is not None else 0
    entries = []
    for e in root.findall("a:entry", NS):
        aid = e.find("a:id", NS).text.strip()
        m = re.search(r"abs/([0-9]{4}\.[0-9]{4,5})v?(\d*)", aid)
        if not m:
            continue
        arxiv_id = m.group(1)
        title = " ".join(e.find("a:title", NS).text.split())
        abstract = " ".join(e.find("a:summary", NS).text.split())
        published = e.find("a:published", NS).text.strip()
        updated = e.find("a:updated", NS).text.strip()
        authors = [a.find("a:name", NS).text.strip() for a in e.findall("a:author", NS)]
        cats = [c.get("term") for c in e.findall("a:category", NS)]
        comment_el = e.find("arxiv:comment", NS)
        comment = " ".join(comment_el.text.split()) if comment_el is not None and comment_el.text else ""
        journal_el = e.find("arxiv:journal_ref", NS)
        journal = " ".join(journal_el.text.split()) if journal_el is not None and journal_el.text else ""
        doi_el = e.find("arxiv:doi", NS)
        doi = doi_el.text.strip() if doi_el is not None and doi_el.text else ""
        entries.append({
            "id": arxiv_id,
            "title": title,
            "abstract": abstract,
            "published": published,
            "updated": updated,
            "authors": authors,
            "categories": cats,
            "comment": comment,
            "journal_ref": journal,
            "doi": doi,
        })
    return total, entries


def main():
    db = {}
    stats = {}
    for q, tag in QUERIES:
        query = f"({q}) AND {DATE}"
        start = 0
        per_page = 100
        got = 0
        total = None
        while True:
            url = (f"{API}?search_query={quote_plus(query)}"
                   f"&start={start}&max_results={per_page}&sortBy=submittedDate&sortOrder=descending")
            try:
                total, entries = parse_atom(curl_xml(url))
            except Exception as exc:
                print(f"[{tag}] page start={start} FAILED: {exc}", flush=True)
                break
            for e in entries:
                if e["id"] not in db:
                    e["query_tags"] = [tag]
                    db[e["id"]] = e
                else:
                    db[e["id"]]["query_tags"].append(tag)
            got += len(entries)
            print(f"[{tag}] start={start} got={len(entries)} total={total} accumulated={len(db)}", flush=True)
            start += per_page
            if start >= total or not entries or start >= 300:
                break
            time.sleep(3.0)
        stats[tag] = {"query": q, "total": total, "fetched": got}
        time.sleep(3.0)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"stats": stats, "papers": list(db.values())}, ensure_ascii=False, indent=1))
    print(f"WROTE {OUT} papers={len(db)}")
    for k, v in stats.items():
        print(f"  {k}: total={v['total']} fetched={v['fetched']}")


if __name__ == "__main__":
    main()
