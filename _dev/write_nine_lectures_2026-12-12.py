#!/usr/bin/env python3
"""The nine review lectures into data/lectures.LECTURES: five replacements, four additions.

THE SHAPE WAS READ, NOT ASSUMED. The four meta rows keyed 'd' are ONE gzip stream split
across four rows: decrypted and concatenated IN META ORDER they give 64,864,823 B of JSON
with 635 keys, of which data/lectures is 9,977,513 B holding {'LECTURES': [...]} at 370
records. Only the first part begins 1f 8b; the other three are continuations. A writer that
treats the four as independent payloads corrupts the stream, and a reader that concatenates
them out of meta order gets garbage rather than an error.

FIVE OF THE NINE KEYS ARE ALREADY SERVED as thin records (scd-pain 10 fields / 7 sections,
scd-stroke 8/7, scd-heart-kidney 7/7, tdt 7/8, platelet-transfusion 7/8, all with 0 props),
so this is a REPLACE BY KEY for those five and an APPEND for the other four. A naive append
would leave two records with one key in one array and the reader's last-wins would silently
decide what a student sees.

WHY REPLACE AND NOT A NEW KEY: progress and bookmarks are keyed on the lecture key, so a
replace keeps a student's place and a new key loses it.

ASSERTIONS (each one fails the write rather than warning):
  1. the result is 374 records
  2. 374 distinct keys by strict match
  3. the nine touched keys each appear exactly once
  4. no two keys collide case-insensitively after trimming whitespace - a "scd-pain " with a
     trailing space passes a strict match and still renders as a second record
  5. every untouched record is byte-identical to what it was

HELD: the app lane is repacking these same four d rows into per-key c: rows. Writing into a
structure being rebuilt underneath is how a good change destroys a good change. Dry run only
until that lands or is deferred.

usage: write_nine_lectures_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYPATH = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))

NINE = [
    ('scd-pain-v2-5cfd2b4b.json', '5b030696'),
    ('scd-stroke-v2-40c860c1.json', 'deb46db1'),
    ('scd-heart-kidney-v2-e2f93b64.json', '62dea775'),
    ('tdt-v2-0930f9b4.json', '714d323e'),
    ('platelet-transfusion-v2-d149f380.json', 'c0404eaa'),
    ('periopanticoag-v2-3b29234d.json', 'b9bdf08c'),
    ('poems-v1-1cb0dd6d.json', 'dc431e31'),
    ('photopheresis-v1-9f1bfb2f.json', 'f2acaa8b'),
    ('inheritedthrombocytopenia-v1-1643df5b.json', 'ad63135c'),
]
# the fields a full lecture record carries; the payload must bring all of them
REQUIRED = ('key', 'grp', 'subg', 'title', 'audience', 'current', 'props',
            'objectives', 'sections', 'check', 'refs')


def load_payloads():
    out = []
    for fname, want in NINE:
        p = os.path.join('/downloads', fname)
        b = open(p, 'rb').read()
        got = hashlib.sha256(b).hexdigest()
        if not got.startswith(want):
            raise SystemExit('STOP: %s is sha %s, expected %s' % (fname, got[:8], want))
        rec = json.loads(b)
        missing = [f for f in REQUIRED if f not in rec]
        if missing:
            raise SystemExit('STOP: %s carries no %r - an item is not published because it '
                             'passes a gate, it is published because it carries the fields'
                             % (fname, missing))
        out.append((fname, rec))
    return out


def read_d(key):
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    rows = [x for x in meta['files'] if x['k'] == 'd']
    cat = b''.join(AESGCM(key).decrypt(base64.b64decode(x['iv']),
                                     open(os.path.join(ROOT, x['n']), 'rb').read(), None)
                   for x in rows)
    return meta, rows, json.loads(gzip.decompress(cat))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    key = base64.b64decode(open(KEYPATH).read().strip())
    payloads = load_payloads()
    print('payloads   %d, all shas verified, all carrying the %d required fields'
          % (len(payloads), len(REQUIRED)))

    meta, drow, D = read_d(key)
    L = D['data/lectures']['LECTURES']
    before = json.loads(json.dumps(L))
    print('served     data/lectures.LECTURES %d records, %d d rows forming one gzip stream'
          % (len(L), len(drow)))

    by = {r['key']: i for i, r in enumerate(L)}
    replaces, appends = [], []
    for fname, rec in payloads:
        (replaces if rec['key'] in by else appends).append((fname, rec))
    print('plan       %d replace by key (%s)' % (len(replaces), ', '.join(r['key'] for _, r in replaces)))
    print('           %d append (%s)' % (len(appends), ', '.join(r['key'] for _, r in appends)))

    for fname, rec in replaces:
        L[by[rec['key']]] = rec
    for fname, rec in appends:
        L.append(rec)

    # ---- assertions, each of which fails the write -------------------------
    problems = []
    if len(L) != len(before) + len(appends):
        problems.append(('count', '%d -> %d, expected %d' % (len(before), len(L), len(before) + len(appends))))
    keys = [r['key'] for r in L]
    if len(set(keys)) != len(keys):
        dup = sorted({k for k in keys if keys.count(k) > 1})
        problems.append(('duplicate keys', dup[:5]))
    touched = [rec['key'] for _, rec in payloads]
    for k in touched:
        if keys.count(k) != 1:
            problems.append(('touched key count', '%s appears %d times' % (k, keys.count(k))))
    norm = {}
    for r in L:
        n = str(r['key']).strip().lower()
        if n in norm:
            problems.append(('normalised collision', '%r and %r' % (norm[n], r['key'])))
        norm[n] = r['key']
    touched_set = set(touched)
    kept = {r['key']: r for r in before if r['key'] not in touched_set}
    for r in L:
        if r['key'] in touched_set:
            continue
        if enc(r) != enc(kept[r['key']]):
            problems.append(('untouched record changed', r['key']))
    if problems:
        raise SystemExit('STOP: %r' % problems[:6])

    print('asserted   %d -> %d records, %d distinct keys, nine touched keys once each, '
          'no case or whitespace collision, every untouched record byte-identical'
          % (len(before), len(L), len(set(keys))))

    if not a.write:
        print('\ndry run: nothing written. THE WRITE IS HELD - the app lane is repacking '
              'these same four d rows.')
        return 0

    D['data/lectures']['LECTURES'] = L
    body = gzip.compress(enc(D).encode(), mtime=0)
    print('repacked   %d B of JSON -> %d B gzip, split back into %d parts' % (len(enc(D)), len(body), len(drow)))
    n = len(drow)
    size = -(-len(body) // n)
    parts = [body[i * size:(i + 1) * size] for i in range(n)]
    for row, part in zip(drow, parts):
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, part, None)
        name = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
        open(os.path.join(ROOT, name), 'wb').write(ct)
        row.update({'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                    'h': hashlib.sha256(ct).hexdigest()})
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(
        html.replace('content="%s"' % build, 'content="%s"' % nxt))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written    %s, meta.json, index.html, sw.js, version.json' % nxt)
    return 0


if __name__ == '__main__':
    sys.exit(main())
