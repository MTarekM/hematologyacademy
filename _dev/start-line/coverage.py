#!/usr/bin/env python3
"""Coverage pop-up uses the same count as the Start Here line: the home pool sections plus MRCP
(loaded bank, else this device's last seen count in localStorage ha.mrcpN, else 8,779) and
USMLE Step 3 (1,925), and Step 2 CK (2,996) only if the pool has no Step 2 CK section.
Run from the repository root:
    python3 -I _dev/start-line/coverage.py
then: python3 -I _dev/offline/bump.py <next build>"""
import hashlib, json, sys

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]

BASE = 'assets/app-7e15703f0baaf996.js'
HELPER = ('function __haCov(m){try{if(!m||m.sumError||!Array.isArray(m.sections))return m;'
          'var k=0,b=window.__bankMemo;if(b&&Array.isArray(b.mrcp)&&b.mrcp.length){k=b.mrcp.length;try{localStorage.setItem("ha.mrcpN",String(k))}catch{}}'
          'else{try{k=+localStorage.getItem("ha.mrcpN")||0}catch{}k=Math.max(k,8779)}'
          'var s=m.sections.slice(),h=function(x){return s.some(function(y){return y.key===x})};'
          'if(!h("mrcp"))s.push({key:"mrcp",label:"MRCP",n:k});'
          'if(!h("usmle2"))s.push({key:"usmle2",label:"USMLE Step 2 CK",n:2996});'
          'if(!h("ug3"))s.push({key:"ug3",label:"USMLE Step 3",n:1925});'
          's.sort(function(x,y){return y.n-x.n});var t=0;s.forEach(function(x){t+=x.n});'
          'return Object.assign({},m,{sections:s,total:t})}catch{return m}}')
SPLICES = [
    ('function Ss({onClose:a}){', HELPER + 'function Ss({onClose:a}){'),
    ('let r=t2(),c=r.m,', 'let r=t2(),c=__haCov(r.m),'),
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
for line in ['%-42s # served app chunk (Coverage matches Start Here)' % new_chunk,
             '%-42s # ROLLBACK - app chunk before Coverage matched Start Here' % BASE]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]:
        keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(json.dumps({'chunk': new_chunk, 'bytes': len(out.encode('utf-8')) - len(base.encode('utf-8'))}))
