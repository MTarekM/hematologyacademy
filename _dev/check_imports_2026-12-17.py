#!/usr/bin/env python3
"""Every static import in the served entry and the served app chunk must resolve 200 before a push.

This is the 16 December outage: the served app chunk statically imported ./index-wi9VAw-A.js at its first line and
that path 404'd, so every signed-in student got a broken page and nothing signed out showed it.

THE ONE THING THIS MUST GET RIGHT: a specifier is resolved against the URL OF THE FILE THAT IMPORTS IT, never against
the origin root. On 17 December a hand probe stripped the leading './' and fetched from the root, and reported two
404s for files that both serve 200 under assets/ - an instrument that invents an outage is worse than none.

usage: check_imports_2026-12-17.py [--origin URL]   exits 1 on any unresolved import
"""
import argparse, re, sys
import urllib.request
from urllib.parse import urljoin

ORIGIN = 'https://mtarekm.github.io/hematologyacademy/'
SPEC = re.compile(r'''(?:from\s*|import\s*)["'](\.{1,2}/[^"']+)["']''')


def fetch(url, timeout=60):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--origin', default=ORIGIN)
    a = ap.parse_args()
    base = a.origin if a.origin.endswith('/') else a.origin + '/'
    _, idx = fetch(base + 'index.html')
    idx = idx.decode('utf-8', 'replace')
    m = re.search(r'assets/index-[0-9a-f]+\.js', idx)
    if not m:
        print('NO RESULT: index.html names no entry chunk'); return 2
    entry = m.group(0)
    files = [entry]
    _, eb = fetch(urljoin(base, entry))
    apps = sorted({x.decode() for x in re.findall(rb'app-[A-Za-z0-9_-]+\.js', eb)})
    files += ['assets/' + x for x in apps]
    if not apps:
        print('NOTE: the entry names no app chunk; only the entry was checked')
    checked = unresolved = 0
    for f in files:
        url = urljoin(base, f)
        try:
            _, body = fetch(url)
        except Exception as e:
            print('FAIL  %s could not be fetched: %s' % (f, e)); unresolved += 1; continue
        text = body.decode('utf-8', 'replace')
        specs = sorted(set(SPEC.findall(text)))
        print('%s imports %d specifier(s)' % (f, len(specs)))
        for s in specs:
            target = urljoin(url, s)          # RELATIVE TO THE IMPORTING FILE, never the origin root
            checked += 1
            try:
                st, b = fetch(target)
                ok = st == 200 and len(b) > 0
                print('  %-8s %-34s -> %s' % ('ok' if ok else 'FAIL', s, target.replace(base, '')))
                if not ok:
                    unresolved += 1
            except Exception as e:
                print('  %-8s %-34s -> %s (%s)' % ('FAIL', s, target.replace(base, ''), e))
                unresolved += 1
    print()
    print('import resolution: %d file(s) read, %d specifier(s) checked, %d unresolved' % (len(files), checked, unresolved))
    print('VERDICT: %s' % ('PASS - every static import resolves' if not unresolved else 'FAIL'))
    return 0 if not unresolved else 1


if __name__ == '__main__':
    sys.exit(main())
