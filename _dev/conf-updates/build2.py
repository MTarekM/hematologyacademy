import json,gzip,re,sys,math,collections
sys.path.insert(0,'.')
from entities import E, AREA_TO_ENTITY
from content_malignant import M
from content_transplant import T
from content_classical import C
d=json.load(gzip.open(sys.argv[1]))
ab=d['ash-2026-ab']
CONFS=[('ash-2026','ASH','ASH'),('eha-2026','EHA','EHA'),('ebmt-2026','EBMT','EBMT'),('soho-2026','SOHO','SOHO'),('tandem-2026','TANDEM','Tandem ASTCT')]
# ---------- rows, deduped
rows={}
for k,c,cn in CONFS:
    for r in d[k]:
        nid=str(r['id']).replace('ASH','') if c=='ASH' else str(r['id'])
        r=dict(r); r['c']=c; r['cn']=cn; r['nid']=nid
        key=(c,nid)
        if key not in rows or len(str(r.get('r','')))>len(str(rows[key].get('r',''))): rows[key]=r
bytitle={}
for key,r in rows.items():
    t=re.sub(r'[^a-z0-9]','',str(r['t']).lower())[:90]
    if t in bytitle and len(str(bytitle[t].get('r','')))>=len(str(r.get('r',''))): continue
    bytitle[t]=r
rows=list(bytitle.values())
# ---------- entity regex compile: lowercase alternatives case-insensitive, mixed/upper case-sensitive
def split_top(p):
    out=[];depth=0;cur='';i=0
    while i<len(p):
        ch=p[i]
        if ch=='\\': cur+=p[i:i+2]; i+=2; continue
        if ch=='(': depth+=1
        if ch==')': depth-=1
        if ch=='|' and depth==0: out.append(cur); cur=''
        else: cur+=ch
        i+=1
    out.append(cur); return out
def comp(p, caps=False):
    alts=split_top(p); parts=[]
    for a in alts:
        letters=re.sub(r'\\[a-zA-Z]','',a)
        is_abbr=bool(re.fullmatch(r'\\b[A-Z0-9\-\?:+/]{2,6}\\b',a.replace('(?:','')))
        if caps:
            if is_abbr and len(re.sub(r'[^A-Z]','',a))<=4: continue
            parts.append('(?i:'+a+')')
        elif re.search(r'[A-Z]',letters): parts.append(a)
        else: parts.append('(?i:'+a+')')
    return re.compile('|'.join(parts)) if parts else None
ENT=[]
for eid,lab,g,inc,exc in E:
    ENT.append(dict(id=eid,label=lab,g=g,inc=comp(inc),incC=comp(inc,True),exc=re.compile(exc,re.I) if exc else None,excC=re.compile(exc,re.I) if exc else None))
FALLBACK={'AML / APL':'aml','ALL':'all','CML':'cml','Hodgkin lymphoma':'hodgkin','Myeloma / plasma cell':'myeloma','Chronic GVHD / GVHD':'cgvhd','Sickle cell / hemoglobinopathy':'sickle','Aplastic anemia / marrow failure':'aplastic','Thrombosis / anticoagulation':'vte','Transplant / cellular therapy':'allo-outcomes','Infection / supportive care':'tx-infection'}
def text_of(r): return ' '.join(str(r.get(f,'')) for f in ('t','x'))
def is_caps(t):
    L=[ch for ch in t if ch.isalpha()]; return len(L)>10 and sum(ch.isupper() for ch in L)/len(L)>0.6
def entities_of(r):
    t=text_of(r); caps=is_caps(str(r['t'])); out=[]; hit=False
    for e in ENT:
        inc=e['incC'] if caps else e['inc']; exc=e['excC'] if caps else e['exc']
        if inc and inc.search(t):
            hit=True
            if not (exc and exc.search(t)): out.append(e['id'])
    if not out and not hit and r.get('a') in FALLBACK: out=[FALLBACK[r['a']]]
    return out
# ---------- clean results text
def clean_r(s):
    s=str(s or '').strip()
    for cut in ['| Verified in source image','Verified in source image','Audit:','Source figure:','Source figure :','| Source']:
        i=s.find(cut)
        if i>=0: s=s[:i]
    s=re.sub(r'\s+',' ',s).strip(' |;')
    if len(s)>460:
        cut=max(s.rfind('; ',0,460),s.rfind('. ',0,460))
        s=(s[:cut] if cut>200 else s[:460]).rstrip(' ;.,')+'…'
    return s
