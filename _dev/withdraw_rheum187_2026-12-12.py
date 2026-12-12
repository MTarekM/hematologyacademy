#!/usr/bin/env python3
"""Withdraw MRCP1-RHEUM-187 from c:mrcp-items: a hybrid row.

The store's row welds the 09:18 BNF aspirin ASK ("Which low dose of aspirin is used in UK practice?") onto
the OLD Raynaud STEM ("A man with secondary Raynaud phenomenon has had an ischaemic digital ulcer"), so the
two halves disagree about what the question is. Withdrawn rather than repaired field by field: the lane
republishes it whole under a fresh id.

usage: withdraw_rheum187_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
DROP = 'MRCP1-RHEUM-187'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [r for r in meta['files'] if r['k'] == 'c:mrcp-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != row['h']:
        raise SystemExit('STOP: the blob on disk does not hash to the meta row')
    items = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None)))
    by = {x['id']: x for x in items}
    if DROP not in by:
        raise SystemExit('STOP: %s is not served' % DROP)
    x = by[DROP]
    print('  %s as served:' % DROP)
    print('    stem: %s' % str(x.get('stem'))[:90])
    print('    ask : %s' % str(x.get('ask'))[:90])
    before = json.loads(json.dumps(items))
    items = [i for i in items if i['id'] != DROP]
    bad = [o['id'] for o in before if o['id'] != DROP
           and enc(o) != enc(next(i for i in items if i['id'] == o['id']))]
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  withdraw   %d -> %d items; every other record byte-identical' % (len(before), len(items)))

    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(enc(items).encode(), mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    print('  blob       %s -> %s (%d -> %d B)' % (row['n'], name, len(blob), len(ct)))
    row['n'], row['iv'], row['sz'], row['h'] = name, base64.b64encode(iv).decode(), len(ct), h
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    print('  build      %s -> %s' % (build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'wb').write(ct)
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html.replace('content="%s"' % build, 'content="%s"' % nxt))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written    %s, meta.json, index.html, sw.js, version.json' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
