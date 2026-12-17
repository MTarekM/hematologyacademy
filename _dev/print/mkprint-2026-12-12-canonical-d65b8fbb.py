#!/usr/bin/env python3
"""mkprint.py - the house A4 print builder, one file.

Two record shapes through one executable:
  lecture record    sections of `blocks` (p, key, trap, ul, figd) -> the lecture page
  guideline record  sections of `lines` plus inline SVG figures -> the guideline page

Renders with wkhtmltopdf 0.12.6 / Qt 5.15.3 (A4, 595 x 842 pt) and stamps the running
head and the n / N footer with reportlab + pypdf, because that wkhtmltopdf build
ignores --header and --footer on unpatched Qt.

Why one file: the builder that made the served lecture prints existed only inside a
lane's sandbox and died with it, and its guideline half then had to be reassembled
from three separate Drive uploads (mkprint.py, inkslice.py, slice.py) that were only
usable together. The two modules are embedded below, unmodified, each with its sha256
recorded here and printed by --version so a reader can prove what is inside.

Embedded modules:
  inkslice.py  ae5aa446af0f6a38afbd6c80f4838a45f8a99af4ad7cd6427358a32bd9240075  (Drive 1kMdUDR9AMBf2KphyUyHdVQ64Dv6iUeNG)
  slice.py     4b5e3c2f52c6e4881d98d05710e6e68d24c8ef2db7ed3a712f57225cf5afdb9a  (Drive 11rhTKSOnS5nev4EYa7GT1kluCtu70u8i)
Builder logic below is mkprint-lecture.py as committed at 05:23 on 11 December 2026,
sha256 939330cafe94cdc80a2b9dadfbc72a0fbde975d13266413ea9e1934878861512 (Drive 1W7LluRqy-XhDTFJnD083pPFChbgxtHrJ), plus a --dpi passthrough
and a --version line. Nothing else in the layout code was changed.

usage:
  python3 mkprint.py --records REC.json [--figs FIG.json] --outdir DIR [--only KEY]
                     [--paginate-figs] [--dpi N]

  Lecture prints that must match the served corpus need --dpi 118. At 118 wkhtmltopdf's
  smart-shrink factor lands on 0.768675270, which is the factor the served lecture
  prints were laid out at; at the default it is 0.768000011 and the text wraps a
  fraction wider. See mkprint-record-2026-12-11.md for the measurement.
"""
import os, re, sys, types

_HERE = os.path.abspath(__file__)


def _embedded(name):
    """Return the source of an embedded module, read from this file between markers."""
    src = open(_HERE, encoding="utf-8").read()
    m = re.search(r"^# ==== BEGIN %s ====\n(.*?)^# ==== END %s ====$"
                  % (re.escape(name), re.escape(name)), src, re.S | re.M)
    if not m:
        raise SystemExit("mkprint: embedded module %r not found in %s" % (name, _HERE))
    return m.group(1)


def _install(name):
    mod = types.ModuleType(name)
    mod.__file__ = "<embedded %s>" % name
    exec(compile(_embedded(name), "<embedded %s>" % name, "exec"), mod.__dict__)
    sys.modules[name] = mod
    return mod


_install("slice")
_install("inkslice")

EMBEDDED_SHAS = {
    "inkslice.py": "ae5aa446af0f6a38afbd6c80f4838a45f8a99af4ad7cd6427358a32bd9240075",
    "slice.py": "4b5e3c2f52c6e4881d98d05710e6e68d24c8ef2db7ed3a712f57225cf5afdb9a",
}

if "--version" in sys.argv:
    print("mkprint.py sha256 " + __import__("hashlib").sha256(open(_HERE, "rb").read()).hexdigest())
    for k, v in sorted(EMBEDDED_SHAS.items()):
        print("  embedded %-12s %s" % (k, v))
    raise SystemExit(0)

"""mkprint - rebuild of the guideline print builder.

Consumes gl-records-<date>.json (text) + glfigx-<date>.json (inline SVG figures),
renders each record with wkhtmltopdf, stamps running heads / page footers with
reportlab + pypdf.
"""
import argparse, io, json, os, re, subprocess, sys, tempfile, datetime

EXPORTED_DEFAULT = "11 December 2026"
import xml.etree.ElementTree as ET
import inkslice as SVGSLICE

WK = os.environ.get("WKHTMLTOPDF", "wkhtmltopdf")
# keep-with-next for section headings: "wrap" puts the marker, the title and the
# section's first paragraph in one page-break-inside:avoid box; "after" relies on
# page-break-after:avoid on the marker and the title. Tested, not assumed.
KEEP = os.environ.get("MK_KEEP", "wrap")

CSS = r"""
@page { size: A4; margin: 0; }
html, body { margin:0; padding:0; }
body { font-family: "DejaVu Sans", sans-serif; font-size:15px; line-height:21px;
       color:#1b2430; }
p { margin:0 0 9px 0; }
p.last { margin-bottom:0; }
.kick { font-size:11px; font-weight:bold; color:#b3141f; letter-spacing:2.16px;
        line-height:15px; margin:0 0 6px 0; }
.skick { font-size:10px; font-weight:bold; color:#b3141f; letter-spacing:1.42px;
         line-height:14px; margin:0 0 0 0; }
h1 { font-size:34px; line-height:44px; font-weight:bold; margin:0 0 11px 0; }
h2 { font-size:20px; line-height:28px; font-weight:bold; margin:0 0 9px 0; }
.sub { font-size:15px; line-height:21px; margin:0 0 14px 0; }
.note { font-size:13px; line-height:18px; font-style:italic; color:#6b7280; margin:0; }
.ver { font-size:13px; line-height:18px; margin:0 0 6px 0; }
.cite { font-size:12px; line-height:17px; color:#6b7280; margin:0 0 9px 0; }
.wrap { padding-right:1.7px; }
.cover { page-break-after: always; }
.sec { page-break-inside: auto; }
.sec + .sec { margin-top:20px; }
.fig { page-break-before: always; margin:0 0 9px 0; }
.figfirst { margin:0 0 9px 0; }
.brk { page-break-before: always; }
.cont { font-size:8.24px; line-height:11px; color:#6b7280; letter-spacing:0;
        margin:0 0 10px 0; text-transform:uppercase; }
.fig svg, .figfirst svg { display:block; width:100%; height:auto; }
.cap { font-size:12px; line-height:17px; color:#6b7280; margin:4px 0 0 0;
       padding-left:2px;; page-break-after: avoid; }
"""

