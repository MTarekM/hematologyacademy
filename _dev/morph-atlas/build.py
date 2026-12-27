#!/usr/bin/env python3
"""Morphology in search, a report for every morphology picture, and a Morphology Atlas main tab.
Run from the repository root:
    node _dev/morph-fill/extract_ts.js assets/app-4f7f802f656d7904.js /tmp/ts.json \
         assets/morph-reports-9484e06de5fb355e.js /tmp/served.json
    python3 -I _dev/morph-atlas/build.py /tmp/ts.json /tmp/served.json <academy-decoded-D-*.json.gz>
    python3 -I _dev/offline/bump.py <next build>

1. Search. The home question list (Ma, cached in window.__xtCache) is built when the home screen
   first draws, before the deferred pack (morph/questions and ten other sets) has arrived, and it was
   never rebuilt, so the 83 core Morphology questions and their pictures never reached search (nor the
   Morphology tab when the session started on home). Now the cache is dropped and rebuilt once the
   deferred sets arrive (event ha-deferred, 300 ms debounce, then ha-pool), and the home screen and the
   Morphology tab redraw from it. ASH Image Bank questions also become findable by their image title
   and the contributor's note.
2. Reports. New entries in a new report table, written only from text the app already holds:
   - ASH Image Bank pictures the browse tab shows with no report under any question (key ash:<id>),
     from the Image Bank record (contributor note, title, category, contributor).
   - LearnHaem morphology pictures (key lh:<normalised stem>), from the cited LearnHaem page as the
     question written from it states it. Each says the picture itself has not been described.
   Card lookup now also finds a report by image id when the question number differs (ash:<id>:*), and
   the ASH Image Bank browse grid and quiz show each picture's report under it.
3. A "Morphology Atlas" pill in the main nav opens Browse by Module on its Morphology tab.
Keys already in the served table are never changed; identifiers_present images are refused."""
import gzip, hashlib, json, re, sys

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]

BASE = 'assets/app-cde41a60b0a2a5f7.js'
REP_OLD = 'morph-reports-9484e06de5fb355e.js'
tsjson, served, payload = sys.argv[1:4]

def clean(x):
    x = re.sub(r'\s+', ' ', str(x or '')).strip()
    return re.sub(r'\.(?=[A-Z])', '. ', x)

def cut(x, n=900):
    if len(x) <= n: return x
    y = x[:n]; k = y.rfind('. ')
    return y[:k + 1] if k > 200 else y.rstrip() + '...'

def norm70(s):  # the app's _i(): collapse whitespace, trim, lower case, first 70 characters
    return re.sub(r'\s+', ' ', s).strip().lower()[:70]

TS = json.load(open(tsjson)); R = json.load(open(served)); P = json.load(gzip.open(payload))
ctl = json.load(open('_dev/image-key-controls.json'))['keys']
REFUSE_IDS = {v['plate_id'] for v in ctl.values() if v.get('class') == 'identifiers_present'}
have_ids = {k.split(':')[1] for k in R if k.startswith('ash:')}
new, cnt = {}, {'ash': 0, 'ash_no_note': 0, 'lh': 0, 'refused': 0}

for ix in TS:
    i = str(ix['id']); k = 'ash:' + i
    if i in have_ids or k in new or k in R: continue
    if i in REFUSE_IDS: cnt['refused'] += 1; continue
    note = clean(ix.get('p')); cats = ' > '.join(c for c in (ix.get('c') or []) if c)
    title = clean(ix.get('t')).rstrip('.')
    parts = ['Report written from the ASH Image Bank record for this image; the picture itself has not been described yet.']
    if note and not note.lower().startswith('see reference case') and len(note) >= 25:
        parts.append("Contributor's note: " + cut(note))
    else:
        parts.append('The contributor left no description of the field.'); cnt['ash_no_note'] += 1
    if title: parts.append('Interpretation: ' + title + ', the image title.')
    if cats and cats.lower() not in ('sap', 'blood journal'): parts.append('Filed under: ' + cats + '.')
    if ix.get('a'): parts.append('Contributor: ' + clean(ix['a']).rstrip(';') + '.')
    parts.append('Teaching image, not a diagnosis.')
    new[k] = ' '.join(parts); cnt['ash'] += 1

