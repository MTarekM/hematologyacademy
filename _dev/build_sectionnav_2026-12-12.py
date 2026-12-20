#!/usr/bin/env python3
"""Mint the one change that puts the Section nav back in every section: app chunk + entry.

The served Browse panel renders the Section nav as `X.section==="mrcp"?null:<nav>`, so MRCP gets
an empty slot where the six-button list belongs. This removes that conditional and nothing else.
Undoing the splice returns the served chunk byte for byte.

usage: build_sectionnav_2026-12-12.py [--write]
"""
import datetime, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
SERVED_APP = 'app-92b63f72.js'
SERVED_ENTRY = 'index-7f27ff9e.js'
OLD_BUILD = 'z320'
NEW_BUILD = 'z321'
OLD = 'children:[X.section==="mrcp"?null:(0,e.jsxs)("div",{className:"hubnav-block",children:[(0,e.jsx)("span",{className:"hubnav-level",children:(0,e.jsx)(le,{v:"Section"})})'
NEW = 'children:[(0,e.jsxs)("div",{className:"hubnav-block",children:[(0,e.jsx)("span",{className:"hubnav-level",children:(0,e.jsx)(le,{v:"Section"})})'
WRITE = '--write' in sys.argv


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    A0 = open(os.path.join(ROOT, 'assets', SERVED_APP), encoding='utf-8').read()
    n = A0.count(OLD)
    print('find count   %d (must be exactly 1)' % n)
    if n != 1:
        raise SystemExit('STOP: the target string occurs %d times, not once' % n)
    A1 = A0.replace(OLD, NEW)
    print('after splice old string %d times, new string %d times' % (A1.count(OLD), A1.count(NEW)))
    back = A1.replace(NEW, OLD)
    print('containment  undo -> served chunk identical: %s' % (back == A0))
    if back != A0:
        raise SystemExit('STOP: not contained')
    for lab in ['Transplant material', 'Clinical hematology', 'USMLE Step 1', 'Step 2 CK', 'Step 3']:
        if lab not in A1:
            raise SystemExit('STOP: %r missing from the patched chunk' % lab)
    print('labels       the five other section labels are still in the patched chunk')

    E = open(os.path.join(ROOT, 'assets', SERVED_ENTRY), encoding='utf-8').read()
    if A1.count('./' + SERVED_ENTRY) != 1 or E.count('./' + SERVED_APP) != 2:
        raise SystemExit('STOP: import wiring is not what it was')
    stamp = datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    entry_name = 'index-%s.js' % md5((E.replace('./' + SERVED_APP, './APPNAME') + stamp).encode())[:8]
    A2 = A1.replace('./' + SERVED_ENTRY, './' + entry_name)
    app_name = 'app-%s.js' % md5(A2.encode())[:8]
    E2 = E.replace('./' + SERVED_APP, './' + app_name)
    if A2.count('./' + entry_name) != 1 or SERVED_ENTRY in A2 or E2.count('./' + app_name) != 2:
        raise SystemExit('STOP: mint failed')
    print('pair         %s (%d B) -> %s (%d B)' % (app_name, len(A2), entry_name, len(E2)))
    print('sha256       %s  %s' % (hashlib.sha256(A2.encode()).hexdigest()[:16], hashlib.sha256(E2.encode()).hexdigest()[:16]))

    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    idx2 = idx.replace('content="./assets/%s"' % SERVED_ENTRY, 'content="./assets/%s"' % entry_name)
    idx2 = idx2.replace('content="%s"' % OLD_BUILD, 'content="%s"' % NEW_BUILD)
    if idx2.count(entry_name) != 1 or SERVED_ENTRY in idx2 or OLD_BUILD in idx2:
        raise SystemExit('STOP: index.html rewrite failed')
    h = lambda t: re.search(r'<script>(window\.__errs=\[\];.*?)</script>', t, re.S).group(0)
    if h(idx) != h(idx2):
        raise SystemExit('STOP: startup handler changed')
    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    sw2 = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read().replace("const BUILD = '%s';" % OLD_BUILD, "const BUILD = '%s';" % NEW_BUILD)

    if not WRITE:
        open('/tmp/app_sectionnav.js', 'w', encoding='utf-8').write(A2)
        print('DRY RUN')
        return
    open(os.path.join(ROOT, 'assets', app_name), 'w', encoding='utf-8').write(A2)
    open(os.path.join(ROOT, 'assets', entry_name), 'w', encoding='utf-8').write(E2)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    json.dump({'build': NEW_BUILD, 'entry': 'assets/' + entry_name, 'at': at}, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump({'build': NEW_BUILD, 'at': at, 'entry': 'assets/' + entry_name}, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    a = re.search(r'ha-build" content="([^"]+)"', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()).group(1)
    b = json.load(open(os.path.join(ROOT, 'version.json')))['build']
    c = re.search(r"const BUILD = '([^']+)'", open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()).group(1)
    print('version      index.html %s, version.json %s, sw.js %s, agree %s' % (a, b, c, a == b == c))
    print('written      assets/%s, assets/%s, index.html, sw.js, version.json, build.json' % (app_name, entry_name))


if __name__ == '__main__':
    main()