LECSS = r"""
@page { size: A4; margin: 0; }
html, body { margin:0; padding:0; }
body { font-family: "DejaVu Sans", sans-serif; font-size:15px; line-height:21px;
       color:#1b2430; }
p { margin:0 0 9px 0; }
.kick { font-size:11px; font-weight:bold; color:#b3141f; letter-spacing:2.0px;
        line-height:15px; margin:0 0 6px 0; }
.skick { font-size:11px; font-weight:bold; color:#b3141f; letter-spacing:1.5px;
         line-height:15px; margin:0 0 2px 0; }
h1 { font-size:34px; line-height:44px; font-weight:bold; margin:0 0 11px 0; }
h2 { font-size:22px; line-height:28px; font-weight:bold; margin:0 0 9px 0; }
h3 { font-size:15px; line-height:21px; font-weight:bold; margin:0 0 6px 0; }
.lead { color:#6b7280; margin:0 0 14px 0;; orphans:2; widows:2; }
.note { font-size:13px; line-height:18px; font-style:italic; color:#6b7280; margin:0; }
.pb { margin:0 0 0 0; orphans:2; widows:2; }
.src { font-size:12px; line-height:17px; color:#6b7280; margin:6px 0 11px 0;
       page-break-inside: avoid; }
.pgrp { page-break-inside: avoid; }
.cap { font-size:12px; line-height:17px; color:#6b7280; margin:0 0 7px 0; }
.sechead { page-break-inside: avoid; page-break-after: avoid; }
.secopen { page-break-inside: avoid; page-break-after: avoid; }
.sechead h2 { margin:0 0 12px 0; }
.cover { page-break-after: always; }
.front { page-break-after: always; }
ol.num { margin:0 0 12px 0; padding:0 0 0 34px; }
ol.num li { margin:0 0 5px 0; padding-left:0; page-break-inside: avoid; }
ul.kp { margin:0 0 11px 0; padding:0 0 0 18px; list-style:none; }
ul.kp li { margin:0 0 5px 0; position:relative; page-break-inside: avoid; }
ul.kp li:before { content:""; position:absolute; left:-15.9px; top:6px;
                  width:4.9px; height:4.9px; background:#1b2430; }
.kpbox { page-break-inside: avoid; }
table.t { border-collapse:collapse; width:100%; margin:0 0 9px 0;
          page-break-inside: avoid;; page-break-inside: avoid; }
table.t th { background:#b3141f; color:#ffffff; font-size:13px; line-height:17px;
             font-weight:bold; text-align:left; padding:5px 4px; }
table.t td { font-size:13px; line-height:17px; padding:5px 4px;
             border-bottom:1px solid #e5e7eb; vertical-align:top; }
table.t td.b { font-weight:bold; }
.qa { page-break-inside: avoid; margin:0 0 10px 0; }
.q { font-weight:bold; margin:0 0 2px 0; }
.a { margin:0; }
"""

def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

ROMAN = ["I","II","III","IV","V","VI","VII","VIII","IX","X","XI","XII","XIII","XIV",
         "XV","XVI","XVII","XVIII","XIX","XX","XXI","XXII","XXIII","XXIV","XXV"]

LAST_FIGS = []

_VERRE = re.compile(r"(?i)version\s+(\d[\w.]*)\s*,?\s*cover date\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})")

def _verline(rec):
    """The cover's version line, read from the record, never typed."""
    for s in rec.get("sections") or []:
        for ln in s.get("lines") or []:
            m = _VERRE.search(ln.get("t") or "")
            if m:
                return "Version %s, cover date %s." % (m.group(1), m.group(2))
    return ""

def build_html(rec, figs, exported=EXPORTED_DEFAULT, paginate=False):
    out = []
    out.append("<!doctype html><html><head><meta charset='utf-8'><title>%s</title>" % esc(rec["name"]))
    extra = ""
    # Guideline pages were accepted with the 24px numbered-list indent; the 34px
    # reference indent is the lecture rule. Kept apart so neither moves.
    extra = "ol.num { padding:0 0 0 24px; }"
    if KEEP == "wrap":
        extra = ".sechead { page-break-inside: avoid; }"
    elif KEEP == "after":
        extra = ".skick { page-break-after: avoid; } h2 { page-break-after: avoid; }"
    out.append("<style>%s%s</style></head><body><div class='wrap'>" % (CSS, extra))
    out.append("<div class='cover'>")
    out.append("<div class='kick'>HEMATOLOGY ACADEMY</div>")
    out.append("<h1>%s</h1>" % esc(rec["name"]))
    out.append("<p class='sub'>%s</p>" % esc(rec.get("sub","")))
    _vl = _verline(rec)
    if _vl:
        out.append("<p class='ver'>%s</p>" % esc(_vl))
    out.append("<p class='note'>Guideline page exported %s. Personal study copy for "
               "signed-in learners.</p>" % exported)
    out.append("</div>")
    n = 0
    figs_after = {}
    for f in rec.get("figs") or []:
        figs_after.setdefault(f.get("after"), []).append(f)
    for s in rec["sections"]:
        n += 1
        ownfig = bool(figs_after.get(s["k"])) and paginate
        out.append("<div class='sec%s'>" % (" brk" if ownfig else ""))
        lines = s["lines"]
        wrap = KEEP == "wrap"
        if wrap:
            out.append("<div class='sechead'>")
        out.append("<div class='skick'>SECTION %s</div>" % ROMAN[(n-1) % len(ROMAN)])
        out.append("<h2>%s</h2>" % esc(s["title"]))
        for i, ln in enumerate(lines):
            last = " last" if (i == len(lines)-1 and not ln.get("s")) else ""
            out.append("<p class='%s'>%s</p>" % (last.strip(), esc(ln["t"])))
            if ln.get("s"):
                out.append("<p class='cite'>%s</p>" % esc(ln["s"]))
            if wrap and i == 0:
                out.append("</div>")
        if wrap and not lines:
            out.append("</div>")
        out.append("</div>")
        prev_fig = False
        for f in figs_after.get(s["k"], []):
            svg = figs.get(f["id"], "")
            if paginate and svg:
                fu = 520.0 if prev_fig else 300.0
                chunks, pages, H = SVGSLICE.slice_svg(svg, first_units=fu)
                # A figure with a run that will not fit a page is drawn smaller, so
                # that run fits; nothing else about the figure changes, and a figure
                # whose runs all fit is untouched.
                figk = 1.0
                for _ in range(4):
                    worst = max((p[1] - p[0]) for p in pages)
                    if worst * figk <= 545.0:
                        break
                    figk = 545.0 / worst
                    chunks, pages, H = SVGSLICE.slice_svg(
                        svg, page_units=545.0 / figk, first_units=fu / figk)
                if max((p[1] - p[0]) for p in pages) * figk > 545.5:
                    raise SystemExit("figure %r will not fit a page: run %g at scale %g"
                                     % (f.get("id"), max((p[1] - p[0]) for p in pages), figk))
                if figk < 1.0:
                    print('SCALED %s scale=%.4f pages=%d' % (f.get("id"), figk, len(pages)),
                          file=sys.stderr)
                st = list(SVGSLICE.STATS)
                sev = [x for x in st if x[1]]
                ft = _fig_title(svg)
                name = ft if 0 < len(ft) <= 45 else s['title']
                LAST_FIGS.append((f['id'], name, len(pages), f.get('cap', '')))
                print('SLICESTAT %s pages=%d cuts=%d severed=%d heights=%s'
                      % (f['id'], len(pages), len(st), len(sev),
                         ','.join('%.0f' % h for _, _, h in sev)), file=sys.stderr)
                prev_fig = True
                over = [p for p in pages if (p[1]-p[0]) > 545]
                if len(pages) == 1 or over:
                    print('UNSLICEABLE %s pages=%d overflow=%s' % (f.get('id'), len(pages),
                          [round(p[1]-p[0]) for p in over]), file=sys.stderr)
                for ci, ch in enumerate(chunks):
                    tail = ("<div class='cap'>%s</div>" % esc(f.get("cap",""))) if ci == len(chunks)-1 else ""
                    if ci == 0:
                        cls = "figfirst"
                        mark = ""
                    else:
                        cls = "fig"
                        # the marker says a card was cut; a cut between two cards
                        # severs nothing and must not claim otherwise
                        sev = st[ci-1][1] if ci-1 < len(st) else False
                        mark = ("<div class='cont'>CARD CONTINUES FROM THE PAGE BEFORE</div>"
                                if sev else "")
                    figbody = (("<div style='width:%.2f%%'>%s</div>" % (figk * 100.0, ch))
                               if figk < 1.0 else ch)
                    out.append("<div class='%s'>%s%s%s</div>" % (cls, mark, figbody, tail))
            else:
                prev_fig = False
                out.append("<div class='fig'>%s<div class='cap'>%s</div></div>" % (svg, esc(f.get("cap",""))))
    out.append("</div></body></html>")
    return "\n".join(out)

