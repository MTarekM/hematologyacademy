#!/usr/bin/env python3
"""One app chunk, three edits, one rename cascade.

a. the AI panel calls `await i()` where every other site calls the imported client getter `ze`
b. the Quick facts renderer reads a section's `lines` or its `blocks` (the lecture shape)
c. the tab row appears on the lecture shelves as well as on entries that carry refs

usage: build_tutor_and_facts_2026-12-12.py [--write]
"""
import datetime, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
WRITE = '--write' in sys.argv
md5 = lambda b: hashlib.md5(b).hexdigest()

EDITS = [
    ('tutor', 'await i(),', 'await ze(),'),
    ('facts-read',
     'children:t.lines.map((l,o)=>l.fig?',
     'children:(t.lines||(t.blocks||[]).map(b=>({t:b.x||b.title||(b.items||[]).join(" \u00b7 "),s:b.s}))).map((l,o)=>l.fig?'),
    ('tab-row',
     's&&t.sections.length?(0,e.jsxs)("div",{style:{display:"flex",gap:8,margin:"0 0 12px"}',
     '(s||["Adult haematology","Paediatric haematology","General paediatrics"].includes(t.grp))&&t.sections.length?(0,e.jsxs)("div",{style:{display:"flex",gap:8,margin:"0 0 12px"}'),
]


def main():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    app = re.search(r'ha-entry" content="\./assets/(index-[0-9a-f]+\.js)"', html).group(1)
    E0raw = open(os.path.join(ROOT, 'assets', app), encoding='utf-8').read()
    appname = re.search(r'\./(app-[0-9A-Za-z_-]+\.js)', E0raw).group(1)
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    A0 = open(os.path.join(ROOT, 'assets', appname), encoding='utf-8').read()
    E0 = open(os.path.join(ROOT, 'assets', app), encoding='utf-8').read()
    print('base         %s %d B | entry %s %d B | build %s' % (appname, len(A0.encode()), app, len(E0.encode()), build))
    if 'y as ze' not in A0.split('from"./')[0]:
        raise SystemExit('STOP: the client getter is not imported as ze')

    A1 = A0
    applied = []
    for label, old, new in EDITS:
        n = A1.count(old)
        print('  %-11s find count %d (must be 1)' % (label, n))
        if n != 1:
            raise SystemExit('STOP: %s occurs %d times' % (label, n))
        i = A1.index(old)
        A1 = A1[:i] + new + A1[i + len(old):]
        applied.append((label, i, old, new))
    # undo at the recorded offsets, newest first: matching by text alone would find a DIFFERENT
    # occurrence, because "await ze()," already appears 27 times before this edit adds the 28th
    back = A1
    for label, i, old, new in reversed(applied):
        if back[i:i + len(new)] != new:
            raise SystemExit('STOP: %s is not at its recorded offset' % label)
        back = back[:i] + old + back[i + len(new):]
    print('containment  undo the three edits -> identical to served: %s' % (back == A0))
    if back != A0:
        raise SystemExit('STOP: not contained')
    for lab in ['AI case coach', 'AI study coach', 'AI tutor', 'ai_ask', 'ai_poll', 'ai_status']:
        if lab not in A1:
            raise SystemExit('STOP: %r missing after the splice' % lab)
    print('labels       all six panel strings still present')
    print('after        await i(),=%d | await ze(),=%d | lines-or-blocks=%d | shelf-row=%d'
          % (A1.count('await i(),'), A1.count('await ze(),'),
             A1.count('(t.lines||(t.blocks||[])'), A1.count('Paediatric haematology","General paediatrics')))

    if A1.count('./' + app) != 1 or E0.count('./' + appname) != 2:
        raise SystemExit('STOP: import wiring is not what it was')
    stamp = datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    entry_name = 'index-%s.js' % md5((E0.replace('./' + appname, './APPNAME') + stamp).encode())[:8]
    A2 = A1.replace('./' + app, './' + entry_name)
    app_name = 'app-%s.js' % md5(A2.encode())[:8]
    E2 = E0.replace('./' + appname, './' + app_name)
    if A2.count('./' + entry_name) != 1 or app in A2 or E2.count('./' + app_name) != 2:
        raise SystemExit('STOP: mint failed')
    nxt = 'z%d' % (int(build[1:]) + 1)
    print('pair         %s (%d B) -> %s (%d B) | build %s -> %s'
          % (app_name, len(A2.encode()), entry_name, len(E2.encode()), build, nxt))

    idx2 = html.replace('content="./assets/%s"' % app, 'content="./assets/%s"' % entry_name)
    idx2 = idx2.replace('content="%s"' % build, 'content="%s"' % nxt)
    if idx2.count(entry_name) != 1 or app in idx2 or build in idx2:
        raise SystemExit('STOP: index.html rewrite failed')
    h = lambda t: re.search(r'<script>(window\.__errs=\[\];.*?)</script>', t, re.S).group(0)
    if h(html) != h(idx2):
        raise SystemExit('STOP: startup handler changed')
    sw2 = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read().replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if ("const BUILD = '%s';" % nxt) not in sw2:
        raise SystemExit('STOP: sw.js BUILD did not change')
    if not WRITE:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, 'assets', app_name), 'w', encoding='utf-8').write(A2)
    open(os.path.join(ROOT, 'assets', entry_name), 'w', encoding='utf-8').write(E2)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from version_write import write_version
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written      assets/%s, assets/%s, index.html, sw.js, version.json, build.json' % (app_name, entry_name))
    return 0


if __name__ == '__main__':
    sys.exit(main())
