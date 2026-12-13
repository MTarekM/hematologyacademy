#!/usr/bin/env python3
"""Do the course-tab banks differ in a field the app might filter on?

Counts items carrying 'derived' and prints the value distribution, per ch-0x bank.
"""
import base64, collections, gzip, json, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


def blob_d():
    meta = json.load(open(ROOT + '/meta.json'))
    ps = [x for x in meta['files'] if x['k'] == 'd']
    buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
    return json.loads(gzip.decompress(buf))


def main():
    d = blob_d()
    for k in sorted(k for k in d if k.startswith('data/ch-0')):
        v = d[k]
        rows = list(v.values())[0] if isinstance(v, dict) else v
        der = collections.Counter(str(r.get('derived')) for r in rows if isinstance(r, dict))
        keys = collections.Counter()
        for r in rows:
            keys.update(r.keys())
        extra = sorted(set(keys) - {'answer', 'ask', 'distractors', 'n', 'options', 'origin', 'rationale', 'source', 'stem', 'topic'})
        print('%-34s rows %3d | derived %s | extra fields %s' % (k, len(rows), dict(der), extra))
    print()
    # what does an origin value look like
    v = d['data/ch-05-myeloid-leukemia']
    rows = list(v.values())[0]
    print('ch-05 sample origins:', collections.Counter(str(r.get('origin')) for r in rows).most_common(5))
    print('ch-05 sample derived values:', collections.Counter(str(r.get('derived')) for r in rows).most_common(5))
    v6 = d['data/ch-06-lymphoid-myeloma']
    rows6 = list(v6.values())[0]
    print('ch-06 sample origins:', collections.Counter(str(r.get('origin')) for r in rows6).most_common(5))
    print('ch-06 sample derived values:', collections.Counter(str(r.get('derived')) for r in rows6).most_common(5))
    v1 = d['data/ch-01-lab-hematology']
    rows1 = list(v1.values())[0]
    print('ch-01 sample origins:', collections.Counter(str(r.get('origin')) for r in rows1).most_common(5))


if __name__ == '__main__':
    sys.exit(main())
