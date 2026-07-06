# -*- coding: utf-8 -*-
"""Build a Marketing Gap Register DOCX from a register.json.

Usage: python build_gap_register.py <register.json> [out.docx]

register.json schema (see report SKILL.md for the full spec):
  client         : brand name, used in title page + header/footer + output filename
  subtitle       : e.g. "Prepared for <Client>  ·  <one-line positioning>"
  domain         : e.g. "example.com"
  intro_what     : "What this is." paragraph
  intro_how      : "How to use it." paragraph
  benchmark_line : e.g. "benchmarked against A, B, C and D"
  pagespeed      : OPTIONAL lead section (omit the key entirely to skip). Keys:
                   heading, para1, client_image, client_caption, note,
                   compare_intro, compare_a_image, compare_a_caption,
                   compare_b_image, compare_b_caption, closing
  sections       : [{ id, name, blurb?, gaps:[gap] }]
    gap (format "3col"):   {area, priority(High|Medium|Low), format:"3col", title,
                            summary_gap, first_action, evidence, why, fix,
                            hook?, figures?[{path,caption}], extra_figure?{path,caption,width}}
    gap (format "visual"): {area, priority, format:"visual", title, summary_gap, first_action,
                            gap_text, fix_text, hook?, figures?[{path,caption}]}
Image paths are resolved relative to the register.json's directory. Missing images are skipped gracefully.
"""
import json, os, sys
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

REG_PATH = os.path.abspath(sys.argv[1])
ROOT = os.path.dirname(REG_PATH)
REG = json.load(open(REG_PATH, encoding="utf-8"))
CLIENT = REG.get("client") or "Client"

CACHE = os.path.join(ROOT, "_imgcache"); os.makedirs(CACHE, exist_ok=True)
def prep(abspath, max_w=1100, q=73):
    try:
        base = os.path.basename(abspath)
        key = f"{base}.{int(os.path.getmtime(abspath))}.jpg"
        out = os.path.join(CACHE, key)
        if os.path.exists(out): return out
        im = Image.open(abspath)
        if im.mode in ("RGBA","LA","P"):
            bg = Image.new("RGB", im.size, (255,255,255))
            im = im.convert("RGBA"); bg.paste(im, mask=im.split()[-1]); im = bg
        else:
            im = im.convert("RGB")
        if im.width > max_w:
            im = im.resize((max_w, round(im.height*max_w/im.width)), Image.LANCZOS)
        if im.height > im.width * 1.8:
            im = im.crop((0, 0, im.width, int(im.width * 1.7)))
        im.save(out, "JPEG", quality=q, optimize=True)
        return out
    except Exception:
        return abspath

# Palette (dark forest green + teal accent, cream neutrals).
NAVY  = RGBColor(0x14, 0x3B, 0x2E)
TEAL  = RGBColor(0x1C, 0x8A, 0x6A)
RED   = RGBColor(0xC0, 0x39, 0x2B)
AMBER = RGBColor(0xB0, 0x6A, 0x00)
DARK  = RGBColor(0x22, 0x22, 0x22)
GREY  = RGBColor(0x6b, 0x6b, 0x6b)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
NAVY_HEX = "143B2E"; LIGHT = "EEF4F1"; GREEN_BG = "E7F1EC"

doc = Document()
st = doc.styles["Normal"]
st.font.name = "Calibri"; st.font.size = Pt(10.5); st.font.color.rgb = DARK
for s in doc.sections:
    s.left_margin = Inches(0.9); s.right_margin = Inches(0.9)
    s.top_margin = Inches(0.8); s.bottom_margin = Inches(0.8)

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hexcolor); tcPr.append(sh)

def set_cell_margins(cell, top=70, bottom=70, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr(); m = OxmlElement("w:tcMar")
    for tag, val in (("top",top),("bottom",bottom),("start",left),("end",right)):
        e = OxmlElement(f"w:{tag}"); e.set(qn("w:w"), str(val)); e.set(qn("w:type"),"dxa"); m.append(e)
    tcPr.append(m)

def no_borders(table):
    borders = OxmlElement("w:tblBorders")
    for edge in ("top","left","bottom","right","insideH","insideV"):
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"),"none"); e.set(qn("w:sz"),"0"); borders.append(e)
    table._tbl.tblPr.append(borders)

def thin_borders(table, color="C9D3E0"):
    borders = OxmlElement("w:tblBorders")
    for edge in ("top","left","bottom","right","insideH","insideV"):
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"),"single"); e.set(qn("w:sz"),"4"); e.set(qn("w:color"),color); borders.append(e)
    table._tbl.tblPr.append(borders)

def cant_split(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))

