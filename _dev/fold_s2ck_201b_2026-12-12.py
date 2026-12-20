#!/usr/bin/env python3
"""s2ck-neuro-201: rewrite plus a deliberate clear.

The row cited NBK470399, which is Delirium and does not carry the claim, and its page field held the section
name "Treatment / Management" - wrong in two ways at once. page, source_page and source_url are cleared to
absent (the payload carries them as null) and source becomes an own-words line, because leaving the StatPearls
citation in prose would keep the same unsupported citation in the row.

usage: fold_s2ck_201b_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
D = '/downloads'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
FN = 's2ck-neuro-201-rewrite-2026-12-12-cb328b69.json'
SHA = '52c43ff6acfe6182aa9964faf87a1e4d2933288ab3e5bfb225e3e00c12b09ce5'
SKIP = ('evidence', 'evidence_second', 'page_sha256')
CLEAR_ON_NULL = ('page', 'source_page', 'source_url')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    p = os.path.join(D, FN)
    if hashlib.sha256(open(p, 'rb').read()).hexdigest() != SHA:
        raise SystemExit('STOP: payload sha does not match')
    doc = json.load(open(p, encoding='utf-8'))
    row = doc['rows'][0]
    fields = row['fields']

    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    mr = [r for r in meta['files'] if r['k'] == 'c:ug-items'][0]
    blob = open(os.path.join(ROOT, mr['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != mr['h']:
        raise SystemExit('STOP: the blob on disk does not hash to the meta row')
    items = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(mr['iv']), blob, None)))
    by = {x['id']: x for x in items}
    it = by.get(row['id'])
    if it is None:
        raise SystemExit('STOP: %s is not served' % row['id'])
    print('store      c:ug-items %s, %d items' % (mr['n'], len(items)))

    touched = set()
    for f, v in fields.items():
        if f in SKIP:
            print('  skip       %-14s (never written to a served payload)' % f)
            continue
        if v is None and f in CLEAR_ON_NULL:
            if f in it:
                del it[f]
                touched.add(f)
                print('  clear      %-14s was %r' % (f, None))
            continue
        if it.get(f) != v:
            touched.add(f)
            print('  set        %-14s -> %s' % (f, str(v)[:46]))
            it[f] = v

    before = {k: v for k, v in it.items()}
    others = [x['id'] for x in items if x['id'] != row['id']]
    print('  fields touched: %s' % ', '.join(sorted(touched)))
    print('  page=%r source_page=%r source_url=%r' % (it.get('page'), it.get('source_page'), it.get('source_url')))

    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(enc(items).encode(), mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    print('  blob       %s -> %s (%d -> %d B)' % (mr['n'], name, len(blob), len(ct)))
    mr['n'], mr['iv'], mr['sz'], mr['h'] = name, base64.b64encode(iv).decode(), len(ct), h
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
