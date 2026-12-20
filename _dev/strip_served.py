#!/usr/bin/env python3
"""Licence and build-note strip over served Step 1 items. The served chunk is the base.

usage: strip_served.py <served step1-XXXXXXXX.js> [--out new.js] [--sidecar writers.json]   (no --out = check-only)

Removes, from every item:
  1. fact_source (verbatim page text)                       -> sidecar, not served
     evidence and evidence_second (verbatim page sentences)  -> sidecar, not served
  2. quoted fragments in `source`  ("Ref p.N: '...'")       -> reduced to title + page reference, original to sidecar
  3. the "Objective: ..." build note in every text field    -> note to sidecar
  4. spelling: "per cent" -> "percent", "mould" -> "mold"   (stem, options, explanation, option_notes only; never source)
Protected by exact key: evidence, source_page, id, n. Refuses to write if an id disappears, the count changes,
or any gate below fails. Every gate prints its totals on the clean path.
"""
import json, re, sys, hashlib, collections
import internal_keys as IK
# evidence AND evidence_second ARE STRIPPED FROM THE SERVED PAYLOAD AND KEPT IN THE AUTHORING ROWS.
# Decided 2026-12-12. The record's quote_rule says a served bank carries no fact_source by the licence
# ruling, and that on served items the quote assertion "is NOT APPLICABLE and asserts nothing" - so
# evidence on a served item buys the check nothing, because the check does not run there. What it does
# buy is a verbatim page sentence in a blob anyone can download. A field that adds no verification and
# does add a distribution is the wrong way round, whichever list it is on.
# THIS IS NOT THE LICENCE QUESTION ANSWERED. The record supports "deliberate"; nothing in 42 record
# versions supports "permitted". The conservative reading is taken until whoever made the ruling says
# whether a stored-but-unrendered copy is a distribution, and it is reversible in one line if they do.
# THE QUOTE SURVIVES WHERE IT IS CHECKED: working files and the gate's view keep both fields.
PROTECT = {'source_page', 'id', 'n'}
QUOTE = re.compile("p\\.[^\\s:]{1,30}[^:]{0,200}:\\s*['\"\u2018\u2019\u201c\u201d]")
OPEN = re.compile(":\\s*(['\"\u2018\u2019\u201c\u201d])")
CLOSERS = {'"': '"', "'": "'", '\u2018': '\u2019', '\u2019': '\u2019', '\u201c': '\u201d', '\u201d': '\u201d'}
PAGEREF = re.compile(r"\bp\.\s*[A-Za-z0-9.\-]+")
REF = re.compile(r"(?P<ref>[^';]*?\bp\.\s*[A-Za-z0-9.\-]+)\s*:\s*'")
TEXT_FIELDS = ('stem', 'ask', 'explanation', 'distractors', 'topic', 'evidence')
ABBR = r"(?:e\.g|i\.e|vs|etc|Dr|approx|cf|Fig|No|St)"
_END = re.compile(r"[.!?](?=\s+[A-Z(\[]|\s*$)")
_ABBR = re.compile(r"(?:\b%s|\b[A-Za-z])$" % ABBR)
class SENT_END:
    @staticmethod
    def search(text, pos):
        for m in _END.finditer(text, pos):
            if text[m.start()] == '.' and _ABBR.search(text[max(0, m.start() - 6):m.start()]):
                continue
            return m
        return None
OBJ = re.compile(r"(?:(?<=[.!?])\s+|^\s*|(?<=\s))Objective:\s")
NOTE_EXCLUDE = re.compile(r"^The source names")

QUOTE_END = re.compile(r"\s*(?:[;,(]|-\s|:|$)")

def _close_quote(src, start, lim, ch="'"):
    """The mark that ends the quote opened at `start`. A single-quoted fragment can contain an
    apostrophe of its own ("Kussmaul's sign"), so the first apostrophe is not the close: take the
    first one followed by a delimiter or the end of the reference segment. A double-quoted or curly
    fragment closes at its own matching mark."""
    close = CLOSERS.get(ch, ch)
    i = src.find(close, start, lim)
    while i >= 0:
        if ch in ('"', '\u201c', '\u201d') or QUOTE_END.match(src, i + 1):
            return i
        i = src.find(close, i + 1, lim)
    return -1

def reduce_source(src):
    """Cut every "p.N: 'quoted fragment'" down to the reference. Parsed structurally rather than by a
    negated-character regex: a title carrying an apostrophe ("Legionnaires' Disease") must not end the
    reference segment, and a source can cite more than one page."""
    if not QUOTE.search(src): return src, []
    head = None; refs = []; quotes = []; pos = 0
    while True:
        m = OPEN.search(src, pos)
        if not m: break
        ch = m.group(1); q_start = m.end()
        q_end = _close_quote(src, q_start, len(src), ch)
        if q_end < 0: break
        seg = src[pos:m.start()]
        hits = list(PAGEREF.finditer(seg))
        if head is None:
            head = (seg[:hits[-1].start()] if hits else seg).strip()
        if hits and hits[-1].group(0) not in refs: refs.append(hits[-1].group(0))
        quotes.append(src[q_start:q_end])
        pos = q_end + 1
    tail = src[pos:].strip(' ;,-')
    head = (head or '').strip(' ;,-')
    out = head
    if refs: out += ('; ' if out else '') + '; '.join(refs)
    if tail: out += ' ' + tail
    return out.strip(), quotes

