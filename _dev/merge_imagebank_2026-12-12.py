#!/usr/bin/env python3
"""Merge duplicate options inside image-bank rows of the served payload.

usage: merge_imagebank_2026-12-12.py --spec FILE [--write]

Guards, all hard stops:
  every spec row is present in the payload and its served options equal spec 'old' exactly
  every 'new' is a subsequence of 'old' (drops only: nothing added, nothing reordered, nothing edited)
  the row count of the image banks is unchanged, and the set of bank keys is unchanged
  no option marked '(II)' survives in any 'new'
  only the affected bank keys differ from the served payload; everything else is identical
  containment: putting the dropped options back at their own indices reproduces the served
    plaintext byte for byte
  the tree is whole before the write and after it
"""
import base64, gzip, hashlib, json, os, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
SPECF = sys.argv[sys.argv.index('--spec') + 1]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def tree_missing(rows, what):
    missing = [f['n'] for f in rows if f['n'].endswith('.bin') and not os.path.exists(os.path.join(ROOT, f['n']))]
    missing += [f['k'] for f in rows if f['k'].startswith('dl:') and not os.path.exists(os.path.join(ROOT, f['n']))]
    if missing:
        raise SystemExit('STOP: %s names files that are not in the tree: %s' % (what, missing))


def main():
    spec = json.load(open(SPECF, encoding='utf-8'))['rows']
    key = base64.b64decode(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    plain = b''
    for r in files:
        if r['k'] == 'd':
            plain += AESGCM(key).decrypt(base64.b64decode(r['iv']), open(os.path.join(ROOT, r['n']), 'rb').read(), None)
    raw = gzip.decompress(plain)
    payload = json.loads(raw)
    print('spec          %d rows' % len(spec))

    banks = [k for k in payload if k.startswith('data/imgsba')]
    index = {}
    for b in banks:
        for inner, rs in payload[b].items():
            for r in rs:
                index[str(r.get('id'))] = (b, inner, r)
    total_before = sum(len(payload[b][i]) for b in banks for i in payload[b])
    print('banks         %d, rows %d' % (len(banks), total_before))

    for x in spec:
        hit = index.get(str(x['id']))
        if not hit:
            raise SystemExit('STOP: id %s is not in the served payload' % x['id'])
        b, inner, r = hit
        served = list(r.get('options') or [])
        if served != list(x['old']):
            raise SystemExit('STOP: id %s served options differ from the spec old array' % x['id'])
        new = list(x['new'])
        it = iter(served)
        if not all(any(o == s for s in it) for o in new):
            raise SystemExit('STOP: id %s new array is not a subsequence of the served one' % x['id'])
        if any('(II)' in o for o in new):
            raise SystemExit('STOP: id %s keeps an (II)-marked option' % x['id'])
        if not [o for o in served if o not in new]:
            raise SystemExit('STOP: id %s drops nothing' % x['id'])
    print('guard         every spec row matches its served array; every new array is drops-only')

    changed = set()
    for x in spec:
        b, inner, r = index[str(x['id'])]
        r['options'] = list(x['new'])
        changed.add(b)
    total_after = sum(len(payload[b][i]) for b in banks for i in payload[b])
    if total_after != total_before:
        raise SystemExit('STOP: the row count moved, %d -> %d' % (total_before, total_after))
    if [k for k in payload if k.startswith('data/imgsba')] != banks:
        raise SystemExit('STOP: the set of bank keys changed')
    print('guard         row count unchanged at %d, bank keys unchanged' % total_after)

    served = json.loads(raw)
    diff = [k for k in payload if payload[k] != served[k]]
    if sorted(diff) != sorted(changed):
        raise SystemExit('STOP: keys changed other than the banks holding the spec rows: %s' % diff)
    print('guard         only %d bank keys differ: %s' % (len(diff), sorted(diff)))

    # containment: undo the merges and the served plaintext comes back byte for byte
    undo = json.loads(raw)
    for x in spec:
        b, inner, r = index[str(x['id'])]
        tgt = [y for y in undo[b][inner] if str(y.get('id')) == str(x['id'])][0]
        tgt['options'] = list(x['old'])
    enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).encode()
    if enc(served) != raw:
        raise SystemExit('STOP: the served plaintext does not round-trip through this serialiser')
    if enc(undo) != raw:
        raise SystemExit('STOP: undoing the merges does not reproduce the served plaintext')
    print('guard         undoing the merges reproduces the served plaintext byte for byte (%d B)' % len(raw))

    print('options       %d -> %d across the %d rows' % (sum(len(x['old']) for x in spec), sum(len(x['new']) for x in spec), len(spec)))
    body = enc(payload)
    gz = gzip.compress(body, 9)
    chunks = [gz[i:i + CAP] for i in range(0, len(gz), CAP)]
    d_rows, d_bins = [], []
    for p in chunks:
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, p, None)
        n = sha(ct)[:16] + '.bin'
        d_rows.append({'k': 'd', 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': sha(ct)[:20]})
        d_bins.append((n, ct))
    files2 = [f for f in files if f['k'] != 'd'] + d_rows
    print('parts         %d -> %d  %s' % (len([f for f in files if f['k'] == 'd']), len(chunks), [r['n'] for r in d_rows]))
    tree_missing(files, 'the current meta.json')
    print('guard         the tree as it stands is whole (%d rows)' % len(files))
    if not WRITE:
        print('would write   %d parts + meta.json' % len(d_bins))
        print('DRY RUN')
        return
    for n, c in d_bins:
        open(os.path.join(ROOT, n), 'wb').write(c)
    tree_missing(files2, 'the new meta.json')
    print('guard         every part meta.json names is in the tree')
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    json.dump({'what': 'fifteen image-bank option merges (a duplicate option removed per row)', 'rows': spec},
              open(os.path.join(ROOT, '_dev', 'merge-imagebank-2026-12-12.json'), 'w'), indent=1, ensure_ascii=False)
    print('written       %d parts + meta.json' % len(d_bins))


if __name__ == '__main__':
    main()
