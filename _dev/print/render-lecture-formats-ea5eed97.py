# -*- coding: utf-8 -*-
"""Render a lecture record to the house PDF and PPTX."""
import re, os, json, datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
                                Table, TableStyle, PageBreak, KeepTogether, NextPageTemplate,
                                CondPageBreak)

FIGS = {}

class RenderRefused(Exception):
    """The record cannot be rendered as it stands: rendering it would print something false."""


GENERATED_SOURCE = [
    ("decided-by", re.compile(r"(?:^|[.;]\s*)Decided by\s")),
    ("leads-to", re.compile(r"leads to [A-Z][^.;:]{0,60}:")),
    ("empty-parens", re.compile(r"\(\s*\)")),
]


def assert_no_generated_sources(rec):
    """Refuse a record whose source lines carry generated decision-graph text.

    The grammatical test is the refusal: "Decided by ..." at the head of a clause, "leads to X: ..."
    (the generator's join), and an empty "()" placeholder all come from a decision graph, not from a
    reader's source. Measured on the ten-record spot check, this is what separates gl-nlphl (7, 4 and
    3 lines) from every other record.

    The structural test is a notice, not a refusal. Records in the `lines` shape were assumed to have
    no citation slot; the same ten records disproved it, because 3 of the 4 records in that shape cite
    properly (pcs-3c-00 1 of 1 sources with a URL, pcs-1r-04 1 of 1, gl-cancer-anticoag 23 of 25).
    A rule that refused the shape would have stopped three good records to catch one bad one, which is
    the same over-reporting fault as the font assertion. So the shape is reported and the text decides.

    A refusal names the record, section, line and pattern, so the repair has a worklist.
    """
    key = rec.get("key") or "?"
    refused, shaped = [], []
    for i, s in enumerate(rec.get("sections") or []):
        if not isinstance(s, dict):
            continue
        title = clean(s.get("title"))[:44]
        if s.get("lines") and not s.get("blocks"):
            shaped.append(i + 1)
        for j, ln in enumerate(s.get("lines") or []):
            if isinstance(ln, dict):
                for name, rx in GENERATED_SOURCE:
                    if rx.search(str(ln.get("s") or "")):
                        refused.append("%s section %d (%r) line %d: source matches %r"
                                       % (key, i + 1, title, j + 1, name))
        for j, b in enumerate(s.get("blocks") or []):
            if isinstance(b, dict):
                for name, rx in GENERATED_SOURCE:
                    if rx.search(str(b.get("s") or "")):
                        refused.append("%s section %d (%r) block %d: source matches %r"
                                       % (key, i + 1, title, j + 1, name))
    if refused:
        more = " (+%d more)" % (len(refused) - 6) if len(refused) > 6 else ""
        raise RenderRefused("; ".join(refused[:6]) + more)
    if shaped:
        import sys as _sys
        print("NOTICE %s: %d sections in the 'lines' shape (sections %s); sources read as citations, "
              "so the record builds" % (key, len(shaped), ", ".join(map(str, shaped[:8]))), file=_sys.stderr)


def fig_png(fid):
    """Return PNG bytes for a figure id, from the served lecfigs1 store."""
    raw = FIGS.get(fid)
    if not raw:
        return None
    try:
        import io, base64
        from PIL import Image
        data = raw.split(",", 1)[1] if raw.startswith("data:") else raw
        blob = base64.b64decode(data)
        im = Image.open(io.BytesIO(blob)).convert("RGB")
        out = io.BytesIO()
        im.save(out, format="PNG")
        return out.getvalue()
    except Exception:
        return None

RED = colors.HexColor("#B3141F")
DARK = colors.HexColor("#1B2430")
GREY = colors.HexColor("#6B7280")
BODY = colors.HexColor("#333C48")
PALE = colors.HexColor("#F4F5F7")
PALERED = colors.HexColor("#FDF0F0")
FOOT = ("Not medical advice. For personal study by signed-in learners. Figures remain the property "
        "of their sources and are credited in place; do not redistribute.")
EXPORT = "Exported {d}. Personal study copy for signed-in learners."

def clean(s):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s

def first_sentence(s, limit=230):
    s = clean(s)
    m = re.match(r"(.+?[.!?])(\s|$)", s)
    out = m.group(1) if m else s
    if len(out) > limit:
        out = out[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return out

def sentences(s, limit=None):
    s = clean(s)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\"'])", s)
    parts = [p.strip() for p in parts if p.strip()]
    return parts[:limit] if limit else parts

SUP = {"\u2070": "0", "\u00b9": "1", "\u00b2": "2", "\u00b3": "3", "\u2074": "4",
       "\u2075": "5", "\u2076": "6", "\u2077": "7", "\u2078": "8", "\u2079": "9",
       "\u207a": "+", "\u207b": "-"}
SUB = {"\u2080": "0", "\u2081": "1", "\u2082": "2", "\u2083": "3", "\u2084": "4",
       "\u2085": "5", "\u2086": "6", "\u2087": "7", "\u2088": "8", "\u2089": "9"}


def _caret_scripts(s):
    """Write exponents in caret notation, as the served decks do.

    The core font has no superscript nine: U+2079 draws as a solid box. The served
    estate writes "10^9/L", so this renderer writes the same thing rather than
    introducing a typographic change inside a re-render. Raising ordinary digits with
    markup is the better answer and is deliberately not being made tonight; one change
    at a time, or a failure tells you nothing about which change caused it.
    """
    out = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch in SUP:
            j = i
            while j < len(s) and s[j] in SUP:
                j += 1
            out.append("^" + "".join(SUP[c] for c in s[i:j]))
            i = j
        elif ch in SUB:
            j = i
            while j < len(s) and s[j] in SUB:
                j += 1
            out.append("_" + "".join(SUB[c] for c in s[i:j]))
            i = j
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def esc(s):
    t = str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return _caret_scripts(t)

GEN_SOURCE_SIG = re.compile(r"(?:^|[.;]\s*)Decided by\s|leads to [A-Z][^.;:]{0,60}:")


