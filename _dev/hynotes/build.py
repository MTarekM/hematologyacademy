"""Build the High-yield notes add-on.
Pages: _dev/hynotes/src/<exam>/<subject>.body.html (head.html + body + tail.html), written to
hynotes-<exam>-<subject>-<sha16>.html at the site root. Script: hynotes-<sha16>.js, wired in
index.html before the offline script. Subjects without a page show as coming soon.
Only the exams listed in _dev/hynotes/live.txt are built, if that file exists (one key per line).
Run from the repo root: python3 -I _dev/hynotes/build.py, then _dev/offline/bump.py <next build>."""
import hashlib, json, os, re, glob
root = os.getcwd(); base = os.path.join(root, '_dev', 'hynotes'); src = os.path.join(base, 'src')
h16 = lambda b: hashlib.sha256(b).hexdigest()[:16]
head = open(os.path.join(src, 'head.html'), encoding='utf-8').read()
tail = open(os.path.join(src, 'tail.html'), encoding='utf-8').read()
tail = tail.replace('/*PAGETOOLS*/', open(os.path.join(root, '_dev', 'pagetools', 'pagetools.js'), encoding='utf-8').read())  # shared read-aloud + saved answers
subj = json.load(open(os.path.join(base, 'subjects.json'), encoding='utf-8'))
live_p = os.path.join(base, 'live.txt')
if os.path.isfile(live_p):
    keep = open(live_p).read().split()
    subj = {k: v for k, v in subj.items() if k in keep}
out, written = [], []
for ek, e in subj.items():
    rows = []
    for sk, st in e['s']:
        p = os.path.join(src, ek, sk + '.body.html'); f = None
        if os.path.isfile(p):
            b = open(p, encoding='utf-8').read()
            title = re.search(r'<!--title:(.*?)-->', b).group(1)
            search = re.search(r'<!--search:(.*?)-->', b, re.S).group(1).strip()
            page = (head.replace('{TITLE}', '%s · %s' % (title, e['t'])).replace('{SEARCH}', search)
                    .replace('{C1}', e['c'][0]).replace('{C2}', e['c'][1]) + b + tail).encode('utf-8')
            f = 'hynotes-%s-%s-%s.html' % (ek, sk, h16(page))
            open(os.path.join(root, f), 'wb').write(page); written.append(f)
        rows.append({'k': sk, 't': st, 'f': f})
    out.append({'k': ek, 't': e['t'], 'd': e['d'], 'c': e['c'][0], 's': rows})
js = open(os.path.join(base, 'hynotes.src.js'), encoding='utf-8').read()
assert js.count('__EXAMS__') == 1
usm = [e['t'] for e in out if not e['k'].startswith('mrcp')]
mr = any(e['k'].startswith('mrcp') for e in out)
ct = 'High-yield notes: ' + ('USMLE and MRCP' if usm and mr else ('MRCP' if mr else 'USMLE'))
cs = ', '.join([t.replace('USMLE ', '') for t in usm] + (['MRCP Part 1 and Part 2'] if mr else [])) + ', subject by subject: core tables, what examiners test, traps and a self-check'
assert js.count('__CARD_T__') == 1 and js.count('__CARD_S__') == 1
js = js.replace('__CARD_T__', json.dumps(ct)).replace('__CARD_S__', json.dumps(cs))
jb = js.replace('__EXAMS__', json.dumps(out, ensure_ascii=False)).encode('utf-8')
jname = 'hynotes-%s.js' % h16(jb)
open(os.path.join(root, jname), 'wb').write(jb); written.append(jname)
idx_p = os.path.join(root, 'index.html'); idx = open(idx_p, encoding='utf-8').read()
tag = '<script defer src="./%s"></script>' % jname
pat = r'<script defer src="\./hynotes-[0-9a-f]{16}\.js"></script>'
if re.search(pat, idx): idx = re.sub(pat, tag, idx)
else:
    a = re.search(r'<script defer src="\./offline-[0-9a-f]{16}\.js"></script>', idx)
    assert a, 'offline script tag not found'
    idx = idx[:a.start()] + tag + idx[a.start():]
open(idx_p, 'w', encoding='utf-8').write(idx)
for f in glob.glob(os.path.join(root, 'hynotes-*')):
    if os.path.basename(f) not in written: os.remove(f)
print(jname, len(jb)); [print(w) for w in written[:-1]]