def full(r): return ab.get(r['nid'],'') if r['c']=='ASH' else ''
def nval(s):
    best=0
    for m in re.finditer(r'(?:\bn\s*=\s*|\bN\s*=\s*)(\d{1,3}(?:,\d{3})+|\d{2,6})|(\d{1,3}(?:,\d{3})+|\d{2,6})\s*(?:patients|pts|participants|children|adults|subjects|cases|recipients|transplants|randomi[sz]ed)',s,re.I):
        v=int((m.group(1) or m.group(2)).replace(',',''))
        if v<300000: best=max(best,v)
    return best
PRE=re.compile(r'\b(mouse|mice|murine|in vitro|cell lines?|xenograft|zebrafish|organoid|ex vivo|preclinical)\b',re.I)
def tags_score(r):
    t=str(r['t']); rr=str(r.get('r','')); F=full(r)[:2500]; tx=t+' '+rr+' '+F; tl=tx.lower()
    tags=[]; sc=0
    tr=(t+' '+rr+' '+str(r.get('x',''))).lower()
    own=re.search(r'(this|our|the present|in a|we conducted a|we performed a)\s+(\w+[- ]){0,4}phase\s*(1b?/2|2/3|ii/iii|3|iii|2|ii)\b|phase\s*(2|3|ii|iii)[^.]{0,60}\(?NCT\d+',F[:3000],re.I)
    ownp=own.group(0).lower() if own else ''
    if re.search(r'phase\s*(3|iii)\b|phase\s*(2/3|ii/iii)',tr) or re.search(r'phase\s*(3|iii|2/3|ii/iii)\b',ownp): tags.append('Phase 3'); sc+=10
    elif re.search(r'phase\s*(2|ii)\b|phase\s*(1b?/2|i/ii)',tr) or re.search(r'phase\s*(2|ii|1b?/2)\b',ownp): tags.append('Phase 2'); sc+=4
    if re.search(r'randomi[sz]ed|randomised',tr) or re.search(r'were randomi[sz]ed|randomly (assigned|allocated)|randomi[sz]ed (1:1|2:1|in a|to )',F[:4000],re.I):
        tags.append('Randomised'); sc+=7
    if re.search(r'meta-analys|systematic review|pooled analysis',t,re.I):
        tags=[x for x in tags if x not in ('Phase 3','Phase 2','Randomised')]; sc=2; tags.append('Meta-analysis')
    if re.search(r'\btrial\b',t,re.I) and 'Meta-analysis' not in tags: sc+=3
    if re.search(r'late[- ]breaking|\bLBA\b',t+' '+str(r['nid'])+' '+F[:300],re.I): tags.append('Late-breaking'); sc+=10
    if re.search(r'real[- ]world|registry|retrospective|nationwide|population-based',t,re.I): tags.append('Real-world'); sc+=1
    n=nval(t+' '+rr+' '+F[:2000])
    if n:
        tags.append('n='+f'{n:,}')
        trialish=any(x in tags for x in ('Phase 3','Phase 2','Randomised'))
        sc+=min(5,math.log10(n+1)*1.5) if trialish else min(2.5,math.log10(n+1)*0.8)
    if re.search(r'C-?index|AUROC|\bAUC\b',rr): sc+=2
    if re.search(r'\bHR\b|p\s*[<=]\s*0\.0|P<0\.0|OR \d',rr): sc+=1
    if PRE.search(t) or (str(r.get('v','')).lower().startswith('preclinical')): sc-=15
    if re.search(r'\bcase (report|series)\b|\ba case of\b',t,re.I): sc-=15
    if re.search(r'^(No results|Design only|-)\b|no outcome data|No efficacy results',rr,re.I) or len(rr.strip())<25: sc-=30
    return tags,sc,n
CL=re.compile(r'classif|\bWHO\b|\bICC\b|\bELN\b|\bIMWG\b|\bIWG\b|\bNIH\b criteria|consensus|criteria|reclassif|subtyp|subgroups? defin|genomic (subtype|group|axis)|staging|nomenclature|definition',re.I)
DX=re.compile(r'diagnos|assay|screening|detect|imaging|\bPET\b|sequencing|flow cytometr|biomarker|sensitivity|specificity|point-of-care|test(ing)?\b|morpholog|artificial intelligence|machine learning|\bAI\b|deep learning',re.I)
PX=re.compile(r'prognos|predict|risk (score|model|factor|stratif)|survival (outcomes|of)|score\b|\bMRD\b|measurable residual|minimal residual|outcomes? (of|in|after)|natural history|incidence|mortality',re.I)
TRIAL=re.compile(r'phase\s*(1/2|2|3|ii|iii|i/ii)|randomi[sz]ed|trial|versus|\bvs\.?\b|compared|efficacy|safety|treatment|therapy|regimen|prophylaxis|maintenance|consolidation|induction|dose|dosing',re.I)
def category(r,tags):
    t=str(r['t']); s=str(r.get('s',''))
    if 'Phase 3' in tags or 'Phase 2' in tags or 'Randomised' in tags or re.search(r'\btrial\b',t,re.I): return 'treatment'
    if CL.search(t): return 'classification'
    if s.startswith('Prediction: diagnostic') or DX.search(t): return 'diagnosis'
    if s.startswith('Prediction: prognosis') or s.startswith('Prediction: onset') or PX.search(t): return 'prognosis'
    if TRIAL.search(t) or s.startswith('Prediction: response'): return 'treatment'
    if 'Meta-analysis' in tags: return 'treatment'
    return 'prognosis' if PX.search(str(r.get('r',''))) else 'treatment'
