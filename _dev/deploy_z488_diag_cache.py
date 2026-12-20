#!/usr/bin/env python3
"""Apply the z488 patch: one insertion at the end of the inline boot script, then bump to z488.

The block is read out of the patch document itself, between the code fence under "## The block to
insert", so nothing is retyped. After the insertion the file must be 13,240 B sha ed436479... with the
build still reading z487; then the label moves to z488.
"""
import datetime, hashlib, json, re

ROOT = '/downloads/z299'
DOC = '/downloads/index-html-diag-and-cache-repair-z487-2ace7fde.md'
BEFORE = 'f2775ae05d21015ddeb32f1e219265557ed3cb932390a88e499e6b218e09708a'
AFTER = 'ed4364790f61a55ac863d777241d5c2c65bdd5a1886e829e02de7b5f9e1a38ae'


def sha(b):
    return hashlib.sha256(b).hexdigest()


doc = open(DOC, encoding='utf-8').read()
m = re.search(r'## The block to insert\s*```js\n(.*?)```', doc, re.S)
if not m:
    raise SystemExit('block not found in the patch document')
block = m.group(1).rstrip('\n')
print('block bytes', len(block.encode()), 'first 60:', block[:60])
print('block last 40:', block[-40:])

p = ROOT + '/index.html'
raw = open(p, 'rb').read()
print('before', len(raw), sha(raw))
if sha(raw) != BEFORE:
    raise SystemExit('index.html is not the z487 file the patch was written against')

s = raw.decode('utf-8')
anchor = "setInterval(function(){if(document.visibilityState==='visible')check()},600000);\n}catch(e){}})();</script>"
if s.count(anchor) != 1:
    raise SystemExit('anchor occurs %d times, not once' % s.count(anchor))
head, tail = anchor.split('\n', 1)
s = s.replace(anchor, head + '\n' + block + '\n' + tail)
patched = s.encode('utf-8')
print('after insertion', len(patched), sha(patched))
if sha(patched) != AFTER:
    raise SystemExit('patched file does not match the after-sha in the patch document')
print('after-sha matches the patch document')

assert s.count('<meta name="ha-build" content="z487"/>') == 1
s = s.replace('<meta name="ha-build" content="z487"/>', '<meta name="ha-build" content="z488"/>')
open(p, 'w', encoding='utf-8').write(s)
print('index.html now', len(s.encode()), sha(s.encode()))

v = open(ROOT + '/version.json').read()
assert '"build":"z487"' in v
v = v.replace('"build":"z487"', '"build":"z488"')
v = re.sub(r'"at":"[^"]*"', '"at":"%s"' % datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), v)
open(ROOT + '/version.json', 'w').write(v)
print('version.json', v.strip())

t = open(ROOT + '/sw.js').read()
assert t.count("const BUILD = 'z487';") == 1
open(ROOT + '/sw.js', 'w').write(t.replace("const BUILD = 'z487';", "const BUILD = 'z488';"))
print('sw.js BUILD z488')
