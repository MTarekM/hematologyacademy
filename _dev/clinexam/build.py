"""Build the Clinical examination add-on (z1085+).
Builds each chapter from _dev/clinexam/src (head.html + <chapter>.body.html + tail.html),
writes clinexam-<chapter>-<sha16>.html and clinexam-<sha16>.js at the site root, removes older
built copies that index.html no longer names, and points index.html at the new script.
Run from the repo root: python3 -I _dev/clinexam/build.py
Then run python3 -I _dev/offline/bump.py <next build> (it rebuilds offline-files.json)."""
import hashlib, json, os, re, glob
root = os.getcwd(); src = os.path.join(root, '_dev', 'clinexam', 'src')
def h16(b): return hashlib.sha256(b).hexdigest()[:16]
head = open(os.path.join(src, 'head.html'), encoding='utf-8').read()
tail = open(os.path.join(src, 'tail.html'), encoding='utf-8').read()
tail = tail.replace('/*PAGETOOLS*/', open(os.path.join(root, '_dev', 'pagetools', 'pagetools.js'), encoding='utf-8').read())  # shared read-aloud + saved answers

import html as _html
def _cell(t):
    t = _html.escape(t.strip(), quote=False)
    return re.sub(r'\[\[(.+?)\]\]', r'<span class="pos">\1</span>', t)
def cases_html(key, num):
    cp = os.path.join(root, '_dev', 'clinexam', 'cases', key + '.txt')
    if not os.path.isfile(cp): return '', None
    cases = []
    for line in open(cp, encoding='utf-8').read().splitlines():
        if line.startswith('## '): cases.append({'t': line[3:].strip(), 'H': [], 'E': [], 'C': []})
        elif line[:2] in ('H ', 'E ', 'C ') and ':' in line:
            lab, val = line[2:].split(':', 1); cases[-1][line[0]].append((lab.strip(), val))
    out = ['<h2 id="longcases"><span class="n">%s</span>Worked long cases</h2>' % num,
           '<p>Complete cases the way you present them in the exam: full history, then the examination system by system, then what it adds up to. <span class="pos">Highlighted</span> words are the positive findings. Cover the conclusion, make your own diagnosis, then open it to check.</p>']
    for i, c in enumerate(cases, 1):
        out.append('<details><summary>Case %d: %s</summary>' % (i, _html.escape(c['t'], quote=False)))
        for k, head in (('H', 'History'), ('E', 'Examination'), ('C', 'Conclusion')):
            out.append('<h4>%s</h4><table>' % head + ''.join('<tr><th style="width:28%%">%s</th><td>%s</td></tr>' % (_html.escape(a, quote=False), _cell(b)) for a, b in c[k]) + '</table>')
        out.append('</details>')
    return '\n'.join(out) + '\n', len(cases)
def add_cases(key, b):
    m = re.search(r'<h2 id="quiz"><span class="n">([^<]*)</span>', b)
    if not m: return b
    n = m.group(1); nxt = str(int(n) + 1) if n.isdigit() else chr(ord(n) + 1)
    block, cnt = cases_html(key, n)
    if not block: return b
    b = b[:m.start()] + block + b[m.start():].replace('<span class="n">%s</span>Self-check' % n, '<span class="n">%s</span>Self-check' % nxt, 1)
    return b.replace('<a href="#quiz">Self-check</a>', '<a href="#longcases">Worked cases</a><a href="#quiz">Self-check</a>', 1)
DESC = {
 'ch1-general': 'The bedside route, vital signs, colour, neck veins, hands, nails, legs, lymph nodes',
 'ch2-cardiology': 'Cardiac symptoms, the precordium, heart sounds, murmurs, valve and congenital disease',
 'ch3-chest': 'Chest symptoms, the four steps, the signs grid, COPD, bronchiectasis, ILD, effusion',
 'ch4-abdomen': 'Liver failure signs, liver, spleen, kidneys, ascites, hepatosplenomegaly',
 'ch5-neurology': 'Higher functions, motor, reflexes, sensation, cranial nerves, localisation, long cases',
 'ch6-rheumatology': 'GALS, the hand, joint patterns, RA, SLE, spondyloarthritis, scleroderma, gout',
 'ch7-heme-renal-endo': 'Blood syndromes and signs, bleeding, blood long cases, kidney, thyroid, pituitary, stature'}
chapters = []; written = []
for p in sorted(glob.glob(os.path.join(src, 'ch*.body.html'))):
    key = os.path.basename(p)[:-len('.body.html')]
    b = add_cases(key, open(p, encoding='utf-8').read())
    title = re.search(r'<!--title:(.*?)-->', b).group(1)
    search = re.search(r'<!--search:(.*?)-->', b, re.S).group(1).strip()
    page = (head.replace('{TITLE}', title).replace('{SEARCH}', search) + b + tail).encode('utf-8')
    name = 'clinexam-%s-%s.html' % (key, h16(page))
    open(os.path.join(root, name), 'wb').write(page); written.append(name)
    chapters.append({'f': name, 't': title, 'd': DESC[key]})
js = open(os.path.join(root, '_dev', 'clinexam', 'clinexam.src.js'), encoding='utf-8').read()
assert js.count('__CHAPTERS__') == 1
jb = js.replace('__CHAPTERS__', json.dumps(chapters, ensure_ascii=False)).encode('utf-8')
jname = 'clinexam-%s.js' % h16(jb)
open(os.path.join(root, jname), 'wb').write(jb); written.append(jname)
idx_p = os.path.join(root, 'index.html'); idx = open(idx_p, encoding='utf-8').read()
tag = '<script defer src="./%s"></script>' % jname
pat = r'<script defer src="\./clinexam-[0-9a-f]{16}\.js"></script>'
if re.search(pat, idx): idx = re.sub(pat, tag, idx)
else:
    a = re.search(r'<script defer src="\./offline-[0-9a-f]{16}\.js"></script>', idx)
    assert a, 'offline script tag not found'
    idx = idx[:a.start()] + tag + idx[a.start():]
open(idx_p, 'w', encoding='utf-8').write(idx)
tp = os.path.join(root, '_dev', 'clinexam', 'test.html')
if os.path.isfile(tp):
    t = open(tp, encoding='utf-8').read(); open(tp, 'w', encoding='utf-8').write(re.sub(r'clinexam-[0-9a-f]{16}\.js', jname, t))
for f in glob.glob(os.path.join(root, 'clinexam-*')):
    if os.path.basename(f) not in written: os.remove(f)
print(jname, len(jb)); [print(c['f']) for c in chapters]
