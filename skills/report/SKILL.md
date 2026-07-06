---
name: report
description: Paste a website and generate a Marketing Gap Register - a plain-language, screenshot-backed marketing audit. Title page + gap summary table + optional PageSpeed lead + sections of validated gaps, each with evidence / why it matters / the fix and a competitor screenshot doing it right. Renders to DOCX (and optionally PDF).
arguments:
  - name: url
    description: The client website (optional; if omitted, ask the user to paste it)
    required: false
allowed_tools:
  - Bash
  - Read
  - Write
  - Edit
  - WebFetch
  - WebSearch
  - AskUserQuestion
  - Workflow
  - ToolSearch
---

# Marketing Gap Register (/report)

Produce `<Client>-Marketing-Gap-Register.docx` for the pasted website via the bundled renderer:

```bash
python "<this-skill>/scripts/build_gap_register.py" <register.json> [out.docx]
```
Installed, the script is at `~/.claude/skills/report/scripts/build_gap_register.py` (Windows: `%USERPROFILE%\.claude\skills\report\scripts\build_gap_register.py`).

The renderer is the source of truth for layout. You supply a `register.json` and a `shots/` folder of screenshots next to it. Missing images are skipped gracefully, so a text-only register still renders. Save the final file to the user's chosen output directory (default: current working directory).

**House rules:**
- **No em dashes** anywhere. Use commas, colons, periods, parentheses, mid-dots.
- **Plain, non-technical language.** Every gap = the evidence, the business impact (lost demos / pipeline / customers), then the exact fix. Talk to the buyer, not to an engineer.
- **Varied, targeted screenshots.** Each gap pairs a screenshot of the client's weakness with a screenshot of a competitor already doing it right. Do not reuse the same shot.
- It is a **sales document**: honest evidence, framed around what would be fixed. Optional per-gap `hook` field adds a short closing pitch line to the fix.

---

## Step 1 - Get the URL
Use `$url` if passed, else ask the user to paste the website. Derive the client name + domain. Ask (or default) where to save the DOCX.

## Step 2 - Recon the site
- `WebFetch` the homepage and crawl the visible nav: product/features, pricing, about, blog/resources, solutions, contact. Note the total page count and site structure.
- Check for `/sitemap.xml` and `/robots.txt`. Note thin content, single-page products, missing service/persona/pricing pages, missing blog, weak titles/meta, no schema, no case studies, weak CTAs, no trust proof, etc.
- Establish: **what they sell, their category, their ICP/buyer, and 3-5 competitors** to benchmark against (from the site, plus a quick `WebSearch` "`<brand>` competitors" / "`<category>` companies"). Confirm the competitor set with the user if unsure (one `AskUserQuestion`).

## Step 3 - Capture screenshots (`shots/` next to register.json)
Use headless Chrome (auto-detected; override with `CHROME_BIN`):
```bash
"$CHROME_BIN" --headless=new --disable-gpu --window-size=1440,2200 --hide-scrollbars \
  --screenshot="shots/<name>.png" "<url>"
```
For a tighter crop, screenshot then crop with PIL/`fitz`. Capture the client's weak areas (one shot per gap) AND a competitor's strong version of the same thing. Keep shots visually varied and legibly zoomed on the relevant element.

**PageSpeed lead (optional, high-impact):** pull mobile scores from the PageSpeed Insights API and/or screenshot the score band.
```bash
curl -s "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=<encoded-url>&strategy=mobile" \
  | python -c "import sys,json;d=json.load(sys.stdin);print(round(d['lighthouseResult']['categories']['performance']['score']*100))"
```
Grab the same for 1-2 competitors so the lead can say "the whole category is slow, this is open ground."

## Step 4 - Find and validate gaps (optionally via Workflow)
Group gaps into 4-6 **sections**, e.g.:
- **Getting found on Google** (no service pages, no persona pages, buried pricing/contact, weak titles/meta, no schema).
- **Building a content engine** (no blog, no comparison pages, nothing for buyers researching on Google/ChatGPT).
- **GEO / AI-answer readiness** (not cited by ChatGPT/Perplexity, no listicle presence, no structured facts). Reuse `/sidebyside` findings here if available.
- **Converting the visit** (weak hero, no proof/case studies, weak or single CTA, no pricing clarity, trust gaps).
- **Speed and technical** (mobile PageSpeed, heavy hero image, render-blocking scripts).

