#!/usr/bin/env python3
"""Point the page at a per-build entry name that re-exports the stable one.

WHY: GitHub Pages sends max-age=600 on index-live.js and will not let us send no-cache, so a page that
names a stable entry can be served a ten-minute-old pointer whose chunk has since been pruned. Naming
the entry per build makes the pointer fresh on every publish.

WHY A WRAPPER AND NOT A RENAME: the app chunk statically imports the entry by the STABLE name. If the
page loaded a differently-named copy of the real entry, the module graph would hold two instances of the
bootstrap. So the per-build file is a one-line re-export - `export * from './index-live.js'` - which
gives the page a fresh URL while the real entry stays the single module the chunk imports.

usage: make_entry_pointer.py --build z935 [--root DIR] [--dry-run]
"""
import argparse, os, re, sys

WRAPPER = "export * from './index-live.js';\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--build', required=True)
    ap.add_argument('--root', default='/downloads/z299')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    name = 'assets/index-live-%s.js' % a.build
    html = open(os.path.join(a.root, 'index.html'), encoding='utf-8').read()
    if not os.path.exists(os.path.join(a.root, 'assets', 'index-live.js')):
        print('POINTER FAIL: assets/index-live.js is not in the tree'); return 1
    targets = re.findall(r'"imports"\s*:\s*\{[^}]*\}', html)
    if not targets:
        print('POINTER FAIL: no import map in the page'); return 1
    print('pointer  %s -> ./index-live.js (%d bytes)' % (name, len(WRAPPER)))
    print('page     ha-entry and every import-map target -> ./%s' % name)
    if a.dry_run:
        print('dry run: nothing written'); return 0
    open(os.path.join(a.root, name), 'w', encoding='utf-8').write(WRAPPER)
    html = re.sub(r'(name="ha-entry"\s+content=")\./[^"]+(")', r'\g<1>./%s\g<2>' % name, html, count=1)
    def fix(m):
        block = re.sub(r':\s*"\./[^"]+"', ': "./%s"' % name, m.group(0))
        return block
    html = re.sub(r'"imports"\s*:\s*\{[^}]*\}', fix, html)
    open(os.path.join(a.root, 'index.html'), 'w', encoding='utf-8').write(html)
    print('written  %s and index.html' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
