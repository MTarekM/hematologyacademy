#!/usr/bin/env python3
"""The three checks a publish must pass, run as a git pre-push hook.

1. Preload byte check (_dev/check_preloads.py --local-page): the page this push is about to publish,
   read from the tree - every file its own version.json, entry and index.html name must be in the
   tree at its committed size - and then the page already served, every file it names fetched and
   compared. The local half is the one that can refuse a broken publish; the origin half can only
   ever describe the build that is already live.
2. Registry describes its chunk (_dev/check_registry.py): the registry index.html names must declare the
   item count and chapter counts of the step1 chunk index.html names. The registry is a second artefact
   carrying those numbers baked in, and at z913 it was 57 rows behind the chunk it shipped beside.
3. Import resolution (_dev/check_imports_2026-12-17.py): every static import in the served entry and app chunk
   resolves 200, each specifier resolved against the URL of the file that imports it.
4. Referenced-name inventory (_dev/inventory_hashed_2026-12-17.py): no content-hashed name the served page or its
   rollback target references has gone missing or non-200. A name disappearing from the tree is information; only a
   referenced one is a failure.

WHAT THIS IS NOT: it is a hook, not a gate. It bites on a publish made from this worktree, which is the case that
actually happened on 14 December; a push from another clone skips it. Making it bind every publish needs a token
that can write a workflow, which is the owner's decision and not this lane's.

Install once per clone:  cp _dev/pre_push_checks.py .git/hooks/pre-push && chmod +x .git/hooks/pre-push
In /downloads/z299 core.hooksPath points at that hooks directory, so a plain `git push` from the
worktree runs it; another clone still skips it until installed there.
Exit 1 blocks the push. Every check prints its own population and verdict.
"""
import os, subprocess, sys

ROOT = '/downloads/z299'
CHECKS = [
    ('preload byte check', ['python3', '_dev/check_preloads.py', '--local-page']),
    ('registry describes its chunk', ['python3', '_dev/check_registry.py']),
    ('import resolution', ['python3', '_dev/check_imports_2026-12-17.py']),
    # The origin-reading import check can only see an origin that is not yet broken: on 18 December it
    # refused the push AFTER the one that shipped two dangling static imports. This one reads the tree.
    ('local import resolution', ['python3', '_dev/check_local_imports.py']),
    ('referenced-name inventory', ['python3', '_dev/inventory_hashed_2026-12-17.py', '--compare',
                                   '/tmp/hashed-before-push.txt', '--origin']),
    # The downloads invariant, including the dl: hash state. A dl: record names either the full sha256 of
    # its part or a 20-hex prefix; the check reports those two states separately rather than comparing a
    # 64-character digest to a 20-character prefix, which reads every short hash as a mismatch.
    ('downloads invariant and dl: hashes', ['python3', '_dev/assert_downloads.py', '--dl-hashes', '10']),
    # The answer-index invariant. Until z916, 238 MRCP rows carried the answer as a string '0'..'4' and
    # the view model defaulted a bad value to option A; since z919 the view model refuses instead, so a
    # bad value disappears from the list and a count taken before the drop overstates what can be drawn.
    # The population is empty today and this is what keeps that a fact rather than a coincidence.
    ('answer index invariant', ['python3', '_dev/check_answer_indices.py']),
    # Two numbers that describe the page and both drifted at z924: the loader comment's byte figure
    # (3,383 B over) and meta.json's build (one behind). Neither is kept by hand any more.
    ('page comment figure', ['python3', '_dev/check_page_comment.py']),
    ('meta build matches the page', ['python3', '_dev/check_meta_build.py']),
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
            # Both ends: the failing line is often at the top (a named file that is missing), and a
            # tail-only excerpt hid exactly that on the first refusal, 17 December.
            print('--- first lines ---')
            print(r.stdout[:1600])
            print('--- last lines ---')
            print(r.stdout[-1200:])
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
