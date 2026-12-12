#!/usr/bin/env python3
"""Replace lecture records in place, caption-only. usage: replace_records_2026-12-12.py --spec FILE [--write]

The spec rows carry the FULL record to ship. Guards, all hard stops:
  the key is served; the new record's title, sub, grp, subg and audience equal the served ones
  the record differs from the served one only in block-level 'cap' fields, and every one of them is an addition
  the record count and key order are unchanged; only data/lectures changes
  containment: undoing the caption additions reproduces the served plaintext byte for byte
"""
import base64, gzip, hashlib, json, os, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
SPEC = sys.argv[sys.argv.index('--spec') + 1]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def tree_missing(rows, what):
    miss = [f['n'] for f in rows if f['n'].endswith('.bin') and not os.path.exists(os.path.join(ROOT, f['n']))]
    if miss:
        raise SystemExit('STOP: %s names files not in the tree: %s' % (what, miss))


def main():
    spec = json.load(open(SPEC, encoding='utf-8'))['records']
    key = base64.b64decode(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    plain = b''
    for r in files:
        if r['k'] == 'd':
            plain += AESGCM(key).decrypt(base64.b64decode(r['iv']), open(os.path.join(ROOT, r['n']), 'rb').read(), None)
    raw = gzip.decompress(plain)
    payload = json.loads(raw)
    L = payload['data/lectures']['LECTURES']
    idx = {x['key']: i for i, x in enumerate(L)}
    added = {}
    for rec in spec:
        k = rec['key']
        if k not in idx:
            raise SystemExit('STOP: %s is not served' % k)
        old = L[idx[k]]
        for f in ('title', 'sub', 'grp', 'subg', 'audience'):
            if rec.get(f) != old.get(f):
                raise SystemExit('STOP: %s %s differs from served' % (k, f))
        if len(rec['sections']) != len(old['sections']):
            raise SystemExit('STOP: %s section count moved' % k)
        caps = []
        for si, (so, sn) in enumerate(zip(old['sections'], rec['sections'])):
            if len(so.get('blocks', [])) != len(sn.get('blocks', [])):
                raise SystemExit('STOP: %s section %d block count moved' % (k, si))
            for bi, (bo, bn) in enumerate(zip(so.get('blocks', []), sn.get('blocks', []))):
                if bo == bn:
                    continue
                extra = set(bn) - set(bo)
                if extra != {'cap'} or 'cap' in bo:
                    raise SystemExit('STOP: %s section %d block %d changes %s' % (k, si, bi, sorted(extra) or 'a field'))
                caps.append((si, bi, bn['cap']))
        if not caps:
            raise SystemExit('STOP: %s adds no caption' % k)
        added[k] = caps
        print('%-10s %d caption(s): %s' % (k, len(caps), ['sec%d/block%d' % (a, b) for a, b, _ in caps]))

    L2 = [dict(x) for x in L]
    for rec in spec:
        k = rec['key']
        tgt = json.loads(json.dumps(L[idx[k]]))
        for si, bi, cap in added[k]:
            tgt['sections'][si]['blocks'][bi]['cap'] = cap
        L2[idx[k]] = tgt
    payload2 = dict(payload)
    payload2['data/lectures'] = dict(payload['data/lectures'])
    payload2['data/lectures']['LECTURES'] = L2
    if [k for k in payload if payload2[k] != payload[k]] != ['data/lectures']:
        raise SystemExit('STOP: more than data/lectures would change')
    if len(L2) != len(L) or [x['key'] for x in L2] != [x['key'] for x in L]:
        raise SystemExit('STOP: the record count or order moved')
    print('guard         record count %d and key order unchanged' % len(L2))

    undo = json.loads(json.dumps(payload2))
    for rec in spec:
        k = rec['key']
        for si, bi, _ in added[k]:
            del undo['data/lectures']['LECTURES'][idx[k]]['sections'][si]['blocks'][bi]['cap']
    enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).encode()
    if enc(undo) != raw:
        raise SystemExit('STOP: undoing the captions does not reproduce the served plaintext')
    print('guard         undoing the captions reproduces the served plaintext byte for byte (%d B)' % len(raw))

    body = enc(payload2)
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
    print('parts         %d -> %d %s' % (len([f for f in files if f['k'] == 'd']), len(chunks), [r['n'] for r in d_rows]))
    tree_missing(files, 'the current meta.json')
    print('guard         the tree is whole (%d rows)' % len(files))
    if not WRITE:
        print('would write   %d parts + meta.json' % len(d_bins))
        print('DRY RUN')
        return
    for n, c in d_bins:
        open(os.path.join(ROOT, n), 'wb').write(c)
    tree_missing(files2, 'the new meta.json')
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    print('written       %d parts + meta.json' % len(d_bins))


if __name__ == '__main__':
    main()
