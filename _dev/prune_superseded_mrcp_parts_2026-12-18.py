#!/usr/bin/env python3
"""Remove the superseded c:mrcp-items parts from the served tree, in the same build as the licence strip.

WHY: every pack part this estate has ever served is still in the repository root and still answers 200.
The content key is fetched by the app at open time, so any signed-in student can fetch a superseded part
by name and read the rows the strip just removed from the current one. Leaving them turns a licence fix
into a gesture.

WHAT IT REFUSES: a part that the current meta.json still names (that is the live pack), a part whose
bytes do not hash to the inventory, and a part that is not tracked at HEAD (which would mean the copy
this deletes cannot be restored from git).

WHAT IT DOES NOT DO: it does not touch any other family. The dl: prints are files students may hold
direct links to, and pruning those needs a link check first.

usage: prune_superseded_mrcp_parts_2026-12-18.py --inventory CSV [--write]
"""
import argparse, csv, hashlib, json, os, subprocess, sys

ROOT = '/downloads/z299'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--inventory', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    inv = list(csv.DictReader(open(a.inventory, encoding='utf-8-sig')))
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    live = {f['n'] for f in meta['files'] if f.get('n')}
    tracked = set(subprocess.run(['git', '-C', ROOT, 'ls-tree', '-r', '--name-only', 'HEAD'],
                                 capture_output=True, text=True).stdout.split())
    print('inventory  %d parts' % len(inv))
    bad = []
    total = 0
    for r in inv:
        name = r['part']
        p = os.path.join(ROOT, name)
        if name in live:
            bad.append((name, 'STILL NAMED by meta.json - that is the live pack'))
            continue
        if not os.path.exists(p):
            bad.append((name, 'not on disk'))
            continue
        h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if h != r['sha256']:
            bad.append((name, 'sha256 %s != inventory %s' % (h[:16], r['sha256'][:16])))
            continue
        if name not in tracked:
            bad.append((name, 'not tracked at HEAD - no restorable copy in git'))
            continue
        total += os.path.getsize(p)
    if bad:
        for n, why in bad:
            print('  REFUSED %s: %s' % (n, why))
        raise SystemExit('STOP: %d of %d parts cannot be deleted safely' % (len(bad), len(inv)))
    print('checked    %d parts, all superseded, all hash to the inventory, all tracked at HEAD' % len(inv))
    print('total      %.1f MB' % (total / 1048576))
    print('restore    git show HEAD:<name> > <name> for any one of them, before this commit lands')
    if not a.write:
        print('\ndry run: nothing removed')
        return 0
    names = [r['part'] for r in inv]
    subprocess.run(['git', '-C', ROOT, 'rm', '-q'] + names, check=True)
    print('removed    %d files from the tree (staged for the same commit as the fold)' % len(names))
    json.dump([{'part': r['part'], 'bytes': int(r['bytes']), 'sha256': r['sha256']} for r in inv],
              open('/tmp/mrcp_pruned_parts.json', 'w'), indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
