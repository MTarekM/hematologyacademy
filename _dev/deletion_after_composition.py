import re, os, collections, subprocess, sys

ROOT = '/downloads/z299'
os.chdir(ROOT)
lines = open('/downloads/deletion-list-2026-12-14.md').read().split('\n')
removed = set()
for l in lines:
    m = re.match(r'\| `([^`]+)` \|', l)
    if m:
        removed.add(m.group(1))
tracked = subprocess.run(['git', 'ls-files'], capture_output=True, text=True).stdout.split()
pub = [f for f in tracked if not any(x.startswith('_') or x.startswith('.') for x in f.split('/'))]


def sz(f):
    return os.path.getsize(f) if os.path.exists(f) else 0


after = [f for f in pub if f not in removed]


def fam(f):
    b = os.path.basename(f)
    if re.fullmatch(r'[0-9a-f]{16}\.bin', b):
        return 'store parts'
    if re.fullmatch(r'app-(?:[0-9a-f]{16}|[A-Za-z0-9_]{8})\.js', b):
        return 'app chunks'
    if re.fullmatch(r'step1-[0-9a-f]{8}\.js', b):
        return 'step1 chunks'
    if re.fullmatch(r's2data-[0-9a-f]{16}\.js', b):
        return 's2data'
    if b.startswith('entry-'):
        return 'entries'
    if b.startswith('registry-'):
        return 'registry'
    if b.startswith('step1-subtopics-'):
        return 'taxonomy'
    return 'other (images, css, docs, json)'


c = collections.Counter()
n = collections.Counter()
for f in after:
    c[fam(f)] += sz(f)
    n[fam(f)] += 1
tot = sum(c.values())
print('after: %d files, %.2f GB' % (len(after), tot / 1e9))
for k, v in c.most_common():
    print('  %-32s %6.3f GB  %5d files' % (k, v / 1e9, n[k]))
print('removed rows:', len(removed))
print('check: removed files still present?', sum(1 for f in removed if os.path.exists(f)))
