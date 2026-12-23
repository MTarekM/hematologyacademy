#!/usr/bin/env python3
"""Fill morphology reports for image cards that have none, from text the app's own data already holds.

No picture is described: none of these images can be viewed from the build box (ASH Image Bank host is
blocked, atlas figures sit in encrypted packs). Each report says so in its first sentence, then gives only
what the source text says:
- ASH Image Bank card: the contributor's own note for that image (index field p), the image title (t) and
  its category path (c), all from the ASH index the app chunk carries inline.
- Clinical Hematology Atlas (book 6) card: the atlas caption (from the card's explanation), page and figure.
Keys follow the app's own rule: ash:<id>:<qn>. Keys already in the served table are never touched, and any
key the image-key controls mark identifiers_present is refused.
usage: build_reports.py <app_chunk> <ts.json from extract_ts.js> <served reports json from extract_ts.js> <payload.json.gz> <controls.json> <out_new_entries.json>
"""
import gzip, json, re, sys

app, tsjson, served, payload, controls, out = sys.argv[1:7]
s = open(app).read()

def ts_index():
    return {r['id']: r for r in json.load(open(tsjson))}

def served_table():
    return json.load(open(served))

TS = ts_index()
R = served_table()
P = json.load(gzip.open(payload))
REFUSE = {k for k, v in json.load(open(controls))['keys'].items() if v.get('class') == 'identifiers_present'}

def pools():
    i = s.index('L1=[...'); j = s.index(',C1=6e5', i)
    names = re.findall(r'\.\.\.([\w$]+)', s[i:j])
    mods = ['data/imgsbaAsh21']
    for v in names[1:]:
        m = re.search(r'[,; ]' + re.escape(v) + r'=window\.__D\["([^"]+)"\]', s)
        mods.append(m.group(1))
    return mods

def clean(x):
    x = re.sub(r'\s+', ' ', str(x or '')).strip()
    x = re.sub(r'\.(?=[A-Z])', '. ', x)          # "membrane.This case" -> two sentences
    return x

def cut(x, n=900):
    if len(x) <= n: return x
    y = x[:n]; k = y.rfind('. ')
    return (y[:k + 1] if k > 200 else y.rstrip() + '...')

def key(t):
    return 'ash:%s:%s' % (t['id'], 'null' if t.get('qn') is None else t['qn'])

new = {}
src = {'ash': 0, 'atlas': 0, 'ash_no_note': 0}
for m in pools():
    for t in next(iter(P[m].values())):
        k = key(t)
        if t['id'] not in TS or k in R or k in new or k in REFUSE: continue
        ix = TS[t['id']]
        note = clean(ix.get('p'))
        cats = ' > '.join(c for c in (ix.get('c') or []) if c)
        title = clean(ix.get('t')).rstrip('.')
        parts = ['Report written from the ASH Image Bank record for this image; the picture itself has not been described yet.']
        if note and not note.lower().startswith('see reference case') and len(note) >= 25:
            parts.append("Contributor's note: " + cut(note))
        else:
            parts.append('The contributor left no description of the field.'); src['ash_no_note'] += 1
        parts.append('Interpretation: ' + title + ', the image title.')
        if cats and cats.lower() not in ('sap', 'blood journal'):
            parts.append('Filed under: ' + cats + '.')
        if ix.get('a'): parts.append('Contributor: ' + clean(ix['a']) + '.')
        parts.append('Teaching image, not a diagnosis.')
        new[k] = ' '.join(parts); src['ash'] += 1

for t in P['data/atlassba']['atlasSba']:
    k = key(t)
    if k in R or k in new or k in REFUSE: continue
    expl = clean(t.get('explanation'))
    opts = t.get('options') or []
    ans = t.get('answer') if isinstance(t.get('answer'), int) else 0
    keyed = clean(opts[ans]) if 0 <= ans < len(opts) else ''
    m = re.search(r'names it as (.+?)\.?$', expl)
    if not expl and not keyed: continue
    fig = str(t['id'])[1:]
    body = ('Caption: ' + clean(m.group(1)) + '.') if m else ('Atlas text: ' + cut(expl))
    new[k] = ('Report written from the atlas caption for this figure; the picture itself has not been described yet. '
              + body + (' Interpretation: ' + keyed + ', the keyed answer.' if keyed and not m else '')
              + ' Source: Clinical Hematology Atlas (2022), page ' + str(t.get('page')) + ', figure ' + fig + '.'
              + ' Teaching image, not a diagnosis.')
    src['atlas'] += 1

json.dump(new, open(out, 'w'), ensure_ascii=False, indent=0)
print(json.dumps(src), 'new keys', len(new), 'served keys', len(R))
