import hashlib, json, sys

SERVED = '/downloads/z299/assets/app-dcde0b49.js'
PROVEN = '/tmp/academy-check/assets/app-9548b17a.js'   # served + the top-row fix, rendered and proven
s = open(SERVED, encoding='utf-8').read()
proven = open(PROVEN, encoding='utf-8').read()

# --- 1. the top row: one line, filled active state (the proven fix, never shipped) --------------
i = s.find('p?["Adult haematology"')
j = s.find('},z)):null]})', i)
A0_OLD = s[i:j + len('},z)):null]})')]
k = proven.find('p?(0,e.jsx)("div",{style:{display:"flex",gap:6,flexWrap:"nowrap"')
l = proven.find('},z))}):null]})', k)
A0_NEW = proven[k:l + len('},z))}):null]})')]
if not (i > 0 and k > 0 and A0_OLD.startswith('p?["Adult') and A0_NEW.startswith('p?(0,e.jsx)("div"')):
    sys.exit('STOP: could not cut the top-row slices')
# the five categories must all be visible at once on a narrow phone: wrap, never scroll away
if A0_NEW.count('flexWrap:"nowrap",overflowX:"auto"') != 1:
    sys.exit('STOP: top row does not carry the scrolling style exactly once')
A0_NEW = A0_NEW.replace('flexWrap:"nowrap",overflowX:"auto"', 'flexWrap:"wrap"')
_TOP_OLD = ('style:{padding:"6px 12px",fontSize:12.5,whiteSpace:"nowrap",borderRadius:8,cursor:"pointer",'
            'border:"1px solid "+(c===z?"#0f766e":"#d7dcd9"),background:c===z?"#0f766e":"#fff",'
            'color:c===z?"#fff":"inherit",fontWeight:c===z?700:500}')
_TOP_NEW = ('className:"qb-toggle"+(c===z?" on":""),'
            'style:{padding:"6px 12px",fontSize:13,whiteSpace:"nowrap",'
            'borderColor:c===z?"var(--ds-teal)":"var(--ds-hairline)",'
            'background:c===z?"var(--accent-soft,#b3141f0f)":"var(--surface,#fff)",'
            'color:"var(--ds-teal)",fontWeight:c===z?700:600}')
if A0_NEW.count(_TOP_OLD) != 1:
    sys.exit('STOP: top-row button style not found once')
A0_NEW = A0_NEW.replace(_TOP_OLD, _TOP_NEW)
if 'overflowX' in A0_NEW or 'flexWrap:"wrap"' not in A0_NEW:
    sys.exit('STOP: top row wrap not applied')

A1_OLD = ('p=!l,d=p?qa.filter(y=>y.grp===c):l||qa,'
          'f=d.reduce((y,g)=>y+g.subs.reduce((x,u)=>x+u.topics.length,0),0);')
A1_NEW = ('p=!l,d=p?qa.filter(y=>y.grp===c):l||qa,'
          '_HA_S=["Classical","Malignant","Transplant"],'
          '_HA_C=["Adult haematology","Paediatric haematology"],'
          '[_HA_P,_HA_Q]=(0,m.useState)(""),[_HA_G,_HA_R]=(0,m.useState)(""),'
          '_HA_D=d.reduce((y,g)=>{(g.subs||[]).forEach(u=>{y.indexOf(u.name)<0&&y.push(u.name)});return y},[]),'
          '_HA_T=_HA_C.indexOf(c)>=0?_HA_S:(c==="Guidelines"?_HA_D:(c==="PACES"?[..._HA_D].sort((y,g)=>{const N=n=>{const i=["Respiratory examination","Neurological examination","Cardiovascular examination","Abdominal examination"].indexOf(n);return i<0?99:i};return N(y)-N(g)}):[])),'
          '_HA_V=_HA_T.length>0,'
          '_HA_A=_HA_V?(_HA_G===c&&_HA_T.indexOf(_HA_P)>=0?_HA_P:(_HA_T.find(n=>d.some(y=>(y.subs||[]).some(g=>g.name===n&&g.topics.length)))||_HA_T[0])):"",'
          '_HA_F=d.map(y=>({grp:y.grp,subs:[...y.subs].sort((p,q)=>{const R=n=>{const i=_HA_S.indexOf(n);return i<0?99:i};'
          'return R(p.name)-R(q.name)}).filter(g=>!_HA_A||g.name===_HA_A)})),'
          'f=_HA_F.reduce((y,g)=>y+g.subs.reduce((x,u)=>x+u.topics.length,0),0);')

