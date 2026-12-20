#!/usr/bin/env python3
"""Publish paediatric thalassaemia v1: one print artefact and one page entry, and nothing else.

usage: publish_paediatricthalassaemia_2026-12-12.py [--write]
"""
import base64, collections, gzip, hashlib, json, os, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
REC = '/downloads/lecture-paediatricthalassaemia-2026-12-12-v1-d348e89b.json'
PDF = '/downloads/print-paediatricthalassaemia-2026-12-12-v1-9b7c368a.pdf'
WANT_SHA = '296ff0ce24ee9f976dc5419828ec47e8274f2fcef5b2e3666f4dc5fafa0bde1f'
KEY = 'paediatricthalassaemia'
DL = 'dl:md-paediatricthalassaemia.pdf'


def main():
    raw = open(REC, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    print('record        %d B sha %s' % (len(raw), got[:16]))
    if got != WANT_SHA:
        raise SystemExit('STOP: record sha does not match the lane\'s row')
    rec = json.loads(raw)
    if isinstance(rec, list):
        rec = rec[0]
    if rec.get('key') != KEY:
        raise SystemExit('STOP: record declares key %r' % rec.get('key'))
    print('record        key %s, %d sections, title %r' % (KEY, len(rec.get('sections') or []), rec.get('title')[:50]))
    pdf = open(PDF, 'rb').read()
    if not pdf.startswith(b'%PDF-'):
        raise SystemExit('STOP: print is not a PDF')
    print('print         %d B, %d pages reported by pdfinfo' % (len(pdf), pdf.count(b'/Type /Page') - pdf.count(b'/Type /Pages')))

    key = base64.b64decode(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    if any(f['k'] == DL for f in files):
        raise SystemExit('STOP: %s already published' % DL)
    parts = b''
    for r in files:
        if r['k'] == 'd':
            parts += AESGCM(key).decrypt(base64.b64decode(r['iv']), open(os.path.join(ROOT, r['n']), 'rb').read(), None)
    payload = json.loads(gzip.decompress(parts))
    L = payload['data/lectures']['LECTURES']
    if any(x.get('key') == KEY for x in L):
        raise SystemExit('STOP: %s is already in the payload' % KEY)
    print('lectures      %d' % len(L))

    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, pdf, None)
    name = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
    dl_row = {'k': DL, 'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
              'h': hashlib.sha256(ct).hexdigest()[:20]}
    print('artefact      %s -> %s (%d B ciphertext)' % (DL, name, len(ct)))

    entry = dict(rec)
    entry['grp'] = 'Paediatric haematology'
    entry['subg'] = 'Classical'
    out = list(L) + [entry]

    before = collections.Counter((x.get('grp'), x.get('subg') or '') for x in L)
    after = collections.Counter((x.get('grp'), x.get('subg') or '') for x in out)
    moved = {k: after.get(k, 0) - before.get(k, 0) for k in set(before) | set(after)}
    moved = {k: d for k, d in moved.items() if d}
    print('lectures      %d -> %d, movement %r' % (len(L), len(out), moved))
    if moved != {('Paediatric haematology', 'Classical'): 1}:
        raise SystemExit('STOP: movement is %r' % (moved,))
    print('              Paediatric haematology Classical %d -> %d'
          % (before[('Paediatric haematology', 'Classical')], after[('Paediatric haematology', 'Classical')]))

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
        raise SystemExit('STOP: removing the entry again does not reproduce the served payload')
    print('guard         removing the entry again reproduces the served payload exactly')

    body = json.dumps(payload2, ensure_ascii=False, separators=(',', ':')).encode()
    gz = gzip.compress(body, 9)
    chunks = [gz[i:i + CAP] for i in range(0, len(gz), CAP)]
    d_rows, d_bins = [], []
    for p in chunks:
        iv = os.urandom(12)
        c = AESGCM(key).encrypt(iv, p, None)
        n = hashlib.sha256(c).hexdigest()[:16] + '.bin'
        d_rows.append({'k': 'd', 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(c),
                       'h': hashlib.sha256(c).hexdigest()[:20]})
        d_bins.append((n, c))
    files2 = [f for f in files if f['k'] != 'd'] + d_rows + [dl_row]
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
    for n, c in d_bins + [(name, ct)]:
        open(os.path.join(ROOT, n), 'wb').write(c)
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    print('written       %d parts + 1 artefact + meta.json' % len(d_bins))


if __name__ == '__main__':
    main()