def header_row(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))

def p(par, text, size=10.5, bold=False, color=DARK, italic=False, align=None, after=4, before=0, keep_next=False):
    par.paragraph_format.space_after = Pt(after); par.paragraph_format.space_before = Pt(before)
    if keep_next: par.paragraph_format.keep_with_next = True
    if align is not None: par.alignment = align
    r = par.add_run(text); r.bold = bold; r.italic = italic
    r.font.size = Pt(size); r.font.color.rgb = color
    return r

def runs(par, parts, size=10.5, after=4, keep_next=False):
    par.paragraph_format.space_after = Pt(after)
    if keep_next: par.paragraph_format.keep_with_next = True
    for t,b,c in parts:
        r = par.add_run(t); r.bold=b; r.font.size=Pt(size); r.font.color.rgb=c
    return par

def img_dims(path, target_w_in, max_h=4.0):
    try:
        im = Image.open(path); w,h = im.size; ratio = h / w
        dw = target_w_in; dh = dw * ratio
        if dh > max_h: dh = max_h; dw = dh / ratio
        return dw, dh
    except Exception:
        return target_w_in, target_w_in*0.6

def add_figure_pair(figures, col_w=3.25):
    figs = [f for f in figures if f.get("path") and os.path.exists(os.path.join(ROOT, f["path"]))][:2]
    if not figs: return
    t = doc.add_table(rows=2, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER; no_borders(t)
    for row in t.rows: cant_split(row)
    for col in range(2):
        cell = t.cell(0, col); cell.width = Inches(col_w + 0.1)
        ccell = t.cell(1, col); ccell.width = Inches(col_w + 0.1)
        if col >= len(figs): continue
        f = figs[col]; path = prep(os.path.join(ROOT, f["path"])); dw, dh = img_dims(path, col_w)
        par = cell.paragraphs[0]; par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True
        par.add_run().add_picture(path, width=Inches(dw))
        cp = ccell.paragraphs[0]; cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p(cp, f.get("caption", ""), size=8.5, italic=True, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER, after=8)

def add_single_figure(path, caption, width_in=5.6):
    ap = os.path.join(ROOT, path)
    if not os.path.exists(ap): return
    path2 = prep(ap); dw, dh = img_dims(path2, width_in, max_h=6.5)
    par = doc.add_paragraph(); par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.keep_with_next = True; par.paragraph_format.space_after = Pt(2)
    par.add_run().add_picture(path2, width=Inches(dw))
    cp = doc.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p(cp, caption, size=8.5, italic=True, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)

def hrule(color="2E7D5B", size=18, keep_next=False):
    par = doc.add_paragraph(); pPr = par._p.get_or_add_pPr()
    pb = OxmlElement("w:pBdr"); bo = OxmlElement("w:bottom")
    bo.set(qn("w:val"),"single"); bo.set(qn("w:sz"),str(size)); bo.set(qn("w:space"),"1"); bo.set(qn("w:color"),color)
    pb.append(bo); pPr.append(pb); par.paragraph_format.space_after = Pt(2)
    if keep_next: par.paragraph_format.keep_with_next = True

PRI_COLOR = {"High": RED, "Medium": AMBER, "Low": GREY}

def add_header_footer(section):
    tag = f"{CLIENT}   ·   Marketing Gap Register   ·   Confidential"
    hp = section.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = hp.add_run(tag); r.font.size = Pt(8); r.font.color.rgb = GREY
    fp = section.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run(tag + "   ·   Page "); r.font.size = Pt(8); r.font.color.rgb = GREY
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), "PAGE")
    run = OxmlElement("w:r"); rpr = OxmlElement("w:rPr")
    sz = OxmlElement("w:sz"); sz.set(qn("w:val"),"16"); rpr.append(sz); run.append(rpr)
    t = OxmlElement("w:t"); t.text = "1"; run.append(t); fld.append(run); fp._p.append(fld)

for s in doc.sections:
    add_header_footer(s)

