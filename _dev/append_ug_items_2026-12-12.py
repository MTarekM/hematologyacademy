#!/usr/bin/env python3
"""Append Step 3 rows to the served c:ug-items config blob. usage: --rows FILE [--write]"""
import base64, gzip, hashlib, json, os, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
KEY = sys.argv[sys.argv.index('--key') + 1] if '--key' in sys.argv else 'c:ug-items'
WRITE = '--write' in sys.argv
ROWS = sys.argv[sys.argv.index('--rows') + 1]
sha = lambda b: hashlib.sha256(b).hexdigest()


def main():
    new = []
    for f in ROWS.split(','):
        d = json.load(open(f, encoding='utf-8'))
        new += (d.get('rows') or d.get('items')) if isinstance(d, dict) else d
    key = base64.b64decode(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    i = [j for j, f in enumerate(files) if f['k'] == KEY][0]
    r = files[i]
    ct = open(os.path.join(ROOT, r['n']), 'rb').read()
    served = gzip.decompress(AESGCM(key).decrypt(base64.b64decode(r['iv']), ct, None))
    U = json.loads(served)
    print('served        %d rows, %d B json' % (len(U), len(served)))
    keysets = {tuple(sorted(x)) for x in U}
    UNION = set().union(*[set(x) for x in U])
    ids = {x.get('id') for x in U}
    for x in new:
        if x.get('id') in ids:
            raise SystemExit('STOP: %s already served' % x.get('id'))
        ks = set(x)
        EXTRA = UNION   # every field the bank serves somewhere; named per batch below
        if not any(set(srv) <= ks and ks - set(srv) <= EXTRA for srv in keysets):
            raise SystemExit('STOP: %s carries a key set the bank does not have: %s' % (x.get('id'), sorted(ks)))
        base = max((set(srv) for srv in keysets if set(srv) <= ks), key=len)
        if ks - base:
            print('              variant: %s beyond its base served set (%d fields)' % (sorted(ks - base), len(base)))
    print('guard         %d new ids, none served; every key set is a served key set%s'
          % (len(new), ' (one carries layer)' if any('layer' in x for x in new) else ''))
    U2 = U + new
    enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).encode()
    if len(U2) != len(U) + len(new):
        raise SystemExit('STOP: row count')
    if enc(U2[:len(U)]) != served:
        raise SystemExit('STOP: the served prefix does not survive')
    print('guard         count %d -> %d; dropping the appended rows reproduces the served JSON byte for byte' % (len(U), len(U2)))
    gz = gzip.compress(enc(U2), 9)
    iv = os.urandom(12)
    ct2 = AESGCM(key).encrypt(iv, gz, None)
    n = sha(ct2)[:16] + '.bin'
    row = {'k': KEY, 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct2), 'h': sha(ct2)}
    files2 = list(files); files2[i] = row
    print('blob          %d -> %d B encrypted | %s -> %s' % (r['sz'], len(ct2), r['n'], n))
    from count_packs import log_counts
    log_counts(ROOT, KEYFILE)
    if not WRITE:
        print('DRY RUN')
        return
    open(os.path.join(ROOT, n), 'wb').write(ct2)
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    json.dump({'what': 'Step 3 rows appended to %s' % KEY, 'ids': [x.get('id') for x in new],
               'count_before': len(U), 'count_after': len(U2)}, open(os.path.join(ROOT, '_dev', 'ug-items-2026-12-12.json'), 'w'), indent=1)
    print('written       %s + meta.json' % n)


if __name__ == '__main__':
    main()
