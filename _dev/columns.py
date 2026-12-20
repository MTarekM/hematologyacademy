"""Column-aware PDF text extraction for the Dr Khaled Magdy slide decks.

Why: the decks are PowerPoint exports with side-by-side comparison columns.
pdftotext reads across them and interleaves the columns, so a correct quote from
one cell comes out as absent. This reads word boxes with PyMuPDF, finds vertical
gutters by pixel occupancy, assigns each word to a column by its left edge, and
reads each column top to bottom.

Verified on Endocrinology page 120: DeQuervain's cell extracts as
  "Granulomatous; mixed inflammatory cells (MQs & multinucleated giant cells)"
while linear extraction gives
  "Granulomatous; mixed HURTHLE cells, lymphoid inflammatory cells (MQs ..."
"""
import re, fitz

def page_columns(page, min_gap=6):
    words = page.get_text("words")
    if not words:
        return []
    lo = int(min(w[0] for w in words)); hi = int(max(w[2] for w in words))
    occ = [False] * (hi - lo + 2)
    for w in words:
        for x in range(int(w[0]), int(w[2]) + 1):
            occ[x - lo] = True
    gutters = []; run = 0
    for i, o in enumerate(occ):
        if not o:
            run += 1
        else:
            if run >= min_gap:
                gutters.append(i - run)
            run = 0
    bounds = [lo] + [g + lo for g in gutters] + [hi + 1]
    out = []
    for a, b in zip(bounds, bounds[1:]):
        cw = [w for w in words if a <= w[0] < b]
        if not cw:
            continue
        cw.sort(key=lambda w: (round(w[1] / 4), w[0]))
        lines = []; cur = []; last = None
        for w in cw:
            if last is not None and abs(w[1] - last) > 4:
                lines.append(" ".join(x[4] for x in cur)); cur = []
            cur.append(w); last = w[1]
        if cur:
            lines.append(" ".join(x[4] for x in cur))
        out.append(" ".join(lines))
    return out

def norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', (s or '').lower().replace('\u2019', "'")).strip()

def page_columns_norm(page, min_gap=6):
    return [norm(c) for c in page_columns(page, min_gap)]


def page_columns_fallback(page):
    """Try progressively narrower gutters; if the page still reads as one column,
    split each text line at horizontal gaps so table cells on one row stay apart."""
    for gap in (6, 4, 3, 2):
        cols = page_columns_norm(page, min_gap=gap)
        if len(cols) > 1:
            return cols, 'gutter%d' % gap
    words = page.get_text("words")
    if not words:
        return [], 'empty'
    rows = {}
    for w in words:
        rows.setdefault(round(w[1] / 4), []).append(w)
    cells = []
    for key in sorted(rows):
        line = sorted(rows[key], key=lambda w: w[0])
        cur = [line[0]]
        for prev, w in zip(line, line[1:]):
            if w[0] - prev[2] >= 10:
                cells.append(" ".join(x[4] for x in cur)); cur = []
            cur.append(w)
        cells.append(" ".join(x[4] for x in cur))
    return [norm(c) for c in cells], 'rowcells'