def src_label(s):
    """What a source string is printed under.

    Some records carry generated decision-graph text in the source field: "Decided by X. A leads to
    B: C." It is not a citation and printing it under "Source:" is a false provenance claim. The
    label says what the text actually is, and the text itself is left alone: measured on gl-nlphl,
    88 per cent of that wording appears nowhere else on the page, so deleting it would delete the
    decision content rather than replace a bad reference. What this does not fix: the strings still
    read as machine prose, and the figures those records declare are still not drawn.
    """
    return ("Decision rule (this page's own graph, not a citation)"
            if GEN_SOURCE_SIG.search(clean(s)) else "Source")


def clean_src(s):
    """A source string with an empty bracket pair removed.

    The generator that wrote the decision-graph source lines emitted an empty "()" where a note
    belonged: 69 of them across 23 records, inside the record data rather than the renderer. An
    empty bracket carries nothing, so it is dropped at print time instead of being shown to a
    reader; the underlying string stays as the record has it until the scaffold repair replaces it.
    """
    t = re.sub(r"\s*\(\s*\)", "", clean(s))
    return re.sub(r"\s{2,}", " ", t).strip()


def sec_no(s, i):
    no = s.get("no")
    if isinstance(no, int):
        return str(no)
    if isinstance(no, str) and no.strip():
        return no.strip()
    return str(i + 1)

def sec_title(s, i):
    t = clean(s.get("title") or s.get("k") or "")
    return t or ("Section " + sec_no(s, i))

def table_rows(b):
    head = b.get("head") or (b.get("data") or {}).get("head") or []
    rows = b.get("rows") or (b.get("data") or {}).get("rows") or []
    return [clean(h) for h in head], [[clean(c) for c in r] for r in rows]

def clip_words(text, limit):
    text = clean(text)
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "..."

def split_clip(text, limit):
    """Clip at a word boundary and return (printed_head, remainder).

    text[:limit].rsplit() drops the partial word at the boundary, and computing the
    remainder from character `limit` then loses that word entirely. Measuring the
    remainder from the head actually printed keeps every word.
    """
    head = clip_words(text, limit)
    core = head[:-3] if head.endswith("...") else head
    return head, text[len(core):].lstrip()

def record_bits(rec):
    title = clean(rec.get("title") or rec.get("name") or rec.get("key"))
    sub = clip_words(rec.get("sub") or rec.get("audience") or "", 620)
    ev = clip_words(rec.get("current") or "", 620)
    return title, sub, ev

# ---------------------------------------------------------------- PDF
# ---------------------------------------------------------------- algorithm figures
# A decision graph is not a list. Until 16 December 2026 every algorithm figure was drawn as a
# single column of node texts, which is right for a pathway and wrong for a branch: anticoag-peds
# "The Escalation Ladder" shipped as eight consecutive steps, so anticoagulation read as the step
# after haemodynamic compromise rather than the branch taken for the two presentations without it.
# The outline below encodes the graph in text, because text can be checked and a drawing cannot.

def _algo_rows(data):
    """Rows for a decision graph: (root, level, prefix, text, bold).

    Indentation encodes branching, not depth: an unlabelled edge is a sequence, so its child stays
    at the parent's level; a labelled edge steps in and carries its label, except where the node's
    own text already begins with that label (malt writes "Positive: eradication ..." into the node,
    and a naive prefix prints "Positive: Positive:"). A node reached by two routes prints under
    both, because a reader follows a route and not a graph.
    """
    nodes = [n for n in (data.get("nodes") or []) if isinstance(n, dict) and clean(n.get("text"))]
    if not nodes:
        return None
    byid = {}
    for n in nodes:
        byid.setdefault(n.get("id"), n)
    edges = [e for e in (data.get("edges") or [])
             if isinstance(e, dict) and e.get("from") in byid and e.get("to") in byid]
    out, indeg = {}, {}
    for e in edges:
        out.setdefault(e["from"], []).append(e)
        indeg[e["to"]] = indeg.get(e["to"], 0) + 1
    roots = [n.get("id") for n in nodes if n.get("id") not in indeg]
    if not roots:
        roots = [nodes[0].get("id")]
    rows = []

    def emit(nid, level, prefix, path, root, is_root=False, cont=False):
        rows.append(dict(root=root, level=level, prefix=prefix, cont=cont,
                         text=clean(byid[nid].get("text")), bold=is_root))
        for e in out.get(nid, []):
            lab = clean(e.get("label"))
            child = clean(byid[e["to"]].get("text"))
            lvl = level + 1 if lab else level
            pre = ""
            if lab:
                # The record may already carry the condition in the node text ("Positive:
                # eradication ...", "Negative or persistent disease: ..."), in which case the
                # label adds nothing and prefixing it prints "Persistent: Negative or persistent
                # disease". Compare against the head of the text, not just its first word.
                if lab.lower() in child.lower()[:60]:
                    pre = ""
                elif lab.lower() in ("yes", "no"):
                    pre = "If %s: " % lab.lower()
                else:
                    pre = lab[0].upper() + lab[1:] + ": "
            if e["to"] in path:
                rows.append(dict(root=root, level=lvl, prefix="", cont=True,
                                 text="%s (returns to an earlier step)" % child, bold=False))
                continue
            emit(e["to"], lvl, pre, path | {nid}, root, cont=(not lab))

    for r in roots:
        emit(r, 0, "", frozenset(), r, is_root=True)
    return rows


def _algo_style(ss, level, bold):
    key = "alg_%d_%d" % (level, 1 if bold else 0)
    if key not in ss:
        ss[key] = ParagraphStyle(key, parent=ss["cell"], leftIndent=13 * level,
                                 fontName="Helvetica-Bold" if bold else "Helvetica")
    return ss[key]


def _algo_mark_style(ss, level, bold):
    """A continuation row: the arrow hangs in the left margin and the text keeps the row's indent.

    Drawn as a hanging indent inside the row's own paragraph rather than as a second table column,
    because a separate cell aligned its glyph a line below the text it belonged to (measured: the
    arrow sat 14 pt under its row's first line, so it read as belonging to the row beneath).
    """
    key = "alg_%d_%d_c" % (level, 1 if bold else 0)
    if key not in ss:
        ss[key] = ParagraphStyle(key, parent=ss["cell"], leftIndent=13 * level,
                                 firstLineIndent=-11,
                                 fontName="Helvetica-Bold" if bold else "Helvetica")
    return ss[key]


