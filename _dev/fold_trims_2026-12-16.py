#!/usr/bin/env python3
"""Fold the option trims and the explanation echo back over rows a stale payload had reverted.

Both payloads express their change as a `changes` list of {field, index?, after}. This applies ONLY the two
fields named on the command line, at the index when one is given, and refuses if the write would touch the
answer field - the nine answers corrected at z743 must survive this untouched.

usage: fold_trims_2026-12-16.py --payload F --expect-sha F=SHA ... --expect-bank-sha B [--write]
"""
import argparse, collections, copy, datetime, hashlib, json, os, re, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import bump_label, next_build, write_version
from guard_new_keys import gained_or_lost

ROOT = '/downloads/z299'
GEN = 'dev/fold_trims_2026-12-16.py'
FIELDS = ('options', 'explanation')
GUARD_ANSWERS = {'s1-hem-2300':1,'s1-hem-2301':3,'s1-hem-2303':0,'s1-hem-2304':2,'s1-hem-2305':3,
                 's1-hem-2307':1,'s1-hem-2308':0,'s1-hem-2310':1,'s1-hem-2311':3}

def sha256(p):
    h=hashlib.sha256()
    with open(p,'rb') as fh:
        for b in iter(lambda: fh.read(1<<20), b''): h.update(b)
    return h.hexdigest()

def jd(x): return json.dumps(x, sort_keys=True, ensure_ascii=False)

ap=argparse.ArgumentParser()
ap.add_argument('--payload', action='append', required=True)
ap.add_argument('--expect-sha', action='append', default=[])
ap.add_argument('--expect-bank-sha', required=True)
ap.add_argument('--write', action='store_true')
a=ap.parse_args()

declared={}
for pair in a.expect_sha:
    p,s=pair.rsplit('=',1); declared[os.path.abspath(p)]=s
for p in a.payload:
    d=declared.get(os.path.abspath(p))
    if not d or len(d)<16: raise SystemExit('REFUSING: no --expect-sha for %s' % os.path.basename(p))
    got=sha256(p)
    if not got.startswith(d): raise SystemExit('REFUSING: %s hashes to %s..., declared %s...' % (os.path.basename(p),got[:16],d[:16]))
    print('  sha OK  %-56s %s' % (os.path.basename(p), got[:16]))

html=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
names=set(re.findall(r'step1-[0-9a-f]+\.js',html))
if len(names)!=1: raise SystemExit('STOP: index.html names %r chunks' % sorted(names))
served_name=names.pop()
bank=sha256(os.path.join(ROOT,served_name))
if bank!=a.expect_bank_sha: raise SystemExit('REFUSING: served chunk %s is %s..., declared %s...' % (served_name,bank[:16],a.expect_bank_sha[:16]))
raw=open(os.path.join(ROOT,served_name),encoding='utf-8').read()
items=json.loads(raw[len('window.__UGDATA='):])
ORIG=copy.deepcopy(items); by={x['id']:x for x in items}
print('bank %s matches the served chunk %s, %d rows' % (bank[:16],served_name,len(items)))
before={}
changed=collections.Counter(); rows=[]
for p in a.payload:
    d=json.load(open(p,encoding='utf-8'))
    rs=d.get('rows') or d.get('items') or []
    print('  %s: %d row(s)' % (os.path.basename(p), len(rs)))
    for r in rs:
        sv=by.get(r['id'])
        if sv is None: raise SystemExit('STOP: %s is not served' % r['id'])
        for ch in r.get('changes') or []:
            f=ch.get('field')
            if f not in FIELDS: continue
            if f=='answer': raise SystemExit('STOP: a payload would write the answer field; refusing')
            idx=ch.get('index')
            cur=sv.get(f)
            if idx is not None:
                if not isinstance(cur,list) or not (0<=idx<len(cur)): raise SystemExit('STOP: %s %s[%r] does not resolve' % (r['id'],f,idx))
                if jd(cur[idx])==jd(ch.get('after')): continue
                before.setdefault(r['id'],{}).setdefault(f,{})[idx]=cur[idx]
                cur[idx]=ch.get('after'); changed['%s[%d]'%(f,idx)]+=1
            else:
                if jd(cur)==jd(ch.get('after')): continue
                before.setdefault(r['id'],{})[f]=copy.deepcopy(cur)
                sv[f]=ch.get('after'); changed[f]+=1
        rows.append(r['id'])
print('FOLD  %d rows touched; by field: %s' % (len(before), dict(changed)))
if not before: raise SystemExit('STOP: nothing to change; refusing to build an identical chunk')
for rid in sorted(before): print('  %-14s %s' % (rid, ','.join(sorted(before[rid]))))

