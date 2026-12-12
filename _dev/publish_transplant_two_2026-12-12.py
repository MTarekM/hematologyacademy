#!/usr/bin/env python3
"""Publish hctintro and tatma into Adult haematology > Transplant, with their prints.

usage: publish_transplant_two_2026-12-12.py [--write]
"""
import base64, collections, gzip, hashlib, json, os, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
GRP, SUBG = 'Adult haematology', 'Transplant'

ITEMS = [
    dict(key='hctintro',
         rec='/downloads/lecture-hctintro-2026-12-12-v1.json',
         rec_sha='dc9ec18d8716379d09eec8e6db107cb046f7306d1be7f6110f53936e288b4e52',
         rec_size=53115,
         pdf='/downloads/print-hctintro-2026-12-12-v1-ad211785.pdf',
         pdf_sha='b3e93fa7aed355f9c9df8a9cc781e3e71a61fe483e0f4deb2c88e583e532d6b1',
         pages=11,
         name='Introduction to transplant',
         sub='What a transplant is, the four decisions made before day 0, engraftment and chimerism, and how the first hundred days run.',
         dl='dl:md-hctintro.pdf'),
    dict(key='tatma',
         rec='/downloads/lecture-tatma-2026-12-12-v1.json',
         rec_sha='2b24ed029d645a47e77827cfc0aea243807709ddd9fac627564e8d2c43f43fe2',
         rec_size=49814,
         pdf='/downloads/print-tatma-2026-12-12-v1-ee115d87.pdf',
         pdf_sha='7bdf4a2f5cad84af36e84a82b5d99beb5f3e71d06229789e2a485fc40084577d',
         pages=10,
         name='Transplant-associated microangiopathy',
         sub='The seven harmonised criteria, standard and high risk, and the complement blockade evidence.',
         dl='dl:md-tatma.pdf'),
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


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

    entries, bins = [], []
    for it in ITEMS:
        raw = open(it['rec'], 'rb').read()
        if len(raw) != it['rec_size'] or sha(raw) != it['rec_sha']:
            raise SystemExit('STOP: %s record is %d B sha %s, not the row\'s %d B %s'
                             % (it['key'], len(raw), sha(raw)[:16], it['rec_size'], it['rec_sha'][:16]))
        rec = json.loads(raw)
        if isinstance(rec, list):
            rec = rec[0]
        if rec.get('key') != it['key']:
            raise SystemExit('STOP: record declares key %r' % rec.get('key'))
        pdf = open(it['pdf'], 'rb').read()
        if not pdf.startswith(b'%PDF-') or sha(pdf) != it['pdf_sha']:
            raise SystemExit('STOP: %s print sha does not match the row' % it['key'])
        if any(x.get('key') == it['key'] for x in L):
            raise SystemExit('STOP: %s already in the payload' % it['key'])
        print('%-12s record %d B sha ok, %d sections; print %d B sha ok'
              % (it['key'], len(raw), len(rec.get('sections') or []), len(pdf)))
        print('             record title %r' % (rec.get('title') or '')[:80])
        print('             record audience %r' % (rec.get('audience') or '')[:80])
        e = dict(rec)
        e['grp'], e['subg'] = GRP, SUBG
        e['title'] = it['name']
        e['sub'] = it['sub']
        e['audience'] = it['sub']   # the app shows audience when it is set, so this is what the card reads
        entries.append(e)
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, pdf, None)
        name = sha(ct)[:16] + '.bin'
        bins.append((name, ct))
        it['dl_row'] = {'k': it['dl'], 'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                        'h': sha(ct)[:20]}

    out = list(L) + entries
    before = collections.Counter((x.get('grp'), x.get('subg') or '') for x in L)
    after = collections.Counter((x.get('grp'), x.get('subg') or '') for x in out)
    moved = {k: after.get(k, 0) - before.get(k, 0) for k in set(before) | set(after)}
    moved = {k: d for k, d in moved.items() if d}
    print('\nlectures      %d -> %d, movement %r' % (len(L), len(out), moved))
    if moved != {(GRP, SUBG): 2}:
        raise SystemExit('STOP: movement is %r' % (moved,))
    print('              Adult Transplant %d -> %d' % (before[(GRP, SUBG)], after[(GRP, SUBG)]))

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
        raise SystemExit('STOP: removing both again does not reproduce the served payload')
    print('guard         removing both again reproduces the served payload exactly')

    body = json.dumps(payload2, ensure_ascii=False, separators=(',', ':')).encode()
    gz = gzip.compress(body, 9)
    chunks = [gz[i:i + CAP] for i in range(0, len(gz), CAP)]
    d_rows, d_bins = [], []
    for p in chunks:
        iv = os.urandom(12)
        c = AESGCM(key).encrypt(iv, p, None)
        n = sha(c)[:16] + '.bin'
        d_rows.append({'k': 'd', 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(c), 'h': sha(c)[:20]})
        d_bins.append((n, c))
    files2 = [f for f in files if f['k'] != 'd'] + d_rows + [it['dl_row'] for it in ITEMS]
    print('parts         %d %s' % (len(chunks), [r['n'] for r in d_rows]))
    print('meta          %d rows -> %d' % (len(files), len(files2)))
    # ARTEFACT GUARD: every part and every dl: artefact meta names must exist in the tree
    missing = [f['n'] for f in files2 if f['k'] == 'd' and not os.path.exists(os.path.join(ROOT, f['n']))]
    missing += [f['k'] for f in files2 if f['k'].startswith('dl:') and not os.path.exists(os.path.join(ROOT, f['n']))]
    if missing:
        raise SystemExit('STOP: meta.json names files that are not in the tree: %s' % missing)
    print('guard         every part and artefact meta.json names is in the tree')
    if not WRITE:
        print('DRY RUN')
        return
    for n, c in d_bins + bins:
        open(os.path.join(ROOT, n), 'wb').write(c)
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    print('written       %d parts + %d artefacts + meta.json' % (len(d_bins), len(bins)))


if __name__ == '__main__':
    main()
