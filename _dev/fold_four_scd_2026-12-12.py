#!/usr/bin/env python3
"""Four thin lecture records replaced by key: three whole-record, one keeping sourceRecord.

MODE PER KEY, decided on measured fields rather than on a rule of thumb:
  scd-heart-kidney, tdt, platelet-transfusion  WHOLE-RECORD. Their served rows carry sub and srcs
    and nothing else the payload lacks. The reader derives srcs from the payload's refs when srcs is
    absent and falls back to audience when sub is absent, so nothing rendered is lost.
  scd-stroke  FIELD-LEVEL, sourceRecord kept. It is provenance, nothing renders it, and losing it to
    make a fold tidy is the same fault as losing a figure.
  scd-pain    NOT FOLDED. It carries figs and figsNote, which nothing derives.

usage: fold_four_scd_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
ROOT='/downloads/z299'
KEYPATH='/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
enc=lambda o: json.dumps(o,ensure_ascii=False,separators=(',',':'))
FOUR=[('/downloads/scd-heart-kidney-v2-e2f93b64.json','62dea775','scd-heart-kidney','whole'),
      ('/downloads/tdt-v2-0930f9b4.json','714d323e','tdt','whole'),
      ('/downloads/platelet-transfusion-v2-d149f380.json','c0404eaa','platelet-transfusion','whole'),
      ('/downloads/scd-stroke-v2-40c860c1.json','deb46db1','scd-stroke','keep')]
KEEP=('sourceRecord',)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--write',action='store_true'); a=ap.parse_args()
    key=base64.b64decode(open(KEYPATH).read().strip())
    pays=[]
    for path,want,k,mode in FOUR:
        b=open(path,'rb').read(); got=hashlib.sha256(b).hexdigest()
        if not got.startswith(want): raise SystemExit('STOP: %s is %s'%(path,got[:8]))
        rec=json.loads(b)
        if rec['key']!=k: raise SystemExit('STOP: %s key %r'%(path,rec['key']))
        pays.append((os.path.basename(path),got[:8],rec,mode))
    print('payloads   %d, shas verified: %s'%(len(pays),', '.join('%s %s'%(r['key'],s) for _,s,r,_ in pays)))
    meta=json.load(open(os.path.join(ROOT,'meta.json'),encoding='utf-8'))
    rows=[x for x in meta['files'] if x['k']=='d']
    cat=b''.join(AESGCM(key).decrypt(base64.b64decode(x['iv']),open(os.path.join(ROOT,x['n']),'rb').read(),None) for x in rows)
    text=gzip.decompress(cat).decode('utf-8'); D=json.loads(text)
    if enc(D)!=text: raise SystemExit('STOP: payload does not re-serialise byte-identically')
    print('containment whole payload re-serialises byte-identical (%d B, %d keys)'%(len(text),len(D)))
    L=D['data/lectures']['LECTURES']; before=json.loads(json.dumps(L))
    idx={}
    for _,_,rec,_ in pays:
        h=[i for i,r in enumerate(L) if r['key']==rec['key']]
        if len(h)!=1: raise SystemExit('STOP: %r appears %d times'%(rec['key'],len(h)))
        idx[rec['key']]=h[0]
    problems=[]
    for _,_,rec,mode in pays:
        k=rec['key']; served=L[idx[k]]
        served_only=[f for f in served if f not in rec]
        if mode=='whole':
            merged=rec
            print('  %-20s WHOLE-RECORD; served-only fields dropped: %s'%(k,', '.join(served_only) or 'none'))
        else:
            merged=dict(rec)
            for f in KEEP:
                if f in served: merged[f]=served[f]
            kept=[f for f in served_only if f in KEEP]
            print('  %-20s FIELD-LEVEL; kept from the served row: %s; dropped: %s'
                  %(k,', '.join(kept) or 'none',', '.join(f for f in served_only if f not in KEEP) or 'none'))
        L[idx[k]]=merged
    keys=[r['key'] for r in L]
    if len(L)!=len(before): problems.append(('count','%d -> %d'%(len(before),len(L))))
    if len(set(keys))!=len(keys): problems.append(('dup keys',sorted({k for k in keys if keys.count(k)>1})[:5]))
    for _,_,rec,_ in pays:
        c=keys.count(rec['key'])
        print('EXACTLY ONCE  %-20s %d'%(rec['key'],c))
        if c!=1: problems.append(('touched',rec['key']))
    touched={p[2]['key'] for p in pays}; kept_map={r['key']:r for r in before if r['key'] not in touched}
    for r in L:
        if r['key'] in touched: continue
        if enc(r)!=enc(kept_map[r['key']]): problems.append(('untouched changed',r['key']))
    if problems: raise SystemExit('STOP: %r'%problems[:5])
    print('asserted   %d -> %d records, %d distinct keys, every untouched record byte-identical'%(len(before),len(L),len(set(keys))))
    D2=dict(D); D2['data/lectures']={'LECTURES':L}
    for k in D:
        if k!='data/lectures' and enc(D2[k])!=enc(D[k]): raise SystemExit('STOP: key %r changed'%k)
    print('containment every other payload key byte-identical (%d keys)'%(len(D)-1))
    if not a.write: print('\ndry run: nothing written'); return 0
    body=gzip.compress(enc(D2).encode(),mtime=0); n=len(rows); size=-(-len(body)//n)
    for row,part in zip(rows,[body[i*size:(i+1)*size] for i in range(n)]):
        iv=os.urandom(12); ct=AESGCM(key).encrypt(iv,part,None)
        name=hashlib.sha256(ct).hexdigest()[:16]+'.bin'
        open(os.path.join(ROOT,name),'wb').write(ct)
        row.update({'n':name,'iv':base64.b64encode(iv).decode(),'sz':len(ct),'h':hashlib.sha256(ct).hexdigest()})
    open(os.path.join(ROOT,'meta.json'),'w',encoding='utf-8').write(enc(meta))
    label='z401'
    html=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
    cur=re.search(r'ha-build" content="(z\d+)"',html).group(1)
    open(os.path.join(ROOT,'index.html'),'w',encoding='utf-8').write(html.replace('content="%s"'%cur,'content="%s"'%label))
    sw=open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read()
    sw2=re.sub(r"const BUILD = 'z\d+';","const BUILD = '%s';"%label,sw)
    if sw2==sw: raise SystemExit('STOP: sw BUILD did not change')
    open(os.path.join(ROOT,'sw.js'),'w',encoding='utf-8').write(sw2)
    entry=re.sub(r'^\./','',re.search(r'ha-entry" content="([^"]+)"',html).group(1))
    ver=json.dumps({'build':label,'entry':entry,'at':datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')},ensure_ascii=False,separators=(',',':'))
    for f in ('version.json','build.json'): open(os.path.join(ROOT,f),'w').write(ver)
    print('written    %s (%s -> %s), meta.json, index.html, sw.js, version.json, build.json; %d B json -> %d B gzip'%(label,cur,label,len(enc(D2)),len(body)))
    return 0

if __name__=='__main__': sys.exit(main())
