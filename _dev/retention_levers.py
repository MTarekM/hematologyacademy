import collections, os, re, subprocess

ROOT = '/downloads/z299'
os.chdir(ROOT)
tracked = subprocess.run(['git', 'ls-files'], capture_output=True, text=True).stdout.split()
pub = [f for f in tracked if not any(x.startswith('_') or x.startswith('.') for x in f.split('/'))]


def sz(f):
    return os.path.getsize(f) if os.path.exists(f) else 0


def refs(t):
    return set(re.findall(r'[0-9a-f]{16}\.bin', t))


total = sum(sz(f) for f in pub)
print('published set: %d files %.2f GB' % (len(pub), total / 1e9))

# 1. what the "other" mass is
ext = collections.Counter()
extn = collections.Counter()
for f in pub:
    b = os.path.basename(f)
    if re.fullmatch(r'[0-9a-f]{16}\.bin', b):
        continue
    if re.fullmatch(r'(app|step1|s2data|entry|registry|step1-subtopics)-[^/]*', b):
        continue
    e = os.path.splitext(b)[1].lower() or '(none)'
    ext[e] += sz(f)
    extn[e] += 1
print('\nother files by extension:')
for e, s in ext.most_common(12):
    print('  %-10s %7.3f GB  %5d files' % (e, s / 1e9, extn[e]))

# 2. part-version depth
versions = subprocess.run(['git', 'log', '--format=%h', '-60', '--', 'meta.json'],
                          capture_output=True, text=True).stdout.split()
cur = refs(open('meta.json').read())
prev = refs(open('preview/meta.json').read())
bins = [f for f in pub if re.fullmatch(r'[0-9a-f]{16}\.bin', os.path.basename(f))]
binsz = {os.path.basename(f): sz(f) for f in bins}
print('\nparts kept and freed, by how many meta.json versions are treated as holdable:')
for depth in (1, 2, 3, 5, 10):
    hist = set()
    for h in versions[:depth]:
        hist |= refs(subprocess.run(['git', 'show', '%s:meta.json' % h], capture_output=True,
                                    text=True).stdout)
    keep = cur | prev | hist
    freed = sum(v for k, v in binsz.items() if k not in keep)
    print('  depth %2d: keep %3d parts, free %6.3f GB, drop %3d files'
          % (depth, len(keep), freed / 1e9, len(binsz) - len(keep)))

# 3. generation scenarios
def famfiles(pattern):
    return [f for f in pub if re.fullmatch(pattern, os.path.basename(f))]


def ctime(f):
    out = subprocess.run(['git', 'log', '-1', '--format=%ct', '--', f], capture_output=True,
                         text=True).stdout.strip()
    return int(out) if out else 0


app = famfiles(r'app-(?:[0-9a-f]{16}|[A-Za-z0-9_]{8})\.js')
st1 = famfiles(r'step1-[0-9a-f]{8}\.js')
s2 = famfiles(r's2data-[0-9a-f]{16}\.js')
for label, files in (('app', app), ('step1', st1), ('s2data', s2)):
    s = sorted(files, key=lambda f: (ctime(f), f), reverse=True)
    per = [sz(f) for f in s]
    print('\n%s: %d files, newest sizes %s' % (label, len(s), [round(x / 1e6, 1) for x in per[:6]]))
