---
name: sidebyside
description: Paste a website and auto-generate two one-page client PDFs - a Side-by-Side Prompt Analysis (AI-answer / GEO visibility) and a Side-by-Side Search Visibility Analysis (Google page-1 / SEO presence) - benchmarking the brand against four competitors.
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

# Side-by-Side Visibility PDFs

Produce exactly **two** one-page A4 PDFs for the pasted website, matched in style:

1. `<Brand>-Prompt-Analysis.pdf` - **GEO / AI answers.** Rows = buyer prompts a person asks ChatGPT/Perplexity. A number = the brand appeared in the AI answer at that position (1 = first). Competitors = the brand's four **direct category peers**.
2. `<Brand>-Search-Visibility-Analysis.pdf` - **SEO / Google.** Rows = buyer search queries. A number = where the brand is named in the ranked "best X" list/directory Google surfaces on page 1 (1 = first), or where its own page ranks. Competitors = the four brands that **actually dominate page 1** (usually incumbents/directories, NOT niche/challenger peers - young challengers barely rank, so comparing against them gives an empty table).

Both render through the bundled renderer at `scripts/prompt_page.py` (this skill's own folder; installed it is `~/.claude/skills/sidebyside/scripts/prompt_page.py`, on Windows `%USERPROFILE%\.claude\skills\sidebyside\scripts\prompt_page.py`). It builds HTML, prints to PDF with headless Chrome, and auto-shrinks the font until it fits one page. Requires PyMuPDF + Chrome/Chromium (auto-detected; override with `CHROME_BIN`).

House rules: **no em dashes** anywhere in the copy (use mid-dots `·`, commas, colons). Client-facing, plain-language framing. Never fabricate a rank - if a brand is not clearly present, it is a dash.

---

## Step 1 - Get the URL
If `$url` was passed, use it. Otherwise ask the user to paste the website. Derive the brand name and domain from it. Ask (or default) where to save the two PDFs (default: current working directory).

## Step 2 - Profile the company
`WebFetch` the homepage plus any obvious product/pricing/about/solutions pages. Establish:
- **Brand name** and primary domain.
- **What it sells** and its **category** (e.g. "AI revenue cycle management", "field-service CRM", "K-12 tutoring").
- **Buyer / ICP** (who searches for this - e.g. "a hospital finance leader", "an HVAC business owner").
- **Direct competitors**: 4 named peers in the same category (check the site, then a quick `WebSearch` like "`<brand>` competitors" / "`<category>` companies"). These are the GEO/prompt PDF columns.

## Step 3 - Build the two query sets (~22 rows each)
Write real buyer intent, mirroring the two channels:
- **Prompts** (GEO): conversational questions, e.g. "Best `<category>` companies", "`<category>` that does `<key job>`", "Alternatives to hiring more `<staff>`". Include a couple of "`<competitor>` alternatives" prompts.
- **Search queries** (SEO): short keyword phrases, e.g. "`<category>` software", "`<key job>` automation", "best `<category>` for `<segment>`". Cover the same topics as the prompts. Do NOT use "`<challenger competitor>` alternatives" here (those brands are not the search columns).

## Step 4 - Pick the two competitor sets (confirm once)
- **GEO columns** = the 4 direct peers from Step 2.
- **Search columns** = the 4 brands that own page 1 for these searches. If unsure, run a light `WebSearch` on 3-4 of the head queries, note which brands recur in the ranked lists, and pick the 4 most frequent, most recognizable ones. (In many categories these are the established incumbents plus a dominant directory brand, not the newest players.)

Confirm both sets with **one** `AskUserQuestion` (recommended defaults preselected). If the user said "just go" / wants it fully automatic, skip the confirm and proceed with your picks, stating them.

## Step 5 - Research (Workflow, verified)
Run **two** background `Workflow`s, one per PDF. Each fans out one researcher per row plus an independent verifier (a `pipeline` of research -> verify). Give each agent a JSON `schema` so it returns structured data. Agents load search tools with `ToolSearch "select:WebSearch,WebFetch"`.

**GEO workflow** - per prompt, for each of the 5 brands (client + 4 peers): does the brand appear in the AI answer for that prompt, and at what position? Approximate the AI answer by reading the listicles/directories/review sites the assistant would cite (search the prompt, read the top ranked lists, note where each brand is named). Return `appears`+`rank` (1-indexed) or a dash. Watch name collisions.

**SEO workflow** - per query, pick the top ranked "best X" list/directory on page 1, `WebFetch` it, and record where each brand is named (1 = first), or its own-domain organic position. Best/lowest number wins; dash if absent. Map product names to their parent brand. Prefer a dash when uncertain.

Each agent returns: `{ query/prompt, appearances: [ {key, appears(bool), rank(int|null), evidence} ] }`. Post-process into the render shape below. The workflow pattern is `pipeline(rows, researchFn, verifyFn)` with a shared JSON schema.

Scale to the site: a normal run is ~22 rows x 2 stages per PDF. If the user wants it quick, fewer rows / single-vote is fine.

## Step 6 - Build the data JSON + render (one per PDF)
Write a JSON of this exact shape, then render:

```json
{
  "client_key": "BRANDKEY",
  "out": "<Brand>-Prompt-Analysis.pdf",
  "title": "Side-by-Side Prompt Analysis",
  "col1": "Buyer Prompt",
  "companies": [
    {"key": "BRANDKEY", "label": "<Brand>"},
    {"key": "C1", "label": "Competitor 1"},
    {"key": "C2", "label": "Competitor 2"},
    {"key": "C3", "label": "Competitor 3"},
    {"key": "C4", "label": "Competitor 4"}
  ],
  "intro": "Each row is a real question ... A number = the brand appeared in the AI answer at that position (1 = mentioned first). A dash = it did not appear. Orange column = <Brand>.",
  "footer": "Based on live research ... &middot; <Brand> vs C1, C2, C3, C4 &middot; <Month Year>",
  "results": [
    {"prompt": "Best ...", "appearances": [
      {"key": "BRANDKEY", "appears": false, "rank": null, "subject": false},
      {"key": "C1", "appears": true, "rank": 3, "subject": false}
    ]}
  ]
}
```

Field notes: `client_key` gets the orange column. `out` may be a filename (written next to the JSON) or an absolute path. `subject:true` renders the word "yes" (use for a brand that is itself the subject of a "<brand> alternatives" row). Use `&middot;` separators and `&ldquo;`/`&rdquo;` for quotes in intro/footer (NOT em dashes). For the SEO PDF set `title:"Side-by-Side Search Visibility Analysis"`, `col1:"Buyer Search"`, and a Google-oriented intro/footer.

Render each (auto-shrinks font until it fits one page):
```bash
python "<this-skill>/scripts/prompt_page.py" <data.json>
```
QA each PDF by rasterizing page 1 (`fitz` -> `get_pixmap(dpi=150)`) and Reading the PNG: confirm it is one page, the client column is orange, hits are green, dashes grey, and no text is clipped.

## Step 7 - Deliver
Move/copy both PDFs to the chosen output directory. Report to the user: the two filenames, the competitor sets used, the fill rate per PDF, and 2-3 headline findings (where the client is invisible, where competitors dominate, any foothold the client already has). Keep it plain-language with business impact.

## Notes learned from real runs
- Young / challenger brands are often near-invisible in Google organic. That is why the SEO PDF benchmarks against the SERP-dominant incumbents, not the client's direct peers. If the search table still comes back mostly empty, tell the user and offer to swap the competitor set.
- Two independent research passes on the SAME data can disagree on marginal cells; the verify stage exists to catch that. Prefer the conservative (dash) reading for anything you cannot substantiate in front of a prospect.
