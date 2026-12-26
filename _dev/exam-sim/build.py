#!/usr/bin/env python3
"""z1082: real-exam mocks and MRCP in the Quick test. Run from the repository root:
    python3 -I _dev/exam-sim/build.py
1. Splices the served App chunk (each splice found exactly once, or refused) and writes
   assets/app-<first 16 hex of sha256>.js. The old chunk stays for rollback.
2. Adds the three entry splices that point the entry at the new chunk to
   _dev/offline/entry-splices.json (bump.py applies them and writes the new entry).
3. Writes exam-sim-<h16>.js from _dev/exam-sim/exam-sim.js and wires it in index.html.
Then run: python3 -I _dev/offline/bump.py z1082"""
import hashlib, json, re, sys

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]

BASE = 'assets/app-799d2b697dcfa4c1.js'
SPLICES = [
    # Exam hub track: official format, facts and sources (window.__haExamTrack in exam-sim)
    ('h=Ot.find(H=>H.id===r.track)||Ot[0]',
     'h=(window.__haExamTrack||(__t=>__t))(Ot.find(H=>H.id===r.track)||Ot[0])'),
    # Hub mock line: the real paper / block structure instead of "one way"
    ('h.mock.minutes?`, ${h.mock.minutes} minutes`:", no timer",", one way, no feedback until the end. Result is saved to your profile history."',
     'h.simLine?h.simLine:h.mock.minutes?`, ${h.mock.minutes} minutes`:", no timer",h.simLine?"":", one way, no feedback until the end. Result is saved to your profile history."'),
    ('". Read on 30 Nov 2026."', 'h.readOn||". Read on 30 Nov 2026."'),
    # The mock definition carries its track, so the simulator knows the exam
    ('i({items:f.slice(0,me),bands:h.bands,title:`${h.name}: mock exam`',
     'i({track:h.sim,items:f.slice(0,me),bands:h.bands,title:`${h.name}: mock exam`'),
    # Runner: a mock with a known track opens in the exam simulator; the result is saved
    # to the profile through the app's own addTest
    ('V(0),u.current=!1,E&&E.minutes&&(A.current=Date.now()+E.minutes*6e4,J(E.minutes*60)),v("run")},Y=(0,p.useRef)(!1)',
     'V(0),u.current=!1,E&&E.minutes&&(A.current=Date.now()+E.minutes*6e4,J(E.minutes*60)),E&&E.track&&window.__haExamSim&&window.__haExamSim(E,_,function(__r){l&&l.store.cur&&l.addTest(__r)})?v("setup"):v("run")},Y=(0,p.useRef)(!1)'),
    # Quick test: the MRCP deck joins the pool when MRCP is picked
    ('m=(0,p.useMemo)(()=>[...r,...c],[r,c])',
     '[__dk,__sdk]=(0,p.useState)(()=>window.__deckCache||null),m=(0,p.useMemo)(()=>__dk?[...r,...c,...__dk.filter(__x=>!c.includes(__x))]:[...r,...c],[r,c,__dk])'),
    ('[L,j]=(0,p.useState)("both")',
     '[L,j]=(0,p.useState)("both"),__dke=(0,p.useEffect)(()=>{!__dk&&/^mrcp/.test(L)&&window.__haLoadDeck&&window.__haLoadDeck().then(__d=>{__d&&__d.length&&__sdk(__d)})},[L,__dk])'),
    ('ie=(0,p.useMemo)(()=>m.filter(q=>(L==="both"||q.sec===L)',
     'ie=(0,p.useMemo)(()=>m.filter(q=>(L==="both"?!/^(mrcp|usmle[23])/.test(q.sec):q.sec===L)'),
    ('q(L==="ug","USMLE Step 1 only",()=>j("ug")),',
     'q(L==="ug","USMLE Step 1 only",()=>j("ug")),q(L==="mrcp1","MRCP Part 1 only",()=>j("mrcp1")),q(L==="mrcp2","MRCP Part 2 only",()=>j("mrcp2")),'),
    ('children:[ie.length," questions match these settings. "',
     'children:[/^mrcp/.test(L)&&!__dk?"Loading the MRCP questions... ":"",ie.length," questions match these settings. "'),
    # History labels: a saved mock names its exam; Quick tests name MRCP parts
    ('E=_=>`${_.scope==="tx"?"Transplant":_.scope==="ch"?"Clinical":_.scope==="ug"?"USMLE":"Both"}',
     'E=_=>_.title?_.title:`${_.scope==="mrcp1"?"MRCP Part 1":_.scope==="mrcp2"?"MRCP Part 2":_.scope==="tx"?"Transplant":_.scope==="ch"?"Clinical":_.scope==="ug"?"USMLE":"Both"}'),
    ('j=y=>y.scope==="tx"?"Transplant":y.scope==="ch"?"Clinical":"Mixed"',
     'j=y=>y.title?y.title:y.scope==="mrcp1"?"MRCP Part 1":y.scope==="mrcp2"?"MRCP Part 2":y.scope==="tx"?"Transplant":y.scope==="ch"?"Clinical":"Mixed"'),
]

ver = json.load(open('version.json'))
entry = rd(ver['entry'])
if BASE.split('/')[-1] not in entry:
    sys.exit('refused: the served entry does not import ' + BASE)
base = rd(BASE)
if hashlib.sha256(base.encode('utf-8')).hexdigest()[:16] != BASE[11:27]:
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

src = rd('_dev/exam-sim/exam-sim.js')
addon = 'exam-sim-%s.js' % h16(src)
wr(addon, src)
html = rd('index.html')
tag = '<script defer src="./%s"></script>' % addon
if re.search(r'<script defer src="\./exam-sim-[0-9a-f]{16}\.js"></script>', html):
    html = re.sub(r'<script defer src="\./exam-sim-[0-9a-f]{16}\.js"></script>', tag, html, count=1)
else:
    anchor = '<script defer src="./videos-'
    if html.count(anchor) != 1:
        sys.exit('refused: videos script tag not found once in index.html')
    html = html.replace(anchor, tag + anchor)
wr('index.html', html)
keep = rd('keep-list.txt').rstrip('\n').split('\n')
for line in ['%-42s # served app chunk (z1082, exam simulator hooks)' % new_chunk,
             '%-42s # ROLLBACK - app chunk before z1082' % BASE,
             '%-42s # named by the served page (script src, z1082)' % addon]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]:
        keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(json.dumps({'chunk': new_chunk, 'addon': addon, 'bytes': len(out.encode('utf-8')) - len(base.encode('utf-8'))}))
