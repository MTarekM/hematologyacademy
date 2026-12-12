#!/usr/bin/env python3
"""Put paediatric ITP v11 back into the served lecture payload, and nothing else.

The record was pulled at 3b714a6 because its nine tables were transcribed as run-on paragraphs.
v11 is the rebuild: nine table objects with head + rows, 99,005 bytes, sha
790a7c8848d1dfe80820ea95066307bdef4bc31dd3f5595acb583a4161922503, checked against the lane's row
before a byte is written.

Guards: the record's own key is paediatric-itp; it is not already in the payload; the only payload
key that changes is data/lectures; removing the record again reproduces the served payload byte for
byte; group counts move by exactly one, in Paediatric haematology.

usage: restore_paediatric_itp_v11_2026-12-12.py [--write]
"""
import base64, collections, gzip, hashlib, json, os, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
RECORD = '/downloads/lecture-paediatric_itp-2026-12-12-v11.json'
RECORD = '/downloads/lecture-paediatric-itp-2026-12-12-v11.json'
WANT_SHA = '790a7c8848d1dfe80820ea95066307bdef4bc31dd3f5595acb583a4161922503'
WANT_SIZE = 99005
GRP = 'Paediatric haematology'


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    raw = open(RECORD, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    print('record        %s  %d B  sha %s' % (os.path.basename(RECORD), len(raw), got[:16]))
    if len(raw) != WANT_SIZE or got != WANT_SHA:
        raise SystemExit('STOP: record does not match the lane\'s size/sha (%d B, %s)' % (WANT_SIZE, WANT_SHA[:16]))
    rec = json.loads(raw)
    if isinstance(rec, list):
        rec = rec[0]
    if rec.get('key') != 'paediatric-itp':
        raise SystemExit('STOP: record declares key %r' % rec.get('key'))
    tables = [(s['k'], b) for s in (rec.get('sections') or [])
              for b in (s.get('blocks') or [])
              if isinstance(b, dict) and b.get('t') == 'figd' and b.get('kind') == 'table']
    print('record        key %s, title %r, %d sections, %d table blocks'
          % (rec['key'], rec.get('title'), len(rec.get('sections') or []), len(tables)))
    if len(tables) != 9:
        raise SystemExit('STOP: %d table blocks, expected 9' % len(tables))
    for k, b in tables:
        d = b.get('data') or {}
        if not d.get('head') or not d.get('rows'):
            raise SystemExit('STOP: table in section %s has no head or no rows' % k)
        if any(len(row) != len(d['head']) for row in d['rows']):
            raise SystemExit('STOP: table in section %s has a row whose width differs from the head' % k)
    print('tables        every one has a head and rows of matching width')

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
    if any(x.get('key') == 'paediatric-itp' for x in L):
        raise SystemExit('STOP: paediatric-itp is already in the payload')

    entry = dict(rec)
    entry['grp'] = GRP
    entry['subg'] = ''
    out = list(L) + [entry]

    before = collections.Counter((x.get('grp'), x.get('subg') or '') for x in L)
    after = collections.Counter((x.get('grp'), x.get('subg') or '') for x in out)
    print()
    print('%-26s %-12s %5s %5s %6s' % ('group', 'subgroup', 'before', 'after', 'delta'))
    for k in sorted(set(before) | set(after), key=lambda k: str(k)):
        b, a = before.get(k, 0), after.get(k, 0)
        print('%-26s %-12s %5d %5d %6d' % (k[0], k[1] or '-', b, a, a - b))
    moved = {k: after.get(k, 0) - before.get(k, 0) for k in set(before) | set(after)}
    moved = {k: d for k, d in moved.items() if d}
    print('\nlectures      %d -> %d' % (len(L), len(out)))
    if moved != {(GRP, ''): 1}:
        raise SystemExit('STOP: group movement is %r, expected only Paediatric haematology +1' % moved)
    if sum(after.values()) != len(out):
        raise SystemExit('STOP: group counts do not sum to the list')

    payload2 = dict(payload)
    payload2['data/lectures'] = dict(payload['data/lectures'])
    payload2['data/lectures']['LECTURES'] = out
    changed = [k for k in payload if payload2[k] != payload[k]]
    print('payload keys changed: %s' % changed)
    if changed != ['data/lectures']:
        raise SystemExit('STOP: more than data/lectures would change')

    back = dict(payload2)
    back['data/lectures'] = dict(payload2['data/lectures'])
    back['data/lectures']['LECTURES'] = L
    if json.dumps(back, ensure_ascii=False, sort_keys=True) != json.dumps(payload, ensure_ascii=False, sort_keys=True):
        raise SystemExit('STOP: removing the record again does not reproduce the served payload')
    print('guard         removing the record again reproduces the served payload exactly')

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
    print('meta          %d rows -> %d' % (len(files), len(files2)))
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
