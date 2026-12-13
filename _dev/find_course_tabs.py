#!/usr/bin/env python3
"""Where do the seven course tabs live, and what does each hold?

Searches every decrypted store blob AND the served app chunk for the tab titles the user's screen
shows, then prints the structure around each hit so the tab-to-content mapping is visible.
"""
import base64, collections, gzip, json, os, re, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
TABS = ['Laboratory hematology', 'Consultative hematology', 'Anemia and iron',
        'Thrombosis and hemostasis', 'Myeloid neoplasms', 'Lymphoid neoplasms', 'Coagulation testing']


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
            pass
    return out


def main():
    bs = blobs()
    where = collections.Counter()
    for k, d in sorted(bs.items()):
        txt = json.dumps(d)
        for t in TABS:
            if t in txt:
                where[(k, t)] += txt.count(t)
    print('tab titles found in blobs:')
    for (k, t), n in sorted(where.items()):
        print('   %-10s %-32s %d' % (k, t, n))
    if not where:
        print('   none in any blob')
    app = open(ROOT + '/assets/app-8caec67935ec9a32.js', encoding='utf-8', errors='replace').read()
    print('\napp chunk mentions:')
    for t in TABS:
        print('   %-32s %d' % (t, app.count(t)))
    for t in ('Clinical Hematology course', 'Review lectures', 'reviewLectures', 'courses'):
        print('   %-32s %d' % (t, app.count(t)))
    # structure of the blobs that carry lecture-ish content
    for k in ('d', 's', 'x'):
        d = bs.get(k)
        if isinstance(d, dict):
            print('\nblob %s top-level keys: %d' % (k, len(d)))
            for kk in list(d)[:6]:
                print('   %-34s %s' % (kk, type(d[kk]).__name__))


if __name__ == '__main__':
    sys.exit(main())
