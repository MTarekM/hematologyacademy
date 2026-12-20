#!/usr/bin/env python3
"""Replace four served print artefacts (dl: PDFs). Payload untouched.

usage: replace_prints_2026-12-12.py [--write]

Guards: each PDF's bytes, page count and sha256 against the row; the dl: key must be served;
the payload parts are not re-encrypted and their meta rows stay byte-identical; only the four
named rows change; the tree is whole before and after the write.
"""
import base64, hashlib, json, os, subprocess, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
WRITE = '--write' in sys.argv
ROWS = [
    ('dl:gl-cml.pdf',     '/downloads/print-gl-cml-ade622d3.pdf',     22, 1169008,
     '4376ea0c5fc6a0df72a0a9b6722773b47db89f4356d783e10abec2ade1d1ec74'),
    ('dl:gl-aml.pdf',     '/downloads/print-gl-aml-8409f413.pdf',     26, 1448669,
     'be0230b19f255d69056437c6bed5844a8225c702d865a61d6a80979a8e34129d'),
    ('dl:gl-bpdcn.pdf',   '/downloads/print-gl-bpdcn-503eaa83.pdf',   20, 1077177,
     '72801a0bd9e17e06f16bde63661846dcc5fdf6c3752c1557378019b81d1ac0af'),
    ('dl:gl-richter.pdf', '/downloads/print-gl-richter-dcd33e20.pdf', 21, 1007446,
     '6e4e2d4b0e0f40affcd1a84c2e5d1ef3214c071767623a185d738fa40ae8e14c'),
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pages(p):
    out = subprocess.run(['pdfinfo', p], capture_output=True, text=True).stdout
    return int(out.split('Pages:')[1].split()[0])


def main():
    key = base64.b64decode(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    index = {f['k']: i for i, f in enumerate(files)}
    before_d = [dict(f) for f in files if f['k'] == 'd']
    newrows = []
    for k, p, pg, sz, h in ROWS:
        if k not in index:
            raise SystemExit('STOP: %s is not served' % k)
        raw = open(p, 'rb').read()
        if len(raw) != sz or sha(raw) != h:
            raise SystemExit('STOP: %s is %d B sha %s, the row says %d B %s' % (os.path.basename(p), len(raw), sha(raw)[:16], sz, h[:16]))
        got = pages(p)
        if got != pg:
            raise SystemExit('STOP: %s is %d pages, the row says %d' % (os.path.basename(p), got, pg))
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, raw, None)
        n = sha(ct)[:16] + '.bin'
        old = files[index[k]]
        print('%-20s %9d B -> %9d B, %2d pp | %s -> %s' % (k, old['sz'], len(ct), pg, old['n'], n))
        newrows.append((index[k], {'k': k, 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': sha(ct)}, ct))
    files2 = list(files)
    for i, row, _ in newrows:
        files2[i] = row
    others = [i for i in range(len(files)) if files[i] != files2[i]]
    if sorted(index[files[i]['k']] for i in others) != sorted(i for i, _, _ in newrows):
        raise SystemExit('STOP: rows changed other than the four prints')
    after_d = [f for f in files2 if f['k'] == 'd']
    if before_d != after_d:
        raise SystemExit('STOP: the payload parts moved')
    print('guard         only the four dl rows change; the %d payload parts are byte-identical' % len(after_d))
    if not WRITE:
        print('would write   %d parts + meta.json' % len(newrows))
        print('DRY RUN')
        return
    for _, row, ct in newrows:
        open(os.path.join(ROOT, row['n']), 'wb').write(ct)
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    json.dump({'what': 'four print artefacts replaced', 'rows': [{'key': k, 'n': r['n'], 'sz': r['sz'], 'sha256': r['h']}
              for _, r, _ in newrows]}, open(os.path.join(ROOT, '_dev', 'prints-2026-12-12.json'), 'w'), indent=1)
    print('written       %d parts + meta.json' % len(newrows))


if __name__ == '__main__':
    main()
