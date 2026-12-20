#!/usr/bin/env python3
"""Publish an app bundle's ASSETS without replacing the live page.

A build lane's dist/index.html is a plain Vite page: one module script, a modulepreload and a stylesheet.
The live index.html is not that page. It carries an import map whose key is the boot guard's capability
probe, an inline defer-loader that names the two banks, and the ha-entry and ha-build metas. Copying a dist
over the repo deletes all four and the site loads a shell that never fetches a question.

So this tool takes the assets and rewrites only the names that must move in the page we already have:
the entry, the stylesheet, the Step 1 chunk, the registry and the page-comment sizes. It then proves the
boot chain is still intact before it writes anything.

usage: publish_app_bundle_2026-12-16.py --dist DIR --expect-app-sha S [--expect-css-sha S] --write
"""
import argparse, datetime, hashlib, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import bump_label, next_build, write_version
from served_bank_write import write_served_bank

ROOT = '/downloads/z299'

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

ap = argparse.ArgumentParser()
ap.add_argument('--dist', required=True)
ap.add_argument('--expect-app-sha', required=True)
ap.add_argument('--write', action='store_true')
ap.add_argument('--entry', default=None,
                help='the dist entry asset name (assets/index-XXXX.js) when the package carries no index.html; '
                     'read from the package instead of from a dist page that does not exist, so no page is '
                     'invented to feed this tool')
ap.add_argument('--css', default=None,
                help='the dist stylesheet asset name, when the package carries no index.html')
ap.add_argument('--label', default=None,
                help='write this label instead of the next one from version.json; used when a withdrawn build '
                     'already spent the labels in between (z745 and z746 were withdrawn at the rollback, so the '
                     'app fix ships as z747). Printed loudly, because a label that skips the counter is a '
                     'deliberate override and must be visible in the run log.')
a = ap.parse_args()

if a.entry:
    # A package that carries assets and no page: the entry name is declared, not discovered. The declared
    # file must be in the package, and every check below still runs against the live page.
    new_entry = a.entry.lstrip('./')
    new_css = (a.css or '').lstrip('./') or None
    if not os.path.exists(os.path.join(a.dist, new_entry)):
        raise SystemExit('STOP: --entry %s is not in the package' % new_entry)
    if new_css and not os.path.exists(os.path.join(a.dist, new_css)):
        raise SystemExit('STOP: --css %s is not in the package' % new_css)
    print('package carries no index.html; entry and stylesheet taken from the declaration, not a dist page')
else:
    dhtml = open(os.path.join(a.dist, 'index.html'), encoding='utf-8').read()
    entry = re.search(r'<script type="module" crossorigin src="\./(assets/index-[A-Za-z0-9_\-]+\.js)"', dhtml)
    css = re.search(r'<link rel="stylesheet" crossorigin href="\./(assets/index-[A-Za-z0-9_\-]+\.css)"', dhtml)
    if not entry or not css:
        raise SystemExit('STOP: the dist index.html does not carry the module script and stylesheet this tool expects')
    new_entry, new_css = entry.group(1), css.group(1)
appname = sorted(x for x in os.listdir(os.path.join(a.dist, 'assets')) if x.startswith('app-') and x.endswith('.js'))
if len(appname) != 1:
    raise SystemExit('STOP: the dist carries %d app chunks: %r' % (len(appname), appname))
apppath = os.path.join(a.dist, 'assets', appname[0])
got = sha256(apppath)
if not got.startswith(a.expect_app_sha):
    raise SystemExit('REFUSING: the dist app chunk hashes to %s..., the declared sha is %s...' % (got[:16], a.expect_app_sha[:16]))
print('dist app chunk %s %d B sha %s' % (appname[0], os.path.getsize(apppath), got[:16]))
print('dist entry %s | dist stylesheet %s' % (new_entry, new_css))

