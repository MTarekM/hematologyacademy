#!/usr/bin/env python3
"""Fail a publish that drops a content-hashed file, and prove every one of them is served.

A content-addressed name is an identity, not a label. Renaming one is a deletion followed by an
addition, and the deletion is the part that hurts: a browser holding a cached page still asks for the
old name. That happened three times on 2026-12-17 (step1-e72f7d84, s2data-19dee311, and a converter
writing into the rollback copy), so the rule - never rewritten in place, never renamed, never deleted -
now has a check rather than a memory.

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
    print('%d before, %d now, %d lost' % (len(before), len(now), len(lost)))
    for n in lost:
        print('  LOST %s' % n)
    bad = 0
    if a.origin:
        for n in sorted(now):
            url = ORIGIN + n
            try:
                req = urllib.request.Request(url, method='HEAD')
                code = urllib.request.urlopen(req, timeout=20).status
            except Exception as e:
                code = getattr(e, 'code', 'ERR')
            if code != 200:
                print('  NOT SERVED %s -> %s' % (n, code)); bad += 1
        print('origin check: %d of %d answered 200' % (len(now) - bad, len(now)))
    sys.exit(1 if (lost or bad) else 0)
