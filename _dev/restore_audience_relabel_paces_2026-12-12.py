#!/usr/bin/env python3
"""Restore the writers' audience lines and name the four PACES categories as examinations.

Two changes, both on records that already exist, nothing added or removed:
  * hctintro and tatma get back the audience value the writers wrote, from the exports. Their title and
    sub stay as the row set them, and the app is changed to prefer sub, so the card reads the same.
  * the four PACES categories take the word "examination": Respiratory, Cardiovascular, Neurological and
    Abdominal examinations.

usage: restore_audience_relabel_paces_2026-12-12.py [--write]
"""
import base64, collections, gzip, hashlib, json, os, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
AUD = {
    'hctintro': '/downloads/lecture-hctintro-2026-12-12-v1.json',
    'tatma': '/downloads/lecture-tatma-2026-12-12-v1.json',
}
PACES = {
    'Respiratory': 'Respiratory examination',
    'Cardiovascular': 'Cardiovascular examination',
    'Neurological': 'Neurological examination',
    'Abdominal': 'Abdominal examination',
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

    aud = {}
    for k, p in AUD.items():
        e = json.loads(open(p, 'rb').read())
        if isinstance(e, list):
            e = e[0]
        if e.get('key') != k:
            raise SystemExit('STOP: export %s declares key %r' % (p, e.get('key')))
        aud[k] = e.get('audience') or ''
        print('export        %-10s audience %r' % (k, aud[k][:70]))

    out, aud_changed, paces_changed = [], [], []
    for x in L:
        y = dict(x)
        if y.get('key') in aud:
            if (y.get('audience') or '') != aud[y['key']]:
                aud_changed.append((y['key'], y.get('audience') or '', aud[y['key']]))
                y['audience'] = aud[y['key']]
        if y.get('grp') == 'PACES' and (y.get('subg') or '') in PACES:
            paces_changed.append((y['key'], y['subg'], PACES[y['subg']]))
            y['subg'] = PACES[y['subg']]
        out.append(y)

    print('audience      %d record(s) restored' % len(aud_changed))
    print('paces         %d record(s) relabelled' % len(paces_changed))
    for a, b in zip(L, out):
        if a['key'] in aud:
            # title and sub must be untouched
            for f in ('title', 'sub'):
                if a.get(f) != b.get(f):
                    raise SystemExit('STOP: %s %s changed' % (a['key'], f))
    before = collections.Counter((x.get('grp'), x.get('subg') or '') for x in L)
    after = collections.Counter((x.get('grp'), x.get('subg') or '') for x in out)
    if sum(before.values()) != sum(after.values()):
        raise SystemExit('STOP: the record count moved')
    if sum(v for k, v in before.items() if k[0] == 'PACES') != sum(v for k, v in after.items() if k[0] == 'PACES'):
        raise SystemExit('STOP: the PACES total moved')
    print('\nPACES subgroups after:')
    for k, v in sorted([(k, v) for k, v in after.items() if k[0] == 'PACES'], key=lambda kv: kv[0][1]):
        print('   %-24s %3d' % (k[1], v))
    print('cards after:')
    for x in out:
        if x['key'] in aud:
            print('   %-10s name %r' % (x['key'], (x.get('title') or '')[:40]))
            print('              sub      %r' % (x.get('sub') or '')[:60])
            print('              audience %r' % (x.get('audience') or '')[:60])

    payload2 = dict(payload)
    payload2['data/lectures'] = dict(payload['data/lectures'])
    payload2['data/lectures']['LECTURES'] = out
    changed = [k for k in payload if payload2[k] != payload[k]]
    if changed != ['data/lectures']:
        raise SystemExit('STOP: more than data/lectures would change')
    back = dict(payload2)
    back['data/lectures'] = dict(payload2['data/lectures'])
    back['data/lectures']['LECTURES'] = L
    if json.dumps(back, ensure_ascii=False, sort_keys=True) != json.dumps(payload, ensure_ascii=False, sort_keys=True):
        raise SystemExit('STOP: reverting does not reproduce the served payload')
    print('guard         reverting reproduces the served payload exactly')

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
    print('parts         %d %s' % (len(chunks), [r['n'] for r in d_rows]))
    if not WRITE:
        print('DRY RUN')
        return
    for n, ct in d_bins:
        open(os.path.join(ROOT, n), 'wb').write(ct)
    files2 = [f for f in files if f['k'] != 'd'] + d_rows
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    print('written       %d parts + meta.json' % len(d_bins))


if __name__ == '__main__':
    main()