A2_OLD = '}):null]}),(0,e.jsxs)("p",{className:"qb-stem",style:{margin:"0 0 12px"},children:[f," ",'
A2_NEW = ('}):null]}),'
          '_HA_V?(0,e.jsx)("div",{style:{height:1,background:"var(--ds-hairline)",width:"100%",margin:"2px 0 6px"}}):null,'
          '_HA_V?(0,e.jsx)("div",{style:{display:"flex",gap:6,flexWrap:"wrap",width:"100%",'
          'margin:"0 0 4px"},children:_HA_T.map(z=>(0,e.jsx)("button",{type:"button",'
          'onClick:()=>{_HA_Q(z);_HA_R(c)},className:"qb-toggle"+(_HA_A===z?" on":""),'
          'style:{padding:"4px 10px",fontSize:12,whiteSpace:"nowrap",'
          'borderColor:_HA_A===z?"var(--ds-teal)":"var(--ds-hairline)",'
          'background:_HA_A===z?"var(--accent-soft,#b3141f0f)":"var(--surface,#fff)",'
          'color:"var(--ds-teal)",fontWeight:_HA_A===z?700:500},children:(0,e.jsx)(le,{v:z})},z))}):null,'
          '(0,e.jsxs)("p",{className:"qb-stem",style:{margin:"0 0 12px"},children:[f," ",')

A3_OLD = ('children:[f," ",(0,e.jsx)(le,{v:"topics in this category, laid out the same way: what it is, '
          'key facts, diagnosis, treatment, the numbers to remember, the traps, and where each figure comes '
          'from. Reading only. Your questions and progress are untouched."})]}')
A3_NEW = ('children:f?[f," ",(0,e.jsx)(le,{v:(_HA_A?"topics in this subtab":"topics in this category")+", '
          'laid out the same way: what it is, key facts, diagnosis, treatment, the numbers to remember, the '
          'traps, and where each figure comes from. Reading only. Your questions and progress are untouched."})]:'
          '[(0,e.jsx)(le,{v:_HA_A?"No lectures in this subtab yet. Pick another subtab above.":"No lectures here yet."})]}')

A4_OLD = 'children:d.map(y=>(0,e.jsxs)("div",{style:{display:"grid",gap:10},children:['
A4_NEW = 'children:_HA_F.map(y=>(0,e.jsxs)("div",{style:{display:"grid",gap:10},children:['

A5_OLD = ('[...y.subs].sort((p,q)=>{const R=n=>{const O=["Classical","Malignant","Transplant"];'
          'const i=O.indexOf(n);return i<0?99:i};return R(p.name)-R(q.name)}).map(g=>')
A5_NEW = 'y.subs.map(g=>'

# --- 7. the headings: with a subtab selected the tab row already says both, so they come out ------
A6_OLD = ('(0,e.jsx)("div",{style:{margin:"10px 0 0",fontSize:15,fontWeight:700},'
          'children:(0,e.jsx)(le,{v:y.grp})})')
A6_NEW = ('_HA_A?null:(0,e.jsx)("div",{style:{margin:"10px 0 0",fontSize:15,fontWeight:700},'
          'children:(0,e.jsx)(le,{v:y.grp})})')

A7_OLD = ('(0,e.jsx)("div",{style:{margin:"4px 0 0",fontSize:12.5,fontWeight:600,opacity:.75},'
          'children:(0,e.jsx)(le,{v:g.name})})')
A7_NEW = ('_HA_A?null:(0,e.jsx)("div",{style:{margin:"4px 0 0",fontSize:12.5,fontWeight:600,opacity:.75},'
          'children:(0,e.jsx)(le,{v:g.name})})')

A8_OLD = 'sub:r.audience||r.sub||"",'
A8_NEW = 'sub:r.sub||r.audience||"",'

pairs = [(A0_OLD, A0_NEW, 'top row one line'),
         (A1_OLD, A1_NEW, 'declarations'), (A2_OLD, A2_NEW, 'second row'),
         (A3_OLD, A3_NEW, 'count and empty sentence'), (A4_OLD, A4_NEW, 'body source'),
         (A5_OLD, A5_NEW, 'subgroup map'),
         (A6_OLD, A6_NEW, 'group heading'), (A7_OLD, A7_NEW, 'subgroup heading'),
         (A8_OLD, A8_NEW, 'card sub line')]
s2 = s
for old, new, label in pairs:
    n = s2.count(old)
    if n != 1:
        sys.exit('STOP: anchor %r found %d times (%s)' % (label, n, old[:60]))
    s2 = s2.replace(old, new)
    print('%-24s anchored once' % label)

if 'const O=["Classical","Malignant","Transplant"]' in s2 or 'topics in this category, laid out' in s2:
    sys.exit('STOP: a replaced anchor is still in the chunk')

undone = s2
for old, new, label in reversed(pairs[1:]):
    if undone.count(new) != 1:
        sys.exit('STOP: region %r is not present exactly once' % label)
    undone = undone.replace(new, old)
proven_wrapped = proven.replace('flexWrap:"nowrap",overflowX:"auto"', 'flexWrap:"wrap"').replace(_TOP_OLD, _TOP_NEW)
if undone.replace('./index-e5b38330.js', './ENTRY.js') != proven_wrapped.replace('./index-526e127d.js', './ENTRY.js'):
    sys.exit('STOP: undoing the second-level edits does not give back the proven chunk')

json.dump([[o, n, l] for o, n, l in pairs], open('/tmp/academy-check/sub2-patches.json', 'w'))
open('/tmp/academy-check/app-sub2.js', 'w', encoding='utf-8').write(s2)
print('patched app: %d -> %d bytes, md5 %s' % (len(s), len(s2), hashlib.md5(s2.encode()).hexdigest()[:8]))