def strip_note(text):
    """Remove each 'Objective: <one sentence>' (anchored at a sentence start), repeat until none. No truncation:
    882 notes lead and real content follows, and 56 Step 3 items carry text after the note, so a cut to the
    end of the field would empty them. When the note was the opening sentence, capitalise what now opens it."""
    notes = []; guard = 0; opened = False
    while guard < 10:
        guard += 1
        m = OBJ.search(text)
        if not m: break
        start = m.start(); body_from = m.end()
        if not text[:start].strip(): opened = True
        e = SENT_END.search(text, body_from)
        end = e.end() if e else len(text)
        notes.append(text[m.start():end].strip())
        text = (text[:start].rstrip() + ' ' + text[end:].lstrip()).strip()
    if opened and text and text[0].islower():
        text = text[0].upper() + text[1:]
    return text, notes

def spell(t):
    t = re.sub(r'\bper cent\b', 'percent', t); t = re.sub(r'\bPer cent\b', 'Percent', t)
    t = re.sub(r'\bmould\b', 'mold', t); t = re.sub(r'\bMould\b', 'Mold', t)
    return t

def load(path):
    s = open(path, encoding='utf-8').read()
    i = s.index('['); j = s.rindex(']') + 1
    return s[:i], json.loads(s[i:j]), s[j:]

def gates(items, tag):
    c = collections.Counter()
    for x in items:
        if x.get('fact_source'): c['fact_source'] += 1
        if QUOTE.search(str(x.get('source', ''))): c['source_quote'] += 1
        if any('Objective:' in str(x.get(f, '')) for f in TEXT_FIELDS): c['objective_note'] += 1
        if any(re.search(r'\bper cent\b|\bmould\b', str(x.get(f, ''))) for f in ('stem', 'explanation', 'distractors')) or \
           any(re.search(r'\bper cent\b|\bmould\b', str(o)) for o in (x.get('options') or [])): c['spelling'] += 1
        if x.get('evidence'): c['evidence_field'] += 1
    print('%-7s items %d | fact_source %d | quoted fragment in source %d | Objective note %d | per cent/mould %d | evidence %d' % (
        tag, len(items), c['fact_source'], c['source_quote'], c['objective_note'], c['spelling'], c['evidence_field']))
    return c

def run(path, out=None, sidecar=None):
    pre, items, post = load(path)
    raw = open(path, 'rb').read()
    print('served file    %s  sha256 %s  bytes %d' % (path, hashlib.sha256(raw).hexdigest(), len(raw)))
    before = gates(items, 'BEFORE')
    ids_before = [x['id'] for x in items]; side = {}; new = []
    excluded = 0
    for x in items:
        y = dict(x); sc = {}
        if y.get('fact_source'): sc['fact_source'] = y['fact_source']
        y.pop('fact_source', None)
        # decided 2026-12-12: evidence and evidence_second leave the served payload and go to the sidecar
        for _f in ('evidence', 'evidence_second'):
            if _f in y:
                sc[_f] = y[_f]
                y.pop(_f, None)
        src = str(y.get('source', ''))
        if QUOTE.search(src):
            r, q = reduce_source(src); sc['source_full'] = src; y['source'] = r
        for f in TEXT_FIELDS:
            v = y.get(f)
            if isinstance(v, str) and 'Objective:' in v:
                if f == 'explanation' and NOTE_EXCLUDE.match(v) and False: excluded += 1; continue
                t, notes = strip_note(v)
                if notes and t:
                    y[f] = t; sc.setdefault('notes', []).extend(notes)
        for f in ('stem', 'explanation', 'distractors'):
            if isinstance(y.get(f), str): y[f] = spell(y[f])
        if isinstance(y.get('options'), list): y['options'] = [spell(o) if isinstance(o, str) else o for o in y['options']]
        if isinstance(y.get('option_notes'), list): y['option_notes'] = [spell(o) if isinstance(o, str) else o for o in y['option_notes']]
        if sc: side[y['id']] = sc
        new.append(y)
    internal_before = IK.count(items)
    internal_removed = IK.strip_all(new)
    print('internal keys  before %s | removed %s' % (dict(internal_before), dict(internal_removed)))
    after = gates(new, 'AFTER')
    fails = list(IK.gate(new))
    if [x['id'] for x in new] != ids_before: fails.append('ids or order changed')
    if len(new) != len(items): fails.append('item count changed')
    for k in ('fact_source', 'source_quote', 'objective_note', 'spelling'):
        if after[k]: fails.append('%s survives on %d items' % (k, after[k]))
    if after['evidence_field'] != before['evidence_field']: fails.append('evidence field changed')
    ids = set(ids_before)
    for need in ('s1-imm-c1203', 's1-imm-c1204'):
        print('present        %s: %s' % (need, need in ids))
        if need not in ids: fails.append('%s missing' % need)
    empt = [x['id'] for x in new if not str(x.get('explanation', '')).strip()]
    if empt: fails.append('empty explanation after strip on %d items: %s' % (len(empt), empt[:5]))
    print('sidecar rows   %d (items touched: fact_source %d, source quote %d, note %d)' % (
        len(side), sum('fact_source' in v for v in side.values()), sum('source_full' in v for v in side.values()), sum('notes' in v for v in side.values())))
    print('GATE           %s' % ('PASS' if not fails else 'FAIL: ' + '; '.join(fails)))
    if out and not fails:
        open(out, 'w', encoding='utf-8').write(pre + json.dumps(new, ensure_ascii=False, separators=(',', ':')) + post)
        if sidecar: json.dump(side, open(sidecar, 'w'), ensure_ascii=False)
        print('wrote          %s' % out)
    elif not out: print('check-only     nothing written')
    return new, side, fails

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    run(a[0], a[a.index('--out') + 1] if '--out' in a else None, a[a.index('--sidecar') + 1] if '--sidecar' in a else None)
