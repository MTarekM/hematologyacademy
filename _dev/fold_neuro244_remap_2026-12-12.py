#!/usr/bin/env python3
"""One page remap and two withdrawals in c:ug-items.

  s2ck-neuro-244  page, source_page, source and source_url all to NBK499997 (4 rows). The lane's caveat:
                  its before values are quoted from the z370 record and 244 was rewritten at z373 - the page
                  field was not in that patch, so they should still hold. Every before value is checked
                  here, so a re-cut shows up as a refusal rather than as a silent overwrite.
  s2ck-neuro-234  withdrawn as a duplicate of 85
  s2ck-neuro-99   withdrawn as a duplicate of 70
                  Both drop the id with no replacement; the fuller item stays untouched in each pair.

evidence, evidence_second and page_sha256 are never written (z372 stripped the first two from served
payloads; page_sha256 is a pinned-store sha).

usage: fold_neuro244_remap_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
D = '/downloads'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
SKIP = ('evidence', 'evidence_second', 'page_sha256')
FILES = [
    ('s2ck-neuro-244-page-remap-2026-12-12-cde04bf8.json', 'fa1d59a60ca7a4b923b9c7cb6c17efcbbf13c0b9974c23f9ea430e3d0ce0bb91'),
]
WITHDRAWALS = [
    ('s2ck-neuro-234-withdrawal-2026-12-12-fa7b3e5c.json', '1133fab3e4667a3bdf3f93af17b9c8c1a2bf32f3ca1f02ef4f8d216f955d5d03', 's2ck-neuro-234', 's2ck-neuro-85'),
    ('s2ck-neuro-99-withdrawal-2026-12-12-23bfb6d4.json', '9699ceb54e4f9164688176269b52c6d87d51032f39faa4621fad9e39045e7302', 's2ck-neuro-99', 's2ck-neuro-70'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [r for r in meta['files'] if r['k'] == 'c:ug-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != row['h']:
        raise SystemExit('STOP: the blob on disk does not hash to the meta row')
    plain = gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None))
    items = json.loads(plain)
    by = {x['id']: x for x in items}
    print('store      c:ug-items %s, %d items' % (row['n'], len(items)))

    touched, skipped = {}, []
    for fn, want in FILES:
        p = os.path.join(D, fn)
        got = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if got != want:
            raise SystemExit('STOP: %s sha %s is not the declared %s' % (fn, got[:16], want[:16]))
        rows = json.load(open(p, encoding='utf-8'))['rows']
        print('  %-44s %d rows' % (fn[:44], len(rows)))
        for r in rows:
            it = by.get(r['id'])
            if it is None:
                raise SystemExit('STOP: %s is not served' % r['id'])
            f = r['field']
            if f in SKIP:
                skipped.append((r['id'], f))
                continue
            cur = it.get(f)
            absent = r['before'] in (None, 'None') and f not in it
            if not absent and str(cur) != str(r['before']):
                raise SystemExit('STOP: %s %s is %r not the before %r - RE-CUT, do not force' % (r['id'], f, str(cur)[:44], str(r['before'])[:44]))
            it[f] = r['after']
            touched.setdefault(r['id'], set()).add(f)
            print('     %-16s %-12s %s -> %s' % (r['id'], f, 'absent' if absent else str(r['before'])[:26], str(r['after'])[:30]))

    before = json.loads(json.dumps(items))
    for rec_name, want, drop, survivor in WITHDRAWALS:
        p = os.path.join(D, rec_name)
        if hashlib.sha256(open(p, 'rb').read()).hexdigest() != want:
            raise SystemExit('STOP: %s sha does not match' % rec_name)
        rec = json.load(open(p, encoding='utf-8'))
        if not str(rec.get('action', '')).startswith('drop ' + drop):
            raise SystemExit('STOP: %s does not ask for this drop' % rec_name)
        if drop not in by or survivor not in by:
            raise SystemExit('STOP: %s or its survivor %s is not served' % (drop, survivor))
        items = [x for x in items if x['id'] != drop]
        print('  withdraw   %s dropped; survivor %s present' % (drop, survivor))
    print('  items      %d -> %d' % (len(before), len(items)))

    dropped = {d for _, _, d, _ in WITHDRAWALS}
    bad = []
    for o in before:
        if o['id'] in dropped:
            continue
        n = next(x for x in items if x['id'] == o['id'])
        diff = {k for k in set(o) | set(n) if o.get(k) != n.get(k)}
        if diff - touched.get(o['id'], set()):
            bad.append((o['id'], sorted(diff - touched.get(o['id'], set()))))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment: %d changed in %s, %d removed, every other record byte-identical'
          % (len(touched), ','.join(sorted({f for v in touched.values() for f in v})), len(dropped)))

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