def figure_algorithm(b, data, ss, cap, src, page=A4):
    """Flowables for an algorithm figure, kept together and split only at a root boundary.

    Keep-together is priced on the height the table actually wraps to, not on a row count: the row
    count was a proxy that held only while every figure was short, and the moment a figure grew the
    proxy would have let it split after its header. A figure taller than a page splits at a root
    boundary with the caption repeated as "continued"; only a single root taller than a page splits
    at a row, and that case is printed as a NOTICE rather than passing silently.
    """
    import sys as _sys
    rows = _algo_rows(data)
    if not rows:
        return []
    width = page[0] - 90
    cap_h = (page[1] - 108) - 34 - (26 if cap else 0) - (16 if src else 0)

    def table_for(rs):
        # One column. A continuation row carries the sequence arrow in the left margin by hanging
        # indent, so the arrow shares the row's first line and the indent still means branch.
        body = [[Paragraph(esc("Pathway step"), ss["cellh"])]]
        for r in rs:
            txt = (("<b>%s</b>" % esc(r["prefix"])) if r["prefix"] else "") + esc(r["text"])
            if r.get("cont"):
                txt = '<font color="#6B7280">\u2192</font>  ' + txt
                body.append([Paragraph(txt, _algo_mark_style(ss, r["level"], r["bold"]))])
            else:
                body.append([Paragraph(txt, _algo_style(ss, r["level"], r["bold"]))])
        tb = Table(body, colWidths=[width], repeatRows=1)
        tb.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D7DAE0")),
                                ("BACKGROUND", (0, 0), (-1, 0), PALE),
                                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                                ("TOPPADDING", (0, 0), (-1, -1), 3),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        return tb

    def measure(rs):
        return table_for(rs).wrap(width, 10000)[1] if rs else 0

    groups = []
    for r in rows:
        if not groups or r["root"] != groups[-1][0]["root"]:
            groups.append([r])
        else:
            groups[-1].append(r)

    chunks, cur = [], []
    for g in groups:
        if measure(cur + g) <= cap_h:
            cur = cur + g
            continue
        if cur:
            chunks.append(cur)
            cur = []
        if measure(g) <= cap_h:
            cur = g
            continue
        print("NOTICE figure %r: one root is taller than a page, so it splits inside the branch"
              % (b.get("id") or cap or "?"), file=_sys.stderr)
        part = []
        for r in g:
            if part and measure(part + [r]) > cap_h:
                chunks.append(part)
                part = []
            part.append(r)
        cur = part
    if cur:
        chunks.append(cur)

    out = []
    for i, ch in enumerate(chunks):
        grp = []
        if cap:
            grp.append(Paragraph(esc(cap + (" (continued)" if i else "")), ss["h3"]))
        grp.append(table_for(ch))
        if i == len(chunks) - 1 and src:
            grp.append(Paragraph(esc(src_label(src)) + ": " + esc(src), ss["src"]))
        grp.append(Spacer(1, 6))
        out.append(KeepTogether(grp))
    return out


