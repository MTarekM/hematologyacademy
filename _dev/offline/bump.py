#!/usr/bin/env python3
"""Re-stamp the offline files for a new build. Run from the repository root:
    python3 -I _dev/offline/bump.py z1074
- If _dev/offline/entry-helper.js changed, writes a new entry (served entry with its helper
  swapped) and re-points index.html (meta, import map, old entry mapped to new), version.json,
  build.json.
- If _dev/offline/offline.js changed, writes a new offline-<h>.js and re-points index.html.
- Sets the build in sw.js, index.html meta, version.json, build.json; rebuilds offline-files.json.
Old files stay for rollback."""
import hashlib, json, os, re, sys, subprocess, datetime
B = sys.argv[1]
def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]
html = rd('index.html'); ver = json.load(open('version.json'))
old_entry = ver['entry']; keep = []
helper_new = rd('_dev/offline/entry-helper.js')
et = rd(old_entry)
m = re.match(r'(/\* ha-offline-grant.*?\n\}\)\(\);\n)\n', et, re.S)
if not m: sys.exit('refused: served entry does not start with the offline helper')
body0 = et[m.end():]
body = body0
# Optional one-line splices on the entry body, kept in _dev/offline/entry-splices.json as
# [old, new] pairs; each must be found exactly once, or already applied.
if os.path.isfile('_dev/offline/entry-splices.json'):
    for old_s, new_s in json.load(open('_dev/offline/entry-splices.json')):
        n_old = body.count(old_s)
        if n_old == 1 and (not new_s or old_s not in new_s or body.count(new_s) == 0):
            body = body.replace(old_s, new_s)
        elif new_s and body.count(new_s) == 1:
            pass
        elif not new_s and n_old == 0:
            pass
        else:
            sys.exit('refused: splice found %d times: %s' % (n_old, old_s[:60]))
if m.group(1) != helper_new or body != body0:
    nt = helper_new + '\n' + body
    new_entry = 'assets/index-%s.js' % h16(nt)
    wr(new_entry, nt)
    assert html.count('./' + old_entry) >= 2
    html = html.replace('./' + old_entry, './' + new_entry)
    im = re.search(r'<script type="importmap">(.*?)</script>', html, re.S)
    imap = json.loads(im.group(1)); imap['imports']['./' + old_entry] = './' + new_entry
    html = html[:im.start(1)] + json.dumps(imap) + html[im.end(1):]
    ver['entry'] = new_entry
    keep += ['%-42s # served entry (%s, offline)' % (new_entry, B), '%-42s # ROLLBACK - entry before %s' % (old_entry, B)]
off_old = re.search(r'offline-[0-9a-f]{16}\.js', html).group(0)
ot = rd('_dev/offline/offline.js')
off_new = 'offline-%s.js' % h16(ot)
if off_new != off_old:
    wr(off_new, ot); html = html.replace(off_old, off_new)
    keep += ['%-42s # named by the served page (script src, offline use, %s)' % (off_new, B)]
html = re.sub(r'<meta name="ha-build" content="[^"]*"/>', '<meta name="ha-build" content="%s"/>' % B, html, count=1)
wr('index.html', html)
sw = rd('sw.js'); sw = re.sub(r"const BUILD = '[^']*';", "const BUILD = '%s';" % B, sw, count=1); wr('sw.js', sw)
ver['build'] = B; wr('version.json', json.dumps(ver, separators=(',', ':')))
now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
wr('build.json', json.dumps({'build': B, 'entry': ver['entry'], 'at': now}, separators=(',', ':')))
if keep: wr('keep-list.txt', rd('keep-list.txt').rstrip('\n') + '\n' + '\n'.join(keep) + '\n')
subprocess.run([sys.executable, '-I', '_dev/offline/build.py', '--manifest'], check=True)
mf = json.load(open('offline-files.json')); mf['build'] = B
wr('offline-files.json', json.dumps(mf, indent=0, separators=(',', ':')) + '\n')
print(json.dumps({'build': B, 'entry': ver['entry'], 'offline': off_new}))
