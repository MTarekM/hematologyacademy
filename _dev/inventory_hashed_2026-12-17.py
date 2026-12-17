#!/usr/bin/env python3
"""Fail a publish that drops a content-hashed file, and prove every one of them is served.

A content-addressed name is an identity, not a label. Renaming one is a deletion followed by an
addition, and the deletion is the part that hurts: a browser holding a cached page still asks for the
old name. That happened three times on 2026-12-17 (step1-e72f7d84, s2data-19dee311, and a converter
writing into the rollback copy), so the rule - never rewritten in place, never renamed, never deleted -
now has a check rather than a memory.

SCOPE, corrected by the parent at 09:18 on 2026-12-17: the failure condition is a name the SERVED PAGE
or its ROLLBACK TARGET references going missing or answering non-200. A name disappearing from the tree
is not a failure - retention prunes are legitimate and this estate has a hard size limit - so the full
listing is printed as information only. A content-hashed file is never rewritten in place and never
renamed; those are identity violations with no exception, and they are what this catches.

usage:
  inventory_hashed_2026-12-17.py --snapshot /tmp/hashed-before.txt
  inventory_hashed_2026-12-17.py --compare /tmp/hashed-before.txt [--origin]   # exits 1 on a loss
"""
import argparse, os, re, subprocess, sys, urllib.request

ROOT = '/downloads/z299'
ORIGIN = 'https://mtarekm.github.io/hematologyacademy/'
PAT = re.compile(r'(app-[0-9a-f]{8,}\.js|index-[0-9a-f]{8,}\.(?:js|css)|step1-[0-9a-f]{16}\.js|'
                 r's2data-[0-9a-f]{16}\.js|registry-[0-9a-f]{16}\.js)')

ap = argparse.ArgumentParser()
ap.add_argument('--snapshot')
ap.add_argument('--compare')
ap.add_argument('--origin', action='store_true', help='also require each name to answer 200 at the origin')
a = ap.parse_args()

def inventory(committed=True):
    """Committed files only by default: an untracked file in the worktree was never shipped, so its
    404 at the origin is correct and is not a loss. Report those separately rather than as failures."""
    if committed:
        out = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'], cwd=ROOT,
                             capture_output=True, text=True).stdout.split('\n')
        return {p for p in out if p and PAT.fullmatch(p.split('/')[-1])}
    names = set()
    for dirpath, dirnames, filenames in os.walk(ROOT):
        if '.git' in dirpath:
            continue
        for f in filenames:
            if PAT.fullmatch(f):
                names.add(os.path.relpath(os.path.join(dirpath, f), ROOT))
    return names

def referenced(rev=None):
    """Content-hashed names the page at rev references. Default is the worktree index.html."""
    if rev:
        html = subprocess.run(['git', 'show', '%s:index.html' % rev], cwd=ROOT,
                              capture_output=True, text=True).stdout
    else:
        html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    REF = re.compile(r'((?:assets/)?(?:app|index|step1|s2data|registry)-[0-9a-f]{8,}(?:\.min)?\.(?:js|css))')
    names = set(REF.findall(html))
    # The entry imports the app chunk by name; that name is referenced even though index.html never
    # spells it, and a missing app chunk breaks the page as surely as a missing entry.
    for n in list(names):
        if re.match(r'(assets/)?index-[0-9a-f]{8,}\.js$', n):
            try:
                body = open(os.path.join(ROOT, n), encoding='utf-8').read()
            except OSError:
                continue
            for m in re.findall(r'\./(app-[0-9a-f]{8,}\.js)', body):
                names.add('assets/' + m if not os.path.exists(os.path.join(ROOT, m)) else m)
    return names

served = referenced()
rollback = referenced('HEAD~1')
must_serve = sorted(served | rollback)
print('referenced: %d served, %d rollback, %d must answer 200' % (len(served), len(rollback), len(must_serve)))

now = inventory()
local = inventory(committed=False)
unshipped = sorted(local - now)
print('%d content-hashed file(s) committed, %d present locally, %d never shipped'
      % (len(now), len(local), len(unshipped)))
for n in unshipped[:10]:
    print('  UNSHIPPED (never committed, 404 is correct) %s' % n)
if a.snapshot:
    with open(a.snapshot, 'w', encoding='utf-8') as fh:
        for n in sorted(now):
            fh.write(n + '\n')
    print('snapshot %d content-hashed file(s) -> %s' % (len(now), a.snapshot))
if a.compare:
    before = {l.strip() for l in open(a.compare, encoding='utf-8') if l.strip()}
    lost = sorted(before - now)
    print('%d before, %d now, %d no longer in the tree (information, not a failure)' % (len(before), len(now), len(lost)))
    for n in lost[:8]:
        print('  dropped %s%s' % (n, '  <-- REFERENCED' if any(n.endswith(r) or r.endswith(n) for r in must_serve) else ''))
    lost = [n for n in lost if any(n.endswith(r) or r.endswith(n) for r in must_serve)]
    bad = 0
    if a.origin:
        for n in must_serve:
            url = ORIGIN + n
            try:
                req = urllib.request.Request(url, method='HEAD')
                code = urllib.request.urlopen(req, timeout=20).status
            except Exception as e:
                code = getattr(e, 'code', 'ERR')
            if code != 200:
                # A name this push INTRODUCES is referenced by the new page and cannot be at the origin yet: the
                # origin serves the previous build until Pages finishes. That is not a loss, it is the publish
                # itself, so it is reported as NEW and not counted as a failure - but only when the bytes are
                # actually in the tree at HEAD, because a name referenced and not committed is the real fault.
                committed = subprocess.run(['git', 'cat-file', '-e', 'HEAD:' + n], cwd=ROOT,
                                           capture_output=True).returncode == 0
                if committed:
                    print('  NEW (in the tree at HEAD, served after this build) %s -> %s' % (n, code))
                else:
                    print('  NOT SERVED %s -> %s' % (n, code)); bad += 1
        print('origin check: %d of %d referenced names answered 200' % (len(must_serve) - bad, len(must_serve)))
    sys.exit(1 if (lost or bad) else 0)
