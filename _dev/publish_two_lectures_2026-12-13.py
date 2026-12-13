#!/usr/bin/env python3
"""Publish the survivorship and maintenance lecture records into data/lectures.

usage: publish_two_lectures_2026-12-13.py [--write]

WHAT THIS TOUCHES, AND NOTHING ELSE: the two lecture records are appended to
data/lectures.LECTURES in the encrypted 'l' stream, with grp Adult haematology and
subg Transplant appended at the END of each record's stored key order. The 'l' stream
is re-chunked at 4 MiB of plaintext per part, each part encrypted with its own nonce,
each part named for the sha256 of its own ciphertext. The old 'l' parts are retained on
disk and their rows are replaced in meta.json. Every other meta.json row is asserted
byte-identical, and every other top-level key in the stream is asserted byte-identical
after the edit.

THE PAYLOADS CARRY NO grp, subg OR deck (recorded field exclusion: the store's 377
records carry eleven fields and deck is not one of them). The build supplies grp/subg,
which is why the stored record's sha is predicted here rather than taken from the file:
5695342e... for survivorship, a4f3baad... for maintenance. A different value means the
pair went in somewhere other than the end of the key order.
"""
import base64, gzip, hashlib, json, os, sys, datetime

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
PART = 4194304          # plaintext bytes per part, matching the existing 'l' parts
WRITE = '--write' in sys.argv

ITEMS = [
    dict(key='survivorship',
         path='/downloads/lecture-survivorship-payload-2026-12-13-4a8c7990.json',
         sha='776fc02dacb198d6f5c0e1c587b0bf521a93d3f8025bb60e818ba5726e8bb12c',
         stored='5695342e7ea4ad0ab58e3c673e20aadc056a08cb5ee3812e4aac4f8817ade7ab',
         size=58265),
    dict(key='maintenance',
         path='/downloads/lecture-maintenance-payload-2026-12-13-99958398.json',
         sha='1e9627243ae77f83b5a1c1a3d4c8f7d0c7c9263d5e22fb7e8633e9ca0f73b3f3',
         stored='a4f3baad60c7c5383849df1d108b023aff9db0ea8192a7643af51e8f2b8d1b45',
         size=45769),
]
GRP, SUBG = 'Adult haematology', 'Transplant'
WANT_FIELDS = {'audience', 'check', 'current', 'key', 'objectives', 'props', 'refs', 'sections', 'title'}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def comp(o):
    return sha(json.dumps(o, separators=(',', ':'), ensure_ascii=False).encode('utf-8'))


