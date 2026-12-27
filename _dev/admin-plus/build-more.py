#!/usr/bin/env python3
"""Admin Console additions, step 2 (z1104). Run from the repository root:
    python3 -I _dev/admin-plus/build-more.py
1. Splices the served App chunk (each splice found exactly once, or refused) and writes assets/app-<sha16>.js:
   every admin list loads all its rows, 1,000 at a time (codes, members, access requests, messages, copy protection,
   downloads, open flags, SBA drafts), and each Contact us message that left an email gets a "Reply by email" button
   (handled by admin-plus, window.__haReply). Updates _dev/offline/entry-splices.json.
2. Writes admin-plus-<sha16>.js from _dev/admin-plus/admin-plus.src.js and names it in index.html.
Then run: python3 -I _dev/offline/bump.py <next build>
The database side is _dev/admin-plus/admin-more.sql."""
import hashlib, json, sys, re, glob, os

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8').write(s)
def h16(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]

ALL = ('window.__haAll=async(__f)=>{let __o=[],__i=0;for(;;){let __r=await __f().range(__i,__i+999);if(__r.error)return __r;'
       'let __d=__r.data||[];__o=__o.concat(__d);if(__d.length<1000)return{data:__o,error:null};__i+=1000}};'
       'window.__haAllRpc=async(__n,__a)=>{let __c=await De(),__r=await window.__haAll(()=>__c.rpc(__n,__a||{}));if(__r.error)throw __r.error;return __r.data};')
QF = 'from("question_flags").select("id,item_key,reason,status,created_at,resolved_at").eq("status","open").order("created_at",{ascending:!1})'
AQ = 'from("admin_questions").select("*").order("id",{ascending:!1})'
BASE = 'assets/app-4903edfad1ff60eb.js'
SPLICES = [
    ('function Gw({onExit:a}){window.__haAdminRpc=async(__n,__a)=>(await De()).rpc(__n,__a);',
     'function Gw({onExit:a}){window.__haAdminRpc=async(__n,__a)=>(await De()).rpc(__n,__a);' + ALL),
    ('let pe=await C.from("promo_codes").select("id,label,plan_scope,duration_days,max_redemptions,redemptions,status,expires_at").order("id",{ascending:!1}).limit(300)',
     'let pe=await window.__haAll(()=>C.from("promo_codes").select("id,label,plan_scope,duration_days,max_redemptions,redemptions,status,expires_at").order("id",{ascending:!1}))'),
    ('ne=await C.from("members").select(zi()?"email,approved_at,removed_at,device_cap,removals_per_week,is_admin_flag":"email,approved_at,removed_at,is_admin_flag").order("approved_at",{ascending:!1})',
     'ne=await window.__haAll(()=>C.from("members").select(zi()?"email,approved_at,removed_at,device_cap,removals_per_week,is_admin_flag":"email,approved_at,removed_at,is_admin_flag").order("approved_at",{ascending:!1}).order("email"))'),
    ('let Ne=await C.from("access_requests").select("id,email,name,message,created_at,status,decided_at,delivered_at").order("id",{ascending:!1}).limit(300)',
     'let Ne=await window.__haAll(()=>C.from("access_requests").select("id,email,name,message,created_at,status,decided_at,delivered_at").order("id",{ascending:!1}))'),
    ('let T=await C.rpc("owner_list_contact_messages",{p_limit:300})',
     'let T=await window.__haAll(()=>C.rpc("owner_list_contact_messages",{p_limit:1000000}))'),
    ('d=()=>Qi("owner_protect_list").then(',
     'd=()=>(window.__haAllRpc?window.__haAllRpc("owner_protect_list"):Qi("owner_protect_list")).then('),
    ('Qi("owner_download_stats").then(',
     '(window.__haAllRpc?window.__haAllRpc("owner_download_stats"):Qi("owner_download_stats")).then('),
    ('let h=await(await De()).' + QF + '.limit(300)',
     'let __qf=await De(),h=await(window.__haAll?window.__haAll(()=>__qf.' + QF + '.order("id")):__qf.' + QF + '.limit(1000))'),
    ('let A=await(await De()).' + AQ + '.limit(200)',
     'let __aq=await De(),A=await(window.__haAll?window.__haAll(()=>__aq.' + AQ + '):__aq.' + AQ + '.limit(1000))'),
    ('children:C.done_at?"Reopen":"Mark done"})',
     'children:C.done_at?"Reopen":"Mark done"}),C.email?(0,e.jsx)("button",{type:"button",className:"qb-toggle","data-ha-reply":C.id,'
     'onClick:__ev=>{window.__haReply&&window.__haReply(C,__ev.currentTarget)},children:"Reply by email"}):null'),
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
for line in ['%-42s # served app chunk (admin lists load every row, reply by email to messages)' % new_chunk,
             '%-42s # ROLLBACK - app chunk z1103, before full lists and replies' % BASE,
             '%-42s # named by the served page (admin statistics, renewal, email all, replies, countries)' % jname]:
    if line.split()[0] not in [k.split()[0] for k in keep if k.strip()]:
        keep.append(line)
wr('keep-list.txt', '\n'.join(keep) + '\n')
print(json.dumps({'chunk': new_chunk, 'addon': jname}))
