#!/usr/bin/env python3
"""Four Step 2 CK patches and one withdrawal into c:ug-items.

  psy-167   1 row  (ask)
  gi-263    1 row  (one option)
  neuro-192 10 rows (stub stem, page off the section name onto NBK470308)
  neuro-98  7 rows  (clock stays, key rebuilt, source_url NBK560510 -> NBK499997)
  s2ck-neuro-166 withdrawn as a duplicate of s2ck-neuro-76: drop the id, no replacement.

evidence, evidence_second and page_sha256 are not written: the first two are stripped from every served
payload (z372) and page_sha256 was computed against the pinned store.

usage: fold_s2ck_four_b_2026-12-12.py [--write]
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
    ('s2ck-psy-167-patch-2026-12-12-95297f4b.json', '7edb15099218058cf59e54116e71af2f73930529e9a114b416738c344cc6fd82'),
    ('s2ck-gi-263-patch-2026-12-12-94729d8d.json', 'ad5b03f95dd3abf1822dd21ad2b7c11765c132ca63b16e7b6bf1462cf14cdcd7'),
    ('s2ck-neuro-192-patch-2026-12-12-0eaae387.json', 'ee42e2f29b26463c563c7961f62f6d8a74cd742bf732c847016a957ffebd79d8'),
    ('s2ck-neuro-98-patch-2026-12-12-098fa38a.json', '07a41070c1c16fb3d116e1e4249a2da162adad5d9dc2887622e35de35b318654'),
]
W_REC = 's2ck-neuro-166-withdrawal-2026-12-12-02c7de86.json'
W_SHA = 'd6adfa5493525b8fa7fbe11f5c0c3f71186eb62df15a68b79469cd334de40b82'
W_ID, W_SURVIVOR = 's2ck-neuro-166', 's2ck-neuro-76'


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
                raise SystemExit('STOP: %s %s is %r not the before %r' % (r['id'], f, str(cur)[:44], str(r['before'])[:44]))
            it[f] = r['after']
            touched.setdefault(r['id'], set()).add(f)
            print('     %-16s %-12s %s -> %s' % (r['id'], f, 'absent' if absent else str(r['before'])[:24], str(r['after'])[:30]))

    if skipped:
        print('  not written (stripped or pinned):')
        for i, f in skipped:
            print('     %-16s %s' % (i, f))

    # the withdrawal
    rec_path = os.path.join(D, W_REC)
    if hashlib.sha256(open(rec_path, 'rb').read()).hexdigest() != W_SHA:
        raise SystemExit('STOP: the withdrawal record sha does not match')
    rec = json.load(open(rec_path, encoding='utf-8'))
    if not str(rec.get('action', '')).startswith('drop ' + W_ID):
        raise SystemExit('STOP: the record does not ask for this drop')
    if W_ID not in by or W_SURVIVOR not in by:
        raise SystemExit('STOP: %s or its survivor %s is not served' % (W_ID, W_SURVIVOR))
    before = json.loads(json.dumps(items))
    items = [x for x in items if x['id'] != W_ID]
    print('  withdraw   %s dropped; survivor %s present; %d -> %d items'
          % (W_ID, W_SURVIVOR, len(before), len(items)))

    bad = []
    for o in before:
        if o['id'] == W_ID:
            continue
        n = next(x for x in items if x['id'] == o['id'])
        diff = {k for k in set(o) | set(n) if o.get(k) != n.get(k)}
        if diff - touched.get(o['id'], set()):
            bad.append((o['id'], sorted(diff - touched.get(o['id'], set()))))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment: %d records changed in %s, 1 removed, every other record byte-identical'
          % (len(touched), ','.join(sorted({f for v in touched.values() for f in v}))))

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
