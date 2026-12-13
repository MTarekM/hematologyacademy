#!/usr/bin/env python3
"""How do a question row and an image index row join?

Prints the shape of the map-ish stores (morph/images, morph/lhmap, morph/lhimg) and the ASH question
row shape, so the extract can carry a key that is actually stable per row.
"""
import base64, collections, gzip, json, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


def blobs():
    meta = json.load(open(ROOT + '/meta.json'))
    groups = collections.defaultdict(list)
    for x in meta['files']:
        groups[x['k']].append(x)
    out = {}
    for k, ps in groups.items():
        try:
            buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
            out[k] = json.loads(gzip.decompress(buf))
        except Exception:
            continue
    return out


def describe(name, v):
    print('== %s: %s' % (name, type(v).__name__))
    if isinstance(v, dict):
        ks = list(v)[:5]
        print('   %d keys, first: %s' % (len(v), ks))
        for k in ks[:3]:
            print('   %r -> %s' % (k, json.dumps(v[k])[:200] if not isinstance(v[k], str) else v[k][:160]))
    elif isinstance(v, list):
        print('   %d rows; first: %s' % (len(v), json.dumps(v[0])[:200] if v else None))


def main():
    bs = blobs()
    s = bs.get('s', {})
    for k in ('morph/images', 'morph/lhmap', 'morph/questions'):
        if k in s:
            describe('s / ' + k, s[k])
    x = bs.get('x', {})
    for k in ('morph/lhimg',):
        if k in x:
            describe('x / ' + k, x[k])
    d = bs.get('d', {})
    if 'morph/ashindex' in d:
        describe('d / morph/ashindex', d['morph/ashindex'])
    ash = bs.get('c:ash-2026-ab', {})
    k0 = list(ash)[0] if ash else None
    if k0:
        v = ash[k0]
        print('\n== c:ash-2026-ab / %r: %s' % (k0, type(v).__name__))
        print('   ', json.dumps(v)[:400])


if __name__ == '__main__':
    sys.exit(main())
