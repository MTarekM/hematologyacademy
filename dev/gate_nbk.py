import json, lzma, re, sys
store=json.loads(lzma.open('/downloads/pages_canonical_0f02f928.json.xz','rb').read())
CAP=50000
def norm(s):
    s=s.lower(); s=re.sub(r'[^a-z0-9]+',' ',s); return ' '.join(s.split())
nstore={k:norm(v) for k,v in store.items()}
def nbk_id(url):
    m=re.search(r'(NBK\d+)', url or ''); return m.group(1) if m else None
for f in sys.argv[1:]:
    d=json.load(open(f)); its=d['items']
    print('==', f.split('/')[-1], len(its), 'items, store build 0f02f928,', len(store), 'pages')
    st={'nbk':0,'found':0,'notfound':0,'nocite':0,'external':0,'capped':0}
    for it in its:
        ev=it.get('evidence')
        evs=ev if isinstance(ev,list) else ([ev] if isinstance(ev,dict) else [])
        hits=[e for e in evs if isinstance(e,dict) and nbk_id(e.get('url'))]
        if not hits:
            st['nocite']+=1; st['external']+=len(evs); continue
        for e in hits:
            st['nbk']+=1
            pid=nbk_id(e['url']); page=store.get(pid)
            s=e.get('located_statement') or e.get('why') or ''
            if page is None:
                print('  %-18s %s  PAGE NOT IN STORE' % (it['id'], pid)); st['notfound']+=1; continue
            capped = len(page)>=CAP
            ok = norm(s) in nstore[pid]
            partial = (not ok) and norm(s)[:80] and norm(s)[:80] in nstore[pid]
            if ok: st['found']+=1; tag='found'
            elif partial: st['notfound']+=1; tag='PARTIAL (head matches, tail does not)'
            else: st['notfound']+=1; tag='NOT FOUND'
            if capped: st['capped']+=1
            print('  %-18s %s  %-6s %s%s' % (it['id'], pid, '%dB'%len(page), tag, '  [page at 50k cap]' if capped else ''))
    print('  nbk citations %d: found %d, not found %d; items with no NBK citation %d (external sources %d); pages at cap %d'
          % (st['nbk'],st['found'],st['notfound'],st['nocite'],st['external'],st['capped']))