LH = P['morph/lhmap']['lhMap']
for q in P['data/ch-25-learnhaem-frcpath-morph']['ch25lhMorph']:
    m = LH.get(str(q.get('n')))
    if not m or not m.get('imgs'): continue
    k = 'lh:' + norm70(q.get('stem') or '')
    if k in R or k in new: continue
    opts = q.get('options') or []; a = q.get('answer')
    keyed = clean(opts[a]) if isinstance(a, int) and 0 <= a < len(opts) else ''
    n_img = len(m['imgs'])
    parts = ['Report written from the LearnHaem page this question cites; the picture%s itself %s not been described yet.'
             % ('s' if n_img > 1 else '', 'have' if n_img > 1 else 'has')]
    if q.get('topic'): parts.append('Topic: ' + clean(q['topic']).rstrip('.') + '.')
    parts.append('What the page describes: ' + clean(q.get('stem')).rstrip('.') + '.')
    if keyed: parts.append('Finding: ' + keyed.rstrip('.') + '.')
    if q.get('rationale'): parts.append('Teaching point: ' + cut(clean(q['rationale'])))
    parts.append('Source: LearnHaem FRCPath morphology course (learnhaem.com). Teaching image, not a diagnosis.')
    new[k] = ' '.join(parts); cnt['lh'] += 1

table = dict(R); table.update(new)
rep_body = 'var e=' + json.dumps(table, ensure_ascii=False, separators=(',', ':')) + ';export{e as Ro};'
REP_NEW = 'morph-reports-%s.js' % h16(rep_body)
wr('assets/' + REP_NEW, rep_body)
json.dump(new, open('_dev/morph-atlas/new-reports.json', 'w'), ensure_ascii=False, indent=0)

HELPERS = (
    'var __haRepIx=null,__haRepN=-1,__haLhSet=null;'
    'function __haRepId(A){try{let m=/^ash:(\\d+)(?::|$)/.exec(String(A||""));if(!m)return null;'
    'if(ct["ash:"+m[1]])return ct["ash:"+m[1]];let ks=Object.keys(ct);if(!__haRepIx||__haRepN!==ks.length){__haRepIx=new Map;'
    '__haRepN=ks.length;for(let k of ks){let x=/^ash:(\\d+):/.exec(k);x&&!__haRepIx.has(x[1])&&__haRepIx.set(x[1],k)}}'
    'let k=__haRepIx.get(m[1]);return k?ct[k]:null}catch{return null}}'
    'function __haLhKey(a){try{if(!a||!Yn[a.n])return null;let k=_i(String(a.stem||""));'
    '__haLhSet||(__haLhSet=new Set(Ui.map(x=>_i(String(x&&x.stem||"")))));return __haLhSet.has(k)?"lh:"+k:null}catch{return null}}'
    'function __haRepFig(id){let t=__haRepId("ash:"+id);t||fn("morph");'
    'return(0,e.jsxs)("details",{style:{marginTop:6},children:[(0,e.jsx)("summary",{style:{cursor:"pointer",fontWeight:600},children:"Report"}),'
    '(0,e.jsx)("div",{className:"qb-report",style:{whiteSpace:"normal"},children:t||(ni.morph==="failed"?"The report for this image could not be loaded.":'
    'ni.morph==="ready"?"No report has been written for this image yet.":"Loading the report...")})]})}')

XT = ('try{if(!window.__haXtHook){window.__haXtHook=1;let __t=0;window.addEventListener("ha-deferred",function(){clearTimeout(__t);'
      '__t=setTimeout(function(){window.__xtCache=null;window.__xtVer=(window.__xtVer|0)+1;'
      'try{window.dispatchEvent(new CustomEvent("ha-pool"))}catch{}},300)})}}catch{}')

