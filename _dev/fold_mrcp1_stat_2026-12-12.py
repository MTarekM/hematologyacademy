#!/usr/bin/env python3
"""The MRCP Part 1 statistics items into c:mrcp-items: 31 additions, no withdrawals applied.

  mrcp1-stat-301-320  (20 items, never folded - the store does not carry a single MRCP1-STAT id)
  mrcp1-stat-341      (1 item, the odds-ratio-overstates-relative-risk replacement)
  mrcp1-stat-342-351  (10 items)

MRCP1-STAT-339 is the withdrawal paired with 341, and it is NOT in the store: the store carries no
MRCP1-STAT id at all, so the withdrawal is a no-op here and is recorded as such rather than silently
skipped. The pair still reads correctly after this build - 341 present, 339 absent.

The store's rows carry no `sec`; the app filters MRCP Part 1 by sec === "mrcp1", so sec is derived at
render like ch, and nothing is invented here.

usage: fold_mrcp1_stat_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
D = '/downloads'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
FILES = [
    'mrcp1-stat-301-320-served-2026-12-12-18526e33.json',
    'mrcp1-stat-341-served-2026-12-12-82e09e9d.json',
    'mrcp1-stat-342-351-served-2026-12-12-6dbdf43b.json',
]
WITHDRAWN = 'MRCP1-STAT-339'
# evidence never enters a served payload (z372's decision, and this store is a served payload too)
SKIP = ('evidence', 'evidence_second', 'fact_source')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [r for r in meta['files'] if r['k'] == 'c:mrcp-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != row['h']:
        raise SystemExit('STOP: the blob on disk does not hash to the meta row')
    plain = gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None))
    items = json.loads(plain)
    before = json.loads(plain)
    by = {x['id']: x for x in items}
    print('store      c:mrcp-items %s, %d items' % (row['n'], len(items)))
    if WITHDRAWN in by:
        raise SystemExit('STOP: %s is served, so this is a withdrawal and not a no-op' % WITHDRAWN)
    print('  %s is not in the store: the withdrawal is a no-op and the pair reads correctly' % WITHDRAWN)

    added, stripped = [], []
    for fn in FILES:
        rows = json.load(open(os.path.join(D, fn), encoding='utf-8'))
        print('  %-46s %d items' % (fn[:46], len(rows)))
        for r in rows:
            if r['id'] in by:
                raise SystemExit('STOP: %s is already served' % r['id'])
            r = dict(r)
            for f in SKIP:
                if f in r:
                    stripped.append((r['id'], f))
                    del r[f]
            items.append(r)
            by[r['id']] = r
            added.append(r['id'])

    bad = [(o['id']) for o, n in zip(before, items) if enc(o) != enc(n)]
    if bad:
        raise SystemExit('STOP: a pre-existing record changed: %r' % bad[:5])
    print('  containment: %d of %d pre-existing records untouched, %d appended'
          % (len(before), len(before), len(added)))
    print('  ids added (%d): %s' % (len(added), ', '.join(added)))
    if stripped:
        print('  fields dropped from the appended rows (never served): %s'
              % ', '.join('%s.%s' % t for t in stripped))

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