hp = os.path.join(ROOT, 'index.html')
html = open(hp, encoding='utf-8').read()
old_entry = re.search(r'<meta\s+name="ha-entry"\s+content="\./(assets/index-[A-Za-z0-9_\-]+\.js)"', html)
old_css = re.search(r'href="\./(assets/index-[A-Za-z0-9_\-]+\.css)"', html)
if not old_entry or not old_css:
    raise SystemExit('STOP: the live index.html carries no ha-entry meta or stylesheet reference')
print('live entry %s | live stylesheet %s' % (old_entry.group(1), old_css.group(1)))
if old_entry.group(1) == new_entry:
    print('  the entry name is unchanged, so the import map and ha-entry need no rewrite')
    html2 = html
else:
    html2 = html.replace(old_entry.group(1), new_entry)
if new_css and old_css.group(1) != new_css:
    html2 = html2.replace(old_css.group(1), new_css)

# THE BOOT CHAIN IS THE CHECK THAT MATTERS. A page that renders nothing passes every fetch check.
im = re.search(r'<script type="importmap">(.*?)</script>', html2, re.S)
if not im:
    raise SystemExit('STOP: the rewritten page carries no import map')
mapv = json.loads(im.group(1))['imports']
key = './assets/entry-4ce9ba657d8b.js'
if key not in mapv:
    raise SystemExit('STOP: the import map lost the capability probe key %s' % key)
meta = re.search(r'<meta\s+name="ha-entry"\s+content="([^"]+)"', html2)
if not meta:
    raise SystemExit('STOP: the rewritten page carries no ha-entry meta')
if mapv[key] != meta.group(1):
    raise SystemExit('STOP: the boot guard would fail: import map says %r, ha-entry says %r' % (mapv[key], meta.group(1)))
if not re.search(r'ha-build"\s+content="z\d+"', html2):
    raise SystemExit('STOP: the rewritten page carries no ha-build meta')
files = re.search(r'var files = \[([^\]]+)\]', html2)
if not files:
    raise SystemExit('STOP: the rewritten page carries no defer-loader files array; the banks would never load')
banks = re.findall(r'"\./(step1-[0-9a-f]+\.js|s2data-[0-9a-f]+\.js)"', files.group(1))
if len(banks) != 2:
    raise SystemExit('STOP: the defer-loader array names %r, not the two banks' % (banks,))
print('BOOT CHAIN  import map key present, value == ha-entry (%s), ha-build present, loader names %s: PASS' % (meta.group(1), banks))

# the bank must not move in an app publish: the chunk name and the registry name stay as they are
print('BANK        unchanged: %s' % banks[0])

if not a.write:
    print('dry run: nothing written')
    sys.exit(0)

os.makedirs(os.path.join(ROOT, 'assets'), exist_ok=True)
copied = []
for f in sorted(os.listdir(os.path.join(a.dist, 'assets'))):
    src = os.path.join(a.dist, 'assets', f)
    dst = os.path.join(ROOT, 'assets', f)
    if os.path.exists(dst) and sha256(dst) == sha256(src):
        continue
    shutil.copy2(src, dst)
    copied.append(f)
print('copied %d asset file(s): %s' % (len(copied), copied))

open(hp, 'w', encoding='utf-8').write(html2)
back = open(hp, encoding='utf-8').read()
if meta.group(1) not in back or 'var files = [' not in back or 'importmap' not in back:
    raise SystemExit('STOP: the page on disk is not the page that was written')
if a.label:
    cur = json.load(open(os.path.join(ROOT, 'version.json')))['build']
    if not re.match(r'^z\d+$', a.label):
        raise SystemExit('STOP: --label %r is not of the form zNNN' % (a.label,))
    nxt = a.label
    print('  LABEL OVERRIDE: version.json says %s and this run writes %s instead, as ordered' % (cur, nxt))
else:
    nxt = next_build(ROOT)
bump_label(ROOT, nxt)
write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
sb = write_served_bank(ROOT, nxt)
print('label %s | served-bank.json build %s, ug %s, s2ck %s'
      % (nxt, sb['build'], sb['banks']['ug']['name'], sb['banks']['s2ck']['name']))
