#!/usr/bin/env python3
"""Sweep every path the served site actually names, and print a verdict.

The population, and where each path comes from:
  - every script and stylesheet tag in the served index.html (registry, subtopics, stylesheet)
  - the two banks named in the page's inline defer-loader array
  - the entry named by the page's ha-entry meta, and every asset that entry imports (resolved under assets/)
  - the Step 1 chunk derived from the served registry's built_against
  - ten static files the site serves: version.json, meta.json, admin-config.js, presence.js,
    served-bank.json, manifest.webmanifest, favicon-v2.ico, icon-192-v2.png, icon-512-v2.png,
    apple-touch-icon-v2.png

A path whose name carries a 16-hex content hash must also hash to that prefix, except step1-subtopics, whose
name comes from the subtopic key set rather than from its bytes. The verdict line is printed last so a killed
run still shows what it reached.

usage: sweep_served_2026-12-16.py
"""
import re,json,urllib.request,hashlib,sys
B='https://mtarekm.github.io/hematologyacademy/'
def get(p):
    r=urllib.request.urlopen(B+p,timeout=60); return r.status,r.read()
h=get('index.html')[1].decode()
paths=set()
for m in re.finditer(r'(?:src|href)="\./([A-Za-z0-9_.\-]+\.(?:js|css))"',h): paths.add(m.group(1))
files=re.search(r'var files = \[([^\]]+)\]',h)
banks=re.findall(r'"\./([^"]+)"',files.group(1)) if files else []
paths|=set(banks)
entry=re.search(r'<meta name="ha-entry" content="\./([^"]+)"',h).group(1)
paths.add(entry)
e=get(entry)[1].decode()
for m in re.finditer(r'\./([A-Za-z0-9_.\-]+\.(?:js|css))',e): paths.add('assets/'+m.group(1))
reg=[p for p in paths if p.startswith('registry-')][0]
d=json.loads(get(reg)[1].decode()[len('window.__REGISTRY='):])
paths.add('step1-%s.js'%d['built_against'][:16])
# the static files the earlier 20-path sweep covered, so the population is comparable
for extra in ('version.json','meta.json','admin-config.js','presence.js','served-bank.json',
              'manifest.webmanifest','favicon-v2.ico','icon-192-v2.png','icon-512-v2.png','apple-touch-icon-v2.png'):
    paths.add(extra)
ok=0; bad=[]
for p in sorted(paths):
    try:
        st,b=get(p); sha=hashlib.sha256(b).hexdigest()
        mm=re.match(r'.*-([0-9a-f]{16})\.(js|css)$',p)
        name_ok = (not mm) or p.startswith('step1-subtopics-') or sha.startswith(mm.group(1))
        if st==200 and name_ok: ok+=1
        else: bad.append((p,st,sha[:16]))
    except Exception as ex: bad.append((p,'ERR',str(ex)[:40]))
print('paths swept: %d | 200 and name-consistent: %d | failures: %d' % (len(paths),ok,len(bad)))
for x in bad: print('   ',x)
print('VERDICT: %s - %d paths resolved from the served index.html and the served entry' % ('PASS' if not bad else 'FAIL', len(paths)))