# ================= TITLE PAGE =================
sp_ = doc.add_paragraph(); sp_.paragraph_format.space_before = Pt(70)
p(sp_, "MARKETING GAP REGISTER", size=27, bold=True, color=NAVY, align=WD_ALIGN_PARAGRAPH.CENTER, after=6)
p(doc.add_paragraph(), REG["subtitle"], size=15, bold=True, color=TEAL, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
p(doc.add_paragraph(), "The validated gaps holding your marketing back, and how we would fix each one", size=12, italic=True, color=DARK, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
p(doc.add_paragraph(), REG["domain"], size=12, bold=True, color=NAVY, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
hrule()
tb = doc.add_table(rows=1, cols=1); tb.alignment = WD_TABLE_ALIGNMENT.CENTER
cell = tb.cell(0,0); cell.width = Inches(6.6); shade(cell, LIGHT); set_cell_margins(cell,160,160,200,200); no_borders(tb)
ip = cell.paragraphs[0]
runs(ip, [("What this is.  ", True, NAVY), (REG["intro_what"], False, DARK)], size=10.5, after=6)
ip2 = cell.add_paragraph()
runs(ip2, [("How to use it.  ", True, NAVY), (REG["intro_how"], False, DARK)], size=10.5, after=0)
doc.add_paragraph().paragraph_format.space_after = Pt(6)
ngap = sum(len(s["gaps"]) for s in REG["sections"]); nsec = len(REG["sections"])
p(doc.add_paragraph(), f"{ngap} validated gaps  ·  {nsec} areas  ·  {REG.get('benchmark_line','')}",
  size=10, bold=True, color=TEAL, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)

# ================= GAP SUMMARY TABLE =================
sum_h = doc.add_paragraph(); sum_h.paragraph_format.page_break_before = True
p(sum_h, "Gap summary", size=18, bold=True, color=NAVY, after=3, keep_next=True)
p(doc.add_paragraph(), "The whole register at a glance. Detail and proof for every line follow, in the same order.", size=10, italic=True, color=GREY, after=8, keep_next=True)
summary = []; n = 0
for s in REG["sections"]:
    for g in s["gaps"]:
        n += 1; summary.append((n, g["priority"], g["area"], g["summary_gap"], g["first_action"]))
t = doc.add_table(rows=1, cols=5); t.alignment = WD_TABLE_ALIGNMENT.CENTER; thin_borders(t)
widths = [0.4, 0.85, 1.05, 2.75, 1.95]
hdr = t.rows[0]; header_row(hdr); cant_split(hdr)
for i, htext in enumerate(["#", "Priority", "Area", "Validated gap", "First action"]):
    c = hdr.cells[i]; c.width = Inches(widths[i]); shade(c, NAVY_HEX); set_cell_margins(c, 50, 50, 80, 80)
    p(c.paragraphs[0], htext, size=9, bold=True, color=WHITE, after=0)
for row_data in summary:
    r = t.add_row(); cant_split(r)
    for i, val in enumerate(row_data):
        c = r.cells[i]; c.width = Inches(widths[i]); set_cell_margins(c, 40, 40, 80, 80)
        if i == 1: p(c.paragraphs[0], str(val), size=9, bold=True, color=PRI_COLOR.get(val, DARK), after=0)
        elif i == 0: p(c.paragraphs[0], str(val), size=9, bold=True, color=NAVY, after=0)
        else: p(c.paragraphs[0], str(val), size=9, color=DARK, after=0)

# ================= OPTIONAL PAGESPEED LEAD =================
PS = REG.get("pagespeed")
if PS:
    ps_h = doc.add_paragraph(); ps_h.paragraph_format.page_break_before = True
    p(ps_h, PS["heading"], size=18, bold=True, color=NAVY, after=3, keep_next=True); hrule()
    p(doc.add_paragraph(), PS["para1"], size=10.5, color=DARK, after=8, keep_next=True)
    if PS.get("client_image"): add_single_figure(PS["client_image"], PS.get("client_caption", ""), width_in=6.3)
    if PS.get("note"): p(doc.add_paragraph(), PS["note"], size=10.5, color=DARK, after=10)
    if PS.get("compare_intro"): p(doc.add_paragraph(), PS["compare_intro"], size=10.5, bold=True, color=TEAL, after=8, keep_next=True)
    pair = []
    if PS.get("compare_a_image"): pair.append({"path": PS["compare_a_image"], "caption": PS.get("compare_a_caption", "")})
    if PS.get("compare_b_image"): pair.append({"path": PS["compare_b_image"], "caption": PS.get("compare_b_caption", "")})
    if pair: add_figure_pair(pair, col_w=3.3)
    if PS.get("closing"): p(doc.add_paragraph(), PS["closing"], size=10.5, color=DARK, after=0)

# ================= SECTIONS =================
gn = 0
for si, s in enumerate(REG["sections"]):
    sec_h = doc.add_paragraph()
    if si == 0: sec_h.paragraph_format.page_break_before = True
    else: sec_h.paragraph_format.space_before = Pt(18)
    p(sec_h, f"{s['id']}.  {s['name']}", size=17, bold=True, color=NAVY, after=2, keep_next=True)
    if s.get("blurb"): p(doc.add_paragraph(), s["blurb"], size=10.5, italic=True, color=GREY, after=6, keep_next=True)
    hrule(keep_next=True)
    for g in s["gaps"]:
        gn += 1
        hp = doc.add_paragraph(); hp.paragraph_format.space_before = Pt(12); hp.paragraph_format.space_after = Pt(4)
        hp.paragraph_format.keep_with_next = True
        runs(hp, [(f"{gn}.  ", True, TEAL), (g["title"], True, NAVY)], size=12.5)
        if g.get("format") == "visual":
            t = doc.add_table(rows=2, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER; no_borders(t)
            for row in t.rows: cant_split(row)
            for c, txt in ((t.cell(0,0), "THE GAP"), (t.cell(0,1), "HOW TO FIX IT")):
                c.width = Inches(3.35); shade(c, NAVY_HEX); set_cell_margins(c)
                hp2 = c.paragraphs[0]; hp2.paragraph_format.keep_with_next = True
                p(hp2, txt, size=9, bold=True, color=WHITE, after=0)
            bL, bR = t.cell(1,0), t.cell(1,1)
            bL.width = Inches(3.35); bR.width = Inches(3.35); shade(bL, LIGHT); shade(bR, GREEN_BG)
            set_cell_margins(bL); set_cell_margins(bR)
            p(bL.paragraphs[0], g["gap_text"], size=10, color=DARK, after=0)
            fix_txt = g["fix_text"] + ((" " + g.get("hook")) if g.get("hook") else "")
            p(bR.paragraphs[0], fix_txt, size=10, color=DARK, after=0)
            sv = doc.add_paragraph(); sv.paragraph_format.space_before = Pt(3); sv.paragraph_format.keep_with_next = True
            runs(sv, [("Priority: ", True, GREY), (g["priority"].upper(), True, PRI_COLOR.get(g["priority"], GREY))], size=8.5, after=2)
            if g.get("figures"): add_figure_pair(g["figures"])
        else:
            t = doc.add_table(rows=2, cols=3); t.alignment = WD_TABLE_ALIGNMENT.CENTER; thin_borders(t)
            for row in t.rows: cant_split(row)
            header_row(t.rows[0]); hw = [2.5, 1.9, 2.3]
            for i, htext in enumerate(["Validated evidence", "Why it matters", "Recommended fix"]):
                c = t.cell(0, i); c.width = Inches(hw[i]); shade(c, NAVY_HEX); set_cell_margins(c, 50, 50, 90, 90)
                hp2 = c.paragraphs[0]; hp2.paragraph_format.keep_with_next = True
                p(hp2, htext, size=9, bold=True, color=WHITE, after=0)
            vals = [g["evidence"], g["why"], g["fix"] + ((" " + g.get("hook")) if g.get("hook") else "")]
            for i, val in enumerate(vals):
                c = t.cell(1, i); c.width = Inches(hw[i]); set_cell_margins(c, 60, 60, 90, 90)
                if i == 0: shade(c, LIGHT)
                if i == 2: shade(c, GREEN_BG)
                bp = c.paragraphs[0]
                if g.get("extra_figure"): bp.paragraph_format.keep_with_next = True
                p(bp, val, size=9.5, color=DARK, after=0)
            sv = doc.add_paragraph(); sv.paragraph_format.space_before = Pt(3)
            if g.get("extra_figure") or g.get("figures"): sv.paragraph_format.keep_with_next = True
            runs(sv, [("Priority: ", True, GREY), (g["priority"].upper(), True, PRI_COLOR.get(g["priority"], GREY))], size=8.5, after=2)
            if g.get("figures"): add_figure_pair(g["figures"])
            elif g.get("extra_figure"):
                ef = g["extra_figure"]; add_single_figure(ef["path"], ef["caption"], width_in=ef.get("width", 5.6))

safe = "".join(ch for ch in CLIENT if ch.isalnum() or ch in "-_ ").strip().replace(" ", "-")
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, f"{safe}-Marketing-Gap-Register.docx")
doc.save(out)
print("SAVED", out, os.path.getsize(out), "bytes;", gn, "gaps")
