#!/usr/bin/env python3
"""Publish one lecture: its print artefact and its page entry, and nothing else.

usage: publish_lecture_2026-12-12.py --key K --record F --sha S --pdf F --pdf-sha S --pages N --grp G --subg S [--write]
"""
import base64, collections, gzip, hashlib, json, os, subprocess, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
def arg(f, d=None):
    return sys.argv[sys.argv.index(f) + 1] if f in sys.argv else d


REC = arg('--record')
PDF = arg('--pdf')
WANT_SHA = arg('--sha')
WANT_PDF_SHA = arg('--pdf-sha')
WANT_PAGES = int(arg('--pages', '0'))
KEY = arg('--key')
GRP = arg('--grp')
SUBG = arg('--subg')
DL = 'dl:md-%s.pdf' % KEY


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
    print('record        key %s, %d sections, title %r' % (KEY, len(rec.get('sections') or []), (rec.get('title') or rec.get('name') or '')[:50]))
    pdf = open(PDF, 'rb').read()
    if not pdf.startswith(b'%PDF-'):
        raise SystemExit('STOP: print is not a PDF')
    pg = int(subprocess.run(['pdfinfo', PDF], capture_output=True, text=True).stdout.split('Pages:')[1].split()[0])
    if hashlib.sha256(pdf).hexdigest() != WANT_PDF_SHA or (WANT_PAGES and pg != WANT_PAGES):
        raise SystemExit('STOP: print sha/pages do not match the row')
    print('print         %d B sha ok, %d pages (row says %d)' % (len(pdf), pg, WANT_PAGES))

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
    entry['grp'] = GRP
    entry['subg'] = SUBG
    out = list(L) + [entry]

    before = collections.Counter((x.get('grp'), x.get('subg') or '') for x in L)
    after = collections.Counter((x.get('grp'), x.get('subg') or '') for x in out)
    moved = {k: after.get(k, 0) - before.get(k, 0) for k in set(before) | set(after)}
    moved = {k: d for k, d in moved.items() if d}
    print('lectures      %d -> %d, movement %r' % (len(L), len(out), moved))
    if moved != {(GRP, SUBG): 1}:
        raise SystemExit('STOP: movement is %r' % (moved,))
    print('              %s %s %d -> %d' % (GRP, SUBG, before[(GRP, SUBG)], after[(GRP, SUBG)]))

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
    missing = [f['n'] for f in files2 if f['k'] == 'd' and not os.path.exists(os.path.join(ROOT, f['n']))]
    if missing:
        raise SystemExit('STOP: meta.json names parts that are not in the tree: %s' % missing)
    print('written       %d parts + 1 artefact + meta.json' % len(d_bins))
    print('STAGE         git add -A meta.json %s' % ' '.join(sorted({f['n'] for f in files2 if f['k'] == 'd'} | {n for n, _ in [(r['k'], None) for r in []]})))


if __name__ == '__main__':
    main()
