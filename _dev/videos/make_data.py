import csv, json, re, os, sys
T = '/mnt/project-files/videos/_tools/'
sha = sys.argv[1]
titles = {}
for line in open('/home/user/vstage/chtitles.txt'):
    k, t = line.rstrip('\n').split('|', 1); titles[k] = t
def clean(t): return re.sub(r'\s+', ' ', t.replace('*', '')).strip()
def script_titles(d):
    m = {}
    p = T + 'scripts/' + d + '.txt'
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            if ln.startswith('## '):
                parts = ln[3:].split('::')[0].split('|')
                m[parts[0].strip()] = clean(parts[1])
        return m
    p = T + 'ch_' + {'mm': 'mm'}.get(d, d) + '.py'
    if os.path.exists(p):
        s = open(p, encoding='utf-8').read()
        for n, t in re.findall(r"cover\(([0-9]), *'([^']*)'", s): m['#' + n] = clean(t)
        sh = re.findall(r"type='cover', kicker=[\"'][^\"']*[\"'], title='([^']*)'", s)
        for i, t in enumerate(sh): m['s#%d' % (i + 1)] = clean(t)
    return m
TTP = {1: 'Is this a TMA?', 2: 'ADAMTS13 and von Willebrand factor', 3: 'Diagnosis and the PLASMIC score', 4: 'Plasma exchange, steroids, rituximab, caplacizumab', 5: 'Remission, relapse and ADAMTS13 monitoring', 6: 'Congenital TTP and look-alikes'}
TTPS = {1: 'TTP in 2 minutes', 2: 'The PLASMIC score', 3: 'TTP vs HUS vs DIC', 4: "TTP: what's new in treatment"}
chs = {}
order = []
for k, d, b, dur in csv.reader(open('/home/user/vstage/list.tsv'), delimiter='\t'):
    if k not in chs:
        chs[k] = {'d': d, 'v': []}; order.append(k)
    chs[k]['v'].append((b, float(dur)))
out = []
for k in order:
    d = chs[k]['d']; st = script_titles(d); vids = []
    for b, dur in chs[k]['v']:
        stem = b[:-4]
        ms = re.match(r'short-(\d+)-(.*)', stem)
        mp = re.match(r'[A-Za-z0-9]+-(\d+)-(.*)', stem)
        if ms:
            n = int(ms.group(1)); kind = 'short'
            t = TTPS.get(n) if k == 'sap9-25' else (st.get(stem) or st.get('s#%d' % n))
        elif mp:
            n = int(mp.group(1)); kind = 'part'
            t = TTP.get(n) if k == 'sap9-25' else (st.get(stem) or st.get('#%d' % n))
        else:
            continue
        if not t and stem.endswith('-whats-new'): t = (ms or mp).group(2)[:-len('-whats-new')].replace('-', ' ') + ": what's new"; t = t[0].upper() + t[1:]
        if not t: t = (ms or mp).group(2).replace('-', ' '); t = t[0].upper() + t[1:]; print('fallback title', k, stem, file=sys.stderr)
        v = {'kind': kind, 'title': t, 'sec': round(dur), 'src': 'v/%s/%s' % (k, b), 'poster': 'v/%s/%s.jpg' % (k, stem)}
        if kind == 'part': v['n'] = n
        vids.append(v)
    vids.sort(key=lambda v: (v['kind'] != 'part', v.get('n', 0), v['src']))
    ed, num = (9, int(k.split('-')[1])) if k.startswith('sap9') else (8, 1)
    c = {'key': k, 'book': 'ASH-SAP %s edition' % ('9th' if ed == 9 else '8th'), 'title': 'Chapter %d: %s' % (num, titles[k]), 'n': num, 'videos': vids}
    if k == 'sap9-8': c['aliases'] = ['sap9-9']; c['title'] = 'Chapters 8 and 9: Anemia of inflammation, kidney disease and other organ disease'
    out.append(c)
out.sort(key=lambda c: (c['book'] != 'ASH-SAP 9th edition', c['n']))
for c in out: del c['n']
data = {'v': 2, 'base': 'https://cdn.jsdelivr.net/gh/MTarekM/hematologyacademy@%s/' % sha,
        'note': "Rapid-review videos per chapter. src and poster are paths under base (branch video-files, pinned commit). A video may instead carry a YouTube id. 'key' and 'aliases' are lecture ids (canon: lower case, no data/ prefix, no leading zero in the chapter) whose lecture page shows the chapter's videos.",
        'chapters': out}
json.dump(data, open('/home/claude/hematologyacademy/_dev/videos/videos-data.json', 'w'), ensure_ascii=False, indent=1)
print(len(out), 'chapters', sum(len(c['videos']) for c in out), 'videos')
