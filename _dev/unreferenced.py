import os, re, subprocess, collections

ROOT = '/downloads/z299'
os.chdir(ROOT)
tracked = subprocess.run(['git', 'ls-files'], capture_output=True, text=True).stdout.split()
pub = [f for f in tracked if not any(x.startswith('_') or x.startswith('.') for x in f.split('/'))]
size = {f: (os.path.getsize(f) if os.path.exists(f) else 0) for f in pub}


def bucket(f):
    b = os.path.basename(f)
    if f.startswith('preview/'):
        return 'preview'
    if re.fullmatch(r'[0-9a-f]{16}\.bin', b):
        return 'parts'
    if re.fullmatch(r'step1-[0-9a-f]{8}\.js', b):
        return 'step1'
    if re.fullmatch(r'app-(?:[0-9a-f]{16}|[A-Za-z0-9_]{8})\.js', b) or b.startswith('App-'):
        return 'app'
    if re.fullmatch(r's2data-[0-9a-f]{16}\.js', b):
        return 's2data'
    if b.startswith('entry-') or b.startswith('registry-') or b.startswith('step1-subtopics-'):
        return 'entry/registry/taxonomy'
    if b.endswith('.jpg'):
        return 'atlas jpgs'
    if f.startswith('assets/'):
        return 'assets other'
    return 'root other'

# what a served page can name: text of index.html, preview/index.html, sw.js, the served entry,
# the served app chunk, registry, s2data, step1 chunk and the taxonomy
sources = ['index.html', 'preview/index.html', 'sw.js', 'meta.json', 'preview/meta.json',
           'assets/entry-da844373baa1fee0.js', 'assets/app-3807fbcad03bedbb.js',
           'registry-051014f4.js', 's2data-66cd424b.js', 'step1-8edc3281.js',
           'step1-subtopics-8ad99f21.js']
blob = ''
for s in sources:
    if os.path.exists(s):
        blob += open(s, 'rb').read().decode('utf-8', 'surrogateescape')

print('candidate unreferenced files in the non-chunk, non-part, non-image buckets:')
tot = 0
n = 0
for f in sorted(pub):
    k = bucket(f)
    if k not in ('assets other', 'root other'):
        continue
    base = os.path.basename(f)
    if base in blob or f in blob:
        continue
    tot += size[f]
    n += 1
    print('  %8.2f MB  %-46s %s' % (size[f] / 1e6, f, k))
print('unreferenced: %d files, %.3f GB' % (n, tot / 1e9))

agg = collections.Counter()
for f, s in size.items():
    agg[bucket(f)] += s
print('\nbuckets:')
for k, v in agg.most_common():
    print('  %-24s %7.3f GB' % (k, v / 1e9))
