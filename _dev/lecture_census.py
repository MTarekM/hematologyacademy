#!/usr/bin/env python3
"""Find where the review-lecture course structure lives, and count what each tab holds.

The user's screen shows a course with seven numbered tabs and a set of source chips. The question
is whether the tabs are empty because the content is absent, or because it is filed somewhere the
tab does not read. This script decrypts every store blob, reports which one carries the course
structure, and counts the lectures behind each tab.
"""
import base64, collections, gzip, json, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
NEEDLES = ['Clinical Hematology course', 'Laboratory hematology and cellular therapy',
           'Lymphoid neoplasms and plasma cell disorders', 'ASH Hematology Review Series', 'Morphology']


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
    print('decrypted %d blob families: %s' % (len(bs), sorted(bs)))
    for k, d in sorted(bs.items()):
        txt = json.dumps(d)
        hits = [n for n in NEEDLES if n in txt]
        if hits:
            print('blob %-10s carries %s' % (k, hits))
    # the lecture store
    lec = bs.get('l', {}).get('data/lectures', {}).get('LECTURES', [])
    print('\nlecture rows in data/lectures: %d' % len(lec))
    for field in ('grp', 'subg'):
        c = collections.Counter(str(r.get(field)) for r in lec)
        print('%s:' % field)
        for k, v in c.most_common():
            print('   %4d  %s' % (v, k))


if __name__ == '__main__':
    sys.exit(main())
