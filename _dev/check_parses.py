#!/usr/bin/env python3
"""check_parses: refuse a publish whose served JavaScript does not parse.

WHY THIS EXISTS, measured 15 December 2026. Build z673 shipped s2data-9d080552498849b8.js,
7,776,416 B, which 200'd, which index.html named, and which ended with two closing brackets.
window.__S2DATA was undefined, so the Step 2 CK bank was dead behind the gate while the page
rendered and every path returned 200. The no-404 check passes on a file like that: it asks
whether a path answers, not whether the bytes are a program. node --check on the exact bytes
takes seconds and would have refused the publish.

USAGE
  python3 _dev/check_parses.py [--root .] [--also path ...]
EXIT
  0 every served .js parses; 1 at least one does not; 3 node is not available.

WHAT IT CHECKS
  every .js named by index.html (script src, import map, and any literal filename), plus
  meta.json's ha-entry when present, plus any --also path.
"""
import argparse, json, os, re, shutil, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument('--root', default='.')
ap.add_argument('--also', nargs='*', default=[])
a = ap.parse_args()
if not shutil.which('node'):
    print('REFUSED: node is not on this box, so nothing can be parsed'); sys.exit(3)
root = a.root
names = set(a.also)
idx = os.path.join(root, 'index.html')
if os.path.exists(idx):
    t = open(idx, encoding='utf-8').read()
    names |= set(re.findall(r'[\w./-]+\.js', t))
mp = os.path.join(root, 'meta.json')
if os.path.exists(mp):
    try:
        m = json.load(open(mp))
        if isinstance(m, dict) and isinstance(m.get('ha-entry'), str):
            names.add(m['ha-entry'])
    except Exception:
        pass
bad, missing, ok = [], [], 0
for n in sorted(names):
    p = os.path.join(root, n.lstrip('/'))
    if not os.path.exists(p):
        missing.append(n); continue
    r = subprocess.run(['node', '--check', p], capture_output=True)
    if r.returncode == 0:
        ok += 1
    else:
        bad.append((n, r.stderr.decode('utf-8', 'replace').strip().splitlines()[:1]))
print('served .js named by index.html: %d | parse ok %d | do not parse %d | not in tree %d'
      % (len(names), ok, len(bad), len(missing)))
for n, err in bad:
    print('  DOES NOT PARSE  %-52s %s' % (n, (err[0] if err else '')[:90]))
for n in missing:
    print('  NOT IN TREE     %s' % n)
print('SCOPE: parse only. A file that parses can still be wrong; this refuses the class of breakage that renders and 200s.')
if bad:
    print('VERDICT: FAIL - %d served script(s) do not parse' % len(bad)); sys.exit(1)
print('VERDICT: PASS - every served .js named by index.html parses')
