#!/usr/bin/env python3
"""The three checks a publish must pass, run as a git pre-push hook.

1. Preload byte check (_dev/check_preloads.py): every file the entry preloads answers 200 at its committed size.
2. Import resolution (_dev/check_imports_2026-12-17.py): every static import in the served entry and app chunk
   resolves 200, each specifier resolved against the URL of the file that imports it.
3. Referenced-name inventory (_dev/inventory_hashed_2026-12-17.py): no content-hashed name the served page or its
   rollback target references has gone missing or non-200. A name disappearing from the tree is information; only a
   referenced one is a failure.

WHAT THIS IS NOT: it is a hook, not a gate. It bites on a publish made from this worktree, which is the case that
actually happened on 14 December; a push from another clone skips it. Making it bind every publish needs a token
that can write a workflow, which is the owner's decision and not this lane's.

Install once per clone:  cp _dev/pre_push_checks.py .git/hooks/pre-push && chmod +x .git/hooks/pre-push
Exit 1 blocks the push. Every check prints its own population and verdict.
"""
import os, subprocess, sys

ROOT = '/downloads/z299'
CHECKS = [
    ('preload byte check', ['python3', '_dev/check_preloads.py']),
    ('import resolution', ['python3', '_dev/check_imports_2026-12-17.py']),
    ('referenced-name inventory', ['python3', '_dev/inventory_hashed_2026-12-17.py', '--compare',
                                   '/tmp/hashed-before-push.txt', '--origin']),
    # The downloads invariant, including the dl: hash state. A dl: record names either the full sha256 of
    # its part or a 20-hex prefix; the check reports those two states separately rather than comparing a
    # 64-character digest to a 20-character prefix, which reads every short hash as a mismatch.
    ('downloads invariant and dl: hashes', ['python3', '_dev/assert_downloads.py', '--dl-hashes', '10']),
]


def snapshot():
    subprocess.run(['python3', '_dev/inventory_hashed_2026-12-17.py', '--snapshot', '/tmp/hashed-before-push.txt'],
                   cwd=ROOT, capture_output=True)


def main():
    os.chdir(ROOT)
    snapshot()
    failed = []
    for name, cmd in CHECKS:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        tail = [l for l in r.stdout.splitlines() if l.strip()][-1:] or ['']
        print('%-28s exit %d | %s' % (name, r.returncode, tail[0][:120]))
        if r.returncode != 0:
            failed.append(name)
            print(r.stdout[-1500:])
            print(r.stderr[-500:])
    print()
    if failed:
        print('PRE-PUSH REFUSED: %s' % ', '.join(failed))
        print('A publish that fails a check is not made by hand; fix it or say why in the commit and push with --no-verify.')
        return 1
    print('PRE-PUSH PASS: preloads, imports, referenced names and the downloads invariant all clean')
    return 0


if __name__ == '__main__':
    sys.exit(main())
