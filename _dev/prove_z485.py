#!/usr/bin/env python3
"""Prove z485 from the live site: poll version.json for the build, then check the tags and the meta."""
import hashlib, json, re, subprocess, time

BASE = 'https://mtarekm.github.io/hematologyacademy/'
RESET = 'try{window.__poolCache=null;window.__deckCache=null}catch(e){}'
STEP1_TAG = '<script async src="./step1-8edc3281.js" onload="%s"></script>' % RESET
S2_TAG = '<script async src="./s2data-b710f7d2bc2d86b3.js" onload="%s"></script>' % RESET


def get(url):
    r = subprocess.run(['curl', '-sS', '-L', '--max-time', '120', '-o', '/tmp/z.bin', '-w', '%{http_code}', url],
                       capture_output=True)
    return r.stdout.decode().strip(), open('/tmp/z.bin', 'rb').read()


def api(url):
    r = subprocess.run(['curl', '-sS', '--max-time', '60', url], capture_output=True)
    return json.loads(r.stdout.decode())


build = None
for i in range(40):
    code, ver = get(BASE + 'version.json')
    try:
        build = json.loads(ver).get('build')
    except Exception:
        build = None
    print('poll', i, code, build)
    if build == 'z485':
        break
    time.sleep(15)

try:
    tip = api('https://api.github.com/repos/MTarekM/hematologyacademy/actions/runs?per_page=1')['workflow_runs'][0]
    print('run', tip['id'], tip['status'], tip['conclusion'], tip['head_sha'][:7])
    if tip['status'] == 'completed':
        print('jobs:', [(j['name'], j['conclusion']) for j in api(tip['jobs_url'])['jobs']])
except Exception as e:
    print('api not read:', type(e).__name__)

code, ver = get(BASE + 'version.json')
print('version.json', code, ver.decode().strip())
code, idx = get(BASE + 'index.html')
s = idx.decode('utf-8', 'replace')
print('index.html', code, len(idx), 'sha256', hashlib.sha256(idx).hexdigest())
print('ha-build', re.findall(r'ha-build"\s+content="([^"]+)"', s))
print('step1 tag verbatim:', STEP1_TAG in s, 'count', s.count(STEP1_TAG))
print('s2data tag verbatim:', S2_TAG in s, 'count', s.count(S2_TAG))
print('defer gone from both big files:',
      '<script defer src="./step1-8edc3281.js"' not in s,
      '<script defer src="./s2data-b710f7d2bc2d86b3.js"' not in s)
print('boot call untouched:', 'function go(){whenReady(boot)}' in s)
print('registry and subtopics still defer:',
      '<script defer src="./registry-051014f4.js"></script>' in s,
      '<script defer src="./step1-subtopics-8ad99f21.js"></script>' in s)
code, sw = get(BASE + 'sw.js')
print('sw.js', code, re.findall(r"BUILD = '([^']+)'", sw.decode('utf-8', 'replace')))
code, sc = get(BASE + 'served-counts.json')
print('served-counts.json', code, json.loads(sc)['measured_build'])
