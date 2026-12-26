#!/usr/bin/env python3
"""PACES tile in Browse > MRCP: show the real number of PACES pages and open the PACES tab of
Lectures and guidelines (the app's own Review screen, opened on its PACES pill). Run from the
repository root:
    python3 -I _dev/paces-link/build.py
1. Splices the served App chunk (each splice found exactly once, or refused) and writes
   assets/app-<first 16 hex of sha256>.js. The old chunk stays for rollback.
2. Adds the entry splices that point the entry at the new chunk to
   _dev/offline/entry-splices.json (bump.py applies them and writes the new entry).
Then run: python3 -I _dev/offline/bump.py <next build>"""
import hashlib, json, sys

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]

BASE = 'assets/app-ec79cca4ea5e48f3.js'
WAIT = ('[__plv,__splv]=(0,p.useState)(0),__plve=(0,p.useEffect)(()=>{let __T=()=>__splv(__x=>__x+1);'
        'try{window.__waitD&&window.__waitD("data/lectures").then(__T).catch(()=>{})}catch{}'
        'try{window.addEventListener("qb-packs",__T)}catch{}'
        'return()=>{try{window.removeEventListener("qb-packs",__T)}catch{}}},[]),')
SPLICES = [
    # Review screen can be opened on a named group (pill)
    ('function ud({onBack:a,initialKey:i,groups:o}){',
     'function ud({onBack:a,initialKey:i,groups:o,grp:__g0}){'),
    ('let P=i?qi.find(S=>S.key===i||Ki(S.key)===Ki(i)):null;if(P&&P.grp)return P.grp;',
     'if(__g0)return __g0;let P=i?qi.find(S=>S.key===i||Ki(S.key)===Ki(i)):null;if(P&&P.grp)return P.grp;'),
    # MRCP panel re-renders when the lecture catalogue arrives (it loads after the app opens)
    ('function Q4(){let a=ra(),', 'function Q4(){let a=ra(),' + WAIT),
    # PACES count from the lecture catalogue the Lectures tab uses (was read from the progress store)
    ('S=0;try{S=(a||[]).filter(y=>y&&y.grp==="PACES").length}catch{S=0}',
     'S=0;try{S=qi.filter(y=>y&&y.grp==="PACES").length}catch{S=0}'),
    # PACES opens the Lectures and guidelines screen on its PACES tab; Back returns to Part 1
    ('t==="paces"?(0,e.jsx)(Z4,{}):',
     't==="paces"?(0,e.jsx)(ud,{grp:"PACES",onBack:()=>{n(1),r(""),J("__auto")}}):'),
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
# Rules that pointed the entry at the old chunk are superseded (they would refuse once the
# entry names the new chunk).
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
for line in ['%-42s # served app chunk (MRCP PACES tile opens PACES lectures)' % new_chunk,
             '%-42s # ROLLBACK - app chunk before the PACES tile link' % BASE]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]:
        keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(json.dumps({'chunk': new_chunk, 'bytes': len(out.encode('utf-8')) - len(base.encode('utf-8'))}))
