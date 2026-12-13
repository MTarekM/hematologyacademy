#!/usr/bin/env python3
"""Activate the staged blitz pair: point index.html, version.json and sw.js at the new entry.

Refuses unless the staged entry and chunk are on disk and the entry's own sha names it, so activation
cannot point at bytes that are not there. The import map key stays the first entry service workers
cached (entry-4ce9ba657d8b.js) and only its value follows the current entry, which is how every
activation on this site has worked.

usage: activate_blitz_2026-12-13.py <new entry name> [--write]
"""
import hashlib, json, os, re, sys, datetime

ROOT = '/downloads/z299'
OLD_ENTRY = 'entry-f461ead3c63cb5e5.js'
OLD_CHUNK = 'app-137cece989607205.js'
NEW_CHUNK = 'app-97d478e897ccd0bf.js'
OLD_LABEL = 'z439'
NEW_LABEL = 'z440'
IMPORTMAP_KEY = './assets/entry-4ce9ba657d8b.js'


def main():
    ename = sys.argv[1]
    write = '--write' in sys.argv
    epath = os.path.join(ROOT, 'assets', ename)
    cpath = os.path.join(ROOT, 'assets', NEW_CHUNK)
    for p in (epath, cpath):
        if not os.path.exists(p):
            raise SystemExit('STOP: staged file missing: %s' % p)
    ebytes = open(epath, 'rb').read()
    esha = hashlib.sha256(ebytes).hexdigest()
    if 'entry-%s.js' % esha[:16] != ename:
        raise SystemExit('STOP: the staged entry does not hash to its own name')
    if NEW_CHUNK.encode() not in ebytes or OLD_CHUNK.encode() in ebytes:
        raise SystemExit('STOP: the staged entry does not point at the new chunk alone')
    print('staged     %s sha %s, %d B; chunk %s' % (ename, esha[:16], len(ebytes), NEW_CHUNK))

    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    if idx.count('content="./assets/%s"' % OLD_ENTRY) != 1:
        raise SystemExit('STOP: ha-entry does not name the served entry exactly once')
    if idx.count('"%s":"./assets/%s"' % (IMPORTMAP_KEY, OLD_ENTRY)) != 1:
        raise SystemExit('STOP: the import map does not map the old entry key to the served entry')
    if idx.count('content="%s"' % OLD_LABEL) != 1:
        raise SystemExit('STOP: ha-build is not %s exactly once' % OLD_LABEL)
    idx2 = (idx.replace('content="./assets/%s"' % OLD_ENTRY, 'content="./assets/%s"' % ename)
               .replace('"%s":"./assets/%s"' % (IMPORTMAP_KEY, OLD_ENTRY),
                        '"%s":"./assets/%s"' % (IMPORTMAP_KEY, ename))
               .replace('content="%s"' % OLD_LABEL, 'content="%s"' % NEW_LABEL))
    if idx2.count(ename) != 2 or OLD_ENTRY in idx2:
        raise SystemExit('STOP: index activation did not land cleanly')
    print('index      ha-entry -> %s, import map value -> %s, label %s -> %s'
          % (ename, ename, OLD_LABEL, NEW_LABEL))

    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % OLD_LABEL) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % OLD_LABEL)
    print('sw.js      BUILD %s -> %s' % (OLD_LABEL, NEW_LABEL))

    if not write:
        print('\ndry run: nothing written')
        return 0
    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % OLD_LABEL, "const BUILD = '%s';" % NEW_LABEL))
    json.dump({'build': NEW_LABEL, 'entry': 'assets/%s' % ename, 'at': now},
              open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    b['build'], b['at'] = NEW_LABEL, now
    for p in (NEW_CHUNK, ename):
        if p not in b['emitted']:
            b['emitted'].append(p)
    b['sha256'][NEW_CHUNK] = hashlib.sha256(open(cpath, 'rb').read()).hexdigest()
    b['sha256'][ename] = esha
    for p in (OLD_ENTRY, OLD_CHUNK):
        if p not in b['retainedModules']:
            b['retainedModules'].append(p)
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    index.html, sw.js, version.json, build.json at %s' % now)
    return 0


if __name__ == '__main__':
    sys.exit(main())