def render(html, out_pdf, opts):
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as fh:
        fh.write(html); path = fh.name
    cmd = [WK, "--quiet"] + opts + [path, out_pdf]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("wkhtmltopdf failed: %s %s" % (r.stdout, r.stderr))
    return out_pdf

def _fig_title(svg):
    """The figure's own title block: the text drawn at the root of the SVG, above
    the artwork group. Empty when the figure carries none."""
    try:
        root = ET.fromstring(SVGSLICE.S._clean(svg))
    except Exception:
        return ""
    parts = []
    for ch in root:
        tag = ch.tag.split('}')[-1]
        if tag == 'g':
            break
        if tag == 'text':
            t = " ".join(''.join(ch.itertext()).split())
            if t:
                parts.append(t)
    return " ".join(parts)

def _short(cap, limit=48):
    """The figure's short title: its caption, cut at its own first clause where
    that fits, otherwise at a word boundary."""
    cap = " ".join((cap or "").split())
    if len(cap) <= limit:
        return cap
    head = cap[:limit]
    for sep in (": ", " - ", ", "):
        i = head.rfind(sep)
        if i >= 12:
            return head[:i].rstrip(" ,:;-")
    cut = head[:head.rfind(" ")] if " " in head else head
    return cut + "\u2026"

def figure_cues(raw_pdf, figs, rec):
    """Per page: the short title of a figure that continues from the page before.

    Derived at print time (H309): a figure's caption appears once, on the page its
    last chunk lands on, and each chunk before it takes exactly one page, so the
    figure's pages are counted back from the caption. The cue goes on every page of
    the figure except its first.
    """
    import pymupdf, re
    norm = lambda t: re.sub(r'\s+', '', t)
    doc = pymupdf.open(raw_pdf)
    pages = [norm(" ".join(pg.get_text().split())) for pg in doc]
    cues = [None] * len(pages)
    for fid, short, nch, cap in LAST_FIGS:
        key = norm(cap)[:60]
        if not key:
            continue
        hits = [i for i, t in enumerate(pages) if key in t]
        if not hits:
            continue
        last = hits[-1]
        first = last - (nch - 1)
        for i in range(first + 1, last + 1):
            if 0 <= i < len(cues):
                cues[i] = short
    return cues

def canon_hash(pdf):
    """The print's canonical content hash: the identity of the document.

    A PDF's own sha256 changes on every rebuild, because wkhtmltopdf stamps the
    creation date into the document metadata; it identifies a delivered file, not
    a document. This hash never reads metadata. It covers the page count, each
    page's size, and each page's content stream with its resources: the text and
    its positions, the vector paths, and every embedded image. Two builds of the
    same document agree; a dropped figure, a moved paragraph or a changed word
    does not.
    """
    import hashlib as _h
    from pypdf import PdfReader
    r = PdfReader(pdf)
    hh = _h.sha256(b"mkprint-canon-v1\n")
    hh.update(b"pages %d\n" % len(r.pages))
    for i, pg in enumerate(r.pages):
        mb = pg.mediabox
        hh.update(b"page %d %.2f %.2f\n" % (i + 1, float(mb.width), float(mb.height)))
        try:
            data = pg.get_contents().get_data()
        except Exception:
            data = b""
        hh.update(b"content %s\n" % _h.sha256(data).hexdigest().encode())
        res = pg.get("/Resources")
        res = res.get_object() if hasattr(res, "get_object") else (res or {})
        xo = res.get("/XObject") if res else None
        try:
            items = sorted(xo.items())
        except Exception:
            items = []
        for name, ref in items:
            try:
                obj = ref.get_object(); d = obj.get_data()
            except Exception:
                continue
            hh.update(b"xobj %s %s %d\n"
                      % (str(name).encode(), _h.sha256(d).hexdigest().encode(), len(d)))
    return hh.hexdigest()


def report(final):
    """Say which hash is which, every time, so the two are never confused."""
    import hashlib as _h
    print("  PDF   sha256 %s   (this file: changes on every rebuild)"
          % _h.sha256(open(final, "rb").read()).hexdigest())
    print("  CANON sha256 %s   (the document: same content, same hash)"
          % canon_hash(final))


