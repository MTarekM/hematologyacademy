import hashlib, json, os, subprocess
ROOT='/downloads/z299'
DELTA='/downloads/step1-item-delta-option-length-0182-2026-12-14-76949df9.json'
d=json.load(open(DELTA))
old_name=os.path.basename(d['served_file'])
subprocess.run(['curl','-sS','--max-time','120','-o','/tmp/s1-cur.js','https://mtarekm.github.io/hematologyacademy/'+old_name],check=True)
raw=open('/tmp/s1-cur.js','rb').read()
h=hashlib.sha256(raw).hexdigest()
print('served',old_name,len(raw),'B sha256',h)
print('delta says served sha',d['served_sha256'],'match',h==d['served_sha256'])
txt=raw.decode('utf-8')
i=txt.index('['); j=txt.rindex(']')
pre=txt[:i]; post=txt[j+1:]
rows=json.loads(txt[i:j+1])
print('rows',len(rows))
idx={r['id']:r for r in rows}
applied=[]; refused=[]
for e in d['rows']:
    rid=e['id']; f=e['field']
    r=idx.get(rid)
    if r is None: refused.append((rid,'absent')); continue
    if r.get(f)!=e['before']: refused.append((rid,'before mismatch')); continue
    keep={k:r.get(k) for k in ('answer','stem','explanation','topic','chapter')}
    r[f]=e['after']
    chk=[k for k in keep if json.dumps(idx[rid].get(k),sort_keys=True)!=json.dumps(keep[k],sort_keys=True)]
    applied.append((rid,chk))
print('applied',len(applied),'refused',refused)
for rid,chk in applied:
    r=idx[rid]
    print(rid,'answer',r['answer'],'fields moved outside options:',chk)
    print('  lengths',[len(o) for o in r['options']])
    print('  options',json.dumps(r['options']))
worst=[]
for r in rows:
    o=r.get('options') or []; a=r.get('answer')
    if not o or not isinstance(a,int) or not(0<=a<len(o)): continue
    others=[len(x) for i,x in enumerate(o) if i!=a]
    if not others: continue
    worst.append((len(o[a])/max(1,max(others)), r['id'], len(o[a]), max(others)))
worst.sort(reverse=True)
print('gate 1.8x rows at or above:',[w for w in worst if w[0]>=1.8])
print('top 5 on that axis:',[(round(w[0],2),w[1]) for w in worst[:5]])
new=json.dumps(rows,separators=(',',':'),ensure_ascii=False)
body=pre.encode()+new.encode()+post.encode()
nh=hashlib.sha256(body).hexdigest()
name='step1-'+nh[:16]+'.js'
open(os.path.join(ROOT,name),'wb').write(body)
print('new chunk',name,len(body),'B sha256',nh)
chk=open(os.path.join(ROOT,name),encoding='utf-8').read()
back=json.loads(chk[chk.index('['):chk.rindex(']')+1])
print('round-trip rows',len(back),'0182 after equal:',{r['id']:r for r in back}['s1-legacy-0182']['options']==d['rows'][0]['after'])
