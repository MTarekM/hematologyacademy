#!/usr/bin/env python3
"""Served-source hygiene check, v2: the artefact forms only.

v1 flagged the bare word "provenance", which made it report 12 false positives on the
pack: rows whose source reads "Written in-house for this bank: no page we hold states
this point, so the provenance is ours and no page is cited." That sentence is honest and
is what a student should be told when no page can be cited. Editing it to satisfy a
substring rule would delete the truth to make a check go green.

v2 flags the artefact forms instead: a filesystem path, a sha256, or a provenance or
store-reference label with its colon, which is how those labels appear in a build
artefact. A sentence may still use the words.

Usage:  python3 s2ck-source-hygiene-check-v2.py <chunk.js>
Exit 0 when clean, 1 when any row carries an artefact (so it can gate a fold).
"""
import json
import re
import sys

FORBIDDEN = ('/downloads', 'sha256', 'provenance:', 'Store reference:', 'C:\\\\', '/tmp/')
URL = re.compile(r'https?://')
PAGE = re.compile(r'\bpp?\.?\s?\d{2,4}\b')


def load(path):
    raw = open(path).read()
    return json.loads(raw[raw.index('['):raw.rindex(']') + 1])


def main():
    items = load(sys.argv[1])
    offenders = []
    uncited = []
    for x in items:
        s = str(x.get('source') or '')
        hit = [t for t in FORBIDDEN if t in s]
        if hit:
            offenders.append((x['id'], hit, s[:160]))
        elif not (URL.search(s) or PAGE.search(s)):
            uncited.append((x['id'], s[:160]))
    print(f'population: {len(items)} items, chunk {sys.argv[1]}')
    print(f'  build artefact in source: {len(offenders)}')
    print(f'  no URL and no page number: {len(uncited)}')
    for i, hit, s in offenders[:20]:
        print(f'    {i}: carries {hit} | {s}')
    for i, s in uncited[:20]:
        print(f'    {i}: uncited | {s}')
    return 1 if offenders else 0


if __name__ == '__main__':
    sys.exit(main())
