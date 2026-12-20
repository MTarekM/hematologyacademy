#!/usr/bin/env python3
"""Activate a staged app entry: point index.html, version.json and sw.js at it.

usage: activate_app_2026-12-13.py <new entry name> <old label> <new label> [--write]

Refuses unless the staged entry and the chunk it names are on disk, the entry hashes to its own name,
and index.html's ha-entry, import map value and ha-build each appear exactly once. The import map key
stays the first entry service workers cached; only its value follows the current entry.
"""
import hashlib, json, os, re, sys, datetime

ROOT = '/downloads/z299'
IMPORTMAP_KEY = './assets/entry-4ce9ba657d8b.js'


def main():
    ename, old_label, new_label = sys.argv[1], sys.argv[2], sys.argv[3]
    write = '--write' in sys.argv
    epath = os.path.join(ROOT, 'assets', ename)
    if not os.path.exists(epath):
        raise SystemExit('STOP: staged entry missing: %s' % epath)
    ebytes = open(epath, 'rb').read()
    esha = hashlib.sha256(ebytes).hexdigest()
    if 'entry-%s.js' % esha[:16] != ename:
        raise SystemExit('STOP: the staged entry does not hash to its own name')
    chunk = re.search(rb'\./(app-[0-9a-f]+\.js)', ebytes)
    if not chunk:
        raise SystemExit('STOP: the staged entry names no app chunk')
    cname = chunk.group(1).decode()
    cpath = os.path.join(ROOT, 'assets', cname)
    if not os.path.exists(cpath):
        raise SystemExit('STOP: the chunk the entry names is not on disk: %s' % cname)
    print('staged     %s sha %s, %d B -> %s (%d B)'
          % (ename, esha[:16], len(ebytes), cname, os.path.getsize(cpath)))

    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    cur = re.search(r'content="\./assets/(entry-[a-f0-9]+\.js)"', idx)
    if not cur:
        raise SystemExit('STOP: index.html has no ha-entry')
    old_entry = cur.group(1)
    if idx.count('content="./assets/%s"' % old_entry) != 1:
        raise SystemExit('STOP: ha-entry is not exactly once')
    if idx.count('"%s":"./assets/%s"' % (IMPORTMAP_KEY, old_entry)) != 1:
        raise SystemExit('STOP: the import map does not map the key to the current entry')
    if idx.count('content="%s"' % old_label) != 1:
        raise SystemExit('STOP: ha-build is not %s exactly once' % old_label)
    idx2 = (idx.replace('content="./assets/%s"' % old_entry, 'content="./assets/%s"' % ename)
               .replace('"%s":"./assets/%s"' % (IMPORTMAP_KEY, old_entry),
                        '"%s":"./assets/%s"' % (IMPORTMAP_KEY, ename))
               .replace('content="%s"' % old_label, 'content="%s"' % new_label))
    if idx2.count(ename) != 2 or old_entry in idx2:
        raise SystemExit('STOP: index activation did not land cleanly')
    print('index      %s -> %s (ha-entry and import map value), label %s -> %s'
          % (old_entry, ename, old_label, new_label))

    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    if not write:
        print('\ndry run: nothing written')
        return 0

    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % old_label, "const BUILD = '%s';" % new_label))
    json.dump({'build': new_label, 'entry': 'assets/%s' % ename, 'at': now},
              open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    b['build'], b['at'] = new_label, now
    if 'entry' in b:
        b['entry'] = 'assets/%s' % ename
    # the emitted / sha256 / retainedModules bookkeeping is only written when the file carries
    # those keys. The live build.json holds build, entry and at; assuming the older, richer schema
    # is what made this step fail after index.html, sw.js and version.json had already landed.
    if 'emitted' in b:
        for p in (cname, ename):
            if p not in b['emitted']:
                b['emitted'].append(p)
    if 'sha256' in b:
        b['sha256'][cname] = hashlib.sha256(open(cpath, 'rb').read()).hexdigest()
        b['sha256'][ename] = esha
    if 'retainedModules' in b and old_entry not in b['retainedModules']:
        b['retainedModules'].append(old_entry)
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    index.html, sw.js, version.json, build.json at %s' % now)
    return 0


if __name__ == '__main__':
    sys.exit(main())
