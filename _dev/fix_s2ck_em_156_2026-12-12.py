#!/usr/bin/env python3
"""s2ck-em-156: the `source` field still names the withdrawn page NBK430740.

The page field was right all along, which is why a page-keyed repair never saw it: the page is the
field a repair writes, and this row's page was already correct.

usage: fix_s2ck_em_156_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
DEAD = 'NBK430740'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    payload = json.load(open('/downloads/s2ck-em-156-source-url-2026-12-12-105b0d80.json', encoding='utf-8'))
    fix = payload['rows'][0] if 'rows' in payload else payload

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

    it = by.get(fix['id'])
    if it is None:
        raise SystemExit('STOP: %s is not served' % fix['id'])
    f = fix['field']
    if str(it.get(f) or '') != str(fix['before']):
        raise SystemExit('STOP: %s %s does not hold the payload before-text' % (fix['id'], f))
    it[f] = fix['after']
    print('  %-14s %-11s %s -> %s' % (fix['id'], f, fix['before'], fix['after']))
    hit = [k for k, v in it.items() if DEAD in str(v)]
    if hit:
        raise SystemExit('STOP: %s still names %s in %r' % (fix['id'], DEAD, hit))

    bad = [(o['id']) for o, n in zip(before, items) if o['id'] != fix['id'] and enc(o) != enc(n)]
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment: 1 of %d records touched; every other record byte-identical' % len(items))
    print('  post-check:  no field of %s contains %s' % (fix['id'], DEAD))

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
