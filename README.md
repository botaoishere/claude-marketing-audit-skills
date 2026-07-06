# Claude Marketing Audit Skills

Two [Claude Code](https://claude.com/claude-code) skills that turn **a pasted website URL** into polished, client-ready marketing deliverables:

| Command | Output | What it measures |
| --- | --- | --- |
| `/sidebyside` | **Two** one-page A4 PDFs | How the brand shows up vs 4 competitors, in **AI answers** (ChatGPT/Perplexity) and in **Google search** |
| `/report` | A **Marketing Gap Register** DOCX | A plain-language, screenshot-backed audit of where the site is losing pipeline, with the fix for each gap |

Both produce the same house style: dark-navy/green headers, a client-highlighted column, plain-language copy, and honest, research-backed numbers (never fabricated).

---

## What each skill makes

### `/sidebyside`
Paste a URL and it generates two matched one-pagers:

1. **`<Brand>-Prompt-Analysis.pdf`** - GEO / AI-answer visibility. Each row is a buyer prompt someone types into ChatGPT or Perplexity. A number = the brand appeared in the AI answer at that position (1 = first); a dash = it did not. Benchmarked against the brand's **four direct category peers**.
2. **`<Brand>-Search-Visibility-Analysis.pdf`** - SEO / Google page-1 presence. Each row is a buyer search query. A number = where the brand is named in the ranked "best X" list Google surfaces, or where its own page ranks. Benchmarked against the **four brands that actually own page one** (usually the incumbents, since young challengers rarely rank organically).

The skill profiles the site, builds ~22 buyer prompts and ~22 buyer searches, runs verified research (a researcher plus an independent verifier per row), and renders each table to a single page.

### `/report`
Paste a URL and it generates a **Marketing Gap Register** DOCX: a title page, a one-page gap-summary table, an optional PageSpeed "quick win" lead, then 4-6 sections of validated gaps. Each gap shows **the evidence**, **why it matters** (in lost demos / pipeline), and **the exact fix**, paired with a screenshot of the client's weakness next to a competitor already doing it right.

---

## Requirements

- **Claude Code** (the skills are markdown playbooks Claude executes).
- **Python 3.9+** with the packages in [`requirements.txt`](requirements.txt): `PyMuPDF`, `python-docx`, `Pillow`.
- **Google Chrome or Chromium** (used headless to print the PDFs). Auto-detected on Windows/macOS/Linux; override with the `CHROME_BIN` environment variable.

## Install

```bash
git clone https://github.com/botaoishere/claude-marketing-audit-skills.git
cd claude-marketing-audit-skills
pip install -r requirements.txt

# macOS / Linux
./install.sh
# Windows (PowerShell)
./install.ps1
```

The installer copies `skills/sidebyside` and `skills/report` into your `~/.claude/skills/` folder (`%USERPROFILE%\.claude\skills\` on Windows). Restart Claude Code and the `/sidebyside` and `/report` commands become available.

To install by hand, just copy the two folders under `skills/` into `~/.claude/skills/`.

## Usage

In Claude Code:

```
/sidebyside https://example.com
/report https://example.com
```

Omit the URL and the skill will ask you to paste one. Each skill confirms the competitor set once before running the (multi-minute) research, unless you tell it to "just go".

---

## Using the renderers on their own

The Python renderers work standalone, without Claude, if you already have the data. They are what make the pixel-consistent output.

**One-page visibility table** ([`skills/sidebyside/scripts/prompt_page.py`](skills/sidebyside/scripts/prompt_page.py)):

```bash
python skills/sidebyside/scripts/prompt_page.py data.json
```
`data.json` lists the companies (one flagged as `client_key` for the orange column) and, per row, each brand's `{appears, rank}`. Full schema is documented at the top of [`skills/sidebyside/SKILL.md`](skills/sidebyside/SKILL.md). The font auto-shrinks until the table fits one A4 page.

**Marketing gap register** ([`skills/report/scripts/build_gap_register.py`](skills/report/scripts/build_gap_register.py)):

```bash
python skills/report/scripts/build_gap_register.py register.json out.docx
```
`register.json` holds the title-page copy, an optional PageSpeed lead, and sections of gaps (each with evidence / why / fix and optional screenshots). Full schema is in the script's docstring and [`skills/report/SKILL.md`](skills/report/SKILL.md). Screenshots live in a `shots/` folder next to `register.json`; missing images are skipped so a text-only register still renders.

---

## Repo layout

```
skills/
  sidebyside/
    SKILL.md                  # the /sidebyside playbook
    scripts/prompt_page.py    # HTML -> headless Chrome -> one-page PDF
  report/
    SKILL.md                  # the /report playbook
    scripts/build_gap_register.py   # register.json -> DOCX (python-docx)
install.sh / install.ps1      # copy skills into ~/.claude/skills/
requirements.txt
```

## Notes & conventions

- **No em dashes** in generated copy (a deliberate house style); use commas, colons, mid-dots.
- Numbers are **research-backed, never invented**. If a brand is not clearly present, it is a dash.
- Young / challenger brands are often near-invisible in Google organic, which is why the search PDF benchmarks against the SERP-dominant incumbents rather than the client's direct peers.

## License

[MIT](LICENSE).
