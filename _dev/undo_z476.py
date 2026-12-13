#!/usr/bin/env python3
"""Containment for z476 by undoing its two insertions without the report JSON.

The patcher builds the map's content from an input file that was not delivered, so the forward
direction cannot be reproduced here. The reverse direction still can: remove the inserted map (the
span between its var and the function it was inserted before) and the inserted ternary, and the
result must hash to the served base. That proves nothing else moved, and it is stated in the report
that the map's TEXT is unverified because its source file is missing.
"""
import hashlib, sys

BASE_SHA = 'cea1ec7fdd698f66d6f56e5c950e6cdd51cb5ec930b4f971ad050ad771e9a691'
MAP_HEAD = 'var haMorphReports='
FUNC_HEAD = 'function _e({q:t,fresh:a}){'
TRI_TO = 'haMorphReports[d]?(0,e.jsx)("div",{className:"qb-report",children:haMorphReports[d]}):null,'
TRI_FROM = ''


def main():
    cand = open(sys.argv[1], encoding='utf-8').read()
    i = cand.find(MAP_HEAD)
    j = cand.find(FUNC_HEAD)
    if i < 0 or j < 0 or j < i:
        raise SystemExit('STOP: the map insertion is not where the patcher put it')
    span = cand[i:j]
    print('map insertion: %d chars, ends with %r' % (len(span), span[-12:]))
    print('map content: %d chars of report text' % (len(span) - len(MAP_HEAD)))
    out = cand[:i] + cand[j:]
    n = out.count(TRI_TO)
    if n != 1:
        raise SystemExit('STOP: the ternary appears %d times, need 1' % n)
    out = out.replace(TRI_TO, TRI_FROM)
    print('ternary removed')
    h = hashlib.sha256(out.encode()).hexdigest()
    print('candidate minus both insertions: sha %s' % h)
    print('served base                     : sha %s' % BASE_SHA)
    if h != BASE_SHA:
        raise SystemExit('STOP: undoing the two insertions does not reproduce the served base')
    print('CONTAINMENT: exactly two insertions and nothing else')
    # what the ternary depends on
    print('\nthe ternary keys on the variable d, which the renderer must define; occurrences of '
          '"qb-report" in the candidate: %d' % cand.count('qb-report'))


if __name__ == '__main__':
    sys.exit(main())
