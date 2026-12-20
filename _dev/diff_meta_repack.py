import json, subprocess

a = json.load(open('/tmp/meta-before-repack.json'))
b = json.load(open('/downloads/z299/meta.json'))
print('top keys before', list(a.keys()), 'after', list(b.keys()))
print('v before', a.get('v'), 'after', b.get('v'))
fa = {x['k']: x for x in a['files']}
fb = {x['k']: x for x in b['files']}
print('part count before', len(fa), 'after', len(fb))
diffs = [k for k in fa if fa[k] != fb.get(k)]
print('entries that differ:', diffs)
for k in diffs:
    print('  before', fa[k])
    print('  after ', fb[k])
print('keys only in after:', sorted(set(fb) - set(fa)), 'only in before:', sorted(set(fa) - set(fb)))

subprocess.run(['curl', '-sS', '--max-time', '25', '-o', '/tmp/served-meta.json',
                'https://mtarekm.github.io/hematologyacademy/meta.json'], capture_output=True)
s = json.load(open('/tmp/served-meta.json'))
print('served meta top keys:', {k: (v if not isinstance(v, list) else 'list[%d]' % len(v)) for k, v in s.items()})
print('served v:', s.get('v'))
