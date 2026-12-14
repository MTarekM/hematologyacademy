#!/usr/bin/env python3
"""Prove the z484 s2data deploy from the live site, reading the counts out of the served bytes."""
import hashlib, json, re, subprocess, time

BASE = 'https://mtarekm.github.io/hematologyacademy/'


def get(url):
    r = subprocess.run(['curl', '-sS', '-L', '--max-time', '120', '-o', '/tmp/p.bin', '-w', '%{http_code}', url],
                       capture_output=True)
    return r.stdout.decode().strip(), open('/tmp/p.bin', 'rb').read()


def api(url):
    r = subprocess.run(['curl', '-sS', '--max-time', '60', url], capture_output=True)
    return json.loads(r.stdout.decode())


# wait for the run on the tip commit
for _ in range(30):
    runs = api('https://api.github.com/repos/MTarekM/hematologyacademy/actions/runs?per_page=3')['workflow_runs']
    tip = runs[0]
    print('run', tip['id'], tip['status'], tip['conclusion'], tip['head_sha'][:7])
    if tip['status'] == 'completed':
        break
    time.sleep(15)

if tip['status'] == 'completed' and tip['conclusion'] == 'success':
    jobs = api(tip['jobs_url'])['jobs']
    print('jobs:', [(j['name'], j['conclusion']) for j in jobs])

code, ver = get(BASE + 'version.json')
print('version.json', code, ver.decode().strip())

code, idx = get(BASE + 'index.html')
s = idx.decode('utf-8', 'replace')
print('index.html', code, 'ha-build', re.findall(r'ha-build"\s+content="([^"]+)"', s),
      's2data ref', re.findall(r'src="\./(s2data-[0-9a-f]+\.js)"', s))

code, sw = get(BASE + 'sw.js')
print('sw.js', code, re.findall(r"BUILD = '([^']+)'", sw.decode('utf-8', 'replace')))

name = re.findall(r'src="\./(s2data-[0-9a-f]+\.js)"', s)[0]
code, data = get(BASE + name)
print('s2data', name, code, len(data), hashlib.sha256(data).hexdigest())
t = data.decode('utf-8')
print('opens with', t[:18], '| closes with', repr(t[-12:]))
body = t[t.index('['): t.rindex(']') + 1]
items = json.loads(body)
print('served items', len(items), 'options', sum(len(i.get('options') or []) for i in items),
      'distinct ak', len({i.get('ak') for i in items if i.get('ak')}))

v = json.loads(ver)
code, entry = get(BASE + v['entry'].lstrip('./'))
m = re.search(rb'["\'(]\.?/?((?:assets/)?app-[0-9a-f]+\.js)', entry)
chunk_ref = m.group(1).decode()
code, chunk = get(BASE + (chunk_ref if chunk_ref.startswith('assets/') else 'assets/' + chunk_ref))
print('entry', v['entry'], len(entry), hashlib.sha256(entry).hexdigest()[:16], 'asks for', chunk_ref)
print('chunk', len(chunk), hashlib.sha256(chunk).hexdigest()[:16])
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
print('haMorphReports keys', len(table), 'refuse keys present:',
      'ash:63773:799914' in table, 'ash:63792:799923' in table)