For thoroughness you MAY run a `Workflow` that fans out one auditor per section (and a verifier), each returning structured gaps with evidence. Every gap must be **validated against real evidence** on the site, not assumed. Assign each a priority: High / Medium / Low.

## Step 5 - Write register.json
Schema (matches `build_gap_register.py`):
```json
{
  "client": "Acme Health",
  "subtitle": "Prepared for Acme Health  ·  <one-line positioning>",
  "domain": "acmehealth.com",
  "intro_what": "A plain-language audit of where Acme's marketing is leaving pipeline on the table ...",
  "intro_how": "Each gap gives the evidence, why it costs demos, and the exact fix, next to a screenshot of a competitor already doing it. Start with the High-priority items.",
  "benchmark_line": "benchmarked against Foo, Bar and Baz",
  "pagespeed": {
    "heading": "Start here: the one quick win that lifts everything else",
    "para1": "...", "client_image": "shots/client_ps.png", "client_caption": "...",
    "note": "...", "compare_intro": "The good news: the whole category is slow on a phone ...",
    "compare_a_image": "shots/compA_ps.png", "compare_a_caption": "Competitor A scores 54 on mobile.",
    "compare_b_image": "shots/compB_ps.png", "compare_b_caption": "Competitor B scores 65.",
    "closing": "..."
  },
  "sections": [
    {"id": "A", "name": "Getting found on Google", "blurb": "One-line framing.",
     "gaps": [
       {"area": "Search", "priority": "High", "format": "3col",
        "title": "No page for the searches your buyers actually type",
        "summary_gap": "Every service sits on one homepage; nothing can rank",
        "first_action": "Build focused pages for your top services",
        "evidence": "Your whole product sits on a single homepage. There is no page for 'X', 'Y', or 'Z' ...",
        "why": "The people typing those searches are ready to buy. Today they land on competitors ...",
        "fix": "We would build a small set of focused pages, one per money search, each with proof and a demo button.",
        "hook": "Optional short pitch line appended to the fix.",
        "figures": [
          {"path": "shots/client_features.png", "caption": "Acme: six services compressed into one homepage grid."},
          {"path": "shots/compA_usecase.png", "caption": "Competitor A gives each service its own page."}
        ]}
     ]}
  ]
}
```
Gap block formats:
- `"format": "3col"` - three columns: **Validated evidence** | **Why it matters** | **Recommended fix**. Fields: `evidence`, `why`, `fix`. Add `figures` (a pair of `{path,caption}`) or one `extra_figure` (`{path,caption,width}`).
- `"format": "visual"` - two panels: **THE GAP** | **HOW TO FIX IT**. Fields: `gap_text`, `fix_text`. Use for image-led gaps; add a `figures` pair.
Every gap needs: `area`, `priority` (High/Medium/Low), `title`, `summary_gap` (short, for the summary table), `first_action` (short). Omit `pagespeed` entirely if there is no speed story. Image `path`s are relative to register.json. In the `pagespeed` block, `client_*` = the client's own speed shot/caption and `compare_a_*` / `compare_b_*` = two competitor comparison shots.

Write plain-language copy for every field. Keep `summary_gap` and `first_action` short (they sit in the one-page summary table). Aim for ~12-25 validated gaps across the sections.

## Step 6 - Render + optional PDF
```bash
python "<this-skill>/scripts/build_gap_register.py" register.json "<output-dir>/<Client>-Marketing-Gap-Register.docx"
```
If the user wants a PDF too, convert the DOCX with LibreOffice (`soffice --headless --convert-to pdf`) or Word if available. QA: open/rasterize a couple of pages and confirm the title page, the gap-summary table, the PageSpeed lead (if present), and that screenshots are placed with captions and nothing is clipped.

## Step 7 - Deliver
Report to the user: the DOCX path, the gap count and section list, the competitors benchmarked, and the top 3-5 High-priority gaps in one line each. Keep it business-first.

## Notes
- The dark-green/teal palette, title page, summary table, and per-gap block layouts are all baked into the renderer, do not restyle.
- The `hook` field is the optional close appended to a gap's fix.
- Reuse the `/sidebyside` PDFs as proof inside the "Getting found" and "GEO" sections when they exist for the same client.
