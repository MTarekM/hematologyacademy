#!/usr/bin/env python3
"""Mint the corrected figure bundle: one app chunk and one entry, as a consistent pair.

The four '-alg' figures of gl-cml, gl-aml, gl-bpdcn and gl-richter change inside the Gb figure
object; the other 191 figures stay byte-identical. Records, prints and payload untouched.

usage: build_figx_2026-12-12.py [--write]
"""
import datetime, hashlib, json, os, re, subprocess, sys

ROOT = '/downloads/z299'
SERVED_APP = 'app-61a106a5.js'
SERVED_ENTRY = 'index-b4dbc561.js'
OLD_BUILD = 'z313'
NEW_BUILD = 'z314'
BUNDLE = '/downloads/glfigx-2026-12-12-corrected-776197fb.json'
WRITE = '--write' in sys.argv


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    app_path = os.path.join(ROOT, 'assets', SERVED_APP)
    out = subprocess.run(['node', os.path.join(ROOT, '_dev', 'figx_patch.js'), app_path, BUNDLE, '/tmp/chunk_new.js'],
                         capture_output=True, text=True)
    print('figures       %s %s' % (out.stdout.strip(), out.stderr.strip()[:300]))
    if out.returncode != 0:
        raise SystemExit('STOP: the figure patch refused')
    info = json.loads(out.stdout)
    if info['changed'] != ['aml-alg', 'bpdcn-alg', 'cml-alg', 'richter-alg'] or info['mismatches'] or not info['containment']:
        raise SystemExit('STOP: unexpected figure patch result')
    print('guard         serialiser reproduces the served figure literal; only the four -alg figures differ')
    B = open('/tmp/chunk_new.js', encoding='utf-8').read()

    E = open(os.path.join(ROOT, 'assets', SERVED_ENTRY), encoding='utf-8').read()
    if B.count('./' + SERVED_ENTRY) != 1:
        raise SystemExit('STOP: patched app does not import the served entry exactly once')
    if E.count('./' + SERVED_APP) != 2:
        raise SystemExit('STOP: served entry imports the app %d times' % E.count('./' + SERVED_APP))

    stamp = datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    entry_name = 'index-%s.js' % md5((E.replace('./' + SERVED_APP, './APPNAME') + stamp).encode())[:8]
    B2 = B.replace('./' + SERVED_ENTRY, './' + entry_name)
    app_name = 'app-%s.js' % md5(B2.encode())[:8]
    E2 = E.replace('./' + SERVED_APP, './' + app_name)
    if B2.count('./' + entry_name) != 1 or SERVED_ENTRY in B2:
        raise SystemExit('STOP: app chunk import rewrite failed')
    if E2.count('./' + app_name) != 2 or SERVED_APP in E2:
        raise SystemExit('STOP: entry chunk import rewrite failed')
    print('pair          %s (%d B) <- imports -> %s (%d B)' % (app_name, len(B2), entry_name, len(E2)))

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
        print('would write   assets/%s, assets/%s, index.html, version.json, build.json, sw.js' % (app_name, entry_name))
        print('DRY RUN')
        return
    open(os.path.join(ROOT, 'assets', app_name), 'w', encoding='utf-8').write(B2)
    open(os.path.join(ROOT, 'assets', entry_name), 'w', encoding='utf-8').write(E2)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    json.dump(ver2, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump(bld2, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    print('written       assets/%s, assets/%s, index.html, version.json, build.json, sw.js' % (app_name, entry_name))


if __name__ == '__main__':
    main()
