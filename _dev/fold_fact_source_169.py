import base64,gzip,json,hashlib,os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
KEY=base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
FIELDS=["part","style","system","topic","difficulty","stem","ask","options","answer","explanation","source","source_url","source_page","origin","member","option_notes","fact_source","source_rec","ak"]
def ish(row):
    d={f:row[f] for f in FIELDS if f in row}
    return hashlib.sha256(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
meta=json.load(open('meta.json'))
e=[x for x in meta['files'] if x['k']=='c:mrcp-items'][0]
raw=open('tmp_served_mrcp.bin','rb').read()
assert hashlib.sha256(raw).hexdigest()==e['h'],'served bin sha mismatch'
rows=json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(e['iv']),raw,None)))
print('served rows',len(rows))
before=json.loads(json.dumps(rows))
pay=json.load(open('/downloads/fact_source_restore_169_2026-12-14-bc7d8688.json'))
idx={r['id']:r for r in rows}
applied=[];refused=[]
for p in pay['rows']:
    r=idx.get(p['id'])
    if r is None: refused.append((p['id'],'id not in served pack')); continue
    if 'fact_source' in r: refused.append((p['id'],'served row already carries the key')); continue
    if ish(r)!=p['item_sha256']: refused.append((p['id'],'item_sha256 mismatch')); continue
    if not str(p['fact_source']).strip(): refused.append((p['id'],'empty value')); continue
    r['fact_source']=p['fact_source']; applied.append(p['id'])
print('applied',len(applied),'refused',len(refused))
if refused: print('REFUSED',refused)
assert not refused
diffs=[]
for a,b in zip(before,rows):
    assert a['id']==b['id']
    ka,kb=set(a),set(b)
    if ka!=kb: diffs.append((b['id'],sorted(kb-ka),sorted(ka-kb)))
    for f in ka&kb:
        if a[f]!=b[f]: diffs.append((b['id'],'CHANGED:'+f,None))
print('rows changed',len(diffs),'all pure fact_source adds:',all(d[1]==['fact_source'] and d[2]==[] for d in diffs))
print('changed id set == applied set:',set(d[0] for d in diffs)==set(applied))
plain=json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()
iv=os.urandom(12)
blob=AESGCM(KEY).encrypt(iv,gzip.compress(plain,9),None)
name=hashlib.sha256(blob).hexdigest()[:16]+'.bin'
open(name,'wb').write(blob)
h=hashlib.sha256(blob).hexdigest()
print('new bin',name,len(blob),'sha',h)
e['n']=name; e['iv']=base64.b64encode(iv).decode(); e['sz']=len(blob); e['h']=h
json.dump(meta,open('meta.json','w'),separators=(',',':'))
rt=json.loads(gzip.decompress(AESGCM(KEY).decrypt(iv,open(name,'rb').read(),None)))
print('round-trip rows',len(rt),'with fact_source',sum(1 for r in rt if 'fact_source' in r))
assert len(rt)==5849
print('OK')
