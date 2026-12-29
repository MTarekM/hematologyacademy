"""One-shot chunk splice: adds "Fast track" as a third choice in the bank's "Show questions:" origin filter.
With it chosen, a question shows only if the readiness add-on's window.__haFastHas(q) says it is in the
fast track. Also exposes window.__haOrigin {get,set,ping} so the add-on can refresh views once its fast
sets are ready. Run from the repo root:
    python3 -I _dev/readiness/fast-origin.py
then python3 -I _dev/offline/bump.py <next build>. Refuses if the served chunk is not BASE."""
import hashlib, json, sys
def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]
BASE = 'assets/app-a566a7013cf7b44d.js'
S = [
 ('Di=(a,i)=>a==="both"||a==="supplied"===i,',
  'Di=(a,i,q)=>a==="fast"?(q?!!(window.__haFastHas&&window.__haFastHas(q)):!0):a==="both"||a==="supplied"===i,', 1),
 ('return!Di(t,Qa(a))||!xi(n,Ra(a))?null:', 'return!Di(t,Qa(a),a)||!xi(n,Ra(a))?null:', 1),
 ('Di(x,Qa(y))&&xi(f,Ra(y))', 'Di(x,Qa(y),y)&&xi(f,Ra(y))', 1),
 ('Di(k,Qa(V))&&xi(u,Ra(V))', 'Di(k,Qa(V),V)&&xi(u,Ra(V))', 1),
 ('!a.some(c=>Di(t,Qa(na(c))))', '!a.some(c=>Di(t,Qa(na(c)),na(c)))', 2),
 ('(a==="generated"||a==="supplied"||a==="both")&&(fs=a)', '(a==="generated"||a==="supplied"||a==="both"||a==="fast")&&(fs=a)', 1),
 ('function Pl(){return bs||fs}', 'function Pl(){return bs||fs}try{window.__haOrigin={get:Pl,set:a=>_t(a),ping:function(){ci.forEach(function(i){i()})}}}catch{}', 1),
 ('onClick:()=>_t("supplied"),children:"From a source book only"}),',
  'onClick:()=>_t("supplied"),children:"From a source book only"}),(0,e.jsx)("button",{type:"button",style:o(a==="fast"),onClick:()=>_t("fast"),children:"Fast track"}),', 1),
 ('children:"HaemAcademy = written for this bank. From a source book = taken from a source book or deck."',
  'children:"HaemAcademy = written for this bank. From a source book = taken from a source book or deck. Fast track = the shortest set that covers your exam\'s blueprint (choose the exam under Exam readiness)."', 1),
]
ver = json.load(open('version.json'))
entry = rd(ver['entry'])
if BASE.split('/')[-1] not in entry: sys.exit('refused: the served entry does not import ' + BASE)
base = rd(BASE)
if h16(base) != BASE[11:27]: sys.exit('refused: base chunk bytes do not match its name')
out = base
for a, b, n in S:
    if out.count(a) != n: sys.exit('refused: splice found %d times (want %d): %s' % (out.count(a), n, a[:60]))
    out = out.replace(a, b)
new_chunk = 'assets/app-%s.js' % h16(out); wr(new_chunk, out)
old_name, new_name = BASE.split('/')[-1], new_chunk.split('/')[-1]
sp_path = '_dev/offline/entry-splices.json'; sp = json.load(open(sp_path))
sp = [r for r in sp if not (r[1] and old_name in r[1] and new_name not in r[1])]
for a, b in [('m.f=["./%s"' % old_name, 'm.f=["./%s"' % new_name),
             ('let qt=await Ra(()=>Gt(()=>ut(()=>Be(()=>import("./%s")' % old_name, 'let qt=await Ra(()=>Gt(()=>ut(()=>Be(()=>import("./%s")' % new_name),
             ('.catch(function(){return Be(()=>import("./%s")' % old_name, '.catch(function(){return Be(()=>import("./%s")' % new_name)]:
    if entry.count(a) != 1 and entry.count(b) != 1: sys.exit('refused: entry splice not found once: ' + a[:60])
    if [a, b] not in sp: sp.append([a, b])
wr(sp_path, json.dumps(sp, indent=1, ensure_ascii=False) + '\n')
keep = rd('keep-list.txt').rstrip('\n').split('\n')
for line in ['%-42s # served app chunk (Fast track choice in Show questions)' % new_chunk,
             '%-42s # ROLLBACK - app chunk before the Fast track choice' % BASE]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]: keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(json.dumps({'chunk': new_chunk, 'bytes': len(out.encode('utf-8')) - len(base.encode('utf-8'))}))