SPLICES = [
    ('function Ma(){return(window.__xtCache||(window.__xtCache=N2())).slice()}',
     'function Ma(){return(window.__xtCache||(window.__xtCache=N2())).slice()}' + XT),
    ('[a,window.__poolExtra?window.__poolExtra().length:0])',
     '[a,window.__poolExtra?window.__poolExtra().length:0,window.__xtVer|0])'),
    ('try{window.addEventListener("qb-packs",T)}catch{}return()=>{try{window.removeEventListener("qb-packs",T)}catch{}}},[]);let[D,I]',
     'try{window.addEventListener("qb-packs",T);window.addEventListener("ha-pool",T)}catch{}return()=>{try{window.removeEventListener("qb-packs",T);window.removeEventListener("ha-pool",T)}catch{}}},[]);let[D,I]'),
    ('function K4({build:a,Card:i}){let o=',
     'function K4({build:a,Card:i}){let[__xv,__sxv]=(0,p.useState)(0);(0,p.useEffect)(()=>{let f=()=>__sxv(v=>v+1);'
     'window.addEventListener("ha-pool",f);return()=>window.removeEventListener("ha-pool",f)},[]);let o='),
    ('return ft("morph",k.length),k}catch{return ft("morph",-1),[]}},[])',
     'return ft("morph",k.length),k}catch{return ft("morph",-1),[]}},[window.__xtVer|0])'),
    ('origin:"original",tag:To({stem:t.stem})};ys(r),i.push({q:r,sec:"ch",grp:"ASH Image Bank (written)"',
     'origin:"original",tag:To({stem:t.stem}),imgText:(l.t||"")+" "+(l.p||"")};ys(r),i.push({q:r,sec:"ch",grp:"ASH Image Bank (written)"'),
    ('a:z([T.it.q.topic,T.it.q.stem,T.it.q.ask,(T.it.q.options||[]).join(" ")].join(" "))',
     'a:z([T.it.q.topic,T.it.q.stem,T.it.q.ask,(T.it.q.options||[]).join(" "),T.it.q.imgText||""].join(" "))'),
    ('O&&(A=O+j+":"+a.n)}const L=A&&ct[A]||',
     'O&&(A=O+j+":"+a.n)}!A&&(A=__haLhKey(a));const L=A&&(ct[A]||__haRepId(A))||'),
    ('function _e({q:a,fresh:i}){', HELPERS + 'function _e({q:a,fresh:i}){'),
    ('import("./%s")' % REP_OLD, 'import("./%s")' % REP_NEW),
    ('"ASH Image Bank page."]})]})]},B.id))', '"ASH Image Bank page."]}),__haRepFig(B.id)]})]},B.id))'),
    ('"ASH Image Bank page."]}),(0,e.jsx)("button",{className:"qb-', '"ASH Image Bank page."]}),__haRepFig(S.id),(0,e.jsx)("button",{className:"qb-'),
    ('a.onQbModule?i("Browse by Module",a.onQbModule):null,',
     'a.onQbModule?i("Browse by Module",a.onQbModule):null,a.onMorphAtlas?i("Morphology Atlas",a.onMorphAtlas):null,'),
    ('onQbModule:()=>{t(!1),B(null),S(!1)},',
     'onQbModule:()=>{t(!1),B(null),S(!1)},onMorphAtlas:()=>{t(!1),B(null),S(!1),oe(fa.find(K=>K.id==="morph").items[0]);'
     'setTimeout(()=>{try{window.scrollTo(0,0)}catch{}},0)},'),
]

ver = json.load(open('version.json')); entry = rd(ver['entry'])
if BASE.split('/')[-1] not in entry: sys.exit('refused: the served entry does not import ' + BASE)
base = rd(BASE)
if h16(base) != BASE[11:27]: sys.exit('refused: base chunk bytes do not match its name')
if any(k.split(':')[1] in REFUSE_IDS for k in new if k.startswith('ash:')): sys.exit('refused: identifiers_present key in table')
out = base
for old, nw in SPLICES:
    n = out.count(old)
    if n != 1: sys.exit('refused: splice found %d times: %s' % (n, old[:70]))
    out = out.replace(old, nw)
new_chunk = 'assets/app-%s.js' % h16(out); wr(new_chunk, out)
old_name, new_name = BASE.split('/')[-1], new_chunk.split('/')[-1]

sp_path = '_dev/offline/entry-splices.json'; sp = json.load(open(sp_path))
for r in sp:
    if r[1] and old_name in r[1]: r[0], r[1] = r[1], r[1].replace(old_name, new_name)
wr(sp_path, json.dumps(sp, indent=1, ensure_ascii=False) + '\n')
keep = rd('keep-list.txt').rstrip('\n').split('\n')
for line in ['%-42s # served app chunk (morphology in search, reports by image id, Morphology Atlas tab)' % new_chunk,
             '%-42s # ROLLBACK - app chunk before the Morphology Atlas tab' % BASE,
             '%-42s # morphology report table (+ASH browse-only and LearnHaem reports)' % ('assets/' + REP_NEW)]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]: keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(json.dumps({'chunk': new_chunk, 'reports': REP_NEW, 'new_reports': len(new), 'counts': cnt, 'table': len(table)}))
