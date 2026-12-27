#!/usr/bin/env python3
"""MRCP (and Step 2 CK / Step 3 pack rows) vanished under the "Short stem" Question style.
Pack rows reach the screen through na(), which gave every row tag "Clinical case", so the
"short" filter hid the whole bank ("0 shown: 8,779 hidden by Question style").
Fix: na() classifies an untagged pack row with the app's own To() classifier, as pool rows are,
and a one-time reset moves a saved "short" filter back to "all" (the saved choice was made while
it hid every MRCP item). Run from the repository root:
    python3 -I _dev/style-filter/build.py
then python3 -I _dev/offline/bump.py <next build>"""
import hashlib, json, sys

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]

BASE = 'assets/app-8091ccb4504c2910.js'
SPLICES = [
    ('tag:a.tag||"Clinical case"', 'tag:a.tag||(typeof To=="function"?To(a):"Clinical case")'),
    ('let a=typeof localStorage<"u"?localStorage.getItem(bm):null;',
     'let a=typeof localStorage<"u"?localStorage.getItem(bm):null;try{if(a==="short"&&!localStorage.getItem("qb-style-reset-z1099")){a="all";localStorage.setItem(bm,"all")}localStorage.setItem("qb-style-reset-z1099","1")}catch{}'),
]
ver = json.load(open('version.json'))
entry = rd(ver['entry'])
if BASE.split('/')[-1] not in entry:
    sys.exit('refused: the served entry does not import ' + BASE)
base = rd(BASE)
if h16(base) != BASE[11:27]:
    sys.exit('refused: base chunk bytes do not match its name')
out = base
for old, new in SPLICES:
    n = out.count(old)
    if n != 1:
        sys.exit('refused: splice found %d times: %s' % (n, old[:70]))
    out = out.replace(old, new)
new_chunk = 'assets/app-%s.js' % h16(out)
wr(new_chunk, out)
old_name, new_name = BASE.split('/')[-1], new_chunk.split('/')[-1]

sp_path = '_dev/offline/entry-splices.json'
sp = json.load(open(sp_path))
sp = [r for r in sp if not (r[1] and old_name in r[1] and new_name not in r[1])]
want = [
    ('m.f=["./%s"' % old_name, 'm.f=["./%s"' % new_name),
    ('let qt=await Ra(()=>Gt(()=>ut(()=>Be(()=>import("./%s")' % old_name, 'let qt=await Ra(()=>Gt(()=>ut(()=>Be(()=>import("./%s")' % new_name),
    ('.catch(function(){return Be(()=>import("./%s")' % old_name, '.catch(function(){return Be(()=>import("./%s")' % new_name),
]
for a, b in want:
    if entry.count(a) != 1 and entry.count(b) != 1:
        sys.exit('refused: entry splice not found once: ' + a[:60])
    if [a, b] not in sp:
        sp.append([a, b])
wr(sp_path, json.dumps(sp, indent=1, ensure_ascii=False) + '\n')
keep = rd('keep-list.txt').rstrip('\n').split('\n')
for line in ['%-42s # served app chunk (MRCP shows under every Question style)' % new_chunk,
             '%-42s # ROLLBACK - app chunk before the Question style fix' % BASE]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]:
        keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(json.dumps({'chunk': new_chunk, 'bytes': len(out.encode('utf-8')) - len(base.encode('utf-8'))}))
