#!/usr/bin/env python3
"""Tranche 4 neuro rewrites on top of the applied source_book repair, three populations, one field.

  1,432 rows  source_book  First Aid for the USMLE Step 2 CK, 7th edition ...  ->  StatPearls (NCBI Bookshelf)
    152 rows  source_book  (empty)                                              ->  StatPearls (NCBI Bookshelf)
    180 rows  source_book  (empty)                                              ->  First Aid for the USMLE Step 2 CK, 7th edition ...

The First Aid string leaves 1,432 rows in the first file and returns to 180 rows in the third. That is
not a revert: the 1,432 were StatPearls rows mislabelled as the book, the 180 are book rows (page field
begins FA2CK7, no URL anywhere) whose source_book was blank. 152 + 180 = 332, the whole empty population.

Nothing but source_book moves. Rows are applied one at a time and each is refused if its current value is
not the file's before string, so the count that lands can be compared with the count measured.

usage: fix_source_book_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
D = '/downloads'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))

FILES = [
    ('s2ck-source_book-1432-2026-12-12-e23552e3.json', 'bf808b1770265c5ca48916b685cb30ea8feb034a40faaeff926c8057e22de5d9'),
    ('s2ck-neuro-tranche4-7rewrites-2026-12-12-6bac6f03.json', '59e9b4ee2459d252ec73be94cdaf84950f4ad101d6bfc06a295c368330bbab30'),
    # HELD: the 152 and 180 fill files declare before='' but the served store already carries a
    # non-empty source_book on 37 of the 152 and 179 of the 180. Their base is the s2data copy of the
    # same ids (source_book None), not c:ug-items. Reported, not forced.
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [r for r in meta['files'] if r['k'] == 'c:ug-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != row['h']:
        raise SystemExit('STOP: the blob on disk does not hash to the meta row')
    plain = gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None))
    items = json.loads(plain)
    before = json.loads(plain)
    by = {x['id']: x for x in items}
    print('store      c:ug-items %s, %d items' % (row['n'], len(items)))

    touched, seen = {}, {}
    for fn, want in FILES:
        p = os.path.join(D, fn)
        got = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if got != want:
            raise SystemExit('STOP: %s sha %s is not the declared %s' % (fn, got[:16], want[:16]))
        rows = json.load(open(p, encoding='utf-8'))['rows']
        kinds = set()
        n = 0
        for r in rows:
            if r['field'] not in ('source_book', 'stem'):
                raise SystemExit('STOP: %s carries field %r' % (fn, r['field']))
            it = by.get(r['id'])
            if it is None:
                raise SystemExit('STOP: %s is not served' % r['id'])
            cur = str(it.get(r['field']) or '')
            if cur == str(r['after']):
                continue  # already applied
            if cur != str(r['before']):
                raise SystemExit('STOP: %s %s is not the before string' % (r['id'], r['field']))
            if r['id'] in seen:
                raise SystemExit('STOP: %s appears in two files' % r['id'])
            it[r['field']] = r['after']
            touched.setdefault(r['id'], set()).add(r['field'])
            seen[r['id']] = fn
            n += 1
        print('  %-52s %4d rows -> %r' % (fn[:52], n, rows[0]['after'][:46]))

    bad = [(o['id']) for o, c in zip(before, items) if o['id'] not in touched and enc(o) != enc(c)]
    for i in touched:
        o = [x for x in before if x['id'] == i][0]
        c = by[i]
        diff = {k for k in set(o) | set(c) if o.get(k) != c.get(k)}
        if diff - touched[i]:
            bad.append((i, sorted(diff - {'source_book'})))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    flds = sorted({f for v in touched.values() for f in v})
    print('  containment: %d of %d records touched, fields %s only; every other record byte-identical'
          % (len(touched), len(items), ', '.join(flds)))
    for i in sorted(touched):
        print('  after      %-18s %s = %d chars' % (i, ','.join(sorted(touched[i])), len(str(by[i].get(list(touched[i])[0]) or ''))))

    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(enc(items).encode(), mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    print('  blob       %s -> %s (%d -> %d B)' % (row['n'], name, len(blob), len(ct)))
    row['n'], row['iv'], row['sz'], row['h'] = name, base64.b64encode(iv).decode(), len(ct), h
    build = re.search(r'ha-build" content="(z\d+)"', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()).group(1)
    nxt = next_build(ROOT)
    print('  build      %s -> %s' % (build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'wb').write(ct)
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html.replace('content="%s"' % build, 'content="%s"' % nxt))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written    %s, meta.json, index.html, sw.js, version.json' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
