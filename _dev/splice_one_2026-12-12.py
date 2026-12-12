#!/usr/bin/env python3
"""Replace one live lecture record with a spliced version of itself, and nothing else.

Proves, before writing a byte:
  * the spliced file's sha is the row's sha, and its key is the key being replaced;
  * every top-level field except sections is deep-equal to the export that was handed to the lane;
  * sections went from N to N+1 (a section was added, not a record);
  * only data/lectures changes in the payload, and putting the old record back reproduces the served
    payload byte for byte;
  * the lecture count does not move.

usage: splice_one_2026-12-12.py --key conditioning --spliced FILE --sha SHA --export FILE [--write]
"""
import argparse, base64, gzip, hashlib, json, os, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--key', required=True)
    ap.add_argument('--spliced', required=True)
    ap.add_argument('--sha', required=True)
    ap.add_argument('--export', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    raw = open(a.spliced, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    print('spliced       %d B sha %s' % (len(raw), got[:16]))
    if got != a.sha:
        raise SystemExit('STOP: spliced sha %s is not the row\'s %s' % (got, a.sha))
    new = json.loads(raw)
    if isinstance(new, list):
        new = new[0]
    if new.get('key') != a.key:
        raise SystemExit('STOP: spliced record declares key %r' % new.get('key'))

    exp = json.loads(open(a.export, 'rb').read())
    if isinstance(exp, list):
        exp = exp[0]
    if exp.get('key') != a.key:
        raise SystemExit('STOP: export declares key %r' % exp.get('key'))
    for k in sorted(set(exp) | set(new)):
        if k == 'sections':
            continue
        if exp.get(k) != new.get(k):
            raise SystemExit('STOP: top-level field %r differs from the export' % k)
    print('top-level     every field outside sections is deep-equal to the export (%d fields)' % (len(exp) - 1))
    print('sections      %d -> %d' % (len(exp.get('sections') or []), len(new.get('sections') or [])))
    if len(new.get('sections') or []) != len(exp.get('sections') or []) + 1:
        raise SystemExit('STOP: sections did not go up by exactly one')

    key = base64.b64decode(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    parts = b''
    for r in files:
        if r['k'] == 'd':
            parts += AESGCM(key).decrypt(base64.b64decode(r['iv']), open(os.path.join(ROOT, r['n']), 'rb').read(), None)
    payload = json.loads(gzip.decompress(parts))
    L = payload['data/lectures']['LECTURES']
    idx = [i for i, x in enumerate(L) if x.get('key') == a.key]
    if len(idx) != 1:
        raise SystemExit('STOP: %s appears %d times in the payload' % (a.key, len(idx)))
    i = idx[0]
    if L[i] != exp:
        raise SystemExit('STOP: the live record is not the export that was spliced')
    print('live record   at position %d of %d, deep-equal to the export' % (i, len(L)))

    out = list(L)
    out[i] = new
    if len(out) != len(L):
        raise SystemExit('STOP: the lecture count moved')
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
        raise SystemExit('STOP: putting the old record back does not reproduce the served payload')
    print('guard         putting the old record back reproduces the served payload exactly')
    print('lectures      %d, unchanged' % len(out))

    body = json.dumps(payload2, ensure_ascii=False, separators=(',', ':')).encode()
    gz = gzip.compress(body, 9)
    chunks = [gz[i2:i2 + CAP] for i2 in range(0, len(gz), CAP)]
    d_rows, d_bins = [], []
    for p in chunks:
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, p, None)
        n = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
        d_rows.append({'k': 'd', 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                       'h': hashlib.sha256(ct).hexdigest()[:20]})
        d_bins.append((n, ct))
    print('parts         %d %s' % (len(chunks), [r['n'] for r in d_rows]))
    if not a.write:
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