def build_pdf(rec, path, total_pages=None, probe=False):
    assert_no_generated_sources(rec)
    title, sub, ev = record_bits(rec)
    ss = {}
    ss["word"] = ParagraphStyle("word", fontName="Helvetica-Bold", fontSize=9, leading=12,
                                textColor=RED, spaceAfter=26)
    ss["h1"] = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=23, leading=29,
                              textColor=DARK, spaceAfter=14)
    ss["sub"] = ParagraphStyle("sub", fontName="Helvetica", fontSize=10.5, leading=15,
                               textColor=BODY, spaceAfter=12)
    ss["ev"] = ParagraphStyle("ev", fontName="Helvetica", fontSize=8.6, leading=12.2,
                              textColor=GREY, spaceAfter=6)
    ss["h2"] = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=13, leading=17,
                              textColor=RED, spaceBefore=16, spaceAfter=7)
    ss["h3"] = ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=10.5, leading=14,
                              textColor=DARK, spaceBefore=8, spaceAfter=4)
    ss["p"] = ParagraphStyle("p", fontName="Helvetica", fontSize=9.5, leading=13.4,
                             textColor=BODY, spaceAfter=6)
    ss["src"] = ParagraphStyle("src", fontName="Helvetica-Oblique", fontSize=7.3, leading=9.6,
                               textColor=GREY, spaceAfter=8)
    ss["li"] = ParagraphStyle("li", parent=ss["p"], leftIndent=12, bulletIndent=2, spaceAfter=4)
    ss["cell"] = ParagraphStyle("cell", fontName="Helvetica", fontSize=8, leading=10.4, textColor=BODY)
    ss["cellh"] = ParagraphStyle("cellh", fontName="Helvetica-Bold", fontSize=8, leading=10.4, textColor=DARK)
    ss["q"] = ParagraphStyle("q", parent=ss["p"], fontName="Helvetica-Bold", spaceBefore=6)
    ss["ref"] = ParagraphStyle("ref", fontName="Helvetica", fontSize=7.8, leading=10.4, textColor=BODY,
                               leftIndent=12, firstLineIndent=-12, spaceAfter=3)

    def wrap2(text, width):
        words, line, out = text.split(), "", []
        for w in words:
            if len(line) + len(w) + 1 > width:
                out.append(line); line = w
            else:
                line = (line + " " + w).strip()
        out.append(line)
        return out[0], " ".join(out[1:])

    FOOT_L1, FOOT_L2 = wrap2(FOOT, 105)

    def footer(canv, doc):
        canv.saveState()
        canv.setFont("Helvetica", 6.8)
        canv.setFillColor(GREY)
        canv.drawString(45, 28, FOOT_L1)
        canv.drawString(45, 19, FOOT_L2)
        if total_pages:
            canv.drawRightString(A4[0] - 45, 24, "%d / %d" % (doc.page, total_pages))
        canv.restoreState()

    def header(canv, doc):
        canv.saveState()
        canv.setFont("Helvetica", 7.4)
        canv.setFillColor(GREY)
        ht = clean(title)
        if len(ht) > 92:
            ht = ht[:92].rsplit(" ", 1)[0] + "..."
        canv.drawString(45, A4[1] - 34, ht)
        canv.setStrokeColor(colors.HexColor("#E3E5E9"))
        canv.setLineWidth(0.5)
        canv.line(45, A4[1] - 40, A4[0] - 45, A4[1] - 40)
        canv.restoreState()
        footer(canv, doc)

    doc = BaseDocTemplate(path, pagesize=A4, leftMargin=45, rightMargin=45,
                          topMargin=58, bottomMargin=44, title=title, author="Hematology Academy")
    cover_frame = Frame(45, 44, A4[0] - 90, A4[1] - 88, id="cover", showBoundary=0)
    body_frame = Frame(45, 44, A4[0] - 90, A4[1] - 108, id="body", showBoundary=0)
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[cover_frame], onPage=footer),
        PageTemplate(id="body", frames=[body_frame], onPage=header),
    ])
    st = []
    st.append(Paragraph("H E M A T O L O G Y&nbsp;&nbsp;&nbsp;&nbsp;A C A D E M Y", ss["word"]))
    st.append(Spacer(1, 40))
    st.append(Paragraph(esc(title), ss["h1"]))
    if sub:
        st.append(Paragraph(esc(sub), ss["sub"]))
    if ev:
        st.append(Paragraph(esc(ev), ss["ev"]))
    st.append(Spacer(1, 18))
    st.append(Paragraph(esc(EXPORT.format(d=datetime.date.today().strftime("%-d %B %Y"))), ss["ev"]))
    st.append(NextPageTemplate("body"))
    st.append(PageBreak())
    full_sub = clean(rec.get("sub") or rec.get("audience") or "")
    if len(full_sub) > 620:
        _head_sub, rest = split_clip(full_sub, 620)
        if len(rest.strip()) > 40:
            st.append(Paragraph(esc(rest.strip()), ss["src"]))
            st.append(Spacer(1, 8))
    full_cur = clean(rec.get("current") or "")
    if len(full_cur) > 620:
        _head_cur, restc = split_clip(full_cur, 620)
        if len(restc.strip()) > 40:
            st.append(Paragraph(esc("Provenance, continued. " + restc.strip()), ss["src"]))
            st.append(Spacer(1, 8))

    obj = [clean(o) for o in (rec.get("objectives") or []) if clean(o)]
    if obj:
        st.append(Paragraph("Learning objectives", ss["h2"]))
        for i, o in enumerate(obj, 1):
            st.append(Paragraph(esc(o), ss["li"], bulletText="%d." % i))
    props = [clean(p) for p in (rec.get("props") or []) if clean(p)]
    if props:
        st.append(Paragraph("Executive summary", ss["h2"]))
        for i, p in enumerate(props, 1):
            st.append(Paragraph(esc(p), ss["li"], bulletText="%d." % i))

    for i, s in enumerate(rec.get("sections") or []):
        head = "%s. %s" % (sec_no(s, i), sec_title(s, i))
        lead = clean(s.get("lead") or "")
        blocks = []
        blocks.append(Paragraph(esc(head), ss["h2"]))
        if lead:
            blocks.append(Paragraph(esc(lead), ss["src"]))
        summ = s.get("summary")
        if isinstance(summ, str):
            summ = [summ]
        summ = [clean(x) for x in (summ or []) if clean(x)]
        if summ:
            inner = [[Paragraph("<b>Section %s in short.</b>" % esc(sec_no(s, i)), ss["cell"])]]
            for x in summ:
                inner.append([Paragraph(esc(x), ss["cell"])])
            tb = Table(inner, colWidths=[A4[0] - 90])
            tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PALE),
                                    ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#DDE0E5")),
                                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
            blocks.append(KeepTogether([tb, Spacer(1, 6)]))
        for ln in (s.get("lines") or []):
            if isinstance(ln, dict):
                blocks.append(Paragraph(esc(clean(ln.get("t"))), ss["p"]))
                if clean(ln.get("s")):
                    blocks.append(Paragraph(esc(src_label(ln.get("s"))) + ": " + esc(clean_src(ln.get("s"))), ss["src"]))
            else:
                blocks.append(Paragraph(esc(clean(ln)), ss["p"]))
        for b in (s.get("blocks") or []):
            t = b.get("t")
            if t == "p":
                blocks.append(Paragraph(esc(clean(b.get("x"))), ss["p"]))
                if clean(b.get("s")):
                    blocks.append(Paragraph(esc(src_label(b.get("s"))) + ": " + esc(clean_src(b.get("s"))), ss["src"]))
            elif t == "h":
                blocks.append(Paragraph(esc(clean(b.get("x"))), ss["h3"]))
            elif t == "ul":
                for it in (b.get("items") or []):
                    blocks.append(Paragraph(esc(clean(it)), ss["li"], bulletText="\u2022"))
                if clean(b.get("s")):
                    blocks.append(Paragraph(esc(src_label(b.get("s"))) + ": " + esc(clean_src(b.get("s"))), ss["src"]))
            elif t == "key":
                rows = [[Paragraph(esc(clean(it.get("n"))), ss["cellh"]), Paragraph(esc(clean(it.get("l"))), ss["cell"])]
                        for it in (b.get("items") or []) if isinstance(it, dict)]
                if rows:
                    tb = Table(rows, colWidths=[70, A4[0] - 90 - 70])
                    tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PALE),
                                            ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#DDE0E5")),
                                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                            ("LEFTPADDING", (0, 0), (-1, -1), 6),
                                            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
                    if clean(b.get("title")):
                        blocks.append(Paragraph(esc(clean(b.get("title"))), ss["h3"]))
                    blocks.append(KeepTogether([tb, Spacer(1, 5)]))
            elif t == "trap":
                items = [clean(x) for x in (b.get("items") or [])]
                if items:
                    inner = [[Paragraph("<b>Pitfall.</b> " + esc(items[0]), ss["cell"])]]
                    for x in items[1:]:
                        inner.append([Paragraph(esc(x), ss["cell"])])
                    tb = Table(inner, colWidths=[A4[0] - 90])
                    tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PALERED),
                                            ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#E7C9C9")),
                                            ("LEFTPADDING", (0, 0), (-1, -1), 6),
                                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
                    blocks.append(KeepTogether([tb, Spacer(1, 5)]))
            elif t in ("table", "figd"):
                _cap = clean(b.get("cap") or b.get("caption") or "")
                _src = clean(b.get("s"))
                head_r, rows = table_rows(b)
                data = b.get("data") if isinstance(b.get("data"), dict) else {}
                if not (head_r and rows):
                    # Figure data arrives in more than one shape. An algorithm arrives
                    # as data.nodes, a bar or timeline series as data.points or
                    # data.items. The old branch silently drew nothing for any shape it
                    # did not recognise, which is how a print can lose every figure and
                    # still look text-perfect. Draw what is recognised, and fail on what
                    # is not rather than dropping it.
                    if data.get("nodes") and data.get("edges"):
                        # A decision graph needs its branches on the page: an outline keeps them.
                        blocks.extend(figure_algorithm(b, data, ss, _cap, _src))
                        continue
                    if data.get("nodes"):
                        # A pathway with no edges reads down a single column. An empty second
                        # column is worse than no second column: it looks like lost content.
                        head_r = ["Pathway step"]
                        rows = [[clean(n.get("text"))] for n in data["nodes"] if isinstance(n, dict)]
                    elif data.get("points"):
                        head_r = ["Point", "What happens"]
                        rows = [[clean(p.get("label") or p.get("t")), clean(p.get("text") or p.get("x") or "")]
                                for p in data["points"] if isinstance(p, dict)]
                    elif data.get("series"):
                        head_r = [clean(data.get("y_label") or "Item"), clean(data.get("x_label") or "Value")]
                        rows = [[clean(sr.get("label")), clean("%s %s" % (sr.get("value"), sr.get("unit") or ""))]
                                for sr in data["series"] if isinstance(sr, dict)]
                    elif data.get("left") and data.get("right"):
                        L, Rt = data["left"], data["right"]
                        head_r = [clean(L.get("title") or "Left"), clean(Rt.get("title") or "Right")]
                        li = [clean(x) for x in (L.get("items") or [])]
                        ri = [clean(x) for x in (Rt.get("items") or [])]
                        rows = [[li[i] if i < len(li) else "", ri[i] if i < len(ri) else ""] for i in range(max(len(li), len(ri)))]
                    elif data.get("events"):
                        head_r = ["When", "What happens"]
                        rows = [[clean(e.get("label")), clean(e.get("text"))] for e in data["events"] if isinstance(e, dict)]
                    elif data.get("items"):
                        head_r = ["Item", "Value"]
                        rows = [[clean(i.get("label") or i.get("k")), clean(i.get("value") or i.get("v") or "")]
                                for i in data["items"] if isinstance(i, dict)]
                if not (head_r and rows):
                    raise AssertionError(
                        "figure %r could not be drawn: no head/rows, and data keys %s are not a shape this renderer knows"
                        % (b.get("id") or _cap or "?", sorted(data.keys())))
                _group = []
                if _cap:
                    _group.append(Paragraph(esc(_cap), ss["h3"]))
                ncol = len(head_r)
                _data = [[Paragraph(esc(h), ss["cellh"]) for h in head_r]]
                for r in rows:
                    r = (r + [""] * ncol)[:ncol]
                    _data.append([Paragraph(esc(c), ss["cell"]) for c in r])
                w = (A4[0] - 90) / ncol
                tb = Table(_data, colWidths=[w] * ncol, repeatRows=1)
                tb.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D7DAE0")),
                                        ("BACKGROUND", (0, 0), (-1, 0), PALE),
                                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                        ("LEFTPADDING", (0, 0), (-1, -1), 4),
                                        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                                        ("TOPPADDING", (0, 0), (-1, -1), 3),
                                        ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
                _group.append(tb)
                if _src:
                    _group.append(Paragraph(esc(src_label(_src)) + ": " + esc(_src), ss["src"]))
                _group.append(Spacer(1, 6))
                # A figure that breaks after its header and one row is not a figure.
                # Tables of nine rows or fewer stay whole with their caption and source.
                if len(rows) <= 9:
                    blocks.append(KeepTogether(_group))
                else:
                    blocks.extend(_group)
            elif t == "case":
                blocks.append(Paragraph(esc(clean(b.get("title")) or "Case"), ss["h3"]))
                if clean(b.get("x")):
                    blocks.append(Paragraph(esc(clean(b.get("x"))), ss["p"]))
                for stp in (b.get("steps") or []):
                    blocks.append(Paragraph(esc(clean(stp)), ss["li"], bulletText="\u2022"))
            elif t == "fig":
                png = fig_png(clean(b.get("id")))
                if png:
                    import io as _io
                    from reportlab.platypus import Image as _Img
                    from PIL import Image as _PILImage
                    try:
                        w, h = _PILImage.open(_io.BytesIO(png)).size
                        maxw, maxh = 460.0, 300.0
                        sc = min(maxw / w, maxh / h, 1.0)
                        blocks.append(_Img(_io.BytesIO(png), width=w * sc, height=h * sc))
                    except Exception:
                        pass
                blocks.append(Paragraph("<i>Figure:</i> " + esc(clean(b.get("cap"))), ss["p"]))
                if clean(b.get("s")):
                    blocks.append(Paragraph(esc(src_label(b.get("s"))) + ": " + esc(clean_src(b.get("s"))), ss["src"]))
        # keep a heading with its lead AND its first body flowable: a heading and a lead
        # alone at the foot of a page reads as a broken page, which is what happened to
        # hctintro section VII on 15 December 2026 (page 5 ended on the heading and lead).
        if blocks:
            # A heading, its lead and the summary box must not be left alone at the
            # foot of a page: require room for those plus the start of the first body
            # paragraph. CondPageBreak, not KeepTogether over the summary table, which
            # pushed hctintro from 9 pages to 15 on 15 December 2026.
            _fb = None
            for _b in (s.get("blocks") or []):
                if _b.get("x") or _b.get("items") or _b.get("rows") or _b.get("head"):
                    _fb = _b
                    break
            _summ = s.get("summary") or []
            if isinstance(_summ, str):
                _summ = [_summ]
            _need = 90 + (18 if clean(s.get("lead") or "") else 0) + 22 * len(_summ)
            if _fb and _fb.get("t") in ("table", "figd"):
                _need += 70 + 26 * len(_fb.get("rows") or [])
            elif _fb and _fb.get("t") in ("key", "trap", "ul"):
                _need += 60
            else:
                _need += 32
            _need = min(_need, 470)
            st.append(CondPageBreak(_need))
            st.append(KeepTogether(blocks[:2]))
            st.extend(blocks[2:])

    chk = rec.get("check") or []
    if chk:
        st.append(Paragraph("Check yourself", ss["h2"]))
        for i, c in enumerate(chk, 1):
            if not isinstance(c, dict):
                continue
            st.append(Paragraph(esc(clean(c.get("q"))), ss["q"]))
            st.append(Paragraph(esc(clean(c.get("a"))), ss["p"]))
    def ref_text(r):
        if isinstance(r, dict):
            if clean(r.get("text")):
                return clean(r.get("text"))
            return " ".join(x for x in (clean(r.get("label")), clean(r.get("where")), clean(r.get("url"))) if x)
        return clean(r)

    refs = rec.get("refs") or rec.get("srcs") or []
    refs = [x for x in (ref_text(r) for r in refs) if x]
    if refs:
        st.append(Paragraph("References", ss["h2"]))
        for i, txt in enumerate(refs, 1):
            st.append(Paragraph(esc(txt), ss["ref"]))

    doc.build(st)
    assert_font_coverage(rec)
    assert_no_orphan_headings(path, rec)
    assert_figures_landed(path, rec)
    if probe:
        import pypdf
        return len(pypdf.PdfReader(path).pages)
    return None

