#!/usr/bin/env python3
"""Locate the four atlas collections and the compiled image lookup array.

Prints every store key whose content mentions the atlas names, and finds the array in the app chunk
that the image-bank lane says holds 6,817 ids, so the two coordinate spaces can be compared.
"""
import base64, collections, gzip, json, re, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
APP = ROOT + '/assets/app-cea1ec7fdd698f66.js'
NEEDLES = ['Clinical Hematology Atlas', 'Blood Cells Atlas', 'Bain', 'myeloid', 'lymphoid']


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


def main():
    bs = blobs()
    for fam, d in sorted(bs.items()):
        if not isinstance(d, dict):
            continue
        for k, v in d.items():
            txt = json.dumps(v)[:200000]
            hits = [n for n in NEEDLES if n in txt]
            if len(hits) >= 2 or 'atlas' in k.lower():
                print('%-10s %-40s hits %s' % (fam, k[:40], hits))
    print()
    app = open(APP, encoding='utf-8', errors='replace').read()
    for n in ('Clinical Hematology Atlas', 'Blood Cells Atlas', 'Bain lymphoid', 'Bain myeloid'):
        i = app.find(n)
        print('app %-28s at %s' % (n, i))
        if i > 0:
            print('   ', app[max(0, i - 200):i + 300].replace('\n', ' ')[:480])


if __name__ == '__main__':
    sys.exit(main())
