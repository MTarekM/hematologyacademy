#!/usr/bin/env python3
"""Four Step 2 CK patches into c:ug-items, field-level, in one build.

  s2ck-figure-recall-8    23 rows over nine ids: format "recall" + length_exemption with a per-item
                          reason, plus two ask repairs and three option swaps.
  s2ck-cv-268-recut       7 rows: page/source_page/pdf_page to NBK559090, source onto the Tension
                          Pneumothorax citation, source_url added.
  s2ck-neuro-202 / -244   8 rows each: the ask moves to something answerable from the item's own data.

evidence AND evidence_second ARE SKIPPED HERE ON PURPOSE. The served store is the served payload, and
z372 stripped those fields from it; writing a patch's evidence row into the store would put a verbatim
page sentence back into a downloadable blob. The patch's evidence rows are authoring records and are
reported as skipped, not silently dropped.

usage: fold_s2ck_four_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
D = '/downloads'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
# page_sha256 is also skipped: the patches computed it against the pinned pages_48a1f53b, and a sha from a
# pinned copy is only as good as the pin. It needs recomputing against the live store before it is written.
SKIP = ('evidence', 'evidence_second', 'page_sha256')
# NBK560510 is on the withdrawn-page list (it maps to NBK499997). A patch that writes it into source_page
# would cite a withdrawn key, which is the defect today's census is counting, so that one field is held.
HOLD = {('s2ck-neuro-244', 'source_page'): 'NBK560510 is a withdrawn page (maps to NBK499997)'}
FILES = [
    ('s2ck-figure-recall-8-2026-12-12-6854a5f3.json', 'db7f75f82361987b8f562c2b66e8a8cd2f89210ccd2aa5b062b11e5a13799459'),
    ('s2ck-cv-268-recut-nbk559090-2026-12-12-e0df12a9.json', '0496004f998fcff6f2e74c3833f1f408ef479329395b31feb3d982d650cbe1df'),
    ('s2ck-neuro-202-ask-rewrite-2026-12-12-d17ea5dd.json', '6816496862d6a58ebc76c77a623e657c88608190532eefabd016bb6cb995ba3b'),
    ('s2ck-neuro-244-ask-rewrite-2026-12-12-9a93b2cb.json', 'b813651fbdb0403aee478ea9e01ee81e8348bbf12382221dcfc9bc11cc930652'),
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
    before = json.loads(plain)
    by = {x['id']: x for x in items}
    print('store      c:ug-items %s, %d items' % (row['n'], len(items)))

    touched, skipped = {}, []
    for fn, want in FILES:
        p = os.path.join(D, fn)
        got = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if got != want:
            raise SystemExit('STOP: %s sha %s is not the declared %s' % (fn, got[:16], want[:16]))
        rows = json.load(open(p, encoding='utf-8'))['rows']
        print('  %-46s %d rows' % (fn[:46], len(rows)))
        for r in rows:
            it = by.get(r['id'])
            if it is None:
                raise SystemExit('STOP: %s is not served' % r['id'])
            f = r['field']
            if f in SKIP:
                skipped.append((r['id'], f))
                continue
            if (r['id'], f) in HOLD:
                skipped.append((r['id'], f + ' HELD: ' + HOLD[(r['id'], f)]))
                continue
            cur = it.get(f)
            absent = r['before'] in (None, 'None') and f not in it
            if not absent and str(cur) != str(r['before']):
                raise SystemExit('STOP: %s %s is %r not the before %r' % (r['id'], f, str(cur)[:40], str(r['before'])[:40]))
            it[f] = r['after']
            touched.setdefault(r['id'], set()).add(f)
            print('     %-16s %-14s %s -> %s' % (r['id'], f, ('absent' if absent else str(r['before'])[:26]), str(r['after'])[:34]))

    if skipped:
        print('  skipped (stripped from the served payload by z372, kept as authoring rows):')
        for i, f in skipped:
            print('     %-16s %s' % (i, f))

    bad = []
    for o, c in zip(before, items):
        diff = {k for k in set(o) | set(c) if o.get(k) != c.get(k)}
        if diff - touched.get(o['id'], set()):
            bad.append((o['id'], sorted(diff - touched.get(o['id'], set()))))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment: %d of %d records touched, fields %s; every other record byte-identical'
          % (len(touched), len(items), ','.join(sorted({f for v in touched.values() for f in v}))))

    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(enc(items).encode(), mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    row['n'], row['iv'], row['sz'], row['h'] = name, base64.b64encode(iv).decode(), len(ct), h
    print('  blob       %s -> %s (%d -> %d B)' % (row['n'], name, len(blob), len(ct)))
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