# ---------------------------------------------------------------- PPTX
def build_pptx(rec, path):
    assert_no_generated_sources(rec)
    from pptx import Presentation
    from pptx.util import Emu, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR

    W, H = 12192000, 6858000
    prs = Presentation()
    prs.slide_width = Emu(W)
    prs.slide_height = Emu(H)
    blank = prs.slide_layouts[6]
    REDC = RGBColor(0xB3, 0x14, 0x1F)
    DARKC = RGBColor(0x1B, 0x24, 0x30)
    GREYC = RGBColor(0x6B, 0x72, 0x80)
    BODYC = RGBColor(0x33, 0x3C, 0x48)

    def bg(slide, hexcolor):
        from pptx.oxml.ns import qn
        from lxml import etree
        xml = ('<p:bg xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
               'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:bgPr>'
               '<a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>' % hexcolor)
        slide._element.insert(1, etree.fromstring(xml))

    def rect(slide, x, y, w, h, color):
        from pptx.enum.shapes import MSO_SHAPE
        sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Emu(x), Emu(y), Emu(w), Emu(h))
        sh.fill.solid(); sh.fill.fore_color.rgb = RGBColor.from_string(color)
        sh.line.fill.background()
        sh.shadow.inherit = False
        return sh

    def text(slide, x, y, w, h, runs, size, color, bold=False, space=0, anchor=MSO_ANCHOR.TOP,
             line_spacing=1.05, bullet=False):
        tb = slide.shapes.add_textbox(Emu(x), Emu(y), Emu(w), Emu(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
        if isinstance(runs, str):
            runs = [runs]
        first = True
        for item in runs:
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.line_spacing = line_spacing
            r = p.add_run()
            r.text = ("\u2022  " + item) if bullet else item
            r.font.size = Pt(size); r.font.bold = bold; r.font.name = "Arial"
            r.font.color.rgb = color
            if space:
                from pptx.oxml.ns import qn
                r.font._rPr.set("spc", str(int(space * 100)))
        return tb

    def footer(slide):
        rect(slide, 0, 0, 12188952, 109728, "B3141F") if False else None
        text(slide, 457200, 6446520, 11247120, 274320, FOOT, 9, GREYC)

    def content_slide(head, sub, bullets, size=20, red_bar=True):
        s = prs.slides.add_slide(blank)
        if red_bar:
            rect(s, 0, 0, 12188952, 109728, "B3141F")
        text(s, 548640, 320040, 11064240, 822960, head, 30, REDC, bold=True)
        if sub:
            text(s, 548640, 1097280, 11064240, 365760, sub, 14, GREYC)
        if bullets:
            text(s, 731520, 1645920, 10789920, 4572000, bullets, size, DARKC, bullet=True,
                 line_spacing=1.0)
        footer(s)
        return s

    title, sub, ev = record_bits(rec)
    # --- title slide: house slots, short title (the clause before the colon), nothing can collide
    s = prs.slides.add_slide(blank)
    bg(s, "FFF5F5")
    rect(s, 0, 0, 320040, 6858000, "B3141F")
    text(s, 822960, 731520, 10058400, 365760, "HEMATOLOGY ACADEMY  |  REVIEW LECTURE", 14, REDC,
         bold=True, space=3)
    short = title.split(":")[0].strip() if ":" in title else title
    if len(short) < 25 or len(short) > 95:
        short = title if len(title) <= 95 else short
    tsize = 44 if len(short) <= 60 else 34
    text(s, 822960, 1371600, 10607040, 1554480, short, tsize, DARKC, bold=True)
    if sub:
        text(s, 822960, 3383280, 10424160, 1005840, clip_words(sub, 190), 20, BODYC)
    ev_short = clip_words(ev, 190)
    if ev_short:
        text(s, 822960, 4663440, 10424160, 640080, ev_short, 16, GREYC)
    text(s, 822960, 5486400, 10424160, 365760,
         EXPORT.format(d=datetime.date.today().strftime("%-d %B %Y")), 14, GREYC)
    text(s, 457200, 6446520, 11247120, 274320, FOOT, 9, GREYC)

    obj = [clean(o) for o in (rec.get("objectives") or []) if clean(o)]
    for i in range(0, len(obj), 6):
        chunk = obj[i:i + 6]
        content_slide("Learning Objectives" + ("" if i == 0 else " (cont.)"), None, chunk, 18)
    props = [clean(p) for p in (rec.get("props") or []) if clean(p)]
    n = 6
    tot = max(1, (len(props) + n - 1) // n)
    for i in range(0, len(props), n):
        chunk = props[i:i + n]
        content_slide("Executive Summary (%d/%d)" % (i // n + 1, tot), None, chunk, 18)

    for i, sec in enumerate(rec.get("sections") or []):
        head = "%s. %s" % (sec_no(sec, i), sec_title(sec, i))
        lead = first_sentence(sec.get("lead") or "", 190)
        bullets = []
        tables = []
        figs = []
        _summ = sec.get("summary")
        if isinstance(_summ, str):
            _summ = [_summ]
        bullets.extend(clean(x) for x in (_summ or []) if clean(x))
        for ln in (sec.get("lines") or []):
            txt = clean(ln.get("t") if isinstance(ln, dict) else ln)
            if txt:
                bullets.extend(sentences(txt, 8))
        for b in (sec.get("blocks") or []):
            t = b.get("t")
            if t == "p":
                for sent in sentences(b.get("x"), 8):
                    bullets.append(sent if len(sent) <= 240 else first_sentence(sent, 230))
            elif t == "h":
                bullets.append(clean(b.get("x")))
            elif t == "ul":
                bullets.extend(clean(x) for x in (b.get("items") or []))
            elif t == "key":
                for it in (b.get("items") or []):
                    if isinstance(it, dict):
                        bullets.append("%s: %s" % (clean(it.get("n")), clean(it.get("l"))))
            elif t == "trap":
                for x in (b.get("items") or [])[:3]:
                    bullets.append(clean(x))
            elif t in ("table", "figd"):
                tables.append(b)
            elif t == "case":
                bullets.append(clean(b.get("title")) or "Case")
                if clean(b.get("x")):
                    bullets.append(first_sentence(b.get("x"), 220))
                bullets.extend(clean(x) for x in (b.get("steps") or []))
            elif t == "fig":
                figs.append(b)
        if not bullets and not tables:
            bullets = [lead] if lead else ["(no content)"]
        # pack bullets onto slides by a character budget so nothing overflows or is dropped
        def clip(x, n=210):
            x = clean(x)
            if len(x) <= n:
                return x
            cut = x[:n].rsplit(" ", 1)[0].rstrip(",;:")
            return cut + "..."
        bullets = [clip(b) for b in bullets if clean(b)]
        chunks, cur, used = [], [], 0
        for b in bullets:
            if cur and (used + len(b) > 780 or len(cur) >= 7):
                chunks.append(cur); cur, used = [], 0
            cur.append(b); used += len(b)
        if cur:
            chunks.append(cur)
        if not chunks:
            chunks = [[lead or "(no content)"]]
        first = True
        for chunk in chunks:
            size = 20 if len(chunk) <= 4 else (18 if len(chunk) <= 6 else 16)
            if max(len(x) for x in chunk) > 190:
                size = min(size, 16)
            content_slide(head if first else head + " (cont.)", lead if first else None, chunk, size)
            first = False
        for b in figs:
            png = fig_png(clean(b.get("id")))
            sl = prs.slides.add_slide(blank)
            rect(sl, 0, 0, 12188952, 109728, "B3141F")
            text(sl, 548640, 274320, 11064240, 548640, head, 20, REDC, bold=True)
            if png:
                import io as _io
                from PIL import Image as _PILImage
                w, h = _PILImage.open(_io.BytesIO(png)).size
                maxw, maxh = 9500000.0, 3657600.0
                sc = min(maxw / w, maxh / h, 1.0)
                iw, ih = int(w * sc), int(h * sc)
                sl.shapes.add_picture(_io.BytesIO(png), Emu(int((12192000 - iw) / 2)), Emu(1005840), Emu(iw), Emu(ih))
            text(sl, 548640, 4800600, 11064240, 1188720,
                 ("Figure: " + clean(b.get("cap")))[:420], 12, BODYC)
            if clean(b.get("s")):
                text(sl, 548640, 6126480 - 274320, 11064240, 274320, src_label(b.get("s")) + ": " + clean_src(b.get("s"))[:200], 9, GREYC)
            footer(sl)
        for b in tables:
            head_r, rows = table_rows(b)
            if not head_r or not rows:
                continue
            rows = rows[:9]
            sl = prs.slides.add_slide(blank)
            rect(sl, 0, 0, 12188952, 109728, "B3141F")
            text(sl, 548640, 274320, 11064240, 822960, head, 22 if len(head) > 70 else 26, REDC, bold=True)
            ncol = len(head_r)
            nrow = len(rows) + 1
            width = 11064240
            height = 365760 * nrow
            gt = sl.shapes.add_table(nrow, ncol, Emu(548640), Emu(1554480), Emu(width), Emu(height))
            tbl = gt.table
            tbl.first_row = False
            tbl.horz_banding = False
            from pptx.dml.color import RGBColor as _RGB
            for c, h in enumerate(head_r):
                cell = tbl.cell(0, c)
                cell.fill.solid(); cell.fill.fore_color.rgb = _RGB(0xF4, 0xF5, 0xF7)
                cell.text = h
                for p in cell.text_frame.paragraphs:
                    for r in p.runs:
                        r.font.size = Pt(12); r.font.bold = True; r.font.name = "Arial"
                        r.font.color.rgb = DARKC
            for ri, row in enumerate(rows, 1):
                for ci in range(ncol):
                    cell = tbl.cell(ri, ci)
                    cell.fill.solid(); cell.fill.fore_color.rgb = _RGB(0xFF, 0xFF, 0xFF)
                    cell.text = row[ci] if ci < len(row) else ""
                    for p in cell.text_frame.paragraphs:
                        for r in p.runs:
                            r.font.size = Pt(11); r.font.name = "Arial"; r.font.color.rgb = BODYC
            footer(sl)

    chk = [c for c in (rec.get("check") or []) if isinstance(c, dict)]
    for i in range(0, len(chk), 2):
        s = prs.slides.add_slide(blank)
        rect(s, 0, 0, 12188952, 109728, "B3141F")
        text(s, 548640, 320040, 11064240, 640080, "Check Yourself", 30, REDC, bold=True)
        y = 1371600
        for c in chk[i:i + 2]:
            text(s, 548640, y, 11064240, 365760, clean(c.get("q")), 17, DARKC, bold=True)
            y += 457200
            text(s, 731520, y, 10789920, 1371600, first_sentence(c.get("a"), 420), 15, BODYC)
            y += 1554480
        footer(s)

    def ref_text2(r):
        if isinstance(r, dict):
            if clean(r.get("text")):
                return clean(r.get("text"))
            return " ".join(x for x in (clean(r.get("label")), clean(r.get("where")), clean(r.get("url"))) if x)
        return clean(r)
    refs = [ref_text2(r) for r in (rec.get("refs") or rec.get("srcs") or [])]
    refs = [r for r in refs if r]
    for i in range(0, len(refs), 6):
        s = prs.slides.add_slide(blank)
        rect(s, 0, 0, 12188952, 109728, "B3141F")
        text(s, 548640, 320040, 11064240, 640080, "References", 30, REDC, bold=True)
        text(s, 548640, 1371600, 11064240, 4572000,
             ["%d. %s" % (i + j + 1, r) for j, r in enumerate(refs[i:i + 6])], 12, BODYC,
             line_spacing=1.0)
        footer(s)

    prs.save(path)

# ---------------------------------------------------------------- page check
def assert_no_orphan_headings(path, rec):
    """Fail if any page ends on a section heading with nothing under it.

    Reads the rendered PDF and nothing else. The earlier version of this check asked
    whether the record's first block text appeared on the heading's page, which was
    wrong twice over: the renderer writes heading, lead, summary box, lines and then
    blocks, so blocks[0] is not necessarily the first body text; and esc() rewrites
    characters (caret notation for exponents, entity escaping for & and <), so raw
    record text does not always appear verbatim on the page. A check that compares the
    record to the page can therefore report both false positives and false negatives.

    This version asks the reader's question of the artefact: is the last text on this
    page a heading, or a heading followed only by its lead?
    """
    try:
        import pymupdf
    except Exception:
        try:
            import fitz as pymupdf
        except Exception:
            return
    heads = {}
    for i, s in enumerate(rec.get("sections") or []):
        heads["%s. %s" % (sec_no(s, i), sec_title(s, i))] = clean(s.get("lead") or "")
    if not heads:
        return
    doc = pymupdf.open(path)
    bad = []
    for pno in range(len(doc)):
        lines = [l.strip() for l in doc[pno].get_text().split("\n")]
        lines = [l for l in lines if l]
        if not lines:
            continue
        body = lines[1:]
        body = [l for l in body if not l.startswith("Not medical advice.")
                and not l.startswith("sources are credited in place")
                and not re.match(r"^\d+\s*/\s*\d+$", l)]
        if not body:
            continue
        last = clean(body[-1])
        if last in heads:
            bad.append((pno + 1, last, "page ends on the heading"))
        elif len(body) >= 2 and clean(body[-2]) in heads and last and last == heads[clean(body[-2])]:
            bad.append((pno + 1, clean(body[-2]), "page ends on the heading and its lead"))
    if bad:
        raise AssertionError("orphan section heading(s): " +
                             "; ".join("page %d %r (%s)" % b for b in bad))


def assert_font_coverage(rec):
    """Fail on any character the core font cannot draw.

    The instance was a superscript nine drawn as a solid box. The general rule is the
    one worth having: every character that will be set must be inside the font's own
    coverage. The core fonts draw Latin-1 plus the superscript/subscript markup esc()
    produces, so anything above U+00FF that survives esc() is a character that will
    come out as a box, and the render stops here instead of shipping it.
    """
    bad = {}
    def walk(v):
        if isinstance(v, str):
            # check what will actually be set, not what the record happens to hold:
            # superscripts are transliterated to caret notation by esc() before layout
            for ch in _caret_scripts(v):
                if ord(ch) > 0xFF:
                    bad.setdefault(ch, 0)
                    bad[ch] += 1
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
    walk(rec)
    if bad:
        detail = ", ".join("U+%04X %r x%d" % (ord(c), c, n) for c, n in sorted(bad.items()))
        raise AssertionError("characters the render font cannot draw (they would print as boxes): " + detail)


def count_images(path):
    """Images actually placed in the rendered PDF."""
    try:
        import pymupdf
    except Exception:
        try:
            import fitz as pymupdf
        except Exception:
            return None
    doc = pymupdf.open(path)
    n = 0
    for p in range(len(doc)):
        n += len(doc[p].get_images(full=True))
    return n

def figure_declarations(rec):
    """(image figures, captions) the record asks for.

    Two kinds of figure live in the estate: `fig` blocks carry an image, `figd` blocks
    carry figure data rendered as a table. Counting only images would miss a dropped
    data figure, so the captions are collected as well and checked against the page.
    """
    imgs = 0
    caps = []
    for s in (rec.get("sections") or []):
        for b in (s.get("blocks") or []):
            t = b.get("t")
            if t == "fig":
                if b.get("id") or b.get("fig"):
                    imgs += 1
                if clean(b.get("cap") or b.get("caption")):
                    caps.append(clean(b.get("cap") or b.get("caption")))
            elif t == "figd":
                if clean(b.get("cap") or b.get("caption")):
                    caps.append(clean(b.get("cap") or b.get("caption")))
    return imgs, caps


def assert_figures_landed(path, rec):
    """Fail when a record's figures did not reach the page.

    Two controls, because the estate carries two kinds of figure. An image figure must
    put an image on the page, and every figure caption must appear in the rendered
    text. The second is what catches a data figure whose table was silently dropped -
    the failure mode that took a print from twenty pages to nine while the text stayed
    perfect.
    """
    want, caps = figure_declarations(rec)
    got = count_images(path)
    if got is not None and want and got < want:
        raise AssertionError("figure images missing: record declares %d, page carries %d" % (want, got))
    if not caps:
        return
    try:
        import pymupdf
    except Exception:
        try:
            import fitz as pymupdf
        except Exception:
            return
    doc = pymupdf.open(path)
    text = re.sub(r"\s+", " ", " ".join(doc[p].get_text() for p in range(len(doc))))
    missing = [c for c in caps if re.sub(r"\s+", " ", c)[:60] not in text]
    if missing:
        raise AssertionError("figure captions missing from the page: " + "; ".join(repr(m[:70]) for m in missing[:4]))


# ---------------------------------------------------------------- self-check
# A file with two definitions of the function that matters has behaviour nobody can predict from
# reading it: Python takes the last definition, so an edit to an earlier copy never runs while the
# render, the hash and the image all look consistent with themselves. That happened here on
# 15 December 2026 and shipped a broken title slide through two re-renders. The guard below makes it
# impossible to load this module with a duplicate definition, so it cannot happen silently again.
def _one_definition_each():
    import re as _re
    src = open(__file__, encoding="utf-8").read()
    for fn in ("build_pdf", "build_pptx"):
        n = len(_re.findall(r"^def %s\(" % fn, src, _re.M))
        if n != 1:
            raise RuntimeError("render.py defines %s %d times; it must be defined exactly once" % (fn, n))

_one_definition_each()
