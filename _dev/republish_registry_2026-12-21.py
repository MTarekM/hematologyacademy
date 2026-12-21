#!/usr/bin/env python3
"""Republish the chapter registry: a new hashed file naming the chunk the page serves.

What this fixes: the served registry named step1-3d7838090e74991e.js in banks.ug.bank and in
built_against.chunk, with its sha256, bytes and row count - a second, fetchable file that points at
the plaintext bank the page stopped serving at z1017. Regenerating it is the first half of that
delete: the pointer goes before the target does.

The registry is not edited. It is rebuilt from the rows of the chunk index.html names, by
_dev/registry_rebuild.py, which is the script that recomputes the per-chapter counts rather than
carrying them by hand. The rebuild changes exactly what a real derivation changes: the bank name,
built_against, the totals, and the count of the chapter the 59 folded rows belong to. No chapter
name is added or removed, and no number a student reads moves: the app reads sections[].modules[].ch
to know which chapters exist, and computes every count it shows from the pool, not from here.

usage: republish_registry_2026-12-21.py [--write]
"""
import datetime, hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, '_dev'))
from version_write import bump_label, next_build, write_version

REG = re.compile(r'<script defer src="\./(registry-[0-9a-f]{16}\.js)"></script>')


def main():
    write = '--write' in sys.argv
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = REG.findall(html)
    if len(names) != 1:
        raise SystemExit('STOP: index.html names %d registry files; exactly one is expected' % len(names))
    name = names[0]
    path = os.path.join(ROOT, name)
    if not os.path.exists(path):
        raise SystemExit('STOP: index.html names %s but the tree does not have it' % name)
    sha = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    if sha[:16] != name.split('-', 1)[1].replace('.js', ''):
        raise SystemExit('STOP: %s hashes to %s - the name must be its own hash' % (name, sha[:16]))
    body = open(path, encoding='utf-8').read()
    obj = json.loads(body.split('=', 1)[1].rstrip().rstrip(';'))
    page = re.search(r'var files = \[(.*?)\]', html).group(1)
    step1 = re.search(r'"\./(step1-[0-9a-f]+\.js)"', page).group(1)
    if obj['banks']['ug']['bank'] != step1:
        raise SystemExit('STOP: registry names %s, the page serves %s' % (obj['banks']['ug']['bank'], step1))
    if obj['built_against']['chunk'] != step1:
        raise SystemExit('STOP: built_against names %s, the page serves %s' % (obj['built_against']['chunk'], step1))
    print('registry      %s %d B, sha %s' % (name, os.path.getsize(path), sha[:16]))
    print('names         %s (page serves it), built_against agrees' % step1)
    print('items         %d, sections total %d, chapters %d'
          % (obj['items'], obj['banks']['ug']['sections'][0]['total'],
             len(obj['banks']['ug']['sections'][0]['modules'])))
    if not write:
        print('check only; nothing written')
        return 0
    nxt = next_build(ROOT)
    at = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    bump_label(ROOT, nxt)
    write_version(ROOT, nxt, at)
    print('stamped       %s at %s' % (nxt, at))
    return 0


if __name__ == '__main__':
    sys.exit(main())
