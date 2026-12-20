#!/usr/bin/env python3
"""Apply the prepared MRCP/USMLE release (default filter on one system + blitz mounts) to the worktree.
Prepared and verified against the served chunk app-2b9c320e5f782ddc.js:
  chunk app-31d6c7005b8bf9f2.js  parse OK, containment byte-identical, delta +818 B in f0 and u0 only
  entry entry-19b1f63923fcd890.js  3 chunk refs re-pointed, containment byte-identical
  index.html  2 entry refs re-pointed, importmap key untouched
Copies artefacts in and updates build.json/version.json. Does not commit or push."""
import hashlib, json, os, shutil, datetime
root='/downloads/z299'
chunk='app-31d6c7005b8bf9f2.js'; entry='entry-19b1f63923fcd890.js'
old_chunk='assets/app-2b9c320e5f782ddc.js'; old_entry='assets/entry-1427f788fedf86a7.js'
cd=open('/tmp/'+chunk,'rb').read(); ed=open('/tmp/'+entry,'rb').read()
csha=hashlib.sha256(cd).hexdigest(); esha=hashlib.sha256(ed).hexdigest()
assert csha.startswith('31d6c7005b8bf9f2'), csha
assert esha.startswith('19b1f63923fcd890'), esha
shutil.copyfile('/tmp/'+chunk, os.path.join(root,'assets',chunk))
shutil.copyfile('/tmp/'+entry, os.path.join(root,'assets',entry))
shutil.copyfile('/tmp/index-new.html', os.path.join(root,'index.html'))
b=json.load(open(os.path.join(root,'build.json')))
now=datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
b['entry']='assets/'+entry; b['at']=now
for p in ('assets/'+chunk,'assets/'+entry):
    if p not in b['emitted']: b['emitted'].append(p)
b['sha256']['assets/'+chunk]=csha; b['sha256']['assets/'+entry]=esha
b['entryImportMap']={k:'./assets/'+entry for k in b['entryImportMap']}
for p in (old_entry,old_chunk):
    if p not in b['retainedModules']: b['retainedModules'].append(p)
json.dump(b,open(os.path.join(root,'build.json'),'w'),separators=(',',':'))
v=json.load(open(os.path.join(root,'version.json')))
v['entry']='assets/'+entry; v['at']=now
json.dump(v,open(os.path.join(root,'version.json'),'w'),separators=(',',':'))
print('applied assets/'+chunk, csha)
print('applied assets/'+entry, esha)
print('at', now)
