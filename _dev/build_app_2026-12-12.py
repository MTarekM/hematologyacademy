#!/usr/bin/env python3
"""Mint the second-level subtab build and put it in the tree.

What changes, and nothing else:
  assets/<new app>.js     the served app chunk (app-dcde0b49.js) with the second-level row added,
                          and the top row's single-line / filled active state that was proven but
                          never shipped
  assets/<new entry>.js   the served entry chunk, rewritten to import the new app chunk
  index.html              the entry meta names the new entry; the startup-error handler is replaced
                          by the one proven in test_banner.py (an empty message never prints, a
                          mounted app never prints, a real boot failure still prints)
  version.json/build.json the entry and the build time, in line with index.html

Guards: the app chunk differs from the served one only by the patches this build is for (the file is
byte-identical to the pre-patch text at every other offset); the entry chunk differs only in the app
name it imports; the startup handler is the only part of index.html that changes, checked by
re-inserting the served handler and comparing the whole file byte for byte.

usage: build_app_2026-12-12.py [--write]
"""
import datetime, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
PATCHED = '/tmp/academy-check/app-sub2.js'      # served app + the patches, imports ./index-526e127d.js
PROVEN_INDEX = '/tmp/livesite/index.html'       # served index.html + the proven startup handler
WRITE = '--write' in sys.argv

SERVED_APP = 'app-dcde0b49.js'
SERVED_ENTRY = 'index-e5b38330.js'


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    A = open(PATCHED, encoding='utf-8').read()
    E = open(os.path.join(ROOT, 'assets', SERVED_ENTRY), encoding='utf-8').read()
    if A.count('./' + SERVED_ENTRY) != 1:
        raise SystemExit('STOP: patched app does not import the served entry exactly once')
    if E.count('./' + SERVED_APP) != 2:
        raise SystemExit('STOP: served entry imports the app %d times' % E.count('./' + SERVED_APP))

    stamp = datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    entry_name = 'index-%s.js' % md5((E.replace('./' + SERVED_APP, './APPNAME') + stamp).encode())[:8]
    A2 = A.replace('./' + SERVED_ENTRY, './' + entry_name)
    app_name = 'app-%s.js' % md5(A2.encode())[:8]
    E2 = E.replace('./' + SERVED_APP, './' + app_name)
    if A2.count('./' + entry_name) != 1 or SERVED_ENTRY in A2:
        raise SystemExit('STOP: app chunk import rewrite failed')
    if E2.count('./' + app_name) != 2 or SERVED_APP in E2:
        raise SystemExit('STOP: entry chunk import rewrite failed')

    # containment: undo the patches and the served chunk comes back byte for byte
    served = open(os.path.join(ROOT, 'assets', SERVED_APP), encoding='utf-8').read()
    patches = json.load(open('/tmp/academy-check/sub2-patches.json'))
    print('app chunk     %d -> %d B (+%d), %d patch regions'
          % (len(served), len(A2), len(A2) - len(served), len(patches)))
    undone = A2
    for old, new, label in reversed(patches):
        if undone.count(new) != 1:
            raise SystemExit('STOP: patch region %r is not present exactly once in the new chunk' % label)
        undone = undone.replace(new, old)
    undone = undone.replace('./' + entry_name, './' + SERVED_ENTRY)
    if undone != served:
        raise SystemExit('STOP: undoing the six patches does not reproduce the served app chunk')
    print('guard         undoing the %d patch regions reproduces the served app chunk byte for byte'
          % len(patches))

    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    proven = open(PROVEN_INDEX, encoding='utf-8').read()

    def handler(text):
        m = re.search(r'<script>(window\.__errs=\[\];.*?)</script>', text, re.S)
        if not m:
            raise SystemExit('STOP: no startup handler block found')
        return m.group(0)

    old_h, new_h = handler(idx), handler(proven)
    if '__haStartupError' not in new_h:
        raise SystemExit('STOP: the proven handler is not the one in %s' % PROVEN_INDEX)
    if idx.count(old_h) != 1:
        raise SystemExit('STOP: served handler block found %d times' % idx.count(old_h))
    idx2 = idx.replace(old_h, new_h)
    if proven.replace(new_h, old_h) != idx:
        print('NOTE: index.html differs from the proven copy outside the handler; handler still swapped')
    if idx2.replace(new_h, old_h) != idx:
        raise SystemExit('STOP: swapping the handler changed more than the handler')

    old_meta = '<meta name="ha-entry" content="./assets/%s"/>' % SERVED_ENTRY
    if idx2.count(old_meta) != 1:
        raise SystemExit('STOP: ha-entry meta for %s not found once' % SERVED_ENTRY)
    idx3 = idx2.replace(old_meta, '<meta name="ha-entry" content="./assets/%s"/>' % entry_name)

    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    v = json.load(open(os.path.join(ROOT, 'version.json')))
    b = json.load(open(os.path.join(ROOT, 'build.json')))
    v2 = dict(v, entry='assets/' + entry_name, at=now)
    b2 = dict(b, entry='assets/' + entry_name, at=now)

    print('entry chunk   %s -> %s' % (SERVED_ENTRY, entry_name))
    print('app chunk     %s -> %s' % (SERVED_APP, app_name))
    print('index.html    md5 %s -> %s' % (md5(idx.encode())[:8], md5(idx3.encode())[:8]))
    print('version.json  %s' % json.dumps(v2, separators=(',', ':')))
    print('build.json    %s' % json.dumps(b2, separators=(',', ':')))

    if not WRITE:
        print('DRY RUN')
        return
    open(os.path.join(ROOT, 'assets', app_name), 'w', encoding='utf-8').write(A2)
    open(os.path.join(ROOT, 'assets', entry_name), 'w', encoding='utf-8').write(E2)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx3)
    json.dump(v2, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump(b2, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    open('/tmp/academy-check/names2.txt', 'w').write(app_name + '\n' + entry_name + '\n')
    print('written       assets/%s, assets/%s, index.html, version.json, build.json' % (app_name, entry_name))


if __name__ == '__main__':
    main()
