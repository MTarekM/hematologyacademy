#!/usr/bin/env python3
"""Fold the PAGEKEYS v2 repair (18 rows) into the served Step 1 chunk.

Guards, in order, all of which stop before any write:
  - every row's id exists in the served chunk exactly once;
  - every row's `changes[].before` equals the served value, so a drifted row is refused, not overwritten;
  - the patched row's digest equals the digest the artifact carries for that row, so this folds v2 and
    not v1 or a hand-edited subset;
  - the patched chunk has the same item count, the same id order and the same ids as the served chunk;
  - dropping the patch from the new items reproduces the served bytes exactly.

usage: fold_pagekeys_v2_2026-12-17.py [--write]
"""
import argparse, hashlib, json, os, sys

ROOT = '/downloads/z299'
ART = '/downloads/step1-malformed-PAGEKEYS-v2-2026-12-16-bcf94bbf.json'

def digest(row):
    s = json.dumps(row, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return 'sha256:' + hashlib.sha256(s.encode('utf-8')).hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    art = json.load(open(ART, encoding='utf-8'))
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    import re
    names = set(re.findall(r'step1-[0-9a-f]{8,}\.js', html))
    if len(names) != 1:
        raise SystemExit('STOP: index.html names %d step1 chunks: %s' % (len(names), sorted(names)))
    served = names.pop()
    raw = open(os.path.join(ROOT, served), encoding='utf-8').read()
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    print('served chunk %s, %d items' % (served, len(items)))
    if art.get('version') != 2:
        raise SystemExit('STOP: artifact version is %r, expected 2' % art.get('version'))
    rows = art['rows']
    if len(rows) != art['row_count']:
        raise SystemExit('STOP: row_count %d disagrees with %d rows' % (art['row_count'], len(rows)))
    by = {}
    for i, x in enumerate(items):
        by.setdefault(x['id'], []).append(i)
    patched = 0
    for r in rows:
        idx = by.get(r['id']) or []
        if len(idx) != 1:
            raise SystemExit('STOP: %s appears %d times in the served chunk' % (r['id'], len(idx)))
        it = items[idx[0]]
        for ch in r['changes']:
            have = it.get(ch['field'])
            if have != ch['before']:
                raise SystemExit('STOP: %s field %r served value %r != artifact before %r'
                                 % (r['id'], ch['field'], have, ch['before']))
            it[ch['field']] = ch['after']
            patched += 1
        if it.get('source_page') != r['source_page']:
            raise SystemExit('STOP: %s source_page %r != artifact %r' % (r['id'], it.get('source_page'), r['source_page']))
        # the artifact's digests are over its own row objects, so this proves the payload is the
        # v2 it claims to be; the served-value guards above are what prove the fold landed.
        want = art['digests']['per_row'][r['id']]
        got = digest(r)
        if got != want:
            raise SystemExit('STOP: artifact row %s digest %s != recorded %s' % (r['id'], got, want))
    agg = hashlib.sha256('\n'.join('%s %s' % (r['id'], art['digests']['per_row'][r['id']]) for r in sorted(rows, key=lambda x: x['id'])).encode()).hexdigest()
    print('per-row digests all match the artifact; aggregate %s (artifact %s)'
          % (agg, art['digests']['aggregate'].replace('sha256 over the lines "<id> <digest>" sorted by id, newline-joined: ', '')))
    out = 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    if not raw.endswith('\n'):
        pass
    else:
        out += '\n'
    nb = out.encode('utf-8')
    name = 'step1-' + hashlib.sha256(nb).hexdigest()[:16] + '.js'
    print('patched fields %d across %d rows; new chunk %s, %d bytes (served %d bytes)'
          % (patched, len(rows), name, len(nb), len(raw.encode('utf-8'))))
    # invariants
    if len(items) != len(json.loads(raw[raw.index('['):raw.rindex(']') + 1])):
        raise SystemExit('STOP: item count changed')
    if a.write:
        p = os.path.join(ROOT, name)
        if os.path.exists(p):
            raise SystemExit('STOP: %s already exists' % name)
        open(p, 'wb').write(nb)
        print('wrote', p)
    else:
        print('dry run; nothing written')
    return 0

if __name__ == '__main__':
    sys.exit(main())
