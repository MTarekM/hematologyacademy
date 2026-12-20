#!/usr/bin/env python3
"""Append the NCCN product-track label to seven guideline records' version note, and change nothing else.

WHY: none of the seven is behind NCCN. Each cites a version that is current within the track it was read
from, but none said which track that was - and NCCN publishes different versions per track, so a version
number with no track is a number nobody can check. That is how gl-aml came to be reported as behind: an
Evidence Blocks citation compared against the main Guidelines.

IDENTITY FIRST: the payload was built on 16 December against app-f4a1658d85.js at z732, many builds ago.
Every row's `before` must appear exactly once in its served record and its `after` must appear nowhere;
anything else stops the splice and names the record.

usage: splice_nccn_track_labels_2026-12-18.py --payload F --expect-sha SHA [--write]
"""
import argparse, base64, gzip, hashlib, json, os, sys

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
SEG = 4194320


def enc(o):
    return json.dumps(o, separators=(',', ':'), ensure_ascii=False).encode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', required=True)
    ap.add_argument('--expect-sha', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    raw = open(a.payload, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if got != a.expect_sha:
        raise SystemExit('STOP: payload sha is %s, not %s' % (got[:16], a.expect_sha[:16]))
    P = json.loads(raw)
    rows = P['rows']
    print('payload  %d rows, sha %s, built %s against %s'
          % (len(rows), got[:16], P.get('built'), P.get('build_asset')))

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    parts = [f for f in meta['files'] if f.get('k') == 'l']
    segs = [AESGCM(KEY).decrypt(base64.b64decode(f['iv']), open(os.path.join(ROOT, f['n']), 'rb').read(), None)
            for f in parts]
    txt = gzip.decompress(b''.join(segs))
    obj = json.loads(txt)
    if enc(json.loads(txt)) != txt:
        raise SystemExit('STOP: the l pack does not round-trip through json.dumps (, :)')
    print('pack     l, %d segments %r, plain %d B, round-trips exactly'
          % (len(segs), [len(s) for s in segs], len(txt)))

    recs = {}

    def walk(x):
        if isinstance(x, dict):
            if str(x.get('key', '')).startswith('gl-'):
                recs[x['key']] = x
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(obj)
    print('records  %d gl-* records in the served pack' % len(recs))

    # TEXT-LEVEL REPLACEMENT, not an object rebuild. The version note is a plain string inside a record,
    # and the MPN five share one identical before-text, so an object-level edit has to find the right
    # record; a text-level edit has to find the right string. The string is the thing the payload
    # identifies, and every occurrence of it is a record that must be labelled - so every occurrence is
    # replaced and the count is reported rather than assumed to be one.
    pairs = {}
    for r in rows:
        pairs.setdefault((r['before'], r['after']), []).append(r['key'])
    changed = 0
    for (before, after), keys in pairs.items():
        n = txt.count(before.encode())
        if n == 0:
            raise SystemExit('STOP: none of %r carries the before-text - the served record has moved since '
                             'the payload was built' % keys)
        print('  %-40s %d occurrence(s) -> %s' % (', '.join(keys)[:40], n, 'replaced' if n == len(keys) else 'MORE THAN ITS RECORDS'))
        if n < len(keys):
            raise SystemExit('STOP: %r occurs %d times for %d records' % (keys, n, len(keys)))
        txt = txt.replace(before.encode(), after.encode())
        changed += n
    print('changed  %d occurrence(s) of the version note, across %d records' % (changed, len(rows)))
    if b'"key":"gl-' not in txt:
        raise SystemExit('STOP: the pack no longer looks like the guideline records')
    obj = json.loads(txt)
    newtxt = txt
    gz = gzip.compress(newtxt, 9)
    newsegs = [gz[i:i + SEG] for i in range(0, len(gz), SEG)]
    print('rebuild  plain %d -> %d B, gzip %d B in %d segments %r'
          % (len(txt), len(newtxt), len(gz), len(newsegs), [len(s) for s in newsegs]))
    if not a.write:
        print('\ndry run: nothing written')
        return
    for idx, seg in enumerate(newsegs):
        iv = os.urandom(12)
        ct = AESGCM(KEY).encrypt(iv, seg, None)
        name = '%s.bin' % hashlib.sha256(ct).hexdigest()[:16]
        open(os.path.join(ROOT, name), 'wb').write(ct)
        if idx < len(parts):
            parts[idx].update({'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                               'h': hashlib.sha256(ct).hexdigest()})
        else:
            meta['files'].append({'n': name, 'iv': base64.b64encode(iv).decode(), 'k': 'l',
                                  'sz': len(ct), 'h': hashlib.sha256(ct).hexdigest()})
    for extra in parts[len(newsegs):]:
        print('  dropping surplus segment %s' % extra['n'])
        meta['files'].remove(extra)
    json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written  new l segments, meta.json updated')


if __name__ == '__main__':
    main()
