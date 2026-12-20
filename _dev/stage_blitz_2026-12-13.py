#!/usr/bin/env python3
"""Stage the blitz app chunk: new chunk + a re-cut entry that points at it. Unreferenced.

The app patch is delivered as a complete chunk (app-97d478e897ccd0bf.js), reproduced here by running
the lane's patcher against the served chunk and checking the result hashes to the delivered sha. The
entry is re-cut by replacing the app chunk's filename in the served entry and minting the result under
its own sha, which is how every entry on this site is named. Nothing in index.html changes here, so
the staged pair is unreferenced until activation.

usage: stage_blitz_2026-12-13.py [--write]
"""
import hashlib, os, sys

ROOT = '/downloads/z299'
SERVED_ENTRY = '/tmp/entry.js'            # the served assets/entry-f461ead3c63cb5e5.js, fetched
OLD_CHUNK = 'app-137cece989607205.js'
NEW_CHUNK = 'app-97d478e897ccd0bf.js'
CHUNK_SRC = '/tmp/blitz1.js'              # patcher output from the served chunk
CHUNK_SHA = '97d478e897ccd0bff9b4448843a7197f17c1499325fdb3af42bb6370d53709c2'


def main():
    write = '--write' in sys.argv
    chunk = open(CHUNK_SRC, 'rb').read()
    if hashlib.sha256(chunk).hexdigest() != CHUNK_SHA:
        raise SystemExit('STOP: the patched chunk does not hash to the delivered sha')
    if len(chunk) != 9574449:
        raise SystemExit('STOP: the patched chunk is not 9,574,449 bytes')
    print('chunk      %s, %d B, sha %s' % (NEW_CHUNK, len(chunk), CHUNK_SHA[:16]))

    entry = open(SERVED_ENTRY, 'rb').read()
    served_sha = hashlib.sha256(entry).hexdigest()
    if served_sha != 'f461ead3c63cb5e5b6e5ee7c0b881fdbddc4395f5fecf6663962bce8de73d6cf':
        raise SystemExit('STOP: the entry on disk is not the served one (%s)' % served_sha[:16])
    n = entry.count(OLD_CHUNK.encode())
    if n != 3:
        raise SystemExit('STOP: the served entry names %s %d times, expected 3' % (OLD_CHUNK, n))
    new_entry = entry.replace(OLD_CHUNK.encode(), NEW_CHUNK.encode())
    if new_entry.replace(NEW_CHUNK.encode(), OLD_CHUNK.encode()) != entry:
        raise SystemExit('STOP: the re-cut entry differs by more than the chunk filename')
    if OLD_CHUNK.encode() in new_entry:
        raise SystemExit('STOP: the old chunk name survives in the re-cut entry')
    esha = hashlib.sha256(new_entry).hexdigest()
    ename = 'entry-%s.js' % esha[:16]
    print('entry      %s -> %s (%d -> %d B), 3 chunk references repointed'
          % ('entry-f461ead3c63cb5e5.js', ename, len(entry), len(new_entry)))
    print('           entry sha %s' % esha)

    for p in (os.path.join(ROOT, 'assets', NEW_CHUNK), os.path.join(ROOT, 'assets', ename)):
        print('  %-58s %s' % (p, 'present' if os.path.exists(p) else 'to write'))
    if not write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, 'assets', NEW_CHUNK), 'wb').write(chunk)
    open(os.path.join(ROOT, 'assets', ename), 'wb').write(new_entry)
    print('written    %s, %s' % (NEW_CHUNK, ename))
    print('STAGE_ENTRY=%s' % ename)
    return 0


if __name__ == '__main__':
    sys.exit(main())
