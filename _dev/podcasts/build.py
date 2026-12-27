"""Build the Podcasts tab add-on.
Writes podcasts-data-<sha16>.json and podcasts-<sha16>.js at the site root from
_dev/podcasts/podcasts-data.json and _dev/podcasts/podcasts.src.js, removes older
built copies that index.html no longer names, and points index.html at the new script.
Run from the repo root: python3 -I _dev/podcasts/build.py
Then run python3 -I _dev/offline/build.py --manifest so offline-files.json lists the new files."""
import hashlib, json, os, re, sys
root = os.getcwd()
src = os.path.join(root, '_dev', 'podcasts')
def h16(b): return hashlib.sha256(b).hexdigest()[:16]
data = json.load(open(os.path.join(src, 'podcasts-data.json'), encoding='utf-8'))
ids = [e['key'] for e in data['episodes'] if e.get('file')]
for e in data['episodes']:
    if not str(e.get('file','')).startswith('https://cdn.jsdelivr.net/gh/MTarekM/hematologyacademy@'): sys.exit('bad audio URL for %s' % e.get('key'))
db = (json.dumps(data, ensure_ascii=False, indent=1) + '\n').encode('utf-8')
dname = 'podcasts-data-%s.json' % h16(db)
js = open(os.path.join(src, 'podcasts.src.js'), encoding='utf-8').read()
assert js.count('__DATA_URL__') == 1
jb = js.replace('__DATA_URL__', './' + dname).encode('utf-8')
jname = 'podcasts-%s.js' % h16(jb)
idx_p = os.path.join(root, 'index.html'); idx = open(idx_p, encoding='utf-8').read()
old = re.findall(r'<script defer src="\./(podcasts-[0-9a-f]{16}\.js)"></script>', idx)
tag = '<script defer src="./%s"></script>' % jname
if old:
    idx = re.sub(r'<script defer src="\./podcasts-[0-9a-f]{16}\.js"></script>', tag, idx)
else:
    anchor = re.search(r'<script defer src="\./offline-[0-9a-f]{16}\.js"></script>', idx)
    assert anchor, 'offline script tag not found'
    idx = idx[:anchor.start()] + tag + idx[anchor.start():]
open(os.path.join(root, dname), 'wb').write(db)
open(os.path.join(root, jname), 'wb').write(jb)
open(idx_p, 'w', encoding='utf-8').write(idx)
print(jname, len(jb)); print(dname, len(db), 'episodes with audio:', len(ids))