if 'window.__UGDATA='+json.dumps(ORIG,separators=(',',':'),ensure_ascii=False)!=raw:
    raise SystemExit('STOP: the reversal does not reproduce the served chunk')
print('REVERSAL  restoring the served rows reproduces the chunk byte for byte: PASS')
bad=[i for i,want in GUARD_ANSWERS.items() if by[i]['answer']!=want]
print('  the nine corrected answers still in place: %d of %d' % (len(GUARD_ANSWERS)-len(bad), len(GUARD_ANSWERS)))
if bad: raise SystemExit('STOP: this fold moved the answers on %r' % bad)
moved=[x['id'] for x,o in zip(items,ORIG) if jd({k:v for k,v in x.items() if k not in FIELDS})!=jd({k:v for k,v in o.items() if k not in FIELDS})]
print('  rows where anything outside %s moved: %d' % (list(FIELDS), len(moved)))
if moved: raise SystemExit('STOP: %r' % moved[:5])
bad2=gained_or_lost(ORIG,items)
print('  rows whose key set changed: %d' % len(bad2))
if bad2: raise SystemExit('STOP: %r' % dict(list(bad2.items())[:3]))

chunk='window.__UGDATA='+json.dumps(items,separators=(',',':'),ensure_ascii=False)
chunk_sha=hashlib.sha256(chunk.encode()).hexdigest()
name='step1-%s.js'%chunk_sha[:16]
cnt=collections.Counter(x.get('chapter') for x in items)
reg={'generated_by':GEN,'built_against':chunk_sha,'items':len(items),
     'banks':{'ug':{'items':len(items),'sections':[{'sec':'ug','modules':[{'ch':k,'count':v} for k,v in cnt.most_common()],'total':len(items)}],'packed_by':GEN}}}
regtext='window.__REGISTRY='+json.dumps(reg,separators=(',',':'))
regname='registry-%s.js'%hashlib.sha256(regtext.encode()).hexdigest()[:16]
print('BUILD  chunk %s (%d chars, sha %s), registry %s' % (name,len(chunk),chunk_sha[:16],regname))
if not a.write:
    print('dry run: nothing written'); sys.exit(0)
open(os.path.join(ROOT,name),'w',encoding='utf-8').write(chunk)
open(os.path.join(ROOT,regname),'w',encoding='utf-8').write(regtext)
oldreg=re.findall(r'registry-[0-9a-f]+\.js',html)
html2=html.replace('./'+served_name,'./'+name).replace('./'+oldreg[0],'./'+regname)
nb=os.path.getsize(os.path.join(ROOT,name))
banks=sorted(set(re.findall(r's2data-[0-9a-f]+\.js',html)))
bb=os.path.getsize(os.path.join(ROOT,banks[0])); total=nb+bb
gz=(len(zlib.compress(open(os.path.join(ROOT,name),'rb').read(),9))+len(zlib.compress(open(os.path.join(ROOT,banks[0]),'rb').read(),9)))
for rx,rep in [(r'step1-[0-9a-f]{16}\.js [\d,]+ B','%s %s B'%(name,format(nb,','))),
               (r'[\d,]+ B on disk, [\d,]+ B together','%s B on disk, %s B together'%(format(bb,','),format(total,','))),
               (r'[\d,]+ B of that is what','%s B of that is what'%format(gz,',')),
               (r'the [\d.,]+ (?:MB|B) cannot compete','the %s B cannot compete'%format(total,','))]:
    html2,n=re.subn(rx,rep,html2,count=1)
    if n!=1: raise SystemExit('STOP: the page comment no longer carries %r' % rx)
open(os.path.join(ROOT,'index.html'),'w',encoding='utf-8').write(html2)
nxt=next_build(ROOT); bump_label(ROOT,nxt)
write_version(ROOT,nxt,datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
sb=json.load(open(os.path.join(ROOT,'served-bank.json')))
sb.update({'build':nxt,'bank':name,'sha256':chunk_sha,'rows':len(items),'written_at':datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')})
open(os.path.join(ROOT,'served-bank.json'),'w',encoding='utf-8').write(json.dumps(sb,indent=2)+'\n')
print('label %s | served-bank.json %s %s' % (nxt,sb['bank'],sb['sha256'][:16]))
back={x['id']:x for x in json.loads(open(os.path.join(ROOT,name),encoding='utf-8').read()[len('window.__UGDATA='):])}
for rid in sorted(before):
    print('  READ BACK %-14s answer %d | options changed: %s' % (rid,back[rid]['answer'],'yes' if 'options' in before[rid] else 'no'))
