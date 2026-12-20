import re, subprocess, sys, os

ROOT = '/downloads/z299'
os.chdir(ROOT)
text = open('/downloads/deletion-list-2026-12-14.md').read()
paths = sorted(set(m.group(1) for m in re.finditer(r'\| `([^`]+)` \|', text)))
print('paths in the list:', len(paths))
missing = [p for p in paths if not os.path.exists(p)]
if missing:
    sys.exit('REFUSED: %d listed paths are not on disk: %r' % (len(missing), missing[:5]))
r = subprocess.run(['git', 'rm', '-q', '--'] + paths, capture_output=True, text=True)
print('git rm exit', r.returncode, r.stdout.strip()[:200], r.stderr.strip()[:200])
staged = subprocess.run(['git', 'diff', '--cached', '--name-only', '--diff-filter=D'],
                        capture_output=True, text=True).stdout.split()
added = subprocess.run(['git', 'diff', '--cached', '--name-only', '--diff-filter=AM'],
                       capture_output=True, text=True).stdout.split()
print('staged deletions:', len(staged), '| staged additions or modifications:', len(added))
if added:
    sys.exit('REFUSED: the index also holds non-deletion changes: %r' % added[:5])
if len(staged) != len(paths):
    sys.exit('REFUSED: staged %d deletions, the list holds %d' % (len(staged), len(paths)))
