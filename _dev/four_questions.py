"""Answer four SERVED / NOT SERVED questions from the artefacts, not from memory."""
import gzip
import hashlib
import json
import os
import subprocess

print('=== 4. the three distractors items in the SERVED pack ===')
pt = gzip.decompress(open('/tmp/ug-pack-plain.bin', 'rb').read())
pack = json.loads(pt)
by_id = {r.get('id'): r for r in pack}
for i in ('s1-git-3099', 's1-git-3100', 's1-git-3101'):
    r = by_id.get(i)
    if not r:
        print('  %-12s NOT IN THE SERVED PACK' % i)
        continue
    d = r.get('distractors') or ''
    print('  %-12s in pack, distractors %d chars, sha %s' % (i, len(d), hashlib.sha256(d.encode()).hexdigest()[:12]))
    print('               %r' % d[:150])

print('\n=== 2. any artefact whose sha starts ccb1142a ===')
hits = []
for root, dirs, files in os.walk('/downloads'):
    dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules', '__pycache__')]
    for f in files:
        if f.startswith('ccb1142a'):
            hits.append(os.path.join(root, f))
print('  files named ccb1142a*: %s' % (hits[:5] if hits else 'none'))
g = subprocess.run(['grep', '-rl', 'ccb1142a', '/downloads/z299/_dev', '/downloads/z299/*.json'],
                   capture_output=True, text=True)
print('  files mentioning ccb1142a: %s' % (g.stdout.strip().split('\n')[:5] if g.stdout.strip() else 'none'))

print('\n=== git history, the four by name ===')
for pat in ('derm', 'evidence-empty', '3099', 'distractor', 'explanation rewrite'):
    r = subprocess.run(['git', '-C', '/downloads/z299', 'log', '--all', '--oneline', '--grep=' + pat],
                       capture_output=True, text=True)
    lines = [l for l in r.stdout.strip().split('\n') if l]
    print('  %-18s %d commit(s): %s' % (pat, len(lines), lines[:3]))
