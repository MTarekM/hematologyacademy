#!/usr/bin/env python3
"""Start Here line counts every question bank live, and pushed MD1/MD2 tab names lose their
"as of <date>" tail. Run from the repository root:
    python3 -I _dev/start-line/build.py
1. Splices the served App chunk (each splice found exactly once, or refused) and writes
   assets/app-<first 16 hex of sha256>.js. The old chunk stays for rollback.
2. Adds the entry splices that point the entry at the new chunk to
   _dev/offline/entry-splices.json (bump.py applies them and writes the new entry).
Then run: python3 -I _dev/offline/bump.py <next build>

The line: home pool (transplant, clinical hematology, USMLE Step 1, counted from the pool the
screen already holds) + MRCP (the members' MRCP bank once it has loaded, open additions
included) + USMLE Step 2 CK (2,996) and Step 3 (1,925), the two fixed served banks counted in
served-counts.json, unless the pool already holds Step 2 CK rows."""
import hashlib, json, sys

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]

BASE = 'assets/app-5d098c53198b3609.js'
S2CK, S3 = 2996, 1925

HELPERS = (
    'function __haNoDate(a){try{return String(a==null?"":a).replace(/,?\\s*as of \\d{1,2}\\s+'
    '(?:January|February|March|April|May|June|July|August|September|October|November|December)'
    '(?:\\s+\\d{4})?\\s*$/i,"")}catch{return a}}'
    'function __haStartLine(f,Z,m){try{if(!Z)return"\u2026 questions. Answers show right away.";'
    'var c={};for(var q of f||[]){var s=String(q&&q.sec||"ug");c[s]=(c[s]||0)+1}'
    'var t=Z,p=[];if(c.ch)p.push("clinical hematology");if(c.tx)p.push("transplant");'
    'if(m>0){t+=m;p.push("MRCP")}'
    'if(!c.usmle2)t+=%d;t+=%d;p.push(c.ug?"all three USMLE Steps":"USMLE Step 2 CK and Step 3");'
    'var j=p.length>1?p.slice(0,-1).join(", ")+" and "+p[p.length-1]:p[0];'
    'return t.toLocaleString()+" questions across "+j+", morphology included. Answers show right away."'
    '}catch{return(Z?Z.toLocaleString():"\u2026")+" questions. Answers show right away."}}' % (S2CK, S3))
HOOK = ('[__mrv,__smrv]=(0,p.useState)(0),__mre=(0,p.useEffect)(()=>{let __n=0,__f=()=>{try{let __b=window.__bankMemo;'
        '__smrv(__b&&Array.isArray(__b.mrcp)?__b.mrcp.length:0)}catch{}},__iv=setInterval(()=>{__f();if(++__n>90)clearInterval(__iv)},2000);'
        '__f();try{window.addEventListener("qb-packs",__f)}catch{}'
        'return()=>{clearInterval(__iv);try{window.removeEventListener("qb-packs",__f)}catch{}}},[]),')
G4 = 'function G4({build:a,Card:i,onModules:o,onTest:t,init:n,onInitDone:l,mode:r}){let c=ra(),'
SPLICES = [
    (G4, HELPERS + G4 + HOOK),
    ('children:[Z?Z.toLocaleString():"\u2026"," questions across transplant, clinical hematology and USMLE Step 1, morphology included. Answers show right away."]',
     'children:[__haStartLine(f,Z,__mrv)]'),
    # pushed MD1/MD2 sets: no date in new names, and old names shown without it
    ('+", as of "+P}', '}'),
    ('label:T.name,on:', 'label:__haNoDate(T.name),on:'),
    ('label:R.name,on:', 'label:__haNoDate(R.name),on:'),
    ('name:(__t&&__t.name)||"Tab"', 'name:__haNoDate((__t&&__t.name)||"Tab")'),
    ('z(H&&H.data?H.data:[])',
     'z(H&&H.data?H.data.map(function(__r){return Object.assign({},__r,{name:__haNoDate(__r.name)})}):[])'),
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
for line in ['%-42s # served app chunk (Start Here line counts all banks, MD tab names undated)' % new_chunk,
             '%-42s # ROLLBACK - app chunk before the Start Here line fix' % BASE]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]:
        keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(json.dumps({'chunk': new_chunk, 'bytes': len(out.encode('utf-8')) - len(base.encode('utf-8'))}))
