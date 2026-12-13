#!/usr/bin/env python3
"""Containment for a code chunk: undo the patcher's edits and require the served sha back.

Forward containment (base + edits = candidate) proves the recipe reproduces the file. This is the
other direction: candidate - edits = base, which proves nothing ELSE changed. Both are needed,
because a patcher can reproduce a file that also carries an unrelated edit.

Reads the three edit pairs out of the patcher itself rather than restating them, so the check
cannot drift from the recipe.
"""
import hashlib, re, sys


def edits_from_patcher(path):
    src = open(path, encoding='utf-8').read()
    pairs = []
    # add("name", 'from', 'to') - the patcher's own two-argument literals
    for m in re.finditer(r"add\(\s*\"([^\"]+)\"\s*,\s*'((?:[^'\\]|\\.)*)'\s*,\s*'((?:[^'\\]|\\.)*)'\s*\)", src):
        pairs.append((m.group(1), m.group(2), m.group(3)))
    return pairs


def main():
    patcher, candidate, base, want_base_sha = sys.argv[1:5]
    pairs = edits_from_patcher(patcher)
    print('edits read from the patcher: %d' % len(pairs))
    text = open(candidate, encoding='utf-8').read()
    for name, frm, to in pairs:
        hits = text.count(to)
        if hits != 1:
            raise SystemExit('STOP: the patcher\'s after-text for %r appears %d times, need 1' % (name, hits))
        text = text.replace(to, frm)
        print('  undone %-14s %d -> %d chars' % (name, len(to), len(frm)))
    h = hashlib.sha256(text.encode()).hexdigest()
    print('candidate minus the edits: sha %s' % h)
    print('served base sha          : %s' % want_base_sha)
    if h != want_base_sha:
        raise SystemExit('STOP: undoing the edits does not reproduce the served base; something else moved')
    print('CONTAINMENT: undoing every edit reproduces the served base byte for byte')


if __name__ == '__main__':
    sys.exit(main())
