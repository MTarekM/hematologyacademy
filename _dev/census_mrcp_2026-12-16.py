#!/usr/bin/env python3
"""census_mrcp: the served-vs-branch duplicate census for the MRCP banks, with the empty-row guard.

WHY THE GUARD EXISTS, measured 2026-12-16. A first pass reported a group of 180 identical MRCP1-STAT rows.
They came from a MANIFEST file whose 169 entries carry an id and nothing else - stem None, options null - so
every entry hashed identically because every entry was empty. A manifest counted as rows is a count without a
population, and it would have sent someone to repair a bank that was clean. So a row whose content fields are
all null or empty is SKIPPED, and the number skipped is printed beside every verdict.

usage: census_mrcp_2026-12-16.py [--served] [--branch GLOB]
"""
import argparse, base64, collections, glob, gzip, hashlib, json, os, re, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CONTENT = ('stem', 'ask', 'options', 'answer', 'explanation', 'topic', 'source', 'system', 'part')


def sig(r):
    return hashlib.sha256(json.dumps({k: r.get(k) for k in CONTENT}, sort_keys=True,
                                     separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def norm(s):
    return re.sub(r'\W+', ' ', str(s or '').lower()).strip()


def empty_row(r):
    # A ROW IS A QUESTION. Measured 2026-12-16: a manifest file's entries carry id, system and style and
    # nothing else, so an all-fields-empty test passes them and 180 of them hash identically - a false alarm
    # that would have sent someone to repair a clean bank. The test is therefore positive: no non-empty stem,
    # or no non-empty options list, means this is not a question and it is skipped and counted.
    # Measured with the positive test: 184 skipped and counted on the branch, 0 on served. The lesson is that
    # the test had to be positive - is this a question - rather than negative, is this row empty. This is the
    # third time today a check was right about the wrong property, and the first time the fix was to invert
    # the test rather than to widen it.
    # Same lesson, one layer down, same day: a bracket scan over a minified bundle that walked raw characters
    # stopped at a ']' inside a caption string, reporting 3,544 image entries and '2,835 rows never render'.
    # A string-aware scan gave 6,817 entries and 0 rows dropped. The count was right about the wrong object.
    return not str(r.get('stem') or '').strip() or not (isinstance(r.get('options'), list) and r['options'])


def groups(rows):
    bysig, bystem, skipped = collections.defaultdict(set), collections.defaultdict(set), 0
    for r in rows:
        if empty_row(r):
            skipped += 1
            continue
        rid = str(r.get('id'))
        bysig[sig(r)].add(rid)
        if norm(r.get('stem')):
            bystem[norm(r.get('stem'))].add(rid)
    return ({k: sorted(v) for k, v in bysig.items() if len(v) > 1},
            {k: sorted(v) for k, v in bystem.items() if len(v) > 1}, skipped)


def served_rows():
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    key = base64.b64decode(open(KEYFILE).read().strip())
    part = [f for f in meta['files'] if f['k'] == 'c:mrcp-items'][0]
    ct = open(os.path.join(ROOT, part['n']), 'rb').read()
    return json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(part['iv']), ct, None)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--served', action='store_true')
    ap.add_argument('--branch', default='/downloads/*mrcp*.json')
    a = ap.parse_args()
    if a.served:
        rows = served_rows()
        ds, dt, skipped = groups(rows)
        print('SERVED c:mrcp-items rows %d | content-hash groups %d | stem groups %d | empty rows skipped %d'
              % (len(rows), len(ds), len(dt), skipped))
        for k, v in list(ds.items())[:10]:
            print('   same content: %s' % v)
        for k, v in list(dt.items())[:10]:
            print('   same stem: %s' % v)
        return 0 if not ds and not dt else 1
    rows, files = [], 0
    for f in sorted(glob.glob(a.branch)):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        items = d if isinstance(d, list) else (d.get('items') or d.get('rows') or [])
        if not isinstance(items, list):
            continue
        got = [r for r in items if isinstance(r, dict) and str(r.get('id', '')).startswith('MRCP')]
        if got:
            files += 1
            rows += got
    ds, dt, skipped = groups(rows)
    print('BRANCH %s: %d files, %d rows | content-hash groups %d | stem groups %d | empty rows skipped %d'
          % (a.branch, files, len(rows), len(ds), len(dt), skipped))
    for k, v in ds.items():
        print('   same content: %s' % v)
    for k, v in dt.items():
        print('   same stem: %s' % v)
    return 0


if __name__ == '__main__':
    sys.exit(main())
