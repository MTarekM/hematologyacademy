#!/usr/bin/env python3
"""Second level under the two classified categories: Classical, Malignant, Transplant.

The writer's rule, applied to the paediatric lectures the same way it was applied to the adult ones:
a lecture goes where the patient it treats puts it, not where the discipline puts it.

  Malignant   paediatricall, paediatricbnhl, paediatrichl
  Classical   vwd, paediatricscd, paedtransfusion, hdfn, neutropenia, ibmf, paediatric-itp
  Transplant  nothing yet, so the subtab shows and is empty

General paediatrics stays flat, as the user asked. Nothing else is touched: every record outside
Paediatric haematology is compared field by field and must be identical, and reverting the ten subg
values reproduces the served payload byte for byte.

usage: classify_paediatric_2026-12-12.py [--write]
"""
import base64, collections, gzip, hashlib, json, os, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
GRP = 'Paediatric haematology'
MALIGNANT = ['paediatricall', 'paediatricbnhl', 'paediatrichl']
CLASSICAL = ['vwd', 'paediatricscd', 'paedtransfusion', 'hdfn', 'neutropenia', 'ibmf', 'paediatric-itp']
TRANSPLANT = []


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

    want = {}
    for k in MALIGNANT:
        want[k] = 'Malignant'
    for k in CLASSICAL:
        want[k] = 'Classical'
    for k in TRANSPLANT:
        want[k] = 'Transplant'

    members = sorted(x['key'] for x in L if x.get('grp') == GRP)
    print('paediatric    %d records: %s' % (len(members), members))
    if set(members) != set(want):
        raise SystemExit('STOP: paediatric members are not the ten the rule names: missing %s, extra %s'
                         % (sorted(set(want) - set(members)), sorted(set(members) - set(want))))

    out, changed = [], []
    for x in L:
        y = dict(x)
        if x.get('grp') == GRP:
            s = want[x['key']]
            if (y.get('subg') or '') != s:
                changed.append((x['key'], y.get('subg') or '', s))
            y['subg'] = s
        out.append(y)

    # nothing outside Paediatric haematology may differ, and inside it only subg may differ
    for a, b in zip(L, out):
        if a.get('grp') == GRP:
            if {k: v for k, v in a.items() if k != 'subg'} != {k: v for k, v in b.items() if k != 'subg'}:
                raise SystemExit('STOP: %s changed outside its subg' % a['key'])
        elif a != b:
            raise SystemExit('STOP: %s changed and it is not paediatric' % a['key'])

    print('\n%-12s %-12s %-12s' % ('key', 'was', 'now'))
    for k, was, now in changed:
        print('%-12s %-12s %-12s' % (k, was or '-', now))
    print('records changed: %d of %d' % (len(changed), len(L)))
    if len(changed) != 10:
        raise SystemExit('STOP: %d records changed, expected 10' % len(changed))

    c = collections.Counter((y.get('grp'), y.get('subg') or '') for y in out)
    print()
    for (g, s), n in sorted(c.items(), key=lambda kv: (-kv[1], str(kv[0]))):
        if g in (GRP, 'Adult haematology', 'General paediatrics'):
            print('   %-24s %-12s %3d' % (g, s or '-', n))
    print('   TOTAL %d' % sum(c.values()))

    payload2 = dict(payload)
    payload2['data/lectures'] = dict(payload['data/lectures'])
    payload2['data/lectures']['LECTURES'] = out
    keys_changed = [k for k in payload if payload2[k] != payload[k]]
    print('\npayload keys changed: %s' % keys_changed)
    if keys_changed != ['data/lectures']:
        raise SystemExit('STOP: more than data/lectures would change')

    back = dict(payload2)
    back['data/lectures'] = dict(payload2['data/lectures'])
    back['data/lectures']['LECTURES'] = L
    if json.dumps(back, ensure_ascii=False, sort_keys=True) != json.dumps(payload, ensure_ascii=False, sort_keys=True):
        raise SystemExit('STOP: reverting the ten subg values does not reproduce the served payload')
    print('guard         reverting the ten subg values reproduces the served payload exactly')

    body = json.dumps(payload2, ensure_ascii=False, separators=(',', ':')).encode()
    gz = gzip.compress(body, 9)
    chunks = [gz[i:i + CAP] for i in range(0, len(gz), CAP)]
    d_rows, d_bins = [], []
    for p in chunks:
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, p, None)
        name = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
        d_rows.append({'k': 'd', 'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                       'h': hashlib.sha256(ct).hexdigest()[:20]})
        d_bins.append((name, ct))
    print('payload       %d B json -> %d B gzip, %d parts %s' % (len(body), len(gz), len(chunks), [r['n'] for r in d_rows]))
    files2 = [f for f in files if f['k'] != 'd'] + d_rows
    if not WRITE:
        print('DRY RUN')
        return
    for name, ct in d_bins:
        with open(os.path.join(ROOT, name), 'wb') as fh:
            fh.write(ct)
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    print('written       %d parts + meta.json' % len(d_bins))


if __name__ == '__main__':
    main()