def stamp(src, dst, head, foot_left, pages=None, cues=None, sep=" / "):
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from pypdf import PdfReader, PdfWriter
    reader = PdfReader(src)
    n = len(reader.pages)
    w, h = float(reader.pages[0].mediabox.width), float(reader.pages[0].mediabox.height)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(w, h))
    for i in range(n):
        if i > 0 and head:
            c.setFont("Helvetica", 8)
            c.setFillColorRGB(0x6b/255, 0x72/255, 0x80/255)
            c.drawString(51, h - 36.1, head)
        if cues and cues[i]:
            c.setFont("Helvetica-Oblique", 7.5)
            c.setFillColorRGB(0x6b/255, 0x72/255, 0x80/255)
            c.drawRightString(w - 51, h - 36.1, (cues[i] + " continued").upper())
        c.setFont("Helvetica", 7)
        c.setFillColorRGB(0x6b/255, 0x72/255, 0x80/255)
        c.drawString(51, h - 816.0, foot_left + " ")
        c.drawRightString(w - 51, h - 816.0, "%d%s%d" % (i+1, sep, n))
        c.showPage()
    c.save()
    buf.seek(0)
    over = PdfReader(buf)
    writer = PdfWriter(clone_from=src)
    for i, page in enumerate(writer.pages):
        page.merge_page(over.pages[i])
    with open(dst, "wb") as fh:
        writer.write(fh)

STOP = {"a","an","and","as","at","but","by","for","in","of","on","or","the","to","with"}

def is_lecture(rec):
    """A lecture record carries blocks in its sections; a guideline record carries lines."""
    secs = rec.get("sections") or []
    return bool(secs) and isinstance(secs[0], dict) and "blocks" in secs[0]

def _short_title(t):
    return (t or "").split(":")[0].strip()

def _cover_title(t):
    words = _short_title(t).split()
    out = []
    for i, w in enumerate(words):
        lw = w.lower()
        out.append(lw if (i > 0 and lw in STOP) else (w[:1].upper() + w[1:]))
    return " ".join(out)

def _lede(rec):
    sub = ((rec.get("deck") or {}).get("subtitle") or "").strip()
    if sub:
        return sub
    t = rec.get("title") or ""
    if ":" in t:
        rest = t.split(":", 1)[1].strip()
        if rest:
            return rest[:1].upper() + rest[1:]
    return ""

def _evidence(rec):
    cur = " ".join((rec.get("current") or "").split())
    if not cur:
        return ""
    first = re.split(r'(?<=[.!?])\s', cur)[0]
    return re.sub(r'\bthrough\s+\d{1,2}\s+', 'through ', first)

def _src(s):
    s = " ".join((s or "").split())
    if not s:
        return ""
    if s.lower().startswith("source:"):
        return "<p class='src'>%s</p>" % esc(s)
    if s.lower().startswith("sources:"):
        return "<p class='src'>Source:%s</p>" % esc(s[len("sources:"):])
    return "<p class='src'>Source: %s</p>" % esc(s)

def _lecture_block(b):
    """One block. An unknown type is a hard stop, never a silent drop."""
    t = b.get("t")
    out = []
    if t == "p":
        body = "<p class='pb'>%s</p>" % esc(b.get("x", ""))
        src = _src(b.get("s"))
        # A source line must not be separated from the paragraph it belongs to.
        # wkhtmltopdf ignores page-break-after:avoid, so the pair is boxed. The box
        # is only used when the pair is short enough to fit a page comfortably;
        # a long paragraph keeps the right to break rather than leaving a white hole.
        if src and len(" ".join((b.get("x") or "").split())) <= 1100:
            out.append("<div class='pgrp'>%s%s</div>" % (body, src))
        else:
            out.append(body)
            out.append(src)
    elif t == "key":
        items = b.get("items") or []
        out.append("<div class='kpbox'><h3>%s</h3><ul class='kp'>" % esc(b.get("title") or "Key point"))
        for it in items:
            n = (it.get("n") or "").strip()
            lab = "<b>%s.</b> " % esc(n) if n else ""
            out.append("<li>%s%s</li>" % (lab, esc(it.get("l", ""))))
        out.append("</ul></div>")
    elif t == "trap":
        items = b.get("items") or []
        out.append("<div class='kpbox'><h3>Traps</h3><ol class='num'>")
        for it in items:
            out.append("<li>%s</li>" % esc(it if isinstance(it, str) else it.get("l", "")))
        out.append("</ol></div>")
    elif t == "ul":
        items = b.get("items") or []
        out.append("<ul class='kp'>")
        for it in items:
            out.append("<li>%s</li>" % esc(it if isinstance(it, str) else it.get("l", "")))
        out.append("</ul>")
        out.append(_src(b.get("s")))
    elif t == "table":
        # Older records carry a bare table block: {"t":"table","head":[...],"rows":[...]}.
        # Rendered through the same code path as figd so the markup is identical.
        b = {"t": "figd", "kind": "table",
             "data": {"head": b.get("head") or [], "rows": b.get("rows") or []},
             "cap": b.get("cap"), "s": b.get("s")}
        return _lecture_block(b)
    elif t == "figd":
        kind = b.get("kind") or ""
        if kind != "table":
            raise SystemExit("lecture block figd kind %r has no case" % kind)
        data = b.get("data") or {}
        head = data.get("head") or []
        rows = data.get("rows") or []
        out.append("<div class='kpbox'>")
        if b.get("cap"):
            out.append("<div class='cap'>%s</div>" % esc(b["cap"]))
        out.append("<table class='t'>")
        if head:
            out.append("<tr>%s</tr>" % "".join("<th>%s</th>" % esc(h) for h in head))
        for r in rows:
            out.append("<tr>%s</tr>" % "".join(
                "<td%s>%s</td>" % (" class='b'" if i == 0 else "", esc(c))
                for i, c in enumerate(r)))
        # the table and its source line are one object; a source line alone at the
        # top of the next page is the same defect as an orphaned paragraph source
        out.append("</table>")
        out.append(_src(b.get("s")))
        out.append("</div>")
    else:
        raise SystemExit("lecture block type %r has no case" % t)
    return "".join(x for x in out if x)

