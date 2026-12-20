#!/usr/bin/env python3
"""Remove workbench language from 43 served Step 1 rows, refusing any row whose before-state has moved.

THE PAYLOAD WAS BUILT AT z885 (chunk fdbc94f6). The served chunk is several builds later. Six builds of
folds is exactly the condition under which a blind overwrite silently discards someone else's repair, so
every field of every row is compared against its before-state first and a row that differs is refused
and named rather than folded.

usage: fold_step1_buildnote_43_2026-12-18.py --payload F --expect-sha SHA [--write]
"""
import argparse, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
ALLOWED = {'ask', 'distractors', 'explanation', 'stem'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', required=True)
    ap.add_argument('--expect-sha', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    raw = open(a.payload, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if got != a.expect_sha:
        raise SystemExit('STOP: payload sha is %s, not %s' % (got[:16], a.expect_sha[:16]))
    P = json.loads(raw)
    print('payload  %d rows, sha %s, built against %s'
          % (len(P['changes']), got[:16], P.get('built_against_filename')))

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    chunk = re.search(r'\./(step1-[a-z0-9]+\.js)', html).group(1)
    src = open(os.path.join(ROOT, chunk), encoding='utf-8').read()
    rows = json.loads(src[len('window.__UGDATA='):])
    csha = hashlib.sha256(src.encode()).hexdigest()
    print('chunk    %s  %d rows  sha %s' % (chunk, len(rows), csha[:16]))

    by_id = {r['id']: r for r in rows}
    applied, refused = [], []
    for ch in P['changes']:
        rid = ch['id']
        r = by_id.get(rid)
        if r is None:
            refused.append((rid, 'not served'))
            continue
        bad = [f for f in ch['fields'] if f not in ALLOWED]
        if bad:
            refused.append((rid, 'field outside the allowed set: %r' % bad))
            continue
        drift = []
        for f, pair in ch['fields'].items():
            if r.get(f) != pair['before']:
                drift.append(f)
        if drift:
            refused.append((rid, 'before-state differs on %r' % drift))
            continue
        applied.append((rid, ch['fields']))

    print('identity %d of %d rows match their before-state; %d refused' % (len(applied), len(P['changes']), len(refused)))
    for rid, why in refused:
        print('  REFUSED %-18s %s' % (rid, why))

    changed_fields = {}
    for rid, fields in applied:
        r = by_id[rid]
        before = dict(r)
        for f, pair in fields.items():
            r[f] = pair['after']
            changed_fields[f] = changed_fields.get(f, 0) + 1
        moved = [k for k in set(before) | set(r) if before.get(k) != r.get(k)]
        if set(moved) != set(fields):
            raise SystemExit('STOP: %s moved %r, expected %r' % (rid, moved, list(fields)))
    print('applied  %d rows; fields moved %r' % (len(applied), changed_fields))
    if len(rows) != 5871:
        raise SystemExit('STOP: row count is %d, expected 5,871' % len(rows))

    # the repair's own measure: none of the six patterns plus whole-word "teaching point" may survive
    PATS = [re.compile(p, re.I) for p in (
        r'the graded statement', r'belongs here rather than', r'\bthis (item|question)\b',
        r'\bthe distractors\b', r'\bthe stem\b\s+\w*(show|say|state|describe|read|ask)',
        r'\bkeyed (option|statement)\b', r'\bteaching point\b')]
    left = []
    for rid, _ in applied:
        blob = json.dumps({k: by_id[rid].get(k) for k in ALLOWED}, ensure_ascii=False)
        for p in PATS:
            if p.search(blob):
                left.append((rid, p.pattern))
    print('patterns %d hit(s) remain across the 43 repaired rows %r' % (len(left), left[:5]))

    new = json.dumps(rows, separators=(',', ':'), ensure_ascii=False)
    body = 'window.__UGDATA=' + new
    name = 'step1-%s.js' % hashlib.sha256(body.encode()).hexdigest()[:16]
    print('BUILD    %s (%d B, %d rows), was %s (%d B)' % (name, len(body.encode()), len(rows), chunk, len(src.encode())))
    if not a.write:
        print('\ndry run: nothing written')
        return
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(body)
    html2 = html.replace('./' + chunk, './' + name)
    if './' + name not in html2 or './' + chunk in html2:
        raise SystemExit('STOP: index.html does not name the new chunk')
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    print('written  %s and index.html' % name)
    json.dump({'applied': [x[0] for x in applied], 'refused': refused, 'chunk': name},
              open('/tmp/buildnote_fold.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
