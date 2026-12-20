#!/usr/bin/env python3
"""Payload applier with the 19 December schema enforced.

Checks, in this order, before a single field is written:
  1. the payload declares derived_from, applied_to and build_strip_fields
  2. applied_to matches the tip chunk (name, rows, sha256) - a mismatch is a refusal
  3. build_strip_fields covers the family's known strip fields
  4. every before-value matches the tip exactly, addressed by PATH (options[4] works)
Exit 0 clean, 3 refused by schema or applied_to, 1 a guard dropped.
"""
import json,hashlib,os,re,sys,argparse,copy
ROOT=os.environ.get('ACADEMY_ROOT','/downloads/z299')
SCHEMA=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'payload-schema-2026-12-19-v1.3.json')))
sha=lambda b: hashlib.sha256(b).hexdigest()
enc=lambda o: json.dumps(o,ensure_ascii=False,separators=(',',':')).encode()

def refuse(msg):
    print('REFUSED: '+msg); sys.exit(3)

def check_schema(p):
    if 'ops' in p:
        o=p['ops']
        if 'add_rows' not in o or 'patch' not in o: refuse('ops must carry add_rows and patch; got %r'%sorted(o))
        s=o['add_rows']+o['patch']
        if p.get('count')!=s: refuse('count is %r but ops sum to %d (add_rows %d + patch %d); the payload disagrees with itself before it touches a chunk'%(p.get('count'),s,o['add_rows'],o['patch']))
        if p.get('rows',0)>p.get('count',0): refuse('count is %d and rows is %d: a payload cannot make fewer changes than the rows it touches'%(p['count'],p['rows']))
    for f in SCHEMA['required']:
        if f not in p: refuse('payload has no %s (schema v1 requires %s)'%(f,', '.join(SCHEMA['required'])))
    for k in ('chunk','rows','sha256'):
        if k not in p['derived_from']: refuse('derived_from has no %s'%k)
    at=p['applied_to']
    if at is not None:
        for k in ('chunk','rows','sha256'):
            if k not in at: refuse('applied_to has no %s'%k)
    fam=p['family']; known=SCHEMA['family_strip_fields'].get(fam)
    if known is None: refuse('unknown family %r; known: %s'%(fam,', '.join(SCHEMA['family_strip_fields'])))
    strip=set(p['build_strip_fields'] or [])
    missing=set(known)-strip
    if missing:
        refuse('build_strip_fields is %r but family %s has known strip fields %r; a payload that does not declare them ships a field the student can see'%(sorted(strip),fam,sorted(missing)))

def load_chunk(name):
    path=os.path.join(ROOT,name)
    if not os.path.exists(path): refuse('chunk %s is not in the tree'%name)
    raw=open(path,'rb').read(); t=raw.decode('utf-8')
    m=re.search(r'window\.__[A-Z0-9]+=',t); j=t.index('[',m.start()); k=t.rindex(']')
    return raw,t[:j],json.loads(t[j:k+1]),t[k+1:]

def get_path(row,path):
    m=re.match(r'^(\w+)\[(\d+)\]$',path)
    if m:
        arr=row.get(m.group(1)) or []; i=int(m.group(2))
        return arr[i] if i<len(arr) else None
    return row.get(path)

def set_path(row,path,val):
    m=re.match(r'^(\w+)\[(\d+)\]$',path)
    if m: row[m.group(1)][int(m.group(2))]=val
    else: row[path]=val