def build_lecture_html(rec, exported=EXPORTED_DEFAULT):
    out = []
    title = _cover_title(rec.get("title"))
    out.append("<!doctype html><html><head><meta charset='utf-8'><title>%s</title>" % esc(title))
    out.append("<style>%s</style></head><body>" % LECSS)
    # cover
    out.append("<div class='cover'>")
    out.append("<div class='kick'>HEMATOLOGY ACADEMY</div>")
    out.append("<h1>%s</h1>" % esc(title))
    lede = _lede(rec)
    if lede:
        out.append("<p>%s</p>" % esc(lede))
    ev = _evidence(rec)
    if ev:
        out.append("<p>%s</p>" % esc(ev))
    out.append("<p class='note'>Review lecture exported %s. Personal study copy for "
               "signed-in learners.</p>" % exported)
    out.append("</div>")
    # front matter
    out.append("<div class='front'>")
    out.append("<h2>Learning objectives</h2>")
    out.append("<ol class='num'>")
    for o in rec.get("objectives") or []:
        out.append("<li>%s</li>" % esc(o))
    out.append("</ol>")
    props = rec.get("props") or []
    out.append("<h3>Executive summary: %d propositions</h3>" % len(props))
    out.append("<ol class='num'>")
    for o in props:
        out.append("<li>%s</li>" % esc(o))
    out.append("</ol>")
    out.append("</div>")
    # sections
    n = 0
    for s in rec["sections"]:
        n += 1
        no = s.get("no")
        try:
            num = ROMAN[int(no) - 1]
        except Exception:
            num = ROMAN[(n - 1) % len(ROMAN)]
        blocks = s.get("blocks") or []
        # A heading may not be stranded at a page foot with its content overleaf.
        # The marker, the title, the lead and the first block are boxed together;
        # if the box is taller than a page wkhtmltopdf breaks inside it, which is
        # the fallback rather than the rule.
        out.append("<div class='secopen'>")
        out.append("<div class='sechead'><div class='skick'>SECTION %s</div><h2>%s</h2></div>"
                   % (num, esc(s.get("title", ""))))
        if s.get("lead"):
            out.append("<p class='lead'>%s</p>" % esc(s["lead"]))
        if blocks:
            out.append(_lecture_block(blocks[0]))
        out.append("</div>")
        for b in blocks[1:]:
            out.append(_lecture_block(b))
    # check yourself
    chk = rec.get("check") or []
    if chk:
        qas = ["<div class='qa'><p class='q'>%d. %s</p><p class='a'>Answer: %s</p></div>"
               % (i + 1, esc(c.get("q", "")), esc(c.get("a", ""))) for i, c in enumerate(chk)]
        out.append("<div class='secopen'><h2>Check yourself</h2>%s</div>" % qas[0])
        out.extend(qas[1:])
    # references
    refs = rec.get("refs") or []
    if refs:
        items = "".join("<li>%s</li>" % esc(r.get("text", "")) for r in refs)
        out.append("<div class='secopen'><h3>References</h3><ol class='num'>%s</ol></div>" % items)
    out.append("</body></html>")
    return "\n".join(out)

FOOT = ("Not medical advice. For personal study by signed-in learners. Figures "
        "remain the property of their sources and are credited in place; do not "
        "redistribute.")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--canon", default="", help="print the canonical hash of an existing PDF and exit")
    ap.add_argument("--records", default="")
    ap.add_argument("--figs", default="")
    ap.add_argument("--outdir", default="")
    ap.add_argument("--only", default=None)
    ap.add_argument("--paginate-figs", action="store_true")
    ap.add_argument("--dpi", default=None)
    ap.add_argument("--margin-bottom", default=None)
    ap.add_argument("--margin-left", default="18mm")
    ap.add_argument("--margin-right", default="18mm")
    ap.add_argument("--exported", default=EXPORTED_DEFAULT)
    a = ap.parse_args()
    if a.canon:
        print("CANON sha256 %s  %s" % (canon_hash(a.canon), a.canon))
        return
    if not a.records or not a.outdir:
        raise SystemExit("mkprint: --records and --outdir are required to build")
    recs = json.load(open(a.records))
    if isinstance(recs, dict):
        recs = [recs]
    figs = json.load(open(a.figs)) if a.figs and a.figs != "-" else {}
    os.makedirs(a.outdir, exist_ok=True)
    def _opts(mb):
        o = ["--page-size","A4","--margin-top","20mm","--margin-bottom",mb,
             "--margin-left",a.margin_left,"--margin-right",a.margin_right,"--encoding","utf-8"]
        if a.dpi:
            o += ["--dpi", str(a.dpi)]
        return o
    for rec in recs:
        if a.only and rec["key"] != a.only:
            continue
        if is_lecture(rec):
            opts = _opts(a.margin_bottom or "22mm")
            html = build_lecture_html(rec, exported=a.exported)
            raw = os.path.join(a.outdir, rec["key"] + ".raw.pdf")
            final = os.path.join(a.outdir, "print-%s.pdf" % rec["key"])
            render(html, raw, opts)
            stamp(raw, final, _short_title(rec.get("title", "")), FOOT)
            print("wrote", final)
            report(final)
            continue
        # Guideline-shaped records were accepted at a 19mm bottom margin and an
        # unspaced n/N footer; lecture-shaped records at 22mm and "n / N".
        opts = _opts(a.margin_bottom or "19mm")
        html = build_html(rec, figs, exported=a.exported, paginate=a.paginate_figs)
        raw = os.path.join(a.outdir, rec["key"] + ".raw.pdf")
        final = os.path.join(a.outdir, "print-%s.pdf" % rec["key"])
        render(html, raw, opts)
        stamp(raw, final, rec["name"], FOOT, cues=figure_cues(raw, figs, rec))
        print("wrote", final)
        report(final)

if __name__ == "__main__":
    main()

# ==== BEGIN slice ====
#!/usr/bin/env python3
"""Slice a figure SVG into page-sized chunks at node boundaries."""
import re, xml.etree.ElementTree as ET

def _clean(svg):
    # drop duplicate attributes (the source SVGs carry e.g. two fill= on one <text>)
    def fix(m):
        tag = m.group(0)
        seen=set(); out=[]
        for am in re.finditer(r'([\w:-]+)="([^"]*)"', tag):
            if am.group(1) in seen: continue
            seen.add(am.group(1)); out.append('%s="%s"' % (am.group(1), am.group(2)))
        name = re.match(r'<\s*([\w:-]+)', tag).group(1)
        selfclose = tag.rstrip().endswith('/>')
        return '<%s %s%s' % (name, ' '.join(out), '/>' if selfclose else '>')
    return re.sub(r'<[a-zA-Z][^<>]*>', fix, svg)

