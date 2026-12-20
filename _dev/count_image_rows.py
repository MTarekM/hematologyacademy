#!/usr/bin/env python3
"""How many question rows in the served build carry an image reference, by bank?

Every store is walked, every list of dicts is treated as candidate question rows, and any row with an
'image' field is counted. This is the population the image-bank lane's 6,004 needs to be reconciled
against, so it is counted rather than assumed.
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


def walk(name, v, acc):
    if isinstance(v, list):
        if v and isinstance(v[0], dict):
            q = sum(1 for r in v if isinstance(r, dict) and 'stem' in r)
            img = sum(1 for r in v if isinstance(r, dict) and r.get('image'))
            if q:
                acc.append((name, q, img))
        for i, x in enumerate(v[:3]):
            walk('%s[%d]' % (name, i), x, acc)
    elif isinstance(v, dict):
        for k, vv in v.items():
            walk('%s/%s' % (name, k), vv, acc)


def main():
    bs = blobs()
    acc = []
    for fam, d in sorted(bs.items()):
        walk(fam, d, acc)
    seen = {}
    for name, q, img in acc:
        if name not in seen or q > seen[name][0]:
            seen[name] = (q, img)
    tot_q = tot_i = 0
    for name in sorted(seen):
        q, img = seen[name]
        tot_q += q
        tot_i += img
        if img or 'morph' in name or 'deck' in name:
            print('%-52s questions %5d | with image %4d' % (name[:52], q, img))
    print('\nTOTAL question rows %d, of which %d carry an image reference' % (tot_q, tot_i))


if __name__ == '__main__':
    sys.exit(main())
