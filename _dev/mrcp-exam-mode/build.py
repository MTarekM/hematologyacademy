"""MRCP question bank: an Exam mode button for Part 1 and Part 2 (owner's ask, 30 Dec), like the
USMLE ones. It sits above Blitz in the MRCP module (Q4) and hands a shuffled real-length set of that
part's questions (200: two papers of 100 in 3 hours each, or all there are) to window.__haExamSim, the
Exam hub's real-format MRCP mock (tracks mrcp1 / mrcp2); the result is saved with the profile's
addTest. Hidden on PACES and when the simulator is missing. Run from the repository root:
    python3 -I _dev/mrcp-exam-mode/build.py
then: python3 -I _dev/offline/bump.py <next build>"""
import hashlib, json, sys

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]

BASE = 'assets/app-d36417115562f36f.js'
BTN = ('(t===1||t===2)&&x.length&&window.__haExamSim?(0,e.jsx)("div",{style:{margin:"2px 0 8px"},children:'
       '(0,e.jsx)("button",{type:"button",className:"qb-toggle",onClick:()=>{try{'
       'let __e=bi(x).map(y=>{let q=na(y);return q&&Array.isArray(q.options)&&q.options.length>1'
       '?{q,sec:"mrcp"+t,grp:y&&y.system||"MRCP Part "+t,morph:!1,extra:null}:null}).filter(Boolean).slice(0,200);'
       '__e.length&&window.__haExamSim({track:"mrcp"+t},__e,function(__r){a&&a.store&&a.store.cur&&a.addTest&&a.addTest(__r)})'
       '}catch(__x){}},children:"Exam mode · "+Math.min(200,x.length)+" questions"})}):null,')
ANCHOR = 'L.length?(0,e.jsx)(mi,{target:{label:F||"All systems",items:L},label:"Blitz "+L.length+" questions"}):null,t==="paces"?'
SPLICES = [
    (ANCHOR, BTN + ANCHOR),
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
for line in ['%-42s # served app chunk (MRCP Exam mode button)' % new_chunk,
             '%-42s # ROLLBACK - app chunk before the MRCP Exam mode button' % BASE]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]:
        keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(json.dumps({'chunk': new_chunk, 'bytes': len(out.encode('utf-8')) - len(base.encode('utf-8'))}))
