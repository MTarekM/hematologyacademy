#!/usr/bin/env python3
"""Strip evidence and evidence_second from the served c:ug-items payload.

Decided 2026-12-12. The record's quote_rule says a served bank carries no fact_source by the licence
ruling, and that on served items the quote assertion "is NOT APPLICABLE and asserts nothing" - so
evidence on a served item buys the check nothing, because the check does not run there. What it does buy
is a verbatim page sentence in a blob anyone can download.

This is a SERVED-PAYLOAD strip, not a content deletion: the authoring rows and the lane's working files
keep both fields, and the provenance programme continues to fill them. Nothing else in any row moves.

usage: strip_ug_evidence_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
STRIP = ('evidence', 'evidence_second')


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
    print('store      c:ug-items %s, %d items' % (row['n'], len(items)))

    carried = {f: sum(1 for x in items if f in x) for f in STRIP}
    print('  before     %s' % ', '.join('%s on %d rows' % (k, v) for k, v in carried.items()))
    removed = 0
    for x in items:
        for f in STRIP:
            if f in x:
                del x[f]
                removed += 1
    print('  stripped   %d field instances removed across %d rows'
          % (removed, sum(1 for o, n in zip(before, items) if enc(o) != enc(n))))

    bad = []
    for o, n in zip(before, items):
        if o['id'] != n['id']:
            bad.append((o['id'], 'id moved'))
            continue
        extra = {k for k in set(o) | set(n) if o.get(k) != n.get(k)} - set(STRIP)
        if extra:
            bad.append((o['id'], sorted(extra)))
    if bad:
        raise SystemExit('STOP: something other than the stripped fields changed: %r' % bad[:5])
    print('  containment: %d of %d records touched, and only by losing %s; every other record byte-identical'
          % (sum(1 for o, n in zip(before, items) if enc(o) != enc(n)), len(items), '/'.join(STRIP)))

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
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(
        html.replace('content="%s"' % build, 'content="%s"' % nxt))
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
