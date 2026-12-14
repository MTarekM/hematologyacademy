#!/usr/bin/env python3
"""Hourly read-only audit against the z484 baseline. Prints measured values; reports nothing itself."""
import hashlib, json, re, subprocess

BASE = 'https://mtarekm.github.io/hematologyacademy/'


def get(url):
    r = subprocess.run(['curl', '-sS', '-L', '--max-time', '120', '-o', '/tmp/p.bin', '-w', '%{http_code}', url],
                       capture_output=True)
    return r.stdout.decode().strip(), open('/tmp/p.bin', 'rb').read()


def api(url):
    r = subprocess.run(['curl', '-sS', '--max-time', '60', url], capture_output=True)
    return json.loads(r.stdout.decode())


runs = api('https://api.github.com/repos/MTarekM/hematologyacademy/actions/runs?per_page=2')['workflow_runs']
for r in runs:
    print('run %s %s %s %s' % (r['id'], r['status'], r['conclusion'], r['head_sha'][:7]))
tip = runs[0]
if tip['status'] == 'completed':
    jobs = api(tip['jobs_url'])['jobs']
    print('  jobs:', [(j['name'], j['conclusion']) for j in jobs])

code, ver = get(BASE + 'version.json')
v = json.loads(ver)
print('version.json', code, v)
code, idx = get(BASE + 'index.html')
s = idx.decode('utf-8', 'replace')
print('index.html', code, 'ha-build', re.findall(r'ha-build"\s+content="([^"]+)"', s),
      'ha-entry', re.findall(r'ha-entry"\s+content="([^"]+)"', s),
      's2data', re.findall(r'src="\./(s2data-[0-9a-f]+\.js)"', s))
code, sw = get(BASE + 'sw.js')
print('sw.js', code, re.findall(r"BUILD = '([^']+)'", sw.decode('utf-8', 'replace')))

name = re.findall(r'src="\./(s2data-[0-9a-f]+\.js)"', s)[0]
code, data = get(BASE + name)
print('s2data', name, code, len(data), hashlib.sha256(data).hexdigest()[:16])
t = data.decode('utf-8')
items = json.loads(t[t.index('['): t.rindex(']') + 1])
print('  items', len(items), 'options', sum(len(i.get('options') or []) for i in items),
      'ak', len({i.get('ak') for i in items if i.get('ak')}))
print('old s2data', get(BASE + 's2data-66cd424b.js')[0])

code, entry = get(BASE + v['entry'].lstrip('./'))
m = re.search(rb'["\'(]\.?/?((?:assets/)?app-[0-9a-f]+\.js)', entry)
ref = m.group(1).decode()
code, chunk = get(BASE + (ref if ref.startswith('assets/') else 'assets/' + ref))
print('entry', code, len(entry), hashlib.sha256(entry).hexdigest()[:16], 'asks for', ref)
print('chunk', code, len(chunk), hashlib.sha256(chunk).hexdigest()[:16])
text = chunk.decode('utf-8', 'replace')
i = text.index('var haMorphReports=')
t0 = text.index('{', i)
d = 0
for j in range(t0, len(text)):
    if text[j] == '{':
        d += 1
    elif text[j] == '}':
        d -= 1
        if d == 0:
            break
table = json.loads(text[t0:j + 1])
fam = {}
for k in table:
    f = k.split(':')[0]
    fam[f] = fam.get(f, 0) + 1
print('haMorphReports', len(table), 'ash', fam.get('ash'), 'bca', fam.get('bca'), 'bly', fam.get('bly'), 'bmy', fam.get('bmy'))
print('refuse present:', 'ash:63773:799914' in table, 'ash:63792:799923' in table)

for nm, size, sha in (('step1-8edc3281.js', 18824991, 'a65fe69b'), ('step1-subtopics-8ad99f21.js', 311431, 'a5a78fa2')):
    code, data = get(BASE + nm)
    print('%s %s %d %s sha %s' % (nm, code, len(data), 'ok' if len(data) == size else 'SIZE MISMATCH',
                                  hashlib.sha256(data).hexdigest()[:8]))

for nm in ('step1-59eb3a15.js', 'step1-subtopics-bfb0092ead04.js', 's2data-27bd8299075c5d0c.js',
           '97845f1ae83922e6.bin', 'assets/entry-ce2b41c28b2e648b.js', 's2data-66cd424b.js',
           'step1-2573c83e277bebc1.js', 'step1-5f7be5fd.js', 'assets/app-8caec67935ec9a32.js',
           'assets/app-cea1ec7fdd698f66.js'):
    print('rollback %-40s %s' % (nm, get(BASE + nm)[0]))
