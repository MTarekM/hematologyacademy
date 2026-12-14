#!/usr/bin/env python3
"""Label bump to z491 for the Step 3 fold: index.html ha-build, version.json build, sw.js BUILD.

The pack is named in meta.json, so nothing in index.html changes except the build label. The three
labels move in the same commit as the new part, which is the rule.
"""
import hashlib, json, re

ROOT = '/downloads/z299'
BUILD = 'z491'

h = open(ROOT + '/index.html', encoding='utf-8').read()
print('before index.html', len(h.encode()), hashlib.sha256(h.encode()).hexdigest()[:16])
m = re.findall(r'ha-build" content="(z\d+)"', h)
print('ha-build before', m)
h2 = re.sub(r'(ha-build" content=")z\d+(")', r'\g<1>' + BUILD + r'\g<2>', h)
assert h2 != h
assert len(re.findall(r'ha-build" content="z\d+"', h2)) == 1
open(ROOT + '/index.html', 'w', encoding='utf-8').write(h2)
b = h2.encode()
print('after index.html', len(b), hashlib.sha256(b).hexdigest())

v = json.load(open(ROOT + '/version.json'))
print('version.json before', v)
v['build'] = BUILD
open(ROOT + '/version.json', 'w').write(json.dumps(v, separators=(',', ':')))
print('version.json after', v)

s = open(ROOT + '/sw.js', encoding='utf-8').read()
s2 = re.sub(r"const BUILD = 'z\d+';", "const BUILD = '%s';" % BUILD, s)
assert s2 != s
open(ROOT + '/sw.js', 'w', encoding='utf-8').write(s2)
print('sw.js BUILD line', re.findall(r"const BUILD = 'z\d+';", s2))

# the pack name must appear in meta.json only, and must be the new part
mt = json.load(open(ROOT + '/meta.json'))
print('meta c:ug-items', [x for x in mt['files'] if x['k'] == 'c:ug-items'])
print('index.html mentions any .bin:', re.findall(r'[0-9a-f]{16}\.bin', h2)[:3])
