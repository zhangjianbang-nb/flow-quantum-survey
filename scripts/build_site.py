#!/usr/bin/env python3
"""Build the GitHub Pages entry (index.html) from the print report HTML."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "REPORT_QUANTUM.html"
OUT = ROOT / "index.html"
PDF = "REPORT_QUANTUM.pdf"

FAVICON = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Crect width='64' height='64' rx='12' fill='%230d2233'/%3E"
    "%3Ctext x='32' y='42' font-size='24' text-anchor='middle' fill='%23ffb300'"
    " font-family='sans-serif' font-weight='bold'%3EQM%3C/text%3E%3C/svg%3E"
)


def pdf_label():
    pdf = ROOT / PDF
    if not pdf.exists():
        return "下载 PDF"
    pages, mb = "?", pdf.stat().st_size / 1e6
    try:
        r = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True)
        m = re.search(r"Pages:\s+(\d+)", r.stdout)
        if m:
            pages = m.group(1)
    except Exception:
        pass
    return f"下载 PDF <small>{pages} 页 · {mb:.0f} MB</small>"


PILL_TMPL = """
<style>
#pdf-pill{{position:fixed;right:18px;bottom:18px;z-index:99;display:flex;gap:8px;
  align-items:center;background:#0d2233;color:#fff;text-decoration:none;
  padding:10px 16px;border-radius:999px;font-size:13px;font-weight:600;
  box-shadow:0 6px 20px rgba(13,34,51,.35);transition:transform .15s ease}}
#pdf-pill:hover{{transform:translateY(-2px)}}
#pdf-pill small{{font-weight:400;opacity:.75;font-size:11px}}
/* mobile-only layout fixes (screen); print/PDF untouched */
@media screen and (max-width:640px){{
  .wrap{{padding:16px 12px 76px}}
  .cover{{padding:34px 22px 28px;min-height:auto}}
  .cover h1{{font-size:27px}}
  .cover .stat{{min-width:calc(50% - 6px);padding:10px 14px}}
  .cover .cover-date{{position:static;margin:0 0 14px;font-size:11.5px}}
  .cover .kicker{{font-size:10.5px;letter-spacing:.18em;margin-bottom:14px}}
  .tscroll{{overflow-x:auto;-webkit-overflow-scrolling:touch}}
  .tscroll table{{min-width:760px}}
  .figs figure{{flex:1 1 100%;max-width:100%}}
  #pdf-pill{{right:12px;bottom:12px;padding:9px 14px;font-size:12px}}
}}
@media print{{#pdf-pill{{display:none}}}}
</style>
<a id="pdf-pill" href="{pdf}" download>{label}</a>
"""

WIDE_TABLES = [
    re.compile(r'(<table class="lo">.*?</table>)', re.S),
    re.compile(r'(<table>.*?</table>)', re.S),
]


def wrap_wide_tables(h: str) -> str:
    for rx in WIDE_TABLES:
        h = rx.sub(lambda m: f'<div class="tscroll">{m.group(1)}</div>', h)
    return h


MOBILE_CSS = """
<style>
/* mobile-only layout fixes (screen); print untouched */
@media screen and (max-width:640px){
  .wrap{padding:16px 12px 76px}
  .cover{padding:34px 22px 28px;min-height:auto}
  .cover h1{font-size:27px}
  .cover .stat{min-width:calc(50% - 6px);padding:10px 14px}
  .cover .cover-date{position:static;margin:0 0 14px;font-size:11.5px}
  .cover .kicker{font-size:10.5px;letter-spacing:.18em;margin-bottom:14px}
  .tscroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
  .tscroll table{min-width:760px}
  .figs figure{flex:1 1 100%;max-width:100%}
}
</style>
"""


def main():
    h = SRC.read_text(encoding="utf-8")
    assert "</body>" in h
    h = wrap_wide_tables(h)
    if 'rel="icon"' not in h:
        h = h.replace("</title>", "</title>"
                      f'<link rel="icon" href="{FAVICON}">', 1)
    # 在线网页版：不挂 PDF 下载按钮，但保留移动端适配
    h = h.replace("</body>", MOBILE_CSS + "</body>", 1)
    OUT.write_text(h, encoding="utf-8")
    print("wrote", OUT.name, len(h), "bytes")


if __name__ == "__main__":
    main()
