#!/usr/bin/env python3
"""Stage the composed app chunk (blitz + distractor heading) with a re-cut entry. Unreferenced.

usage: stage_app_2026-12-13.py [--write]

The composed chunk is /tmp/comp2.js: patch_blitz.mjs then patch_distractor_heading.mjs applied to the
served base app-137cece989607205.js, sha 39aed8c152f951c40390069c2c8c89905e2b6c17867d7ec7093f6395956642aa,
9,574,460 B. The entry is the served entry with the chunk filename repointed in all three places it
appears, minted under its own sha. Nothing in index.html changes, so both files are inert until
activation.
"""
import hashlib, os, sys

ROOT = '/downloads/z299'
SERVED_ENTRY = '/tmp/entry.js'      # assets/entry-f461ead3c63cb5e5.js as served
OLD_CHUNK = 'app-137cece989607205.js'
NEW_CHUNK = 'app-39aed8c152f951c4.js'
SRC = '/tmp/comp2.js'
SHA = '39aed8c152f951c40390069c2c8c89905e2b6c17867d7ec7093f6395956642aa'


def main():
    write = '--write' in sys.argv
    chunk = open(SRC, 'rb').read()
    if hashlib.sha256(chunk).hexdigest() != SHA:
        raise SystemExit('STOP: composed chunk does not hash to %s' % SHA[:16])
    if len(chunk) != 9574460:
        raise SystemExit('STOP: composed chunk is %d bytes, expected 9,574,460' % len(chunk))
    entry = open(SERVED_ENTRY, 'rb').read()
    if hashlib.sha256(entry).hexdigest()[:16] != 'f461ead3c63cb5e5':
        raise SystemExit('STOP: the entry on disk is not the served one')
    if entry.count(OLD_CHUNK.encode()) != 3:
        raise SystemExit('STOP: the served entry does not name the base chunk exactly three times')
    new_entry = entry.replace(OLD_CHUNK.encode(), NEW_CHUNK.encode())
    if new_entry.replace(NEW_CHUNK.encode(), OLD_CHUNK.encode()) != entry:
        raise SystemExit('STOP: the re-cut entry differs by more than the chunk filename')
    esha = hashlib.sha256(new_entry).hexdigest()
    ename = 'entry-%s.js' % esha[:16]
    print('chunk  %s %d B sha %s' % (NEW_CHUNK, len(chunk), SHA[:16]))
    print('entry  -> %s %d B sha %s (3 references repointed)' % (ename, len(new_entry), esha[:16]))
    if not write:
        print('dry run: nothing written')
        return 0
    open(os.path.join(ROOT, 'assets', NEW_CHUNK), 'wb').write(chunk)
    open(os.path.join(ROOT, 'assets', ename), 'wb').write(new_entry)
    print('written %s, %s' % (NEW_CHUNK, ename))
    print('STAGE_ENTRY=%s' % ename)
    return 0


if __name__ == '__main__':
    sys.exit(main())
