#!/usr/bin/env python3
"""Four Step 2 CK patches into c:ug-items (125, 144, 123, 236).

  125  9 rows, 144  9 rows, 123  9 rows, 236 10 rows - each also carrying a page fix where the field held a
  section name ("Classification", "Treatment / Management") for a page that source and source_url already
  named.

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
    ('s2ck-125-rewrite-2026-12-12-21f9857c.json', '83043aa2c24d710167b25bbfe43c93f9d405998ca97770584a9b94411dd2c7c9'),
    ('s2ck-144-rewrite-2026-12-12-d6e87538.json', 'a0bbab83c2bc7b3aa2f339d4727f5f9085d3d52ca569b4e2bf453c3324d3df5c'),
    ('s2ck-neuro-123-rewrite-2026-12-12-51ba8bb0.json', '58ee0fa73af1e4539b5ed7abdc22d96a40317897360cc3ecc0e0fbb528606487'),
    ('s2ck-neuro-236-rekey-2026-12-12-ac2e958a.json', '30fa4a255e02c10c9d7e2a9b557b489ac3d33a1366bfadd093fb314b0ed43b8e'),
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

    before = json.loads(json.dumps(items))
    bad = []
    for o in before:
        n = by[o['id']]
        diff = {x for x in set(o) | set(n) if o.get(x) != n.get(x)}
        if diff - touched.get(o['id'], set()):
            bad.append((o['id'], sorted(diff - touched.get(o['id'], set()))))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment: %d records changed in %s; every other record byte-identical'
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
