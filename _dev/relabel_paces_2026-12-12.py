#!/usr/bin/env python3
"""Relabel the four PACES station subgroups by category, and nothing else.

"Station 1, Respiratory examination" -> "Respiratory", and the same for Neurological, Cardiovascular and
Abdominal. Which lectures sit where does not change: only the subg string on the records that already
carried the station name.

usage: relabel_paces_2026-12-12.py [--write]
"""
import base64, collections, gzip, hashlib, json, os, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
MAP = {
    'Station 1, Respiratory examination': 'Respiratory',
    'Station 3, Neurological examination': 'Neurological',
    'Station 3, Cardiovascular examination': 'Cardiovascular',
    'Station 4, Abdominal examination': 'Abdominal',
}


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
    out, changed = [], []
    for x in L:
        y = dict(x)
        if y.get('grp') == 'PACES' and (y.get('subg') or '') in MAP:
            changed.append((x['key'], y['subg'], MAP[y['subg']]))
            y['subg'] = MAP[y['subg']]
        out.append(y)

    for a, b in zip(L, out):
        if {k: v for k, v in a.items() if k != 'subg'} != {k: v for k, v in b.items() if k != 'subg'}:
            raise SystemExit('STOP: %s changed outside its subg' % a['key'])
    print('records changed %d' % len(changed))
    for k, a, b in changed[:6]:
        print('   %-16s %-40s -> %s' % (k, a, b))
    if len(changed) > 6:
        print('   ... %d more' % (len(changed) - 6))

    after = collections.Counter((x.get('grp'), x.get('subg') or '') for x in out)
    paces_before = sum(v for k, v in before.items() if k[0] == 'PACES')
    paces_after = sum(v for k, v in after.items() if k[0] == 'PACES')
    print('\nPACES total   %d -> %d' % (paces_before, paces_after))
    if paces_before != paces_after:
        raise SystemExit('STOP: the PACES total moved')
    print('PACES subgroups after the relabel:')
    for k, v in sorted([(k, v) for k, v in after.items() if k[0] == 'PACES'], key=lambda kv: kv[0][1]):
        print('   %-16s %3d' % (k[1], v))
    other = {k: v for k, v in before.items() if k[0] != 'PACES'}
    other2 = {k: v for k, v in after.items() if k[0] != 'PACES'}
    if other != other2:
        raise SystemExit('STOP: a group outside PACES changed')

    payload2 = dict(payload)
    payload2['data/lectures'] = dict(payload['data/lectures'])
    payload2['data/lectures']['LECTURES'] = out
    changed_keys = [k for k in payload if payload2[k] != payload[k]]
    if changed_keys != ['data/lectures']:
        raise SystemExit('STOP: more than data/lectures would change')
    back = dict(payload2)
    back['data/lectures'] = dict(payload2['data/lectures'])
    back['data/lectures']['LECTURES'] = L
    if json.dumps(back, ensure_ascii=False, sort_keys=True) != json.dumps(payload, ensure_ascii=False, sort_keys=True):
        raise SystemExit('STOP: reverting the labels does not reproduce the served payload')
    print('guard         reverting the four labels reproduces the served payload exactly')

    body = json.dumps(payload2, ensure_ascii=False, separators=(',', ':')).encode()
    gz = gzip.compress(body, 9)
    chunks = [gz[i:i + CAP] for i in range(0, len(gz), CAP)]
    d_rows, d_bins = [], []
    for p in chunks:
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, p, None)
        n = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
        d_rows.append({'k': 'd', 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                       'h': hashlib.sha256(ct).hexdigest()[:20]})
        d_bins.append((n, ct))
    files2 = [f for f in files if f['k'] != 'd'] + d_rows
    print('parts         %d %s' % (len(chunks), [r['n'] for r in d_rows]))
    if not WRITE:
        print('DRY RUN')
        return
    for n, ct in d_bins:
        open(os.path.join(ROOT, n), 'wb').write(ct)
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    print('written       %d parts + meta.json' % len(d_bins))


if __name__ == '__main__':
    main()
