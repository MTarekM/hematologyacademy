import os, re, subprocess, collections

ROOT = '/downloads/z299'
os.chdir(ROOT)
tracked = subprocess.run(['git', 'ls-files'], capture_output=True, text=True).stdout.split()
pub = [f for f in tracked if not any(x.startswith('_') or x.startswith('.') for x in f.split('/'))]


def fam(f):
    b = os.path.basename(f)
    if re.fullmatch(r'[0-9a-f]{16}\.bin', b):
        return 'bin'
    for pre in ('app-', 'step1-', 's2data-', 'entry-', 'registry-', 'step1-subtopics-'):
        if b.startswith(pre):
            return pre.rstrip('-')
    return 'other'


rows = []
for f in pub:
    if fam(f) == 'other':
        rows.append((os.path.getsize(f), f))
rows.sort(reverse=True)
print('other: %d files %.3f GB' % (len(rows), sum(s for s, _ in rows) / 1e9))
for s, f in rows[:15]:
    print('  %9.2f MB  %s' % (s / 1e6, f))
d = collections.Counter()
for s, f in rows:
    d[os.path.dirname(f) or '.'] += s
print('\nby directory:')
for k, v in d.most_common(10):
    print('  %-24s %7.3f GB' % (k, v / 1e9))
