#!/usr/bin/env python3
"""Mint the app final and the entry that names it, in one publish.

The app bytes are re-derived from the served chunk by prefix/suffix recursion and must hash
c30bbcbe; the two wrapper neighbourhoods are printed from those bytes before they are written,
because a wrapper placed inside its raw function parses cleanly and never runs.

usage: mint_app_final_2026-12-12.py [--write]
"""
import hashlib, re, sys, datetime, os
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build

ROOT = '/downloads/z299'
BASE = os.path.join(ROOT, 'assets', 'app-3f87a3e1.js')
ATT = '/downloads/app-z354-e23dd4c4.js'
WANT = '776951f2f91e08e012e4e8cea0d5c7480dc7c327abdaf02b40106881eff88ce4'
WRITE = '--write' in sys.argv


def derive():
    base = open(BASE, encoding='utf-8').read()
    att = open(ATT, encoding='utf-8').read()
    pairs = []

    def rec(b0, b1, a0, a1):
        p = 0
        while b0 + p < b1 and a0 + p < a1 and base[b0 + p] == att[a0 + p]:
            p += 1
        s = 0
        while b1 - s > b0 + p and a1 - s > a0 + p and base[b1 - 1 - s] == att[a1 - 1 - s]:
            s += 1
        if b0 + p == b1 and a0 + p == a1:
            return
        pairs.append((b0 + p, base[b0 + p:b1 - s], att[a0 + p:a1 - s]))
        if b0 < b0 + p:
            rec(b0, b0 + p, a0, a0 + p)
        if b1 - s < b1:
            rec(b1 - s, b1, a1 - s, a1)
    rec(0, len(base), 0, len(att))
    pairs.sort()
    out = base
    for o, old, new in sorted(pairs, key=lambda p: -p[0]):
        out = out[:o] + new + out[o + len(old):]
    return out, len(pairs)


def main():
    app, n = derive()
    sha = hashlib.sha256(app.encode()).hexdigest()
    print('re-derived from the served app: %d edits, %d B, sha %s' % (n, len(app.encode()), sha))
    print('lands on the delivered sha: %s' % (sha == WANT))
    if sha != WANT:
        raise SystemExit('STOP: my bytes are not the delivered file')
    for anchor, lab in [('Loading MRCP questions...', 'F1 anchor'),
                        ('Loading questions...', 'F2 anchor'),
                        ('window.__prefetchMrcp&&setTimeout(window.__prefetchMrcp,1200)', 'E3 anchor'),
                        ('__filtMrcp', 'mrcp filter cache'), ('__filtUg', 'ug filter cache')]:
        i = app.find(anchor)
        print('\n%s at byte %d (count %d)' % (lab, len(app[:i].encode()), app.count(anchor)))
        print('  ...%s...' % app[max(0, i - 60):i + len(anchor) + 60])

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    cur_entry = re.search(r'ha-entry" content="\./assets/(index-[0-9a-f]+\.js)"', html).group(1)
    E = open(os.path.join(ROOT, 'assets', cur_entry), encoding='utf-8').read()
    cur_app = re.search(r'\./(app-[0-9A-Za-z_-]+\.js)', E).group(1)
    print('\nserved pair: entry %s -> app %s' % (cur_entry, cur_app))
    stamp = datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    entry_name = 'index-%s.js' % hashlib.md5((E.replace('./' + cur_app, './APPNAME') + stamp).encode()).hexdigest()[:8]
    app_entry_ref = re.search(r'\./(index-[0-9a-f]+\.js)', app).group(1)
    print('the delivered app names entry %s' % app_entry_ref)
    A2 = app.replace('./' + app_entry_ref, './' + entry_name)
    app_name = 'app-%s.js' % hashlib.md5(A2.encode()).hexdigest()[:8]
    E2 = E.replace('./' + cur_app, './' + app_name)
    if A2.count('./' + entry_name) != 1 or app_entry_ref in A2:
        raise SystemExit('STOP: the app does not name exactly the new entry')
    if E2.count('./' + app_name) != 2 or cur_app in E2:
        raise SystemExit('STOP: the entry does not name the new app twice')
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    html2 = html.replace('content="./assets/%s"' % cur_entry, 'content="./assets/%s"' % entry_name)
    html2 = html2.replace('content="%s"' % build, 'content="%s"' % nxt)
    if html2.count(entry_name) != 1 or cur_entry in html2 or build in html2:
        raise SystemExit('STOP: index.html rewrite failed')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    print('mint: app %s (%d B) + entry %s (%d B) | build %s -> %s'
          % (app_name, len(A2.encode()), entry_name, len(E2.encode()), build, nxt))
    if not WRITE:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, 'assets', app_name), 'w', encoding='utf-8').write(A2)
    open(os.path.join(ROOT, 'assets', entry_name), 'w', encoding='utf-8').write(E2)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written assets/%s, assets/%s, index.html, sw.js, version.json' % (app_name, entry_name))
    return 0


if __name__ == '__main__':
    sys.exit(main())
