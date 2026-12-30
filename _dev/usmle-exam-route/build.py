"""USMLE module Exam mode buttons (Step 1 section, Step 2 CK / Step 3 tab): the block view lh
called _a() (a style object) where the profile hook ra() was meant, so opening it threw
"_a is not a function" and blanked the app. Now lh calls ra(), and on opening it hands a shuffled
real-length set of that step's questions to the exam simulator (window.__haExamSim, the Exam hub's
real-format mock: usmle1 280, usmle2 316, usmle3 232) and closes itself; the result is saved with
the profile's addTest. A block exam already in progress on the device keeps the old view, and so
does any case where the simulator is missing or refuses. Run from the repository root:
    python3 -I _dev/usmle-exam-route/build.py
then: python3 -I _dev/offline/bump.py <next build>"""
import hashlib, json, sys

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]

BASE = 'assets/app-3de6a9d358d515be.js'
ROUTE = ('__hsim=(0,se.useEffect)(()=>{try{if(!window.__haExamSim||g&&!g.submitted)return;'
         'let __t=h==="2CK"?"usmle2":h==="3"?"usmle3":"usmle1",__c=h==="2CK"?"usmle2":h==="3"?"usmle3":"ug",'
         '__b=h==="2CK"?"USMLE Step 2 CK":h==="3"?"USMLE Step 3":"USMLE Step 1",__n=h==="2CK"?316:h==="3"?232:280,'
         '__e=bi(a).map(y=>{let q=y&&y.q?y.q:na(y)||y;return q&&Array.isArray(q.options)&&q.options.length>1'
         '?{q,sec:__c,grp:y&&(y.grp||y.system||y.chapter)||__b,morph:!1,extra:y&&y.extra||null}:null}).filter(Boolean).slice(0,__n);'
         'window.__haExamSim({track:__t},__e,function(__r){F&&F.store&&F.store.cur&&F.addTest&&F.addTest(__r)})&&i&&i()}catch(__x){}},[])')
SPLICES = [
    ('F=_a(),J=(0,se.useMemo)', 'F=ra(),' + ROUTE + ',J=(0,se.useMemo)'),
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
for line in ['%-42s # served app chunk (USMLE Exam mode opens the real-format mock)' % new_chunk,
             '%-42s # ROLLBACK - app chunk before the USMLE Exam mode fix' % BASE]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]:
        keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(json.dumps({'chunk': new_chunk, 'bytes': len(out.encode('utf-8')) - len(base.encode('utf-8'))}))
