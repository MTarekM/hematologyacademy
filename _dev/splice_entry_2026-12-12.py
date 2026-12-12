#!/usr/bin/env python3
"""Entry-chunk splice: derive the seven edits by diffing the served base against the delivered
attachment, then apply the same seven to the CURRENT served entry and mint it.

Two independent applications must agree: my derivation applied to the base has to land on the
attachment's sha, and only then are the same seven windows applied to the entry that is live now.

usage: splice_entry_2026-12-12.py [--write]
"""
import difflib, hashlib, re, sys, datetime, os
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build

ROOT = '/downloads/z299'
BASE = os.path.join(ROOT, 'assets', 'index-189d9a7a.js')
ATT = '/downloads/entry-spliced-d631ba09.js'
WRITE = '--write' in sys.argv


def main():
    base = open(BASE, encoding='utf-8').read()
    att = open(ATT, encoding='utf-8').read()
    print('base   %d B sha %s' % (len(base.encode()), hashlib.sha256(base.encode()).hexdigest()))
    print('attach %d B sha %s' % (len(att.encode()), hashlib.sha256(att.encode()).hexdigest()))
    sm = difflib.SequenceMatcher(None, base, att, autojunk=False)
    raw = [(t, i1, i2, j1, j2) for t, i1, i2, j1, j2 in sm.get_opcodes() if t != 'equal']
    groups = []
    for g in raw:
        if groups and g[1] - groups[-1][2] < 60:
            groups[-1] = (groups[-1][0], groups[-1][1], g[2], groups[-1][3], g[4])
        else:
            groups.append((g[0], g[1], g[2], g[3], g[4]))
    C = 60
    pairs = [(i1, base[max(0, i1 - C):min(len(base), i2 + C)], att[max(0, j1 - C):min(len(att), j2 + C)])
             for t, i1, i2, j1, j2 in groups]
    print('edits  %d windows' % len(pairs))
    out = base
    for i1, o, n in sorted(pairs, key=lambda p: -p[0]):
        if out.count(o) != 1:
            raise SystemExit('STOP: a window is not unique in the base (%d)' % i1)
        out = out.replace(o, n, 1)
    print('derive applying my seven to the base == attachment: %s' % (out == att))
    if out != att:
        raise SystemExit('STOP: my application does not land on the delivered file')

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    cur = re.search(r'ha-entry" content="\./assets/(index-[0-9a-f]+\.js)"', html).group(1)
    E = open(os.path.join(ROOT, 'assets', cur), encoding='utf-8').read()
    print('served entry %s, %d B sha %s' % (cur, len(E.encode()), hashlib.sha256(E.encode()).hexdigest()[:16]))
    new = E
    for i1, o, n in sorted(pairs, key=lambda p: -p[0]):
        if new.count(o) != 1:
            raise SystemExit('STOP: a window is not unique in the live entry (%d)' % i1)
        new = new.replace(o, n, 1)
    back = new
    for i1, o, n in sorted(pairs, key=lambda p: -p[0]):
        j = back.index(n)
        back = back[:j] + o + back[j + len(n):]
    print('undo seven -> identical to the served entry: %s' % (back == E))
    if back != E:
        raise SystemExit('STOP: not contained')
    for lab, frag in [('key filter', 'filter(i=>i.k==="d"||i.k==="x")'),
                      ('version check', 'if(H&&H.v!==g)H=null;'),
                      ('450 s race', '45e4'),
                      ('versioned put', 'be("d",{v:g,')]:
        print('  %-14s %d' % (lab, new.count(frag)))
    if '18e4' in new:
        raise SystemExit('STOP: the 180 s race is still present')
    appname = re.search(r'\./(app-[0-9A-Za-z_-]+\.js)', E).group(1)
    stamp = datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    entry_name = 'index-%s.js' % hashlib.md5((new.replace('./' + appname, './APPNAME') + stamp).encode()).hexdigest()[:8]
    E2 = new
    if cur in E2:
        raise SystemExit('STOP: the served entry name is still inside the new entry')
    print('  self-reference in the entry: %d (the name lives only in index.html)' % E.count('./' + cur))
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    html2 = html.replace('content="./assets/%s"' % cur, 'content="./assets/%s"' % entry_name)
    html2 = html2.replace('content="%s"' % build, 'content="%s"' % nxt)
    if html2.count(entry_name) != 1 or cur in html2 or build in html2:
        raise SystemExit('STOP: index.html rewrite failed')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    print('minted     %s, %d B | app still %s | build %s -> %s'
          % (entry_name, len(E2.encode()), appname, build, nxt))
    if not WRITE:
        open('/tmp/entry_spliced.js', 'w', encoding='utf-8').write(E2)
        print('\ndry run: wrote /tmp/entry_spliced.js, tree untouched')
        return 0
    open(os.path.join(ROOT, 'assets', entry_name), 'w', encoding='utf-8').write(E2)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written    assets/%s, index.html, sw.js, version.json' % entry_name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
