"""Build the Videos tab add-on (z1074+).
Writes videos-data-<sha16>.json and videos-<sha16>.js at the site root from
_dev/videos/videos-data.json and _dev/videos/videos.src.js, removes older
built copies that index.html no longer names, and points index.html at the new script.
Run from the repo root: python3 -I _dev/videos/build.py
Then run python3 -I _dev/offline/build.py --manifest so offline-files.json lists the new files."""
import hashlib, json, os, re, sys
root = os.getcwd()
src = os.path.join(root, '_dev', 'videos')
def h16(b): return hashlib.sha256(b).hexdigest()[:16]
data = json.load(open(os.path.join(src, 'videos-data.json'), encoding='utf-8'))
ids = [v['id'] for c in data['chapters'] for v in c['videos'] if v.get('id')]
for i in ids:
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', i): sys.exit('bad YouTube id: %r' % i)
db = (json.dumps(data, ensure_ascii=False, indent=1) + '\n').encode('utf-8')
dname = 'videos-data-%s.json' % h16(db)
js = open(os.path.join(src, 'videos.src.js'), encoding='utf-8').read()
assert js.count('__DATA_URL__') == 1
jb = js.replace('__DATA_URL__', './' + dname).encode('utf-8')
jname = 'videos-%s.js' % h16(jb)
idx_p = os.path.join(root, 'index.html'); idx = open(idx_p, encoding='utf-8').read()
old = re.findall(r'<script defer src="\./(videos-[0-9a-f]{16}\.js)"></script>', idx)
tag = '<script defer src="./%s"></script>' % jname
if old:
    idx = re.sub(r'<script defer src="\./videos-[0-9a-f]{16}\.js"></script>', tag, idx)
else:
    anchor = re.search(r'<script defer src="\./offline-[0-9a-f]{16}\.js"></script>', idx)
    assert anchor, 'offline script tag not found'
    idx = idx[:anchor.start()] + tag + idx[anchor.start():]
open(os.path.join(root, dname), 'wb').write(db)
open(os.path.join(root, jname), 'wb').write(jb)
open(idx_p, 'w', encoding='utf-8').write(idx)
print(jname, len(jb)); print(dname, len(db), 'videos with ids:', len(ids))