def apply_payload(p, write=False, tipname=None):
    check_schema(p)
    tipname=tipname or os.environ.get('ACADEMY_TIP')
    if not tipname: refuse('no tip given: pass --tip <chunk> or set ACADEMY_TIP; the applier will not guess which chunk is the lane tip')
    at=p['applied_to']
    if at is not None and at['chunk']!=tipname:
        refuse('applied_to names %s but the lane tip is %s; a payload applies to the tip, never to the chunk it was derived from'%(at['chunk'],tipname))
    tip=os.path.join(ROOT,tipname)
    if not os.path.exists(tip): refuse('tip %s is not in the tree'%tipname)
    raw,prefix,rows,suffix=load_chunk(tipname)
    if at is None:
        print('applied_to was null at authoring, which is correct: filled from the tip as %s %d rows %s'%(tipname,len(rows),sha(raw)[:16]))
        at={'chunk':tipname,'rows':len(rows),'sha256':sha(raw)}
    elif sha(raw)!=at['sha256'] or len(rows)!=at['rows']:
        refuse('applied_to says %s %d rows %s; the tip is %d rows %s'%(at['chunk'],at['rows'],at['sha256'][:16],len(rows),sha(raw)[:16]))
    d=p['derived_from']; print('derived_from %s %d rows -> applied_to %s %d rows; delta %+d'%(d['chunk'],d['rows'],at['chunk'],at['rows'],at['rows']-d['rows']))
    fam=p['family']; print('build_strip_fields applied: %r (declared by the payload; family %s requires %r)'%(sorted(p['build_strip_fields']),fam,sorted(SCHEMA['family_strip_fields'][fam])))
    idx={r['id']:r for r in rows}
    for it in (p.get('items') or []):
        if it['id'] in idx: refuse('item %s is already in the chunk'%it['id'])
        for k in p['build_strip_fields']:
            if k in it: it.pop(k); print('stripped %s from incoming item %s'%(k,it['id']))
        rows.append(it); idx[it['id']]=it
    patches=p.get('patches') or []
    exp=p.get('expect')
    if exp=='absent':
        already=[q['id'] for q in patches if q['id'] in idx and get_path(idx[q['id']],q['field'])==q['after']]
        if already:
            refuse('expect=absent but %d row(s) are already in their after-state: %s%s. That is a second application of an applied repair; every before-value guard would have passed it. Verify with expect=applied, or re-derive the payload.'%(len(already),', '.join(already[:10]),' ...' if len(already)>10 else ''))
    elif exp=='applied':
        missing=[q['id'] for q in patches if q['id'] not in idx or get_path(idx[q['id']],q['field'])!=q['after']]
        if missing:
            refuse('expect=applied but %d row(s) are not in their after-state: %s%s'%(len(missing),', '.join(missing[:10]),' ...' if len(missing)>10 else ''))
        print('expect=applied: %d rows verified in their after-state; nothing will be written'%len(patches))
        return 0
    drops=[]
    for q in patches:
        r=idx.get(q['id'])
        if r is None: drops.append((q['id'],'no such row')); continue
        cur=get_path(r,q['field'])
        if cur!=q['before']: drops.append((q['id']+'.'+q['field'],'before mismatch')); continue
        set_path(r,q['field'],q['after'])
    decl_changes=p['count']; decl_rows=p['rows']; ops=p['ops']
    got_items=len(p.get('items') or []); got_patches=len(patches)
    got_rows=len({q['id'] for q in patches}|{i['id'] for i in (p.get('items') or [])})
    print('declared ops add_rows %d patch %d, count %d rows %d; applied add_rows %d patch %d rows %d'%(ops['add_rows'],ops['patch'],decl_changes,decl_rows,got_items,got_patches,got_rows))
    if got_items!=ops['add_rows']: print('FAULT: ops.add_rows %d, applied %d'%(ops['add_rows'],got_items)); sys.exit(1)
    if got_patches!=ops['patch']: print('FAULT: ops.patch %d, applied %d'%(ops['patch'],got_patches)); sys.exit(1)
    if got_items+got_patches!=decl_changes: print('FAULT: count %d, applied %d'%(decl_changes,got_items+got_patches)); sys.exit(1)
    if got_rows!=decl_rows: print('FAULT: rows declared %d, distinct rows touched %d'%(decl_rows,got_rows)); sys.exit(1)
    for k in p['build_strip_fields']:
        n=0
        for r in rows:
            if k in r: r.pop(k); n+=1
        print('stripped %s from %d rows'%(k,n))
    if drops:
        print('DROPS %d:'%len(drops)); [print(' ',d) for d in drops]
        if write: sys.exit(1)
    if write:
        out=(prefix+enc(rows).decode()+suffix).encode('utf-8'); h=sha(out); name=at['chunk'].split('-')[0]+'-'+h[:16]+'.js'
        open(os.path.join(ROOT,name),'wb').write(out)
        print('wrote %s %d B %d rows'%(name,os.path.getsize(os.path.join(ROOT,name)),len(rows)))
    else:
        print('dry run: %d patches, %d drops, nothing written'%(len(patches),len(drops)))
    return len(drops)

