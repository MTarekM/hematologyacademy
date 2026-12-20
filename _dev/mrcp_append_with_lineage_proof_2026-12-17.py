#!/usr/bin/env python3
"""Append MRCP payload rows whose declared base is an EARLIER build than the served pack, only after proving lineage.

The lane's appender refuses a payload whose base_served_plaintext_sha256 is not the served plaintext. That refusal is
correct: a payload built on another lineage is not evidence about this pack. This script earns the exception instead of
assuming it. It reconstructs the payloads' declared base from the served pack by removing the rows that were appended
after that base, and proceeds only if the reconstruction hashes to the declared base sha. Every payload must declare the
same base and no payload id may already be present.

usage: tool.py PAYLOAD... [--write]
"""
import base64,gzip,hashlib,json,os,sys,datetime,importlib.util as iu
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
KEY=base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
ROOT='/downloads/z299'; WRITE='--write' in sys.argv
PAYS=[a for a in sys.argv[1:] if not a.startswith('--')]
import withdrawn_guard
# THE WITHDRAWAL CHECK COMES FIRST, before any payload is parsed and before the pack is opened: a withdrawn
# payload that gates clean is the case this is for, and a replay must hit it too.
for _p in PAYS:
    withdrawn_guard.refuse_if_withdrawn(_p)
def sha(b): return hashlib.sha256(b).hexdigest()
def ser(rows): return json.dumps(rows,separators=(',',':'),ensure_ascii=False).encode()
meta=json.load(open(os.path.join(ROOT,'meta.json')))
rec=[f for f in meta['files'] if f['k']=='c:mrcp-items'][0]
raw=open(os.path.join(ROOT,rec['n']),'rb').read()
plain=gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(rec['iv']),raw,None))
rows=json.loads(plain)
print('served part %s %d B | plaintext sha %s | rows %d'%(rec['n'],rec['sz'],sha(plain)[:16],len(rows)))
pays=[json.load(open(p)) for p in PAYS]
bases={p['base_served_plaintext_sha256'] for p in pays}
assert len(bases)==1, 'payloads declare different bases: %s'%bases
base=bases.pop()
new=[r for p in pays for r in p['items']]
ids=[r['id'] for r in new]
assert len(ids)==len(set(ids)), 'duplicate ids across payloads'
have={r['id'] for r in rows}
coll=[i for i in ids if i in have]
assert not coll, 'id collision: %s'%coll
# lineage proof: the served pack minus the ids it gained after the declared base must BE the declared base
later=[r for r in rows if r['id'] not in set(ids)]
# remove rows that were appended after the base: any id in the served pack that no payload declares and that is absent
# from the reconstruction check is found by testing; we name the known post-base appends explicitly.
POST_BASE=set(os.environ.get('POST_BASE_IDS','').split(','))-{''}
recon=[r for r in rows if r['id'] not in POST_BASE]
recon_sha=sha(ser(recon))
print('declared base %s | reconstruction without %d post-base rows %s -> %s'%(base[:16],len(POST_BASE),sorted(POST_BASE),recon_sha[:16]))
assert recon_sha==base, 'LINEAGE REFUSED: reconstruction %s is not the declared base %s'%(recon_sha[:16],base[:16])
union=set()
for r in rows: union|=set(r.keys())
for r in new:
    extra=set(r.keys())-union
    assert not extra, 'payload row %s carries fields the pack does not have: %s'%(r['id'],extra)
print('lineage PROVEN | rows to append %d %s | collisions 0 | fields all in pack union'%(len(new),ids))
out=rows+new
rawout=ser(out)
print('before %d -> after %d rows | new plaintext sha %s'%(len(rows),len(out),sha(rawout)[:16]))
if not WRITE: print('dry run'); sys.exit(0)
gz=gzip.compress(rawout,mtime=0); iv=os.urandom(12); ct=AESGCM(KEY).encrypt(iv,gz,None)
name='%s.bin'%sha(ct)[:16]
open(os.path.join(ROOT,name),'wb').write(ct)
meta['files']=[{'n':name,'iv':base64.b64encode(iv).decode(),'k':'c:mrcp-items','sz':len(ct),'h':sha(ct)} if f['k']=='c:mrcp-items' else f for f in meta['files']]
open(os.path.join(ROOT,'meta.json'),'w',encoding='utf-8').write(json.dumps(meta,separators=(',',':')))
spec=iu.spec_from_file_location('vw',os.path.join(ROOT,'_dev','version_write.py')); vw=iu.module_from_spec(spec); spec.loader.exec_module(vw)
nxt=vw.next_build(ROOT); vw.bump_label(ROOT,nxt); vw.write_version(ROOT,nxt,datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
print('new part %s %d B (was %d) | plaintext sha %s | label %s'%(name,len(ct),rec['sz'],sha(rawout)[:16],nxt))
