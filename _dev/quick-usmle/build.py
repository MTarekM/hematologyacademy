"""Quick test (Progress Test): USMLE Step 2 CK and Step 3 chips beside MRCP Part 1 and 2.
The deck (window.__haLoadDeck, exam-sim) also loads for these two; a deck section is added only
when the bank pool has no section of that name, so Step 2 CK items already in the pool are not
doubled. "Both" is again the bank pool plus mock items, as before z1082. In the Exam hub the same rule stops deck sections being counted twice. Saved-test labels name the two steps. Run from the repository root:
    python3 -I _dev/quick-usmle/build.py
then: python3 -I _dev/offline/bump.py <next build>"""
import hashlib, json, sys

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]

BASE = 'assets/app-4f7f802f656d7904.js'
SPLICES = [
    ('q(L==="mrcp2","MRCP Part 2 only",()=>j("mrcp2")),',
     'q(L==="mrcp2","MRCP Part 2 only",()=>j("mrcp2")),q(L==="usmle2","USMLE Step 2 CK only",()=>j("usmle2")),q(L==="usmle3","USMLE Step 3 only",()=>j("usmle3")),'),
    ('__dke=(0,p.useEffect)(()=>{!__dk&&/^mrcp/.test(L)',
     '__dke=(0,p.useEffect)(()=>{!__dk&&/^(mrcp|usmle[23])/.test(L)'),
    ('children:[/^mrcp/.test(L)&&!__dk?"Loading the MRCP questions... ":""',
     'children:[/^(mrcp|usmle[23])/.test(L)&&!__dk?"Loading these questions... ":""'),
    ('...__dk.filter(__x=>!c.includes(__x))',
     '...(()=>{let __s=new Set(r.map(__y=>__y.sec));return __dk.filter(__x=>!c.includes(__x)&&!__s.has(__x.sec))})()'),
    # Exam hub pool: a deck section joins only when the pool has no section of that name, so
    # Step 2 CK (already in the bank) and deck items the Quick test already added are not doubled
    ('k=(0,p.useMemo)(()=>(o?a.concat(o):a)',
     'k=(0,p.useMemo)(()=>(o?a.concat((()=>{let __s=new Set(a.map(__y=>__y.sec));return o.filter(__x=>!__s.has(__x.sec))})()):a)'),
    # "Both" means the bank pool and mock items again (as before z1082), never deck sections
    ('[r,c,__dk])', '[r,c,__dk]),__rc=(0,p.useMemo)(()=>new Set([...r,...c]),[r,c])'),
    ('L==="both"?!/^(mrcp|usmle[23])/.test(q.sec):q.sec===L', 'L==="both"?__rc.has(q):q.sec===L'),
    ('E=_=>_.title?_.title:`${_.scope==="mrcp1"?"MRCP Part 1":_.scope==="mrcp2"?"MRCP Part 2":',
     'E=_=>_.title?_.title:`${_.scope==="mrcp1"?"MRCP Part 1":_.scope==="mrcp2"?"MRCP Part 2":_.scope==="usmle2"?"USMLE Step 2 CK":_.scope==="usmle3"?"USMLE Step 3":'),
    ('j=y=>y.title?y.title:y.scope==="mrcp1"?"MRCP Part 1":y.scope==="mrcp2"?"MRCP Part 2":',
     'j=y=>y.title?y.title:y.scope==="mrcp1"?"MRCP Part 1":y.scope==="mrcp2"?"MRCP Part 2":y.scope==="usmle2"?"USMLE Step 2 CK":y.scope==="usmle3"?"USMLE Step 3":'),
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
for line in ['%-42s # served app chunk (Quick test Step 2 CK and Step 3)' % new_chunk,
             '%-42s # ROLLBACK - app chunk before Quick test Step 2 CK and Step 3' % BASE]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]:
        keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(json.dumps({'chunk': new_chunk, 'bytes': len(out.encode('utf-8')) - len(base.encode('utf-8'))}))
