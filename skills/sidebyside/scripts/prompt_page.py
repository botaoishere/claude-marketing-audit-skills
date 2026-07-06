# -*- coding: utf-8 -*-
"""Render a one-page Side-by-Side visibility table (HTML -> headless Chrome -> A4 PDF).

Usage: python prompt_page.py <data.json>

The PDF is written to data.json's "out" field (absolute path, or a name resolved
next to the data.json). Font auto-shrinks until the table fits on a single page.
Requires PyMuPDF (fitz) and a Chrome/Chromium install (auto-detected, or set CHROME_BIN).
See the data.json schema in ../SKILL.md.
"""
import json, os, html, subprocess, sys, shutil
import fitz


def find_chrome():
    env = os.environ.get("CHROME_BIN")
    if env and os.path.exists(env):
        return env
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium-browser", "/usr/bin/chromium",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        p = shutil.which(name)
        if p:
            return p
    raise SystemExit("Chrome/Chromium not found. Install it or set CHROME_BIN=/path/to/chrome")


DATA_PATH = os.path.abspath(sys.argv[1])
DATA_DIR = os.path.dirname(DATA_PATH)
DATA = json.load(open(DATA_PATH, encoding="utf-8"))
CHROME = find_chrome()

COMPANIES = DATA["companies"]              # [{key,label}]
KEYS = [c["key"] for c in COMPANIES]
LABEL = {c["key"]: c["label"] for c in COMPANIES}
CLIENT = DATA["client_key"]
RESULTS = DATA["results"]
_out = DATA["out"]
OUT_PDF = _out if os.path.isabs(_out) else os.path.join(DATA_DIR, _out)

NAVY = "#1B365D"; CLIENTBG = "#FDF3E7"; CLIENTHDR = "#E87A1E"
HIT = "#0a7d3c"; MISS = "#c9ced3"; INK = "#1a1a1a"; MUTE = "#5c6670"


def e(x):
    return html.escape(str(x if x is not None else ""))


def build_html(font_pt, pad_v):
    rows = []
    for r in RESULTS:
        by = {a["key"]: a for a in r["appearances"]}
        cells = [f'<td class="prompt">{e(r["prompt"])}</td>']
        for k in KEYS:
            a = by.get(k, {})
            cls = ' class="client-col center"' if k == CLIENT else ' class="center"'
            if a.get("subject"):
                val = '<span class="hit">yes</span>'
            elif a.get("appears") and a.get("rank"):
                val = f'<span class="hit">{a["rank"]}</span>'
            else:
                val = '<span class="miss">&ndash;</span>'
            cells.append(f"<td{cls}>{val}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")

    head_cells = [f'<th style="width:38%">{e(DATA.get("col1", "Buyer Prompt"))}</th>']
    for k in KEYS:
        style = f' style="background:{CLIENTHDR}"' if k == CLIENT else ""
        head_cells.append(f"<th class='center'{style}>{e(LABEL[k])}</th>")

    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 11mm 11mm 9mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: 'Segoe UI', Arial, sans-serif; color:{INK}; margin:0; }}
h1 {{ color:{NAVY}; font-size:19pt; margin:0 0 4px; border-bottom:3px solid {NAVY}; padding-bottom:5px; }}
.intro {{ font-size:9.2pt; color:{MUTE}; margin:7px 0 9px; line-height:1.45; }}
table {{ border-collapse:collapse; width:100%; font-size:{font_pt}pt; }}
th,td {{ border:1px solid #d5dbe0; padding:{pad_v}px 7px; text-align:left; vertical-align:middle; }}
th {{ background:{NAVY}; color:#fff; font-weight:600; font-size:{font_pt + 0.4}pt; }}
tr:nth-child(even) td {{ background:#f4f7f9; }}
td.center, th.center {{ text-align:center; }}
td.center {{ font-weight:700; }}
.client-col {{ background:{CLIENTBG} !important; }}
.hit {{ color:{HIT}; }}
.miss {{ color:{MISS}; font-weight:400; }}
.prompt {{ font-weight:400; }}
.src {{ font-size:7.6pt; color:{MUTE}; margin-top:7px; }}
</style></head><body>
<h1>{e(DATA.get("title", "Side-by-Side Prompt Analysis"))}</h1>
<div class="intro">{DATA["intro"]}</div>
<table>
<tr>{"".join(head_cells)}</tr>
{"".join(rows)}
</table>
<div class="src">{DATA["footer"]}</div>
</body></html>"""


out_html = os.path.join(DATA_DIR, "_prompt_tmp.html")
for font_pt, pad_v in [(8.8, 6), (8.6, 6), (8.3, 5), (8.0, 4), (7.7, 3), (7.4, 3), (7.1, 2)]:
    open(out_html, "w", encoding="utf-8").write(build_html(font_pt, pad_v))
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={OUT_PDF}", f"file:///{out_html}"],
                   capture_output=True, timeout=120)
    n = fitz.open(OUT_PDF).page_count
    print(f"font {font_pt}pt pad {pad_v}px -> {n} page(s)")
    if n == 1:
        break
print("SAVED", OUT_PDF, os.path.getsize(OUT_PDF), "bytes")
