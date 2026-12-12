#!/usr/bin/env python3
"""Mint the MRCP browse-by-system splice: one app chunk and one entry, as a consistent pair.

What changes: the body of f0 (the MRCP section component) and nothing else. The served chunk is
spliced, never rebuilt: the new function text replaces the served function text between
`function f0(` and the next `function ` at top level, and undoing the splice returns the served
chunk byte for byte.

usage: build_f0_2026-12-12.py [--write]
"""
import datetime, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
SERVED_APP = 'app-953df748.js'
SERVED_ENTRY = 'index-faf446ac.js'
OLD_BUILD = 'z314'
NEW_BUILD = 'z315'
NEW = '/tmp/f0/f0_new.js'
WRITE = '--write' in sys.argv


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    A0 = open(os.path.join(ROOT, 'assets', SERVED_APP), encoding='utf-8').read()
    start = A0.index('function f0(')
    end = A0.index('function ', start + 12)
    served_fn = A0[start:end]
    new_fn = open(NEW, encoding='utf-8').read().strip()
    print('splice        served f0 %d B -> new f0 %d B, one region at [%d:%d]' % (len(served_fn), len(new_fn), start, end))
    A1 = A0[:start] + new_fn + A0[end:]

    # containment: put the served function text back and the served chunk must return byte for byte
    back = A1[:start] + served_fn + A1[start + len(new_fn):]
    print('containment   undo the splice -> served chunk identical: %s' % (back == A0))
    if back != A0:
        raise SystemExit('STOP: the splice is not contained')

    E = open(os.path.join(ROOT, 'assets', SERVED_ENTRY), encoding='utf-8').read()
    if A1.count('./' + SERVED_ENTRY) != 1:
        raise SystemExit('STOP: patched app does not import the served entry exactly once')
    if E.count('./' + SERVED_APP) != 2:
        raise SystemExit('STOP: served entry imports the app %d times' % E.count('./' + SERVED_APP))

    stamp = datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    entry_name = 'index-%s.js' % md5((E.replace('./' + SERVED_APP, './APPNAME') + stamp).encode())[:8]
    A2 = A1.replace('./' + SERVED_ENTRY, './' + entry_name)
    app_name = 'app-%s.js' % md5(A2.encode())[:8]
    E2 = E.replace('./' + SERVED_APP, './' + app_name)
    if A2.count('./' + entry_name) != 1 or SERVED_ENTRY in A2:
        raise SystemExit('STOP: app chunk import rewrite failed')
    if E2.count('./' + app_name) != 2 or SERVED_APP in E2:
        raise SystemExit('STOP: entry chunk import rewrite failed')
    print('pair          %s (%d B) <- imports -> %s (%d B)' % (app_name, len(A2), entry_name, len(E2)))

    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    idx2 = idx.replace('content="./assets/%s"' % SERVED_ENTRY, 'content="./assets/%s"' % entry_name)
    idx2 = idx2.replace('content="%s"' % OLD_BUILD, 'content="%s"' % NEW_BUILD)
    if idx2.count(entry_name) != 1 or SERVED_ENTRY in idx2 or OLD_BUILD in idx2:
        raise SystemExit('STOP: index.html rewrite failed')
    h = lambda t: re.search(r'<script>(window\.__errs=\[\];.*?)</script>', t, re.S).group(0)
    if h(idx) != h(idx2):
        raise SystemExit('STOP: the startup handler changed')
    print('index.html    ha-entry -> %s, ha-build -> %s, handler byte-identical' % (entry_name, NEW_BUILD))

    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    ver2 = {'build': NEW_BUILD, 'entry': 'assets/' + entry_name, 'at': at}
    bld2 = {'build': NEW_BUILD, 'at': at, 'entry': 'assets/' + entry_name}
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % re.search(r"const BUILD = '([^']+)'", sw).group(1),
                     "const BUILD = '%s';" % NEW_BUILD)
    if "const BUILD = '%s';" % NEW_BUILD not in sw2:
        raise SystemExit('STOP: sw.js BUILD not rewritten')
    print('version/build sw.js BUILD -> %s at %s' % (NEW_BUILD, at))

    if not WRITE:
        open('/tmp/f0/app_new.js', 'w', encoding='utf-8').write(A2)
        print('DRY RUN       patched app left at /tmp/f0/app_new.js for node --check')
        return
    open(os.path.join(ROOT, 'assets', app_name), 'w', encoding='utf-8').write(A2)
    open(os.path.join(ROOT, 'assets', entry_name), 'w', encoding='utf-8').write(E2)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    json.dump(ver2, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump(bld2, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    print('written       assets/%s, assets/%s, index.html, version.json, build.json, sw.js' % (app_name, entry_name))


if __name__ == '__main__':
    main()
