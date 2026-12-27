#!/usr/bin/env python3
"""Morphology tab pictures: look the picture up when the card draws, not once at start-up.
Run from the repository root:  python3 -I _dev/morph-img/build.py && python3 -I _dev/offline/bump.py <next>
The Morphology questions (morph/questions and the two decks) took their picture from T2, a copy of the
image stores made once when the app chunk starts. A store that arrives later (the deferred pack) never
reached that copy, so every card in the "Morphology" source drew no picture. Now a small component reads
window.__D's morph/images, morph/deck and morph/deck2 stores at draw time, redraws when packs arrive, and
says so plainly when a picture has not loaded."""
import hashlib, json, sys
def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]
BASE = 'assets/app-e11ab2db055163a5.js'
HELP = ('function __haMorphSrc(k){try{let D=window.__D||{},a=D["morph/images"],b=D["morph/deck"],c=D["morph/deck2"],'
        'r=(a&&a.morphImages&&a.morphImages[k])||(b&&b.deckMorphImages&&b.deckMorphImages[k])||(c&&c.deck2Images&&c.deck2Images[k])||T2[k];'
        'return r&&r.src?r.src:null}catch{return null}}'
        'function __HaMorphImg({k:a}){let[,s]=(0,p.useState)(0);(0,p.useEffect)(()=>{let f=()=>s(v=>v+1);'
        'window.addEventListener("qb-packs",f);window.addEventListener("ha-deferred",f);let n=0,iv=setInterval(()=>{f();++n>20&&clearInterval(iv)},1500);'
        'return()=>{clearInterval(iv);window.removeEventListener("qb-packs",f);window.removeEventListener("ha-deferred",f)}},[]);'
        'let u=__haMorphSrc(a);return u?(0,e.jsx)(ri,{src:u,alt:"Morphology image",style:{maxWidth:"100%",maxHeight:360,borderRadius:8},figureStyle:{margin:"8px 0"}}):'
        '(0,e.jsx)("div",{style:{fontSize:12,fontStyle:"italic",opacity:.7,margin:"6px 0"},children:"The picture for this question has not loaded on this device yet."})}')
SPLICES = [
    ('l=>{let r=T2[l.image];return r?(0,e.jsx)(ri,{src:r.src,alt:"Morphology image",style:{maxWidth:"100%",maxHeight:360,borderRadius:8},figureStyle:{margin:"8px 0"}}):null}',
     'l=>(0,e.jsx)(__HaMorphImg,{k:l.image})'),
    ('return[]}function N2(){', 'return[]}' + HELP + 'function N2(){'),
]
ver = json.load(open('version.json')); entry = rd(ver['entry'])
if BASE.split('/')[-1] not in entry: sys.exit('refused: served entry does not import ' + BASE)
base = rd(BASE)
if h16(base) != BASE[11:27]: sys.exit('refused: base bytes do not match name')
out = base
for o, n in SPLICES:
    if out.count(o) != 1: sys.exit('refused: splice found %d times: %s' % (out.count(o), o[:60]))
    out = out.replace(o, n)
new = 'assets/app-%s.js' % h16(out); wr(new, out)
on, nn = BASE.split('/')[-1], new.split('/')[-1]
sp = json.load(open('_dev/offline/entry-splices.json'))
for r in sp:
    if r[1] and on in r[1]: r[0], r[1] = r[1], r[1].replace(on, nn)
wr('_dev/offline/entry-splices.json', json.dumps(sp, indent=1, ensure_ascii=False) + '\n')
keep = rd('keep-list.txt').rstrip('\n').split('\n')
for line in ['%-42s # served app chunk (Morphology tab pictures looked up at draw time)' % new,
             '%-42s # ROLLBACK - app chunk before the Morphology picture fix' % BASE]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]: keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(new)
