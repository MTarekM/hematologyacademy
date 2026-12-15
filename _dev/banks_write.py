#!/usr/bin/env python3
"""banks_write: publish the live bank names in one file, derived from the page that loads them.

WHY. On 15 December 2026 the served registry named banks.ug.bank = step1-4bb58e96d534138c.js while
index.html loaded step1-8e9af90fa553711c.js. Nothing reads that field - the app reads only
banks[*].sections - so it named a stale file with total confidence and no consequence, and a lane that
read the registry instead of the page reported a fold that never happened. Twenty-four generations of
the chunk are reachable at the root and seventeen of them carry exactly the same 5,649 item ids, so
"fetch the step1 chunk" is a one-in-twenty-four guess with no way to know it was wrong.

WHAT THIS DOES. Reads index.html, takes every script tag that names a served chunk, classifies it into
a bank, and writes banks.json beside version.json with, for each bank: the file the page loads, its
byte count and its sha256, both read from the bytes on disk rather than declared. A lane then reads the
file that says which chunk is live instead of guessing from a name pattern.

IT REFUSES RATHER THAN GUESSING:
  - a script tag naming a chunk that is not on disk;
  - a content-addressed chunk whose bytes do not hash to its own name (step1-subtopics-* excepted: its
    name comes from the subtopic key set, not from its bytes);
  - two chunks claiming the same bank;
  - an empty bank set.

USAGE
  python3 _dev/banks_write.py --root /downloads/z299 [--build z695] [--dry-run]
EXIT 0 written (or dry-run clean); 2 a refusal; 3 the page could not be read.
"""
import argparse
import hashlib
import json
import os
import re
import sys

# A bank is the chunk the page loads under a given script tag, classified by the name it is served at.
BANKS = [
    ('ug', re.compile(r'^step1-[0-9a-f]+\.js$'), 'USMLE Step 1 items (window.__UGDATA)'),
    ('ug_subtopics', re.compile(r'^step1-subtopics-[0-9a-f]+\.js$'), 'Step 1 subtopic map'),
    ('s2ck', re.compile(r'^s2data-[0-9a-f]+\.js$'), 'USMLE Step 2 CK items (window.__S2DATA)'),
    ('registry', re.compile(r'^registry-[0-9a-f]+\.js$'), 'chapter registry (window.__REGISTRY)'),
]
# The one name that is not the hash of its bytes, stated here so the refusal below can exempt it by name.
NOT_CONTENT_ADDRESSED = re.compile(r'^step1-subtopics-')
SCRIPT = re.compile(r'<script[^>]*\bsrc="([^"]+)"', re.I)
# A DEFERRED CHUNK IS STILL A CHUNK. From z699 the page starts its two USMLE bank scripts from an
# inline loader after the load event rather than from script tags. Reading only script tags made
# banks.json drop ug and s2ck, which is a served file claiming the page loads two banks when it
# loads four. So the inline script bodies are read too: any quoted ./name.js inside a <script> body
# counts exactly as a src would.
INLINE = re.compile(r'<script\b[^>]*>(.*?)</script>', re.S | re.I)
QUOTED = re.compile(r'["\'](\.?/?[A-Za-z0-9._-]+\.js)["\']')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='/downloads/z299')
    ap.add_argument('--build', default=None, help='defaults to the label in index.html')
    ap.add_argument('--out', default=None, help='defaults to <root>/banks.json')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    root = a.root

    html = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
    build = a.build or (re.search(r'ha-build" content="(z\d+)"', html) or [None, None])[1]
    if not build:
        sys.exit('REFUSED: index.html carries no ha-build label and none was given')

    srcs = [s for s in SCRIPT.findall(html)]
    if not srcs:
        sys.exit('REFUSED: index.html names no script at all')

    seen_refs = list(srcs)
    for body in INLINE.findall(html):
        for ref in QUOTED.findall(body):
            if ref not in seen_refs:
                seen_refs.append(ref)
    banks = {}
    for src in seen_refs:
        name = src.lstrip('./')
        for key, pat, why in BANKS:
            if not pat.match(name):
                continue
            if key in banks:
                sys.exit('REFUSED: two scripts claim the bank %s: %s and %s' % (key, banks[key]['file'], name))
            fp = os.path.join(root, name)
            if not os.path.exists(fp):
                sys.exit('REFUSED: index.html loads %s and it is not on disk' % name)
            raw = open(fp, 'rb').read()
            digest = hashlib.sha256(raw).hexdigest()
            if not NOT_CONTENT_ADDRESSED.match(name):
                want = name.rsplit('-', 1)[-1].split('.')[0]
                if not digest.startswith(want):
                    sys.exit('REFUSED: %s does not hash to its own name (sha256 %s)' % (name, digest[:16]))
            banks[key] = {'file': name, 'bytes': len(raw), 'sha256': digest, 'what': why}

    if not banks:
        sys.exit('REFUSED: no script tag in index.html matched a known bank')

    doc = {
        'build': build,
        'derived_from': 'the script tags in index.html; bytes and sha256 read from the served files, not declared',
        'banks': banks,
    }
    out = a.out or os.path.join(root, 'banks.json')
    print('build %s' % build)
    for k, v in sorted(banks.items()):
        print('  %-13s %-34s %10d B  sha %s' % (k, v['file'], v['bytes'], v['sha256'][:16]))
    if a.dry_run:
        print('DRY RUN: nothing written; banks.json would carry %d bank(s)' % len(banks))
        return 0
    open(out, 'w', encoding='utf-8').write(json.dumps(doc, separators=(',', ':')))
    back = json.load(open(out))
    if back != doc:
        sys.exit('REFUSED: banks.json on disk is not the document that was written')
    print('banks.json    %d B, read back from disk' % os.path.getsize(out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
