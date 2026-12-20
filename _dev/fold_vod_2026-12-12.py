import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
ROOT='/downloads/z299'; KEY=base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc=lambda o: json.dumps(o,ensure_ascii=False,separators=(',',':'))
ARRAY='data/m1-08-vod'; PATCH='/downloads/vod-distractor-patch-2026-12-12.json'
ap=argparse.ArgumentParser(); ap.add_argument('--write',action='store_true'); a=ap.parse_args()
patch=json.load(open(PATCH,encoding='utf-8'))
meta=json.load(open(os.path.join(ROOT,'meta.json'),encoding='utf-8')); rows=[x for x in meta['files'] if x['k']=='d']
cat=b''.join(AESGCM(KEY).decrypt(base64.b64decode(x['iv']),open(os.path.join(ROOT,x['n']),'rb').read(),None) for x in rows)
text=gzip.decompress(cat).decode('utf-8'); D=json.loads(text)
assert enc(D)==text, 'payload does not re-serialise byte-identically'
print('containment byte-identical, %d B, %d keys'%(len(text),len(D)))
node=D[ARRAY]; arr=node if isinstance(node,list) else (node.get('items') or list(node.values())[0])
before=json.loads(json.dumps(arr)); print('array %s: %d items, sha %s'%(ARRAY,len(arr),hashlib.sha256(enc(arr).encode()).hexdigest()[:8]))
for r in patch['rows']:
    h=[i for i,x in enumerate(arr) if x.get('n')==r['item_n']]
    assert len(h)==1, 'n=%r appears %d times'%(r['item_n'],len(h))
    it=arr[h[0]]; oi=r['option_index']; cur=it['options'][oi]
    assert cur!=r['replacement_text'], 'already applied'
    print(' n=%-3d opt %d key %s\n   was: %s\n   now: %s'%(r['item_n'],oi,it.get('answer'),cur[:110],r['replacement_text'][:110]))
    it['options'][oi]=r['replacement_text']
    assert it.get('answer')==r['key_index'], 'key moved'
touched={r['item_n'] for r in patch['rows']}
for old,cur in zip(before,arr):
    if old.get('n') in touched:
        diff={k for k in set(old)|set(cur) if old.get(k)!=cur.get(k)}; assert diff=={'options'}, diff
    else: assert enc(old)==enc(cur), 'untouched changed'
print('asserted: only "options" differs on the two touched items; every other item byte-identical')
D2=dict(D); D2[ARRAY]=node
for k in D:
    if k!=ARRAY: assert enc(D2[k])==enc(D[k]), k
print('containment: every other payload key byte-identical (%d keys)'%(len(D)-1))
if not a.write: print('dry run: nothing written'); sys.exit(0)
body=gzip.compress(enc(D2).encode(),mtime=0); n=len(rows); size=-(-len(body)//n)
for row,part in zip(rows,[body[i*size:(i+1)*size] for i in range(n)]):
    iv=os.urandom(12); ct=AESGCM(KEY).encrypt(iv,part,None); name=hashlib.sha256(ct).hexdigest()[:16]+'.bin'
    open(os.path.join(ROOT,name),'wb').write(ct); row.update({'n':name,'iv':base64.b64encode(iv).decode(),'sz':len(ct),'h':hashlib.sha256(ct).hexdigest()})
open(os.path.join(ROOT,'meta.json'),'w',encoding='utf-8').write(enc(meta))
label='z404'; html=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
cur=re.search(r'ha-build" content="(z\d+)"',html).group(1)
open(os.path.join(ROOT,'index.html'),'w',encoding='utf-8').write(html.replace('content="%s"'%cur,'content="%s"'%label))
sw=open(os.path.join(ROOT,'sw.js'),encoding='utf-8').read(); sw2=re.sub(r"const BUILD = 'z\d+';","const BUILD = '%s';"%label,sw)
assert sw2!=sw; open(os.path.join(ROOT,'sw.js'),'w',encoding='utf-8').write(sw2)
entry=re.sub(r'^\./','',re.search(r'ha-entry" content="([^"]+)"',html).group(1))
ver={'build':label,'entry':entry,'at':datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')}
open(os.path.join(ROOT,'version.json'),'w').write(enc(ver))
open(os.path.join(ROOT,'build.json'),'w').write(enc(dict(ver,emitted=['assets/entry.js','assets/app-da008d52.js','assets/vendor-ColqEBSj.js','registry-2cd5ff49.js','step1-8cd58d79.js','s2data-73ac68bb.js'])))
print('written %s (%s -> %s)'%(label,cur,label))
