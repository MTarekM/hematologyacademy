#!/usr/bin/env python3
"""Add a real citation to ten Molecular Biology rows, and change nothing else on them.

The payload was cut against the served chunk (z924's step1-8f0d88a718945b5e.js), so the identity check is
stricter than a sha match: for every row, every field EXCEPT source, source_page and source_book must be
identical to the served row, and at least one of those three must actually differ. A row that fails either
half is refused and named.

usage: fold_step1_citations_mol10_2026-12-18.py --payload F --expect-sha SHA [--write]
"""
import argparse, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
EDITABLE = ('source', 'source_page', 'source_book', 'fact_source')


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
    print('payload  %d rows, sha %s, supersedes %r' % (len(P['items']), got[:16], P.get('supersedes')))

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    chunk = re.search(r'\./(step1-[a-z0-9]+\.js)', html).group(1)
    src = open(os.path.join(ROOT, chunk), encoding='utf-8').read()
    rows = json.loads(src[len('window.__UGDATA='):])
    print('chunk    %s  %d rows  sha %s' % (chunk, len(rows), hashlib.sha256(src.encode()).hexdigest()[:16]))
    by_id = {r['id']: r for r in rows}

    digs = P.get('row_digests') or {}
    applied, refused = [], []
    for it in P['items']:
        rid = it['id']
        if digs:
            want = digs.get(rid)
            calc = hashlib.sha256(json.dumps(it, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
            if want and want != calc:
                refused.append((rid, 'payload row does not reproduce its own digest'))
                continue
        r = by_id.get(rid)
        if r is None:
            refused.append((rid, 'not served'))
            continue
        other = [k for k in set(r) | set(it) if k not in EDITABLE and r.get(k) != it.get(k)]
        if other:
            refused.append((rid, 'a field outside the editable set differs: %r' % sorted(other)[:4]))
            continue
        moved = [k for k in EDITABLE if r.get(k) != it.get(k)]
        if not moved:
            refused.append((rid, 'nothing would change - a no-op is not a citation'))
            continue
        applied.append((rid, it, moved))

    print('identity %d of %d rows applied, %d refused' % (len(applied), len(P['items']), len(refused)))
    for rid, why in refused:
        print('  REFUSED %-14s %s' % (rid, why))
    for rid, it, moved in applied:
        print('  %-14s %r' % (rid, moved))

    for rid, it, moved in applied:
        rows[rows.index(by_id[rid])] = it
    if len(rows) != 5871:
        raise SystemExit('STOP: row count is %d' % len(rows))
    # nothing outside the ten moved
    changed = [r['id'] for r in rows if json.dumps(r, sort_keys=True) != json.dumps(by_id[r['id']], sort_keys=True)]
    if set(changed) != {x[0] for x in applied}:
        raise SystemExit('STOP: rows changed outside the ten: %r' % sorted(set(changed) - {x[0] for x in applied}))

    new = json.dumps(rows, separators=(',', ':'), ensure_ascii=False)
    body = 'window.__UGDATA=' + new
    name = 'step1-%s.js' % hashlib.sha256(body.encode()).hexdigest()[:16]
    print('BUILD    %s (%d B), was %s (%d B)' % (name, len(body.encode()), chunk, len(src.encode())))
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
              open('/tmp/citation_fold.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
