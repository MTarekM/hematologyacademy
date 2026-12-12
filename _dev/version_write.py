#!/usr/bin/env python3
"""Write version.json and build.json with the entry DERIVED from index.html.

The entry key has to survive every publish. It is not carried by hand and not
patched afterwards: it is read from the served index.html meta tag that the
browser itself obeys, so the two can never disagree. If the meta is missing the
write refuses rather than publishing a version file that cannot name its entry.
"""
import json
import os
import re

META = re.compile(r'<meta\s+name="ha-entry"\s+content="([^"]+)"')


def entry_from_index(root):
    html = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
    m = META.search(html)
    if not m:
        raise SystemExit('STOP: index.html carries no ha-entry meta; refusing to write version.json without an entry')
    return m.group(1)


def next_build(root):
    cur = json.load(open(os.path.join(root, 'version.json')))['build']
    m = re.match(r'^z(\d+)$', str(cur))
    if not m:
        raise SystemExit('STOP: the current build label %r is not of the form zNNN' % (cur,))
    return 'z%d' % (int(m.group(1)) + 1)


def write_version(root, build, at):
    entry = entry_from_index(root)
    ver = {'build': build, 'entry': entry, 'at': at}
    bld = {'build': build, 'entry': entry, 'at': at}
    json.dump(ver, open(os.path.join(root, 'version.json'), 'w'), separators=(',', ':'))
    json.dump(bld, open(os.path.join(root, 'build.json'), 'w'), separators=(',', ':'))
    print('version.json  %s (entry derived from index.html)' % json.dumps(ver, separators=(',', ':')))
    return ver
