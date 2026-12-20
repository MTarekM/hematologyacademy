#!/usr/bin/env python3
"""Count the questions behind each of the seven Clinical Hematology course tabs.

The app builds each tab's key as "ch-" + the first two characters of the tab title, so tab 01 is
key ch-01 and so on. This finds which store holds those keys and how many questions each carries.
"""
import base64, collections, gzip, json, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
TABS = {'ch-01': '01 Laboratory hematology and cellular therapy',
        'ch-02': '02 Consultative hematology I',
        'ch-03': '03 Anemia and iron disorders',
        'ch-04': '04 Thrombosis and hemostasis',
        'ch-05': '05 Myeloid neoplasms and acute leukemia',
        'ch-06': '06 Lymphoid neoplasms and plasma cell disorders',
        'ch-07': '07 Coagulation testing'}


def load_all():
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


def size_of(v):
    if isinstance(v, list):
        return len(v)
    if isinstance(v, dict):
        for kk in ('questions', 'items', 'rows', 'q'):
            if isinstance(v.get(kk), list):
                return len(v[kk])
        return len(v)
    return 0


def main():
    bs = load_all()
    print('blob families decrypted:', sorted(bs))
    for fam, d in sorted(bs.items()):
        if not isinstance(d, dict):
            continue
        hits = {k: size_of(v) for k, v in d.items() if k.startswith('data/ch-') or k in TABS}
        if hits:
            print('\nblob %s carries course keys:' % fam)
            for k in sorted(hits):
                print('   %-34s %s' % (k, hits[k]))
    # any key at all that starts data/ch-
    print('\nsearching every blob for data/ch-* keys')
    found = False
    for fam, d in sorted(bs.items()):
        if isinstance(d, dict):
            ks = [k for k in d if 'ch-' in k]
            if ks:
                found = True
                print('   %s: %s' % (fam, ks[:12]))
    if not found:
        print('   none')


if __name__ == '__main__':
    sys.exit(main())