def main():
    key = base64.b64decode(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    before_rows, before_sz = len(files), sum(f['sz'] for f in files)
    lrows = [f for f in files if f['k'] == 'l']
    if not lrows:
        raise SystemExit('STOP: no l parts in meta.json')
    ct = b''.join(open(os.path.join(ROOT, f['n']), 'rb').read() for f in lrows)
    plain = b''.join(AESGCM(key).decrypt(base64.b64decode(f['iv']),
                                         open(os.path.join(ROOT, f['n']), 'rb').read(), None) for f in lrows)
    data = gzip.decompress(plain)
    obj = json.loads(data)
    if json.dumps(obj, separators=(',', ':'), ensure_ascii=False).encode('utf-8') != data:
        raise SystemExit('STOP: the stream does not re-serialise byte-identically, so an edit could not be attributed')
    L = obj['data/lectures']['LECTURES']
    print('l parts       %d, %d B ciphertext, %d B plaintext' % (len(lrows), len(ct), len(plain)))
    print('lectures      %d records' % len(L))
    print('meta          %d rows, %d B' % (before_rows, before_sz))
    before_keys = {x.get('key') for x in L}
    other_before = {k: comp(v) for k, v in obj.items() if k != 'data/lectures'}

    new = []
    for it in ITEMS:
        raw = open(it['path'], 'rb').read()
        if len(raw) != it['size'] or sha(raw) != it['sha']:
            raise SystemExit('STOP: %s is %d B sha %s, not the row' % (it['key'], len(raw), sha(raw)[:16]))
        rec = json.loads(raw)
        rec = rec[0] if isinstance(rec, list) else rec
        if set(rec) != WANT_FIELDS:
            raise SystemExit('STOP: %s carries %s, not the nine-field shape' % (it['key'], sorted(rec)))
        if rec.get('key') in before_keys:
            raise SystemExit('STOP: %s is already in the store' % rec.get('key'))
        e = dict(rec)
        e['grp'], e['subg'] = GRP, SUBG
        if comp(e) != it['stored']:
            raise SystemExit('STOP: %s stores as %s, the prediction was %s'
                             % (it['key'], comp(e)[:16], it['stored'][:16]))
        print('%-13s %d B sha ok, nine fields, stored sha %s (prediction met), sections %d refs %d'
              % (rec['key'], len(raw), comp(e)[:16], len(rec.get('sections') or []), len(rec.get('refs') or [])))
        new.append(e)

    obj2 = dict(obj)
    obj2['data/lectures'] = dict(obj['data/lectures'])
    obj2['data/lectures']['LECTURES'] = list(L) + new
    data2 = json.dumps(obj2, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    print('stream        %d -> %d B (%+d)' % (len(data), len(data2), len(data2) - len(data)))
    gz = gzip.compress(data2, 9, mtime=0)

    parts, rows = [], []
    for i in range(0, len(gz), PART):
        piece = gz[i:i + PART]
        iv = os.urandom(12)
        c = AESGCM(key).encrypt(iv, piece, None)
        name = sha(c)[:16] + '.bin'
        parts.append((name, c))
        rows.append({'n': name, 'iv': base64.b64encode(iv).decode(), 'k': 'l', 'sz': len(c), 'h': sha(c)})
    print('re-chunked    %d part(s): %s' % (len(parts), ', '.join('%s %d B' % (n, len(c)) for n, c in parts)))

    files2, seen = [], 0
    for f in files:
        if f['k'] == 'l':
            if seen == 0:
                files2.extend(rows)
            seen += 1
        else:
            files2.append(f)
    if seen != len(lrows):
        raise SystemExit('STOP: l row accounting')
    meta2 = {'v': meta['v'], 'files': files2}
    after_sz = sum(f['sz'] for f in files2)
    print('meta          %d -> %d rows, %d -> %d B (%+d)' % (before_rows, len(files2), before_sz, after_sz, after_sz - before_sz))

    kept = [f for f in files2 if f['k'] != 'l']
    if kept != [f for f in files if f['k'] != 'l']:
        raise SystemExit('STOP: a non-l row changed')
    print('assert        every non-l row identical, %d of them' % len(kept))

    if not WRITE:
        print('\ndry run: nothing written')
        return 0

    for name, c in parts:
        open(os.path.join(ROOT, name), 'wb').write(c)
    json.dump(meta2, open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written       %s, meta.json' % ', '.join(n for n, _ in parts))

    # post-write: read the parts back off disk, decrypt, and prove the change
    m3 = json.load(open(os.path.join(ROOT, 'meta.json')))
    l3 = [f for f in m3['files'] if f['k'] == 'l']
    plain3 = b''.join(AESGCM(key).decrypt(base64.b64decode(f['iv']), open(os.path.join(ROOT, f['n']), 'rb').read(), None) for f in l3)
    obj3 = json.loads(gzip.decompress(plain3))
    L3 = obj3['data/lectures']['LECTURES']
    if len(L3) != len(L) + len(new):
        raise SystemExit('STOP: read back %d records, expected %d' % (len(L3), len(L) + len(new)))
    for e in new:
        got = [x for x in L3 if x.get('key') == e['key']]
        if len(got) != 1 or comp(got[0]) != comp(e):
            raise SystemExit('STOP: %s did not read back as written' % e['key'])
    for a, b in zip(L, L3):
        if comp(a) != comp(b):
            raise SystemExit('STOP: an existing record changed: %s' % a.get('key'))
    for k, v in other_before.items():
        if comp(obj3[k]) != v:
            raise SystemExit('STOP: %s changed' % k)
    for name, c in parts:
        blob = open(os.path.join(ROOT, name), 'rb').read()
        if b'"sections"' in blob or b'Adult haematology' in blob:
            raise SystemExit('STOP: %s carries plaintext' % name)
    print('assert        read back %d records; the 377 unchanged; %s added; other keys identical; parts hold no plaintext'
          % (len(L3), ', '.join(e['key'] for e in new)))
    print('label         bump to the next z in the same commit; sw.js BUILD must equal version.json build')
    print('totals        rows %d -> %d, bytes %d -> %d' % (before_rows, len(m3['files']), before_sz, sum(f['sz'] for f in m3['files'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
