#!/usr/bin/env python3
"""Remove one duplicated lecture record and prove nothing else moved."""
import base64, collections, gzip, hashlib, json, os, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT='/downloads/z299'
KEYFILE='/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP=6982822
WRITE='--write' in sys.argv
DROP=sys.argv[sys.argv.index('--drop')+1]
KEEP=sys.argv[sys.argv.index('--keep')+1]

def main():
    key=base64.b64decode(open(KEYFILE).read().strip())
    meta=json.load(open(os.path.join(ROOT,'meta.json'))); files=meta['files']
    parts=b''
    for r in files:
        if r['k']=='d': parts+=AESGCM(key).decrypt(base64.b64decode(r['iv']),open(os.path.join(ROOT,r['n']),'rb').read(),None)
    payload=json.loads(gzip.decompress(parts)); L=payload['data/lectures']['LECTURES']
    d=[x for x in L if x.get('key')==DROP]; k=[x for x in L if x.get('key')==KEEP]
    if len(d)!=1 or len(k)!=1: raise SystemExit('STOP: expected one of each')
    if {a:b for a,b in d[0].items() if a!='key'}!={a:b for a,b in k[0].items() if a!='key'}:
        raise SystemExit('STOP: the two records are not identical apart from the key')
    if any(DROP in json.dumps(y, ensure_ascii=False) for y in L if y['key'] not in (DROP,KEEP)):
        raise SystemExit('STOP: another record references %s' % DROP)
    if any(f['k'].lower().replace('-','')==('dl:md-%s.pdf'%DROP).lower().replace('-','') for f in files):
        raise SystemExit('STOP: %s has a published artefact' % DROP)
    out=[x for x in L if x.get('key')!=DROP]
    print('dropped       %s (kept %s), %d -> %d lectures' % (DROP,KEEP,len(L),len(out)))
    before=collections.Counter((x.get('grp'),x.get('subg') or '') for x in L)
    after=collections.Counter((x.get('grp'),x.get('subg') or '') for x in out)
    moved={kk:after.get(kk,0)-before.get(kk,0) for kk in set(before)|set(after)}
    print('movement      %r' % {('%s / %s'%kk):v for kk,v in moved.items() if v})
    payload2=dict(payload); payload2['data/lectures']=dict(payload['data/lectures']); payload2['data/lectures']['LECTURES']=out
    changed=[x for x in payload if payload2[x]!=payload[x]]
    if changed!=['data/lectures']: raise SystemExit('STOP: more than data/lectures would change')
    back=dict(payload2); back['data/lectures']=dict(payload2['data/lectures']); back['data/lectures']['LECTURES']=L
    if json.dumps(back,ensure_ascii=False,sort_keys=True)!=json.dumps(payload,ensure_ascii=False,sort_keys=True):
        raise SystemExit('STOP: putting the record back does not reproduce the served payload')
    print('guard         putting the record back reproduces the served payload exactly')
    body=json.dumps(payload2,ensure_ascii=False,separators=(',',':')).encode(); gz=gzip.compress(body,9)
    chunks=[gz[i:i+CAP] for i in range(0,len(gz),CAP)]; rows=[];bins=[]
    for p in chunks:
        iv=os.urandom(12); ct=AESGCM(key).encrypt(iv,p,None); n=hashlib.sha256(ct).hexdigest()[:16]+'.bin'
        rows.append({'k':'d','n':n,'iv':base64.b64encode(iv).decode(),'sz':len(ct),'h':hashlib.sha256(ct).hexdigest()[:20]}); bins.append((n,ct))
    files2=[f for f in files if f['k']!='d']+rows
    print('parts         %d %s' % (len(rows),[r['n'] for r in rows]))
    if not WRITE: print('DRY RUN'); return
    for n,ct in bins: open(os.path.join(ROOT,n),'wb').write(ct)
    json.dump({'v':meta.get('v'),'files':files2},open(os.path.join(ROOT,'meta.json'),'w'),ensure_ascii=False,separators=(',',':'))
    print('written       %d parts + meta.json' % len(bins))
    print('STAGE         git add -A meta.json %s' % ' '.join(r['n'] for r in rows))
if __name__=='__main__': main()
