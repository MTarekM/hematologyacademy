import hashlib, os, sys
BT = chr(96)
OLD = ("answer:typeof e.answer===" + BT + "number" + BT + "?e.answer:0,rationale:e.explanation,distractors:"
       + BT + BT + ",source:e.source,origin:" + BT + "original" + BT)
NEW = ("answer:typeof e.answer===" + BT + "number" + BT + "?e.answer:0,rationale:e.explanation,distractors:e.distractors||"
       + BT + BT + ",source:e.source,origin:" + BT + "original" + BT)

src = '/tmp/w164/assets/App-f6bc641d.js'
raw = open(src, 'rb').read()
print('app in      ', src, len(raw), 'md5', hashlib.md5(raw).hexdigest())
n = raw.count(OLD.encode())
print('needle count', n)
if n != 1:
    sys.exit('REFUSING: needle count %d, expected exactly 1' % n)
out = raw.replace(OLD.encode(), NEW.encode())
md5 = hashlib.md5(out).hexdigest()
name = 'App-' + md5[:8] + '.js'
dst = '/tmp/w164/assets/' + name
open(dst, 'wb').write(out)
print('wrote       ', dst, len(out), 'md5', md5)
# verify the written bytes
back = open(dst, 'rb').read()
assert hashlib.md5(back).hexdigest() == md5
assert back.count(OLD.encode()) == 0, 'old needle survived'
assert back.count(NEW.encode()) == 1, 'new text not exactly once'
print('verify       old needle 0, new text 1, md5 of written bytes matches name')
print('old chunk    left on disk:', os.path.getsize(src), 'bytes')

# re-point the entry chunk that imports it
ent = '/tmp/w164/assets/index-6fb2bce9.js'
e = open(ent, 'rb').read()
c = e.count(b'App-f6bc641d')
print('entry refs to old app chunk', c)
if c not in (1, 2):
    sys.exit('REFUSING: entry holds %d refs to App-f6bc641d, expected 1 (import) or 2 (import plus preload dep)' % c)
e2 = e.replace(b'App-f6bc641d', name[:-3].encode())
print('refs after re-point', e2.count(b'App-f6bc641d'), '| refs to new name', e2.count(name[:-3].encode()))
assert e2.count(b'App-f6bc641d') == 0
assert e2.count(name[:-3].encode()) == c
open(ent, 'wb').write(e2)
print('entry re-pointed to', name[:-3], '| new entry bytes', len(e2), 'md5', hashlib.md5(e2).hexdigest())
print('entry resolves:', name[:-3].encode() in open(ent, 'rb').read())
