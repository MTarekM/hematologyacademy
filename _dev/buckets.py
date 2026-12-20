import os, re, subprocess, collections

ROOT = '/downloads/z299'
os.chdir(ROOT)
tracked = subprocess.run(['git', 'ls-files'], capture_output=True, text=True).stdout.split()
pub = [f for f in tracked if not any(x.startswith('_') or x.startswith('.') for x in f.split('/'))]
size = {f: (os.path.getsize(f) if os.path.exists(f) else 0) for f in pub}

print('published set: %d files %.3f GB' % (len(pub), sum(size.values()) / 1e9))
rows = sorted(((s, f) for f, s in size.items()), reverse=True)
print('largest 15:')
for s, f in rows[:15]:
    print('  %9.2f MB  %s' % (s / 1e6, f))

# classify every file into exactly one bucket, and print the buckets with their totals
def bucket(f):
    b = os.path.basename(f)
    if f.startswith('preview/'):
        return 'preview/ (separate mini-site)'
    if re.fullmatch(r'[0-9a-f]{16}\.bin', b):
        return 'store parts'
    if re.fullmatch(r'step1-[0-9a-f]{8}\.js', b):
        return 'step1 chunks'
    if re.fullmatch(r'app-(?:[0-9a-f]{16}|[A-Za-z0-9_]{8})\.js', b):
        return 'app chunks'
    if b.startswith('App-'):
        return 'App-*.js legacy chunks'
    if re.fullmatch(r's2data-[0-9a-f]{16}\.js', b):
        return 's2data'
    if b.startswith('entry-'):
        return 'entries'
    if b.startswith('registry-'):
        return 'registry'
    if b.startswith('step1-subtopics-'):
        return 'taxonomy'
    if b.endswith('.jpg'):
        return 'atlas jpgs'
    if f.startswith('assets/'):
        return 'assets/ other'
    return 'everything else'

agg = collections.Counter()
cnt = collections.Counter()
for f, s in size.items():
    k = bucket(f)
    agg[k] += s
    cnt[k] += 1
print('\nbuckets:')
for k, v in agg.most_common():
    print('  %-32s %7.3f GB  %5d files' % (k, v / 1e9, cnt[k]))