# ---------- curated refs
CURSET=set()
for src in (M,T,C):
    for a,v in src.items():
        for cat,items in v['updates'].items():
            for it in items: CURSET.update(it['r'])
        for e_ in v['essays']: CURSET.update(e_['r'])
# ---------- assign
ent_items=collections.defaultdict(list); counts_all=collections.Counter()
for r in rows:
    es=entities_of(r)
    if not es: continue
    tags,sc,n=tags_score(r)
    for e in es: counts_all[e]+=1
    if sc<0: continue
    cat=category(r,tags)
    item={'c':r['cn'],'id':r['nid'],'t':re.sub(r'\s+',' ',str(r['t'])).strip()[:200],'r':clean_r(r.get('r','')),'u':str(r.get('u','')),'g':[x for x in tags if x!='Real-world'],'s':round(sc,1),'k':cat}
    key=('TANDEM' if r['c']=='TANDEM' else r['c'])+':'+r['nid']
    if key in CURSET: item['s']=round(item['s']+12,1); item['cur']=1
    for e in es: ent_items[e].append(item)
CUR=set()
for src in (M,T,C):
    for a,v in src.items():
        for cat,items in v['updates'].items():
            for it in items: CUR.update(it['r'])
        for e_ in v['essays']: CUR.update(e_['r'])
CAP={'treatment':45,'prognosis':22,'diagnosis':16,'classification':12}
MIN={'treatment':5,'prognosis':5,'diagnosis':4,'classification':3}
TH={'treatment':6.0,'prognosis':4.0,'diagnosis':4.0,'classification':3.0}
out_ents={}; stats={}
for e in ENT:
    items=ent_items.get(e['id'],[])
    sel={}
    for cat in CAP:
        L=sorted([i for i in items if i['k']==cat],key=lambda i:-i['s'])
        keep=[i for i in L if ('Phase 3' in i['g'] or 'Randomised' in i['g'] or 'Late-breaking' in i['g'] or (('ASH' if i['c']=='ASH' else i['c'].split()[0].upper())+':'+i['id']) in CUR)]
        rest=[i for i in L if i not in keep]
        for i in rest:
            if len(keep)>=CAP[cat]: break
            if i['s']>=TH[cat] or len(keep)<MIN[cat]: keep.append(i)
        keep.sort(key=lambda i:-i['s'])
        sel[cat]=keep
    out_ents[e['id']]=sel
    stats[e['id']]=(counts_all[e['id']],sum(len(v) for v in sel.values()),sum(1 for v in sel.values() for i in v if 'Phase 3' in i['g'] or 'Randomised' in i['g']))
json.dump({'ents':out_ents,'stats':stats},open('stage2.json','w'))
for e in ENT:
    a,b,c=stats[e['id']]; print(f"{e['g'][:5]:6} {e['id']:22} abstracts={a:5} selected={b:4} trials={c:3}")
print('TOTAL selected',sum(v[1] for v in stats.values()))
# ---------- final data
key_ents=collections.defaultdict(set)
for r in rows:
    k=('TANDEM' if r['c']=='TANDEM' else r['c'])+':'+r['nid']
    for e in entities_of(r): key_ents[k].add(e)
refs={}
def ref_of(i):
    k=('TANDEM' if i['c']=='Tandem ASTCT' else i['c'])+':'+i['id']
    return k
allcur={}; allcur.update(M); allcur.update(T); allcur.update(C)
hl=collections.defaultdict(lambda: collections.defaultdict(list)); cur_es=collections.defaultdict(list)
for a,v in allcur.items():
    for cat,items in v['updates'].items():
        for it in items:
            es=key_ents.get(it['r'][0],set())
            for e in es: hl[e][cat].append(it)
    for e_ in v['essays']:
        cnt=collections.Counter(x for rr in e_['r'] for x in key_ents.get(rr,()))
        if cnt:
            top=cnt.most_common(1)[0][1]
            for e,n in cnt.items():
                if n==top: cur_es[e].append(e_)