def selftest():
    print('== case 1: the Step 2 CK payload as delivered at 11:28 (no schema fields)')
    a=copy.deepcopy(json.load(open('/downloads/S2CK-SPELLING-BLOCK2-2026-12-19-58baee85.json')))
    a.setdefault('family','usmle_step2ck'); a['derived_from']={'chunk':'s2data-1dd61ca4ebfab210.js','rows':2977,'sha256':'x'*64}
    a['applied_to']={'chunk':'s2data-ebbd286cc500e238.js','rows':2996,'sha256':sha(open(os.path.join(ROOT,'s2data-ebbd286cc500e238.js'),'rb').read())}
    a['build_strip_fields']=[]; a['count']=31; a['rows']=24; a['ops']={'add_rows':0,'patch':31}; a['expect']='absent'
    try: apply_payload(a,tipname='s2data-ebbd286cc500e238.js')
    except SystemExit as e: print('exit',e.code)
    print('== case 2: same payload, applied_to left at the SERVED chunk (the real drift)')
    b=copy.deepcopy(a); b['applied_to']={'chunk':'s2data-1dd61ca4ebfab210.js','rows':2977,'sha256':sha(open(os.path.join(ROOT,'s2data-1dd61ca4ebfab210.js'),'rb').read())}
    try: apply_payload(b,tipname='s2data-ebbd286cc500e238.js')
    except SystemExit as e: print('exit',e.code)
    print('== case 3: Step 1 family with build_strip_fields empty (the fact_source defect)')
    c=copy.deepcopy(json.load(open('/downloads/STEP1-HOC-BATCH5-2026-12-19-26ba5094.json')))
    c['family']='usmle_step1'; c['derived_from']={'chunk':c['base_chunk'],'rows':c['base_items'],'sha256':c['base_head']}
    c['applied_to']={'chunk':'step1-2486ed3f95b71514.js','rows':5881,'sha256':sha(open(os.path.join(ROOT,'step1-2486ed3f95b71514.js'),'rb').read())}
    c['build_strip_fields']=[]; c['count']=1; c['rows']=1; c['ops']={'add_rows':1,'patch':0}; c['expect']='absent'
    try: apply_payload(c,tipname='step1-2486ed3f95b71514.js')
    except SystemExit as e: print('exit',e.code)
    print('== case 4: same, with build_strip_fields declared')
    c2=copy.deepcopy(c); c2['build_strip_fields']=['fact_source']
    apply_payload(c2,tipname='step1-2486ed3f95b71514.js')
    print('== case 5: path addressing, options[4]')
    d=copy.deepcopy(json.load(open('/downloads/S2CK-SPELLING-BLOCK2-2026-12-19-58baee85.json')))
    d['family']='usmle_step2ck'; d['build_strip_fields']=[]; d['count']=31; d['rows']=24; d['ops']={'add_rows':0,'patch':31}; d['expect']='absent'
    d['derived_from']={'chunk':'s2data-ebbd286cc500e238.js','rows':2996,'sha256':'x'*64}
    d['applied_to']={'chunk':'s2data-ebbd286cc500e238.js','rows':2996,'sha256':sha(open(os.path.join(ROOT,'s2data-ebbd286cc500e238.js'),'rb').read())}
    apply_payload(d,tipname='s2data-ebbd286cc500e238.js')
    print('== case 6: applied_to null at authoring (what a writer can actually produce)')
    e=copy.deepcopy(c2); e['applied_to']=None
    apply_payload(e,tipname='step1-2486ed3f95b71514.js')
    print('== case 7: changes < rows (the v1 defect)')
    f=copy.deepcopy(a); f['count']=24; f['rows']=31; f['ops']={'add_rows':0,'patch':24}
    try: apply_payload(f,tipname='s2data-ebbd286cc500e238.js')
    except SystemExit as e: print('exit',e.code)
    print('== case 8: changes/rows both wrong against the body')
    g=copy.deepcopy(a); g['count']=30; g['ops']={'add_rows':0,'patch':30}
    try: apply_payload(g,tipname='s2data-ebbd286cc500e238.js')
    except SystemExit as e: print('exit',e.code)
    print('== case 9: ops.patch disagrees with the body')
    h=copy.deepcopy(a); h['ops']={'add_rows':0,'patch':30}; h['count']=30
    try: apply_payload(h,tipname='s2data-ebbd286cc500e238.js')
    except SystemExit as e: print('exit',e.code)
    print('== case 10: an add_rows block, ops {add_rows:1, patch:0}')
    m=copy.deepcopy(c2); m['ops']={'add_rows':1,'patch':0}; m['count']=1; m['rows']=1
    apply_payload(m,tipname='step1-2486ed3f95b71514.js')
    print('== case 11: expect=absent on a row already in its after-state')
    _,_,crow,_=load_chunk('s2data-ebbd286cc500e238.js'); cur={r['id']:r for r in crow}['s2ck-cv-54']['stem']
    n=copy.deepcopy(a); n['expect']='absent'; n['patches']=[{'id':'s2ck-cv-54','field':'stem','before':cur,'after':cur}]; n['count']=1; n['rows']=1; n['ops']={'add_rows':0,'patch':1}
    try: apply_payload(n,tipname='s2data-ebbd286cc500e238.js')
    except SystemExit as e: print('exit',e.code)
    print('== case 12: expect=applied, the same row, verification only')
    o=copy.deepcopy(n); o['expect']='applied'
    try: apply_payload(o,tipname='s2data-ebbd286cc500e238.js')
    except SystemExit as e: print('exit',e.code)
    print('== case 13: expect missing entirely')
    q=copy.deepcopy(a); q.pop('expect',None)
    try: apply_payload(q,tipname='s2data-ebbd286cc500e238.js')
    except SystemExit as e: print('exit',e.code)
    print('== selftest done')

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('payload',nargs='?'); ap.add_argument('--write',action='store_true'); ap.add_argument('--tip'); ap.add_argument('--selftest',action='store_true')
    a=ap.parse_args()
    if a.selftest: selftest()
    elif a.payload: apply_payload(json.load(open(a.payload)),a.write,a.tip)
    else: ap.error('give a payload or --selftest')
