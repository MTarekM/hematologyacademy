#!/usr/bin/env python3
"""retain_prev: keep the last served copy of the small root files, so the next build can diff
instead of infer.

WHY. Three same-size moves in one evening (the z-label swap, the s2data hash swap, the BUILD
constant in sw.js) each had to be reasoned about from sizes and hashes because no copy of the
previous file existed. A retained copy turns that into a diff.

Writes _prev/<name>.prev and _prev/<name>.meta.json (build label, sha256, bytes) for
index.html, sw.js and version.json. Run it after the label is bumped and version.json written,
before committing.
"""
import hashlib, json, os, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ['index.html', 'sw.js', 'version.json']
prev = os.path.join(ROOT, '_prev')
os.makedirs(prev, exist_ok=True)
build = None
try:
    build = json.load(open(os.path.join(ROOT, 'version.json')))['build']
except Exception:
    pass
for name in FILES:
    src = os.path.join(ROOT, name)
    if not os.path.exists(src):
        print('MISSING %s' % name); continue
    b = open(src, 'rb').read()
    shutil.copyfile(src, os.path.join(prev, name + '.prev'))
    meta = {'build': build, 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}
    open(os.path.join(prev, name + '.meta.json'), 'w').write(json.dumps(meta, indent=1) + '\n')
    print('retained %-14s %7d B  %s  build %s' % (name, len(b), meta['sha256'][:16], build))
