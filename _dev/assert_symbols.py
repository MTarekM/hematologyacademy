#!/usr/bin/env python3
"""Assert that an app chunk contains what the build was supposed to put in it.

Every app-chunk build must name the things it was supposed to land and print their
counts, and must fail if any of them is zero. A build that drops a fix then reports
success is the fault this exists to stop.

usage: assert_symbols.py <chunk.js> --spec <spec.json> [--quiet]

spec.json:
  {
    "build": "z408",
    "purpose": "Chimera deck resolver + USMLE/browse windowing",
    "base": "assets/app-da008d52.js",
    "symbols": {"__haDeckOf": 3, "_selKey": 3, "_setPg": 2, "__haWin": 3},
    "forbidden": ["index-f5c71944.js"],
    "import": "./entry.js"
  }

"symbols" values are exact expected occurrence counts; an int means exact, a
{"min": n} object means at least n. "forbidden" strings must not appear at all.
"import" is the entry specifier the chunk must import exactly once.

exit 0 = every assertion held; exit 3 = at least one failed; exit 2 = bad usage.
"""
import hashlib
import json
import os
import sys


def main(argv):
    if len(argv) < 2:
        print('usage: assert_symbols.py <chunk.js> --spec <spec.json> [--quiet]')
        return 2
    chunk = argv[1]
    spec_path = None
    quiet = '--quiet' in argv
    if '--spec' in argv:
        spec_path = argv[argv.index('--spec') + 1]
    if not spec_path or not os.path.exists(chunk):
        print('usage: assert_symbols.py <chunk.js> --spec <spec.json> [--quiet]')
        return 2
    spec = json.load(open(spec_path, encoding='utf-8'))
    text = open(chunk, encoding='utf-8', errors='replace').read()
    raw = open(chunk, 'rb').read()
    sha = hashlib.sha256(raw).hexdigest()

    fails = []
    print('chunk   %s' % chunk)
    print('bytes   %d' % len(raw))
    print('sha256  %s' % sha)
    print('build   %s  (%s)' % (spec.get('build', '?'), spec.get('purpose', '')))
    if spec.get('base'):
        print('base    %s' % spec['base'])

    for name, want in sorted(spec.get('symbols', {}).items()):
        got = text.count(name)
        if isinstance(want, dict):
            ok = got >= int(want.get('min', 1))
            wtext = '>=%d' % int(want.get('min', 1))
        else:
            ok = got == int(want)
            wtext = str(want)
        print('symbol  %-24s want %-6s got %-6d %s' % (name, wtext, got, 'OK' if ok else 'FAIL'))
        if not ok:
            fails.append('%s: want %s, got %d' % (name, wtext, got))

    for bad in spec.get('forbidden', []):
        got = text.count(bad)
        print('banned  %-24s got %-6d %s' % (bad, got, 'OK' if got == 0 else 'FAIL'))
        if got:
            fails.append('forbidden %r appears %d times' % (bad, got))

    want_import = spec.get('import')
    if want_import:
        got = text.count('from"%s"' % want_import)
        print('import  %-24s want 1     got %-6d %s' % (want_import, got, 'OK' if got == 1 else 'FAIL'))
        if got != 1:
            fails.append('import %s appears %d times, want 1' % (want_import, got))

    if fails:
        print('RESULT  FAIL (%d)' % len(fails))
        for f in fails:
            print('  - %s' % f)
        return 3
    print('RESULT  OK - every named thing is present at its expected count')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
