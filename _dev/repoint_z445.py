#!/usr/bin/env python3
"""Repoint the site from the composed app chunk back to the z445 build.

usage: repoint_z445.py [--write]

index.html ha-entry and the import map value back to entry-f461ead3c63cb5e5.js, label back to z445,
sw.js BUILD z445, version.json z445 with that entry. app-137cece989607205.js is still served, so the
repoint needs no asset upload and no stage. Forward commit only.
"""
import json, os, re, sys, datetime

ROOT = '/downloads/z299'
CUR_ENTRY = 'entry-7934344bb94538c8.js'
OLD_ENTRY = 'entry-f461ead3c63cb5e5.js'
CUR_LABEL = 'z446'
OLD_LABEL = 'z445'
KEY = './assets/entry-4ce9ba657d8b.js'


def main():
    write = '--write' in sys.argv
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    if idx.count('content="./assets/%s"' % CUR_ENTRY) != 1:
        raise SystemExit('STOP: ha-entry is not %s; the site may already be repointed' % CUR_ENTRY)
    if idx.count('"%s":"./assets/%s"' % (KEY, CUR_ENTRY)) != 1:
        raise SystemExit('STOP: the import map does not map the key to %s' % CUR_ENTRY)
    if idx.count('content="%s"' % CUR_LABEL) != 1:
        raise SystemExit('STOP: ha-build is not %s exactly once' % CUR_LABEL)
    idx2 = (idx.replace('content="./assets/%s"' % CUR_ENTRY, 'content="./assets/%s"' % OLD_ENTRY)
               .replace('"%s":"./assets/%s"' % (KEY, CUR_ENTRY), '"%s":"./assets/%s"' % (KEY, OLD_ENTRY))
               .replace('content="%s"' % CUR_LABEL, 'content="%s"' % OLD_LABEL))
    if CUR_ENTRY in idx2 or idx2.count(OLD_ENTRY) != 2:
        raise SystemExit('STOP: repoint did not land cleanly')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % CUR_LABEL) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % CUR_LABEL)
    print('repoint    %s -> %s, label %s -> %s' % (CUR_ENTRY, OLD_ENTRY, CUR_LABEL, OLD_LABEL))
    if not write:
        print('dry run: nothing written')
        return 0
    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % CUR_LABEL, "const BUILD = '%s';" % OLD_LABEL))
    json.dump({'build': OLD_LABEL, 'entry': 'assets/%s' % OLD_ENTRY, 'at': now},
              open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    b['build'], b['at'] = OLD_LABEL, now
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    index.html, sw.js, version.json, build.json at %s' % now)
    return 0


if __name__ == '__main__':
    sys.exit(main())