rowidx={(('TANDEM' if r['c']=='TANDEM' else r['c'])+':'+r['nid']):r for r in rows}
def short(t,n=110):
    t=re.sub(r'\s+',' ',t).strip()
    return t if len(t)<=n else t[:n].rsplit(' ',1)[0]+'…'
def clauses(rtxt,k):
    parts=[p.strip(' .;') for p in re.split(r';\s+|\.\s+(?=[A-Z])',rtxt) if len(p.strip())>3]
    return parts[:k]
def lab(i): return f"{i['c']} {i['id']}"
final={}; before_after={}
v1count=collections.Counter()
for a,v in allcur.items():
    for cat,items in v['updates'].items():
        for it in items:
            for e in key_ents.get(it['r'][0],()): v1count[e]+=1
for e in ENT:
    eid=e['id']; sel=out_ents[eid]; essays=[]
    for e_ in cur_es.get(eid,[]): essays.append({'k':e_['k'],'q':e_['q'],'a':e_['a'],'r':e_['r']})
    tr=sel['treatment']
    if len(tr)>=3:
        top=tr[:6]
        essays.append({'k':'long','q':f"Discuss the most important 2026 conference updates in the treatment of {e['label']}, with their key efficacy and safety results.",
            'a':[f"{short(i['t'],90)}: {'; '.join(clauses(i['r'],2))} ({lab(i)})" for i in top],'r':[ref_of(i) for i in top]})
    dp=sorted(sel['diagnosis']+sel['classification']+sel['prognosis'],key=lambda i:-i['s'])[:5]
    if len(dp)>=3:
        essays.append({'k':'short','q':f"What new diagnostic, classification and prognostic data on {e['label']} were presented in 2026?",
            'a':[f"{short(i['t'],90)}: {'; '.join(clauses(i['r'],2))} ({lab(i)})" for i in dp],'r':[ref_of(i) for i in dp]})
    trials=[i for i in tr if ('Phase 3' in i['g'] or 'Randomised' in i['g'])][:3]
    for i in trials:
        design=', '.join(x for x in i['g'])
        essays.append({'k':'short','q':f"Summarise the design and main results of this 2026 study: “{short(i['t'],160)}” ({lab(i)}).",
            'a':(['Design: '+design] if design else [])+clauses(i['r'],6),'r':[ref_of(i)]})
    upd={}
    for cat in ('diagnosis','classification','prognosis','treatment'):
        L=[]
        for i in sel[cat]:
            k=ref_of(i); refs[k]={'c':i['c'],'id':i['id'],'t':i['t'],'u':i['u']}
            L.append({'t':i['t'],'r':i['r'],'g':i['g'],'ref':k})
        upd[cat]=L
    H={}
    for cat,items in hl.get(eid,{}).items():
        H[cat]=[{'t':it['t'],'r':it['r']} for it in items]
        for it in items:
            for k in it['r']:
                rr=rowidx.get(k)
                if rr: refs[k]={'c':rr['cn'],'id':rr['nid'],'t':re.sub(r'\s+',' ',rr['t'])[:200],'u':str(rr.get('u',''))}
    for es_ in essays:
        for k in es_['r']:
            rr=rowidx.get(k)
            if rr: refs[k]={'c':rr['cn'],'id':rr['nid'],'t':re.sub(r'\s+',' ',rr['t'])[:200],'u':str(rr.get('u',''))}
    n_items=sum(len(x) for x in upd.values())
    final[eid]={'title':e['label'],'g':e['g'],'n':counts_all[eid],'hl':H,'updates':upd,'essays':essays}
    before_after[eid]=(v1count[eid],n_items,sum(len(x) for x in H.values()),len(essays),counts_all[eid])
groups=[{'id':'transplant','label':'Transplant and cellular therapy'},{'id':'malignant','label':'Malignant haematology'},{'id':'classical','label':'Classical haematology'}]
for g in groups: g['areas']=[e['id'] for e in ENT if e['g']==g['id']]
out={'v':2,'source':'Screened conference abstracts on this site (ASH, EHA, EBMT, SOHO and Tandem ASTCT 2026), read from the site data copy of 5 December 2026.','groups':groups,'ents':final,'refs':refs,'areaMap':AREA_TO_ENTITY}
js=json.dumps(out,ensure_ascii=False,separators=(',',':'))
open('conf-updates-data-v2.json','w').write(js)
json.dump(before_after,open('before_after.json','w'))
print('BYTES',len(js),'ENTS',len(final),'ITEMS',sum(v[1] for v in before_after.values()),'ESSAYS',sum(v[3] for v in before_after.values()),'REFS',len(refs))
empty=[e['label'] for e in ENT if counts_all[e['id']]==0]; print('EMPTY',empty)