def _yext(el, offset):
    tag = el.tag.split('}')[-1]
    if tag == 'rect':
        y = float(el.get('y', 0)); h = float(el.get('height', 0))
        return (y+offset, y+h+offset)
    if tag == 'text':
        y = float(el.get('y', 0)); fs = float(el.get('font-size', 12))
        return (y-fs*0.85+offset, y+fs*0.3+offset)
    if tag == 'path':
        d = el.get('d', '')
        nums = [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', d)]
        ys = nums[1::2]
        if not ys: return (offset, offset)
        return (min(ys)+offset, max(ys)+offset)
    if tag in ('polygon', 'polyline'):
        pts = [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', el.get('points', ''))]
        ys = pts[1::2]
        if not ys: return (offset, offset)
        return (min(ys)+offset, max(ys)+offset)
    if tag == 'line':
        try:
            y1 = float(el.get('y1', 0)); y2 = float(el.get('y2', 0))
        except ValueError:
            return (offset, offset)
        return (min(y1, y2)+offset, max(y1, y2)+offset)
    if tag in ('circle', 'ellipse'):
        try:
            cy = float(el.get('cy', 0)); r = float(el.get('ry', el.get('r', 0)))
        except ValueError:
            return (offset, offset)
        return (cy-r+offset, cy+r+offset)
    return (offset, offset)

def paginate(svg, page_units=460.0, header_units=40.0, first_units=240.0):
    clean = _clean(svg)
    root = ET.fromstring(clean)
    vb = [float(x) for x in root.get('viewBox').split()]
    W, H = vb[2], vb[3]
    # the single wrapper <g>
    g = None
    for ch in root:
        if ch.tag.split('}')[-1] == 'g':
            g = ch; break
    off = 0.0
    if g is not None:
        m = re.search(r'translate\(\s*(-?[\d.]+)\s*[, ]\s*(-?[\d.]+)\s*\)', g.get('transform',''))
        if m: off = float(m.group(2))
        kids = list(g)
        parent_attrs = dict(g.attrib)
    else:
        kids = [c for c in root if c.tag.split('}')[-1] != 'title']
        parent_attrs = {}
    items = []
    for el in kids:
        tag = el.tag.split('}')[-1]
        y0, y1 = _yext(el, off)
        # skip the full-width background rect
        if tag == 'rect' and abs(float(el.get('width', 0)) - W) < 1 and abs(float(el.get('height', 0)) - H) < 1:
            continue
        items.append((y0, y1, el))
    items.sort(key=lambda t: (t[0], t[1]))
    # cluster into node units: each card rect plus the text/paths whose centre falls inside it
    cards=[it for it in items if it[2].tag.split('}')[-1]=='rect'
           and 18 <= float(it[2].get('height',0)) <= 200
           and float(it[2].get('width',0)) <= W-2]
    used=set(); units=[]
    for c in cards:
        cy0,cy1,_=c
        members=[c]; used.add(id(c))
        for it in items:
            if id(it) in used: continue
            tag=it[2].tag.split('}')[-1]
            if tag=='rect': continue
            mid=(it[0]+it[1])/2
            if cy0-1 <= mid <= cy1+1:
                members.append(it); used.add(id(it))
        units.append(members)
    for it in items:
        if id(it) not in used and it[2].tag.split('}')[-1]!='rect':
            units.append([it])
    units.sort(key=lambda u: min(m[0] for m in u))
    units.sort(key=lambda u: min(m[0] for m in u))
    items=[(min(m[0] for m in u), max(m[1] for m in u), u) for u in units]
    # the header block = the title/subtitle texts at the top of the drawing
    head_end = 0.0
    for y0, y1, unit in items[:8]:
        for el in unit:
            if el[2].tag.split('}')[-1] == 'text' and float(el[2].get('y', 0)) + off < 130:
                head_end = max(head_end, y1)
    pages = []
    i = 0
    first = True
    while i < len(items):
        top = 0.0 if first else items[i][0] - 6.0
        cap = first_units if first else page_units - header_units
        bottom = (head_end if first else top + header_units) + cap
        j = i; last_fit = i
        while j < len(items) and items[j][1] <= bottom:
            last_fit = j; j += 1
        if j == i:
            j = i + 1
            last_fit = i
        end = last_fit
        chunk = items[i:end+1]
        pages.append((top, max(t[1] for t in chunk), chunk))
        i = end + 1
        first = False
    return [(a, b, chunk) for a, b, chunk in pages], root, W, H, off

def build_svg(root, W, a, b, chunk, title=None, cont=False, off=0.0, gt='translate(0,0)'):
    body = ET.tostring
    parts = []
    for y0, y1, unit in chunk:
        for it in unit:
            parts.append(body(it[2], encoding='unicode'))
    head = ''
    out = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 %g %g %g" '
           'preserveAspectRatio="xMidYMid meet" role="img" '
           'style="display:block;width:100%%;height:auto" '
           'font-family="system-ui,-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif">'
           '<rect x="0" y="%g" width="%g" height="%g" fill="#ffffff"/>'
           '<g transform="%s">%s</g></svg>'
           % (a, W, b-a, a, W, b-a, gt, ''.join(parts)))
    import re as _re
    out = _re.sub(r'<\/?ns\d+:', lambda m: '<' if m.group(0)[1] != '/' else '</', out)
    out = _re.sub(r'\s+xmlns:ns\d+="[^"]*"', '', out)
    out = _re.sub(r'&(?![a-zA-Z#][a-zA-Z0-9]*;)', '&amp;', out)
    return out

def slice_svg(svg, page_units=460.0, report=None, first_units=240.0):
    pages, root, W, H, off = paginate(svg, page_units, first_units=first_units)
    GT = [off and 'translate(0,%g)' % off or 'translate(0,0)']
    if report is not None:
        ncards=len([1 for p in pages for u in p[2] for it in u[2:] if False])
        report.update(dict(pages=len(pages), height=H, page_units=page_units))
    # title = the first big bold text
    title = ''
    for y0, y1, unit in pages[0][2]:
        for el in unit:
            if el[2].tag.split('}')[-1] == 'text' and el[2].get('font-size') == '15.5':
                title += (el[2].text or '')
    out = []
    for n, (a, b, chunk) in enumerate(pages):
        out.append(build_svg(root, W, a, b, chunk, title=title, cont=(n > 0), off=off, gt=GT[0]))
    return out

# ==== END slice ====

# ==== BEGIN inkslice ====
"""Ink-row figure pagination.

The row profile comes from wkhtmltopdf's own render of the figure at the fixed
column width - not from an SVG rasteriser - so the rows it calls clear are clear
in the print.  A cut must be 6 units clear of any text box and of any card edge;
connector strokes may be crossed, because a line that reaches the page edge and
resumes on the next page reads as a continuation.
"""
import os, re, subprocess, tempfile
import xml.etree.ElementTree as ET
import pymupdf
import slice as S

COLUMN_PT = 491.0     # measured width of the figure column at the fixed scale
CLEAR = 6.0           # units clear of text and of card edges
GAP_CLEAR = 5.0       # card-edge clearance for a cut between two cards
MIN_FILL = 140.0      # do not cut before this much of the page is used
LABEL_BAND = 40.0     # a label this close above a cut is repeated below it
REPEAT_GAP = 16.0
PAGE_PT = 842.0
STATS = []            # per paginate() call: (cut, inside_card, card_height)

def _wk_raster(svg, W, dpi=144):
    """Rasterise the figure through wkhtmltopdf and return per-unit ink flags."""
    d = tempfile.mkdtemp()
    html = os.path.join(d, "f.html")
    pdf = os.path.join(d, "f.pdf")
    with open(html, "w") as f:
        f.write('<html><head><style>@page{size:A4;margin:0}'
                'html,body{margin:0;padding:0}'
                'svg{display:block;width:%gpt;height:auto}'
                '</style></head><body>%s</body></html>' % (COLUMN_PT, svg))
    subprocess.run(["wkhtmltopdf", "--quiet", "--enable-local-file-access",
                    html, pdf], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    doc = pymupdf.open(pdf)
    px_per_pt = dpi / 72.0
    page_px = int(round(PAGE_PT * px_per_pt))
    total = doc.page_count * page_px
    flags = bytearray(total)
    for k in range(doc.page_count):
        pix = doc[k].get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
        s, stride = pix.samples, pix.stride
        for r in range(pix.height):
            row = s[r*stride:(r+1)*stride]
            if min(row) < 225:
                idx = k*page_px + r
                if idx < total:
                    flags[idx] = 1
    doc.close()
    for p in (html, pdf):
        try: os.unlink(p)
        except OSError: pass
    try: os.rmdir(d)
    except OSError: pass
    return flags, px_per_pt

def _walk(root):
    """Yield (element, effective y offset) for every element under root."""
    out = []
    def rec(el, acc):
        for ch in el:
            t = acc
            m = re.search(r'translate\(\s*(-?[\d.]+)\s*[, ]\s*(-?[\d.]+)\s*\)',
                          ch.get('transform', '') or '')
            if m:
                t = acc + float(m.group(2))
            out.append((ch, t))
            rec(ch, t)
    rec(root, 0.0)
    return out

def _bands(root):
    out = []
    for el, off in _walk(root):
        if el.tag.split('}')[-1] != 'text':
            continue
        try:
            y = float(el.get('y', 0)) + off
            fs = float(el.get('font-size', 12))
        except ValueError:
            continue
        txt = ''.join(el.itertext()).strip()
        out.append((y - 0.80*fs, y + 0.28*fs, fs <= 13.0 and len(txt) <= 60, el))
    return out

def paginate(svg, page_units=520.0, first_units=300.0):
    clean = S._clean(svg)
    root = ET.fromstring(clean)
    vb = [float(x) for x in root.get('viewBox').split()]
    W, H = vb[2], vb[3]
    g = None
    for ch in root:
        if ch.tag.split('}')[-1] == 'g':
            g = ch; break
    off = 0.0
    gt = 'translate(0,0)'
    if g is not None:
        m = re.search(r'translate\(\s*(-?[\d.]+)\s*[, ]\s*(-?[\d.]+)\s*\)', g.get('transform',''))
        if m: off = float(m.group(2))
        gt = 'translate(0,%g)' % off

    SKIP = ('defs', 'title', 'style', 'metadata', 'g', 'desc', 'clipPath', 'symbol')
    items = []
    def add(el, o, grp):
        m = re.search(r'translate\(\s*(-?[\d.]+)\s*[, ]\s*(-?[\d.]+)\s*\)', el.get('transform', '') or '')
        if m:
            o = o + float(m.group(2))     # an element can carry its own shift
        if el.tag.split('}')[-1] == 'rect':
            try:
                if abs(float(el.get('width', 0)) - W) < 1 and abs(float(el.get('height', 0)) - H) < 1:
                    return
            except ValueError:
                pass
        y0, y1 = S._yext(el, o)
        items.append((y0, y1, el, grp))
    # elements that sit at the root, outside the artwork group, are part of the
    # drawing too (title block, credit line): they carry no group transform
    for ch in root:
        if ch is g or ch.tag.split('}')[-1] in SKIP:
            continue
        add(ch, 0.0, 0)
    if g is not None:
        for ch in g:
            if ch.tag.split('}')[-1] in SKIP:
                continue
            add(ch, off, 1)
    items.sort(key=lambda t: (t[0], t[1]))
    group_ids = frozenset(id(it[2]) for it in items if it[3])

    flags, px_per_pt = _wk_raster(svg, W)
    units_per_px = (W / COLUMN_PT) / px_per_pt      # units per raster pixel
    n = int(H) + 3
    ink = bytearray(n + 2)
    for u in range(n):
        r = int(u / units_per_px)
        if 0 <= r < len(flags):
            ink[u] = flags[r]

    bands = _bands(root)
    rects = []
    for y0, y1, el, grp in items:
        if el.tag.split('}')[-1] == 'rect':
            try:
                hh = float(el.get('height', 0))
            except ValueError:
                continue
            if 18 <= hh <= 700 and hh < H - 1:
                rects.append((y0, y1))

    # a branch label sits outside every card; a line of card body text does not
    bands = [(t, bt, (isl and not any(a + 4 < (t + bt) / 2.0 < b - 4 for a, b in rects)), el)
             for t, bt, isl, el in bands]

    def near_text(u):
        return any(t - CLEAR <= u <= bt + CLEAR for t, bt, _, _ in bands)
    def near_edge(u):
        return any(abs(u - e) <= CLEAR for a, b in rects for e in (a, b))
    def legal(u):
        if u <= 1 or u >= H - 1: return False
        if near_text(u) or near_edge(u): return False
        return True

    def gap_cut(u):
        """A row between two cards: clear of both card edges and of every text box,
        so nothing is sliced and any label in the gap falls on the next page with
        the card it points into."""
        if any(a + 0.5 < u < b - 0.5 for a, b in rects):
            return False
        return not any(abs(u - e) < GAP_CLEAR for a, b in rects for e in (a, b))

    def card_at(u):
        for a, b in rects:
            if a + 0.5 < u < b - 0.5:
                return (a, b)
        return None

    def keep_whole(u, floor):
        """A card that fits a page moves to the next page whole instead of being
        split. A card taller than a page has to split, at a legal row."""
        for _ in range(20):
            c = card_at(u)
            if c is None:
                return u
            a0, b0 = c
            if (b0 - a0) > page_units:
                return u
            v = int(a0) - 1
            nxt = None
            while v > floor:
                if gap_cut(v):
                    nxt = float(v); break
                v -= 1
            if nxt is None:
                return u
            u = nxt
        return u

    def fix_widow(cut, floor):
        """A page must not end on a branch label with no card under it."""
        lab = None
        for t, bt, isl, _ in bands:
            if not isl or bt > cut:
                continue
            if bt >= cut - LABEL_BAND:      # the reprint rule carries it over
                continue
            has_card = any(a > bt and b <= cut for a, b in rects)
            if not has_card:
                if lab is None or bt > lab[1]:
                    lab = (t, bt)
        if lab is None:
            return cut
        u = int(lab[0]) - 7
        while u > floor:
            if legal(u): return float(u)
            u -= 1
        nxt = [a for a, b in rects if a > lab[1]]
        if nxt:
            card = min(nxt)
            bot = max(b for a, b in rects if a == card)
            u = int(bot) + 7
            while u < min(H - 1, bot + 60):
                if legal(u): return float(u)
                u += 1
        return cut

    rows = [u for u in range(2, int(H) - 2) if legal(u)]
    _all = [u for u in range(2, int(H) - 2) if gap_cut(u)]
    gap_rows = [u for i, u in enumerate(_all) if i == 0 or u != _all[i-1] + 1]
    import bisect
    def last_gap(lo, hi):
        i = bisect.bisect_right(gap_rows, hi) - 1
        if i >= 0 and gap_rows[i] > lo:
            return float(gap_rows[i])
        return None
    pages = []
    top = 0.0
    first = True
    while top < H - 2:
        budget = first_units if first else page_units
        floor = top + MIN_FILL
        cut = None
        tries = 0
        while cut is None and tries < 8:
            limit = min(H - 1, top + budget + 18 + tries * 60)
            # prefer a cut between two cards: nothing is severed there
            cut = last_gap(floor, limit)
            if cut is None:
                u = int(limit)
                while u > floor:
                    if legal(u):
                        cut = float(u); break
                    u -= 1
            tries += 1
        if cut is None:
            pages.append((top, H))
            break
        cut = fix_widow(cut, floor)
        if cut <= top + 40:
            cut = float(int(min(H - 1, top + budget)))
        pages.append((top, cut))
        top = cut
        first = False

    if len(pages) >= 2:
        a0 = pages[-2][0]; d0 = pages[-1][1]
        budget = page_units
        if (d0 - a0) <= budget:
            pages = pages[:-2] + [(a0, d0)]
        elif (pages[-1][1] - pages[-1][0]) < 0.45 * budget:
            target = a0 + (d0 - a0) / 2.0
            cand = [u for u in rows if a0 + MIN_FILL <= u <= d0 - MIN_FILL
                    and abs(u - target) <= 140 and card_at(u) is None]
            if cand:
                cut = float(min(cand, key=lambda u: abs(u - target)))
                pages[-2] = (a0, cut)
                pages[-1] = (cut, d0)
    if len(pages) > 1 and pages[-1][1] - pages[-1][0] < 80:
        pages = pages[:-2] + [(pages[-2][0], H)]

    del STATS[:]
    for (a, b) in pages[:-1]:
        c = card_at(b)
        STATS.append((b, bool(c), round((c[1] - c[0]), 1) if c else 0.0))

    gap_cuts = set(float(u) for u in gap_rows)
    out = []
    for (a, b) in pages:
        pad = 7.0
        chunk = [it for it in items if a <= (it[0] + it[1]) / 2.0 < b]
        reps = []
        if a > 0:
            for t, bt, isl, el in bands:
                if isl and ((a - LABEL_BAND <= bt <= a + 1) or (t <= a <= bt)):
                    reps.append((t, bt, el))
        rep_ids = {id(el) for _, _, el in reps}
        if b < H - 2:      # no next page to carry the label: leave it where it is
            for t, bt, isl, el in bands:
                if isl and t < b and bt >= b - LABEL_BAND:
                    rep_ids.add(id(el))
        chunk = [it for it in chunk if id(it[2]) not in rep_ids]
        out.append((a, b, chunk, reps, pad))
    return out, root, W, H, off, gt, ink, units_per_px, group_ids

def build_svg(root, W, a, b, chunk, reps, gt, H=0.0, group_ids=frozenset(), pad=7.0):
    grp_parts = []
    root_parts = []
    for it in chunk:
        s = ET.tostring(it[2], encoding='unicode')
        (grp_parts if it[3] else root_parts).append(s)
    for y0, y1, el in reps:
        dy = (a + REPEAT_GAP) - y0
        s = ('<g transform="translate(0,%g)">%s</g>'
             % (dy, ET.tostring(el, encoding='unicode')))
        (grp_parts if id(el) in group_ids else root_parts).append(s)
    bp = min(H, b + pad) if H else b + pad
    s = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 %g %g %g" '
         'preserveAspectRatio="xMidYMid meet" role="img" '
         'style="display:block;width:100%%;height:auto" '
         'font-family="system-ui,-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif">'
         '<rect x="0" y="%g" width="%g" height="%g" fill="#ffffff"/>'
         '<g>%s</g><g transform="%s">%s</g></svg>'
         % (a, W, bp - a, a, W, bp - a, ''.join(root_parts), gt, ''.join(grp_parts)))
    s = re.sub(r'<\/?ns\d+:', lambda m: '<' if m.group(0)[1] != '/' else '</', s)
    s = re.sub(r'\s+xmlns:ns\d+="[^"]*"', '', s)
    s = re.sub(r'&(?![a-zA-Z#][a-zA-Z0-9]*;)', '&amp;', s)
    return s

def slice_svg(svg, page_units=520.0, first_units=300.0):
    pages, root, W, H, off, gt, ink, upp, gids = paginate(svg, page_units, first_units)
    return [build_svg(root, W, a, b, ch, reps, gt, H, gids, pad) for (a, b, ch, reps, pad) in pages], pages, H

# ==== END inkslice ====
