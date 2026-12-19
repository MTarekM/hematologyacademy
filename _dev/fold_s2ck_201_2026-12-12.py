#!/usr/bin/env python3
"""s2ck-neuro-201: a rewrite plus a deliberate clear of page, source_page, source and source_url.

  s2ck-cv-268   2 rows: the tracheal shift corrected from right to left (absent breath sounds and
                hyperresonance on the right mean a right tension, which pushes the mediastinum away from
                the affected side), plus the explanation, which until now recited the PEA algorithm.
  s2ck-neuro-140 10 rows: rewrite, page off "History and Physical" onto NBK560787, source_second to NBK554611.
  s2ck-neuro-145 addition: 1,001 characters, our own words, provenance "ours", no page field at all.

evidence, evidence_second and page_sha256 are never written.

usage: fold_s2ck_three_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
D = '/downloads'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
SKIP = ('evidence', 'evidence_second', 'page_sha256')
FILES = [
    ('s2ck-neuro-201-rewrite-2026-12-12-cb328b69.json', '52c43ff6acfe6182aa9964faf87a1e4d2933288ab3e5bfb225e3e00c12b09ce5'),
]
ADD = []
# fields the payload deliberately CLEARS
CLEAR = ('page', 'source_page', 'source', 'source_url')


def rows_of(path):
    d = json.load(open(path, encoding='utf-8'))
    if isinstance(d, list):
        return d
    return d.get('items') or d.get('rows') or ([d] if 'id' in d else [])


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

    touched, skipped = {}, []
    for fn, want in FILES:
        p = os.path.join(D, fn)
        got = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if got != want:
            raise SystemExit('STOP: %s sha %s is not the declared %s' % (fn, got[:16], want[:16]))
        rows = rows_of(p)
        print('  %-52s %d rows' % (fn[:52], len(rows)))
        for r in rows:
            it = by.get(r['id'])
            if it is None:
                raise SystemExit('STOP: %s is not served' % r['id'])
            f = r['field']
            if f in SKIP:
                skipped.append((r['id'], f))
                continue
            cur = it.get(f)
            if r['after'] in (None, '') and f in CLEAR:
                if f in it:
                    del it[f]
                touched.setdefault(r['id'], set()).add(f)
                print('     %-16s %-12s CLEARED (%r)' % (r['id'], f, str(cur)[:30]))
                continue
            absent = r['before'] in (None, 'None') and f not in it
            if not absent and str(cur) != str(r['before']):
                raise SystemExit('STOP: %s %s is %r not the before %r' % (r['id'], f, str(cur)[:44], str(r['before'])[:44]))
            it[f] = r['after']
            touched.setdefault(r['id'], set()).add(f)
            print('     %-16s %-14s %s -> %s' % (r['id'], f, 'absent' if absent else str(r['before'])[:24], str(r['after'])[:30]))
    if skipped:
        print('  not written: %s' % ', '.join('%s.%s' % t for t in skipped))

    added = []
    for fn, want in ADD:
        p = os.path.join(D, fn)
        got = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if got != want:
            raise SystemExit('STOP: %s sha %s is not the declared %s' % (fn, got[:16], want[:16]))
        for r in rows_of(p):
            if r['id'] in by:
                raise SystemExit('STOP: addition %s is already served' % r['id'])
            items.append(dict(r))
            by[r['id']] = items[-1]
            added.append(r['id'])
            print('  add        %-16s %d chars' % (r['id'], len(str(r.get('stem') or ''))))

    bad = []
    for o in before:
        n = by[o['id']]
        diff = {k for k in set(o) | set(n) if o.get(k) != n.get(k)}
        if diff - touched.get(o['id'], set()):
            bad.append((o['id'], sorted(diff - touched.get(o['id'], set()))))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment: %d of %d records touched, %d appended; every other record byte-identical'
          % (len(touched), len(before), len(added)))

    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(enc(items).encode(), mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    print('  blob       %s -> %s (%d -> %d B)' % (row['n'], name, len(blob), len(ct)))
    row['n'], row['iv'], row['sz'], row['h'] = name, base64.b64encode(iv).decode(), len(ct), h
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    print('  build      %s -> %s' % (build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'wb').write(ct)
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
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
