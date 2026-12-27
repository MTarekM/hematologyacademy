#!/usr/bin/env python3
"""Admin Console additions (z1096). Run from the repository root:
    python3 -I _dev/admin-plus/build.py
1. Splices the served App chunk (each splice found exactly once, or refused) and writes
   assets/app-<sha16>.js: the Admin screen hands its signed-in client to the add-on
   (window.__haAdminRpc), and its lists load the newest 300 codes, requests and messages
   instead of every code ever made. Adds the entry splices to _dev/offline/entry-splices.json.
2. Writes admin-plus-<sha16>.js from _dev/admin-plus/admin-plus.src.js and names it in index.html
   (after admin-days). Older admin-plus copies are removed.
Then run: python3 -I _dev/offline/bump.py <next build>
The database side is /mnt/project-files/admin-plus/admin-plus.sql (copy in _dev/admin-plus)."""
import hashlib, json, sys, re, glob, os

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]

BASE = 'assets/app-07825f53caa77a9e.js'
SPLICES = [
    ('function Gw({onExit:a}){',
     'function Gw({onExit:a}){window.__haAdminRpc=async(__n,__a)=>(await De()).rpc(__n,__a);'),
    ('"id,label,plan_scope,duration_days,max_redemptions,redemptions,status,expires_at").order("id",{ascending:!1})',
     '"id,label,plan_scope,duration_days,max_redemptions,redemptions,status,expires_at").order("id",{ascending:!1}).limit(300)'),
    ('"id,email,name,message,created_at,status,decided_at,delivered_at").order("id",{ascending:!1}).limit(100)',
     '"id,email,name,message,created_at,status,decided_at,delivered_at").order("id",{ascending:!1}).limit(300)'),
    ('rpc("owner_list_contact_messages",{p_limit:100})', 'rpc("owner_list_contact_messages",{p_limit:300})'),
]

ver = json.load(open('version.json'))
entry = rd(ver['entry'])
base_name = BASE.split('/')[-1]
if base_name not in entry:
    sys.exit('refused: the served entry does not import ' + BASE)
base = rd(BASE)
if h16(base) != BASE[11:27]:
    sys.exit('refused: base chunk bytes do not match its name')
out = base
for old, new in SPLICES:
    n = out.count(old)
    if n != 1:
        sys.exit('refused: splice found %d times: %s' % (n, old[:70]))
    out = out.replace(old, new)
new_chunk = 'assets/app-%s.js' % h16(out)
wr(new_chunk, out)
new_name = new_chunk.split('/')[-1]

sp_path = '_dev/offline/entry-splices.json'
sp = json.load(open(sp_path))
sp = [r for r in sp if not (r[1] and base_name in r[1] and new_name not in r[1])]
want = [
    ('m.f=["./%s"' % base_name, 'm.f=["./%s"' % new_name),
    ('let qt=await Ra(()=>Gt(()=>ut(()=>Be(()=>import("./%s")' % base_name, 'let qt=await Ra(()=>Gt(()=>ut(()=>Be(()=>import("./%s")' % new_name),
    ('.catch(function(){return Be(()=>import("./%s")' % base_name, '.catch(function(){return Be(()=>import("./%s")' % new_name),
]
for a, b in want:
    if entry.count(a) != 1 and entry.count(b) != 1:
        sys.exit('refused: entry splice not found once: ' + a[:60])
    if [a, b] not in sp:
        sp.append([a, b])
wr(sp_path, json.dumps(sp, indent=1, ensure_ascii=False) + '\n')

js = rd('_dev/admin-plus/admin-plus.src.js')
jname = 'admin-plus-%s.js' % h16(js)
wr(jname, js)
for f in glob.glob('admin-plus-*.js'):
    if f != jname: os.remove(f)
idx = rd('index.html')
tag = '<script defer src="./%s"></script>' % jname
pat = r'<script defer src="\./admin-plus-[0-9a-f]{16}\.js"></script>'
if re.search(pat, idx):
    idx = re.sub(pat, tag, idx)
else:
    a = re.search(r'<script defer src="\./admin-days-[0-9a-f]{16}\.js"></script>', idx)
    if not a: sys.exit('refused: admin-days tag not found')
    idx = idx[:a.end()] + tag + idx[a.end():]
wr('index.html', idx)

keep = rd('keep-list.txt').rstrip('\n').split('\n')
for line in ['%-42s # served app chunk (Admin hands its client to admin-plus, lists capped at 300)' % new_chunk,
             '%-42s # ROLLBACK - app chunk before the admin additions' % BASE,
             '%-42s # named by the served page (script src, admin statistics, renewal, email all)' % jname]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]:
        keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(json.dumps({'chunk': new_chunk, 'addon': jname}))
