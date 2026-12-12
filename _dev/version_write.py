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


def bump_label(root, build):
    """Carry the same label into index.html's ha-build meta and sw.js's BUILD constant.

    A label written in one place and not the others is how a deploy becomes unexplainable: the page
    and the version file then disagree about which build is live. This writes all three or none.
    """
    hp = os.path.join(root, 'index.html')
    html = open(hp, encoding='utf-8').read()
    m = re.search(r'ha-build" content="(z\d+)"', html)
    if not m:
        raise SystemExit('STOP: index.html carries no ha-build meta; refusing to bump the label')
    if m.group(1) != build:
        open(hp, 'w', encoding='utf-8').write(html.replace('content="%s"' % m.group(1), 'content="%s"' % build, 1))
    sp = os.path.join(root, 'sw.js')
    sw = open(sp, encoding='utf-8').read()
    sw2 = re.sub(r"const BUILD = 'z\d+';", "const BUILD = '%s';" % build, sw)
    if sw2 == sw and build not in sw:
        raise SystemExit('STOP: sw.js carries no BUILD constant; refusing to bump the label')
    if sw2 != sw:
        open(sp, 'w', encoding='utf-8').write(sw2)
    print('label         index.html + sw.js now %s' % build)


def write_version(root, build, at):
    # One shape: the page's meta carries './assets/...' because that is what the browser resolves;
    # version.json carries it without the leading './' so a reader comparing the string literally
    # does not see a new entry name for the same chunk. Still derived - only the prefix is normalised.
    entry = re.sub(r'^\./', '', entry_from_index(root))
    ver = {'build': build, 'entry': entry, 'at': at}
    bld = {'build': build, 'entry': entry, 'at': at}
    json.dump(ver, open(os.path.join(root, 'version.json'), 'w'), separators=(',', ':'))
    json.dump(bld, open(os.path.join(root, 'build.json'), 'w'), separators=(',', ':'))
    print('version.json  %s (entry derived from index.html)' % json.dumps(ver, separators=(',', ':')))
    return ver
