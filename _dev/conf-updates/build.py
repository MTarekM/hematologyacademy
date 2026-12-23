import json,gzip,re,sys,hashlib
sys.path.insert(0,'.')
from content_malignant import M
from content_transplant import T
from content_classical import C
d=json.load(gzip.open(sys.argv[1]))
ab=d['ash-2026-ab']
confmap={'ASH':'ash-2026','EHA':'eha-2026','EBMT':'ebmt-2026','SOHO':'soho-2026','TANDEM':'tandem-2026'}
names={'ASH':'ASH','EHA':'EHA','EBMT':'EBMT','SOHO':'SOHO','TANDEM':'Tandem ASTCT'}
idx={}
for c,k in confmap.items():
    for r in d[k]:
        nid=str(r['id']).replace('ASH','') if c=='ASH' else str(r['id'])
        prev=idx.get((c,nid))
        if prev is None or len(str(r.get('r','')))>len(str(prev.get('r',''))): idx[(c,nid)]=r
areas_in_data=set(r.get('a') for k in confmap.values() for r in d[k])
allc={}; allc.update(M); allc.update(T); allc.update(C)
refs={}; problems=[]
def src_text(c,nid):
    r=idx[(c,nid)]
    t=' '.join(str(r.get(f,'')) for f in ('t','r','x','j','y','d'))
    if c=='ASH': t+=' '+ab.get(nid,'')+' '+ab.get('ASH'+nid,'')
    return t
def check(text,rl,where):
    for ref in rl:
        c,nid=ref.split(':',1)
        if (c,nid) not in idx: problems.append(f'MISSING REF {ref} in {where}'); continue
        refs[ref]={'c':names[c],'id':nid,'t':idx[(c,nid)]['t'],'u':idx[(c,nid)].get('u','')}
    st=' '.join(src_text(*r.split(':',1)) for r in rl if tuple(r.split(':',1)) in idx)
    stn=st.replace(',','')
    text=re.sub(r'\((?:(?:ASH|EHA|EBMT|SOHO|Tandem)\s+[\w-]+(?:,\s*)?)+\)','',text)
    for num in re.findall(r'(?<![\w.])(\d+(?:\.\d+)?)(?![\w])',text):
        if num in ('0','1','2','3','4','5','6','7','8','9','10','12','24','2024','2025','2026'): continue
        if num not in stn: problems.append(f'NUM {num} not in sources {rl} :: {where} :: {text[:90]}')
for a,v in allc.items():
    if a not in areas_in_data: problems.append('AREA NOT IN DATA '+a)
    for cat,items in v['updates'].items():
        for it in items: check(it['t'],it['r'],a+'/'+cat)
    for e in v['essays']:
        for refsym in e['r']:
            pass
        for line in e['a']:
            # cite tokens in line like (ASH 1012) map to essay refs
            m=re.findall(r'\b(ASH|EHA|EBMT|SOHO|Tandem)\s+([A-Z]*[\w-]*\d[\w-]*)',line)
            rl=[('TANDEM' if c=='Tandem' else c)+':'+i for c,i in m] or e['r']
            check(line,rl,a+'/essay')
        check('',e['r'],a+'/essayrefs')
groups=[
 {'id':'transplant','label':'Transplant','areas':['Transplant / cellular therapy','Chronic GVHD / GVHD','Infection / supportive care']},
 {'id':'malignant','label':'Malignant haematology','areas':['AML / APL','ALL','CML','MDS / MPN','Lymphoma / CLL','Hodgkin lymphoma','Myeloma / plasma cell']},
 {'id':'classical','label':'Classical haematology','areas':['Sickle cell / hemoglobinopathy','Platelets / ITP / bleeding','Aplastic anemia / marrow failure','Anemia / iron / red cell','Thrombosis / anticoagulation']}]
out={'v':1,'source':'Screened conference abstracts on this site (ASH, EHA, EBMT, SOHO and Tandem ASTCT 2026), read from the site data copy of 5 December 2026.','groups':groups,'areas':allc,'refs':refs}
js=json.dumps(out,ensure_ascii=False,separators=(',',':'))
open('conf-updates-data.json','w').write(js)
print('areas',len(allc),'refs',len(refs),'updates',sum(len(i) for v in allc.values() for i in v['updates'].values()),'essays',sum(len(v['essays']) for v in allc.values()),'bytes',len(js))
print('\n'.join(problems))
