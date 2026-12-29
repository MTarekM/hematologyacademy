"""Build the exam readiness add-on and the Step 1 subject corrections.
Writes, at the site root:
  readiness-terms-<h>.json  high-yield terms per exam, taken from the headings, bold words and table heads
                            of our high-yield notes (_dev/hynotes/src/<exam>/*.body.html)
  readiness-<h>.js          the readiness button and panel, the tagger and the fast-track sets (defer tag,
                            placed before the offline script)
  subject-fix-<h>.js        corrections for Step 1 rows filed under the wrong subject (subject-fixes.json),
                            added to the defer-loader file list so it runs after the Step 1 bank
Run from the repo root: python3 -I _dev/readiness/build.py, then python3 -I _dev/offline/bump.py <next build>."""
import hashlib, html as H, json, os, re, glob, collections
root = os.getcwd(); base = os.path.join(root, '_dev', 'readiness')
h16 = lambda b: hashlib.sha256(b).hexdigest()[:16]
STOP = set(('the and of in a an to for with on or by at as is are be from vs versus what which how why when first line '
            'management treatment diagnosis features key points causes signs symptoms investigation investigations '
            'common rare other type types high yield self-check check part step next after before cases case scenarios '
            'disease diseases syndrome disorder disorders drug drugs patient patients clinical acute chronic primary '
            'secondary severe mild test tests clinic care order orders follow-up monitoring start').split())
terms = {}
for ex in ['mrcp1', 'mrcp2', 'step1', 'step2ck', 'step3']:
    c = collections.Counter()
    for f in sorted(glob.glob(os.path.join(root, '_dev', 'hynotes', 'src', ex, '*.body.html'))):
        s = open(f, encoding='utf-8').read()
        for m in re.findall(r'<(h[2-4]|b|strong|th|dt)[^>]*>(.*?)</\1>', s, re.S):
            t = H.unescape(re.sub('<[^>]+>', '', m[1])).lower()
            for w in re.findall(r"[a-z][a-z0-9'-]{3,}", t):
                if w not in STOP: c[w] += 1
    assert c, 'no notes found for ' + ex
    terms[ex] = sorted(c)
tb = json.dumps(terms, separators=(',', ':'), sort_keys=True).encode('utf-8')
tname = 'readiness-terms-%s.json' % h16(tb)
open(os.path.join(root, tname), 'wb').write(tb)

js = open(os.path.join(base, 'readiness.src.js'), encoding='utf-8').read()
assert js.count('__TERMS_URL__') == 1
jb = js.replace('__TERMS_URL__', json.dumps('./' + tname)).encode('utf-8')
jname = 'readiness-%s.js' % h16(jb)
open(os.path.join(root, jname), 'wb').write(jb)

fixes = json.load(open(os.path.join(base, 'subject-fixes.json'), encoding='utf-8'))
fx = {k: v['to'] for k, v in fixes.items()}
fs = open(os.path.join(base, 'subject-fix.src.js'), encoding='utf-8').read()
assert fs.count('__FIXES__') == 1
fb = fs.replace('__FIXES__', json.dumps(fx, sort_keys=True)).encode('utf-8')
fname = 'subject-fix-%s.js' % h16(fb)
open(os.path.join(root, fname), 'wb').write(fb)

idx_p = os.path.join(root, 'index.html'); idx = open(idx_p, encoding='utf-8').read()
tag = '<script defer src="./%s"></script>' % jname
pat = r'<script defer src="\./readiness-[0-9a-f]{16}\.js"></script>'
if re.search(pat, idx): idx = re.sub(pat, tag, idx)
else:
    a = re.search(r'<script defer src="\./offline-[0-9a-f]{16}\.js"></script>', idx)
    assert a, 'offline script tag not found'
    idx = idx[:a.start()] + tag + idx[a.start():]
fm = re.search(r'var files = \[([^\]]*)\];', idx); assert fm
arr = [f for f in json.loads('[' + fm.group(1) + ']') if not re.match(r'\./subject-fix-[0-9a-f]{16}\.js$', f)]
i1 = max(i for i, f in enumerate(arr) if re.match(r'\./step1-[0-9a-f]{16}\.js$', f))
arr.insert(i1 + 1, './' + fname)
idx = idx[:fm.start(1)] + ', '.join(json.dumps(f) for f in arr) + idx[fm.end(1):]
open(idx_p, 'w', encoding='utf-8').write(idx)
keep = {tname, jname, fname}
for f in glob.glob(os.path.join(root, 'readiness-*')) + glob.glob(os.path.join(root, 'subject-fix-*')):
    if os.path.basename(f) not in keep: os.remove(f)
print(jname, len(jb)); print(tname, len(tb), {k: len(v) for k, v in terms.items()}); print(fname, len(fb), len(fx), 'fixes')
