#!/usr/bin/env python3
"""Pull the paediatric ITP lecture from the served payload, and nothing else.

usage: pull_paediatric_itp_2026-12-12.py [--write]
"""
import base64, collections, gzip, hashlib, json, os, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
TARGET = 'paediatric-itp'


def main():
    key = base64.b64decode(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    parts = b''
    for r in files:
        if r['k'] == 'd':
            parts += AESGCM(key).decrypt(base64.b64decode(r['iv']), open(os.path.join(ROOT, r['n']), 'rb').read(), None)
    payload = json.loads(gzip.decompress(parts))
    L = payload['data/lectures']['LECTURES']
    print('lectures      %d' % len(L))

    before = collections.Counter((x.get('grp'), x.get('subg') or '') for x in L)
    hit = [x for x in L if x['key'] == TARGET]
    if len(hit) != 1:
        raise SystemExit('STOP: %s found %d times' % (TARGET, len(hit)))
    out = [x for x in L if x['key'] != TARGET]
    after = collections.Counter((x.get('grp'), x.get('subg') or '') for x in out)

    print('removed       %s  (grp %r, %d sections)' % (TARGET, hit[0].get('grp'), len(hit[0].get('sections') or [])))
    print('lectures      %d -> %d' % (len(L), len(out)))
    print()
    print('%-26s %-12s %5s %5s %6s' % ('group', 'subgroup', 'before', 'after', 'delta'))
    keys = sorted(set(before) | set(after), key=lambda k: str(k))
    ok = True
    for k in keys:
        b, a = before.get(k, 0), after.get(k, 0)
        d = a - b
        if d:
            print('%-26s %-12s %5d %5d %6d' % (k[0], k[1] or '-', b, a, d))
            if k != ('Paediatric haematology', ''):
                ok = False
        else:
            print('%-26s %-12s %5d %5d %6d' % (k[0], k[1] or '-', b, a, 0))
    if not ok:
        raise SystemExit('STOP: more than the paediatric haematology group would change')
    if sum(after.values()) != len(out):
        raise SystemExit('STOP: group counts do not sum to the list')

    payload2 = dict(payload)
    payload2['data/lectures'] = dict(payload['data/lectures'])
    payload2['data/lectures']['LECTURES'] = out
    changed = [k for k in payload if payload2[k] != payload[k]]
    print()
    print('payload keys changed: %s' % changed)
    if changed != ['data/lectures']:
        raise SystemExit('STOP: more than data/lectures would change')

    body = json.dumps(payload2, ensure_ascii=False, separators=(',', ':')).encode()
    gz = gzip.compress(body, 9)
    chunks = [gz[i:i + CAP] for i in range(0, len(gz), CAP)]
    d_rows, d_bins = [], []
    for p in chunks:
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, p, None)
        name = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
        d_rows.append({'k': 'd', 'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                       'h': hashlib.sha256(ct).hexdigest()[:20]})
        d_bins.append((name, ct))
    print('payload       %d B json -> %d B gzip, %d parts %s' % (len(body), len(gz), len(chunks), [r['n'] for r in d_rows]))
    files2 = [f for f in files if f['k'] != 'd'] + d_rows
    if not WRITE:
        print('DRY RUN')
        return
    for name, ct in d_bins:
        with open(os.path.join(ROOT, name), 'wb') as fh:
            fh.write(ct)
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    print('written       %d parts + meta.json' % len(d_bins))


if __name__ == '__main__':
    main()
