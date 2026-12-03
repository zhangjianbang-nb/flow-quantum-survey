#!/usr/bin/env python3
"""Filter + heuristic score the raw arXiv dump for the flow/diffusion x quantum survey."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "arxiv_raw.json"
OUT = ROOT / "data" / "candidates.json"

# Titles / phrases that are clearly central; force-include with a bonus.
LANDMARKS = [
    "quantum diffusion", "quantum denoising diffusion", "quantum generative diffusion",
    "diffusion model for quantum", "diffusion models for quantum", "diffusion-based quantum",
    "quantum state diffusion", "quantum state generation", "quantum circuit synthesis",
    "quantum circuit generation", "quantum error correction decoding", "quantum state tomography",
    "neural quantum state", "neural quantum states", "quantum monte carlo",
    "flow matching for quantum", "quantum flow model", "normalizing flow quantum",
    "schrodinger bridge quantum", "quantum schrodinger bridge", "stochastic quantization",
    "quantum generative model", "quantum generative models", "quantum-born machine",
    "wavefunction diffusion", "diffusion wavefunction", "quantum many-body generative",
    "generative modeling of quantum", "generative model for quantum", "quantum state preparation",
    "quantum compiling", "quantum compilation", "quantum control diffusion",
]

VENUE_RE = re.compile(
    r"\b(NeurIPS|ICLR|ICML|CVPR|ICCV|ECCV|AAAI|IJCAI|Physical Review|PRL|PRX|PRA|PRB|PRResearch|"
    r"Nature|Science|npj Quantum|Quantum|Quantum Science|SIGGRAPH|TPAMI|TMLR|JMLR|MLST)\b", re.I)
GITHUB_RE = re.compile(r"github\.com/[\w\-]+/[\w\-]+", re.I)

# Off-domain exclusions: hardware/communication/optics papers that merely mention generative.
EXCLUDE_RE = re.compile(
    r"\b(quantum key distribution|quantum cryptography|quantum internet|quantum repeater|"
    r"quantum dot display|quantum dot solar|quantum annealing hardware|superconducting qubit fabrication|"
    r"quantum radar|quantum sensing gravimeter|quantum lidar)\b", re.I)

QUANT_RE = re.compile(
    r"\b(quantum|qubit|wavefunction|wave function|schr[oö]dinger|hamiltonian|fermion|boson|spin|"
    r"many[- ]body|density matrix|entanglement|quantum circuit|vqe|qaoa|tensor network|"
    r"ground state|excited state|state preparation|tomography|error correction|decoherence|"
    r"quantum simulation|quantum chemistry|quantum state|quantum dynamics|quantum field)\b", re.I)
GEN_RE = re.compile(
    r"\b(diffusion|score[- ]based|score matching|denoising|flow matching|normalizing flow|"
    r"generative|rectified flow|schr[oö]dinger bridge|stochastic quantization|variational autoencoder|"
    r"vae|gan|autoregressive|sampling|generator|synthes)\b", re.I)


def score(p):
    text = (p["title"] + " " + p["abstract"] + " " + p["comment"]).lower()
    s = 0.0
    if any(lm in text for lm in LANDMARKS):
        s += 6.0
    if VENUE_RE.search(p["comment"]):
        s += 2.5
    if GITHUB_RE.search(p["abstract"] + " " + p["comment"]):
        s += 1.5
    if re.search(r"\b(first|novel|state-of-the-art|sota|benchmark)\b", text):
        s += 0.8
    if p["published"][:4] >= "2024":
        s += 0.6
    if len(p["query_tags"]) >= 2:
        s += 0.5
    if len(p["abstract"]) > 900:
        s += 0.3
    # both a quantum object and a generative mechanism in the title = strong signal
    if QUANT_RE.search(p["title"]) and GEN_RE.search(p["title"]):
        s += 2.0
    if not GEN_RE.search(text):
        s -= 2.0
    return round(s, 2)


def main():
    data = json.loads(RAW.read_text())
    papers = data["papers"]
    kept = []
    dropped_offdomain = 0
    for p in papers:
        text = (p["title"] + " " + p["abstract"]).lower()
        if EXCLUDE_RE.search(text) and not any(lm in text for lm in LANDMARKS):
            dropped_offdomain += 1
            continue
        if not (QUANT_RE.search(text) and GEN_RE.search(text)):
            continue
        s = score(p)
        if s < 1.5 and not any(lm in text for lm in LANDMARKS):
            continue
        p["score"] = s
        p["is_landmark"] = any(lm in text for lm in LANDMARKS)
        kept.append(p)
    kept.sort(key=lambda x: (-x["score"], x["published"]))
    OUT.write_text(json.dumps({"count": len(kept), "papers": kept}, ensure_ascii=False, indent=1))
    print(f"raw={len(papers)} kept={len(kept)} dropped_offdomain={dropped_offdomain}")
    print(f"landmarks_in_kept={sum(1 for p in kept if p['is_landmark'])}")
    for p in kept[:30]:
        print(f"  {p['score']:5.2f} {p['published'][:10]} {p['id']} {p['title'][:90]}")


if __name__ == "__main__":
    main()
