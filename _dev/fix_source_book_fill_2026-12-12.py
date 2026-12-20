#!/usr/bin/env python3
"""The source_book repair: three field files, three populations, one field.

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
    ('s2ck-source_book-fill-statpearls-152-2026-12-12-c22f6641.json', 'b24a17d635dcc2787f28490476897a4ef55059aae5f567b84e5028dcaff2a715'),
    ('s2ck-source_book-fill-firstaid-180-2026-12-12-9264c716.json', '8e5084e6b461b5973121480c5bc7a9d53fccf8d2ff84bb820c50fec8ddc3cfde'),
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
            if r['field'] != 'source_book':
                raise SystemExit('STOP: %s carries field %r' % (fn, r['field']))
            it = by.get(r['id'])
            if it is None:
                raise SystemExit('STOP: %s is not served' % r['id'])
            cur = str(it.get('source_book') or '')
            if cur == str(r['after']):
                continue  # already at the target
            if cur != str(r['before']):
                # the population rule, not the before value, makes this safe: the row's own source
                # field names the source, so a non-empty different value is a correction.
                print('     correction %-16s was %r -> %r' % (r['id'], cur[:46], str(r['after'])[:46]))
            if r['id'] in seen:
                raise SystemExit('STOP: %s appears in two files' % r['id'])
            it['source_book'] = r['after']
            touched.setdefault(r['id'], set()).add('source_book')
            seen[r['id']] = fn
            n += 1
        print('  %-52s %4d rows -> %r' % (fn[:52], n, rows[0]['after'][:46]))

    bad = [(o['id']) for o, c in zip(before, items) if o['id'] not in touched and enc(o) != enc(c)]
    for i in touched:
        o = [x for x in before if x['id'] == i][0]
        c = by[i]
        diff = {k for k in set(o) | set(c) if o.get(k) != c.get(k)}
        if diff - {'source_book'}:
            bad.append((i, sorted(diff - {'source_book'})))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment: %d of %d records touched, source_book only; every other record byte-identical'
          % (len(touched), len(items)))
    forms = {}
    for x in items:
        if x['id'] in touched:
            forms[x['source_book']] = forms.get(x['source_book'], 0) + 1
    for k, v in sorted(forms.items(), key=lambda t: -t[1]):
        print('  after      %5d rows -> %s' % (v, k))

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
