#!/usr/bin/env python3
"""One app chunk, four splices, one rename cascade: the planner chapter cause, the
planner guard, the linkify helper, and the answer bubble rendered through it.

NOT contained: the ak migration (retired by the parent - Step 2 CK carries ak on
2,801 of 2,801, so no text change in that bank can move a stored key), the coach
RULE change, and the download lookup (the served loader already normalises both
`dl:<key>` and `dl:md-<key>` through window.__dlN).

usage: build_planner_linkify_2026-12-12.py [--write]
"""
import datetime, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
WRITE = '--write' in sys.argv
md5 = lambda b: hashlib.md5(b).hexdigest()

HELPER_ANCHOR = 'const Sd=()=>Ad;'
HELPER = (
    'const Sd=()=>Ad;'
    'function __aiLink(t){let s=String(t||""),o=[],r=/https?:\\/\\/[^\\s]+/g,m,i=0;'
    'while((m=r.exec(s))){let u=m[0].replace(/[.,;:)\\]]+$/,"");'
    'm.index>i&&o.push(s.slice(i,m.index));'
    'o.push((0,e.jsx)("a",{href:u,target:"_blank",rel:"noopener noreferrer",'
    'style:{color:"inherit",textDecoration:"underline",wordBreak:"break-word"},children:u},m.index));'
    'i=m.index+u.length}i<s.length&&o.push(s.slice(i));return o.length?o:t}'
)

EDITS = [
    ('planner cause', 'sec:"usmle2",grp:o.grp,ch:o.ch,morph:!1',
     'sec:"usmle2",grp:o.grp,ch:o.ch||o.chapter,morph:!1'),
    ('planner guard', 'function Ja(t,a){let l=t.toLowerCase(),o=0;',
     'function Ja(t,a){let l=String(t||"").toLowerCase(),o=0;'),
    ('linkify helper', HELPER_ANCHOR, HELPER),
    ('answer bubble', 'children:U.text},T)', 'children:__aiLink(U.text)},T)'),
]


def main():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    entry = re.search(r'ha-entry" content="\./assets/(index-[0-9a-f]+\.js)"', html).group(1)
    E0 = open(os.path.join(ROOT, 'assets', entry), encoding='utf-8').read()
    appname = re.search(r'\./(app-[0-9A-Za-z_-]+\.js)', E0).group(1)
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    A0 = open(os.path.join(ROOT, 'assets', appname), encoding='utf-8').read()
    print('base         %s %d B | entry %s %d B | build %s'
          % (appname, len(A0.encode()), entry, len(E0.encode()), build))
    if 'y as ze' not in A0.split('from"./')[0]:
        raise SystemExit('STOP: the client getter is not imported as ze')

    A1 = A0
    applied = []
    for label, old, new in EDITS:
        n = A1.count(old)
        print('  %-14s find count %d (must be 1)' % (label, n))
        if n != 1:
            raise SystemExit('STOP: %s occurs %d times' % (label, n))
        i = A1.index(old)
        print('  %-14s offset byte %d' % (label, len(A1[:i].encode())))
        A1 = A1[:i] + new + A1[i + len(old):]
        applied.append((label, i, old, new))
    # undo at the RECORDED OFFSETS, newest first: matching by text would find a
    # different occurrence, since the new text may already exist elsewhere
    back = A1
    for label, i, old, new in reversed(applied):
        if back[i:i + len(new)] != new:
            raise SystemExit('STOP: %s is not at its recorded offset' % label)
        back = back[:i] + old + back[i + len(new):]
    print('containment  undo the four edits -> identical to served: %s' % (back == A0))
    if back != A0:
        raise SystemExit('STOP: not contained')
    for lab in ['AI study coach', 'AI case coach', 'AI tutor', 'ai_ask', 'ai_poll',
                'BANK FACTS (generated from the bank itself', 'Study aid, not medical advice']:
        if lab not in A1:
            raise SystemExit('STOP: %r missing after the splice' % lab)
    print('labels       seven panel strings still present')
    print('after        ch:o.ch=%d | ch:o.ch||o.chapter=%d | __aiLink def=%d | __aiLink call=%d'
          % (A1.count('ch:o.ch,morph'), A1.count('ch:o.ch||o.chapter,morph'),
             A1.count('function __aiLink'), A1.count('children:__aiLink(U.text)')))

    if A1.count('./' + entry) != 1 or E0.count('./' + appname) != 2:
        raise SystemExit('STOP: import wiring is not what it was')
    stamp = datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    entry_name = 'index-%s.js' % md5((E0.replace('./' + appname, './APPNAME') + stamp).encode())[:8]
    A2 = A1.replace('./' + entry, './' + entry_name)
    app_name = 'app-%s.js' % md5(A2.encode())[:8]
    E2 = E0.replace('./' + appname, './' + app_name)
    if A2.count('./' + entry_name) != 1 or entry in A2 or E2.count('./' + app_name) != 2:
        raise SystemExit('STOP: mint failed')
    nxt = 'z%d' % (int(build[1:]) + 1)
    print('pair         %s (%d B) -> %s (%d B) | build %s -> %s'
          % (app_name, len(A2.encode()), entry_name, len(E2.encode()), build, nxt))

    idx2 = html.replace('content="./assets/%s"' % entry, 'content="./assets/%s"' % entry_name)
    idx2 = idx2.replace('content="%s"' % build, 'content="%s"' % nxt)
    if idx2.count(entry_name) != 1 or entry in idx2 or build in idx2:
        raise SystemExit('STOP: index.html rewrite failed')
    h = lambda t: re.search(r'<script>(window\.__errs=\[\];.*?)</script>', t, re.S).group(0)
    if h(html) != h(idx2):
        raise SystemExit('STOP: startup handler changed')
    sw2 = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read().replace(
        "const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if ("const BUILD = '%s';" % nxt) not in sw2:
        raise SystemExit('STOP: sw.js BUILD did not change')

    if not WRITE:
        open('/tmp/mint_app.js', 'w', encoding='utf-8').write(A2)
        open('/tmp/mint_entry.js', 'w', encoding='utf-8').write(E2)
        print('\ndry run: wrote /tmp/mint_app.js and /tmp/mint_entry.js, tree untouched')
        return 0
    open(os.path.join(ROOT, 'assets', app_name), 'w', encoding='utf-8').write(A2)
    open(os.path.join(ROOT, 'assets', entry_name), 'w', encoding='utf-8').write(E2)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from version_write import write_version
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written      assets/%s, assets/%s, index.html, sw.js, version.json, build.json'
          % (app_name, entry_name))
    return 0


if __name__ == '__main__':
    sys.exit(main())
