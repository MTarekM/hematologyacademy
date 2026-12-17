#!/usr/bin/env python3
"""Prove z486 from the live site: both data tags defer, no async and no onload, label z486 everywhere."""
import hashlib, json, re, subprocess, time

BASE = 'https://mtarekm.github.io/hematologyacademy/'


def get(url):
    r = subprocess.run(['curl', '-sS', '-L', '--max-time', '120', '-o', '/tmp/z.bin', '-w', '%{http_code}', url],
                       capture_output=True)
    return r.stdout.decode().strip(), open('/tmp/z.bin', 'rb').read()


build = None
for i in range(30):
    code, ver = get(BASE + 'version.json')
    try:
        build = json.loads(ver).get('build')
    except Exception:
        build = None
    print('poll', i, code, build)
    if build == 'z486':
        break
    time.sleep(15)

code, ver = get(BASE + 'version.json')
print('version.json', code, ver.decode().strip())
code, idx = get(BASE + 'index.html')
s = idx.decode('utf-8', 'replace')
print('index.html', code, len(idx), 'sha256', hashlib.sha256(idx).hexdigest())
print('ha-build', re.findall(r'ha-build"\s+content="([^"]+)"', s))
print('step1 defer tag present:', s.count('<script defer src="./step1-8edc3281.js"></script>'))
print('s2data defer tag present:', s.count('<script defer src="./s2data-b710f7d2bc2d86b3.js"></script>'))
print('any async data tag:', len(re.findall(r'<script async src="\./(?:step1|s2data)-', s)))
print('any onload attribute:', s.count('onload='))
print('any poolCache reset left:', s.count('__poolCache=null'))
print('boot call present:', 'function go(){whenReady(boot)}' in s)
code, sw = get(BASE + 'sw.js')
print('sw.js', code, re.findall(r"BUILD = '([^']+)'", sw.decode('utf-8', 'replace')))
code, sc = get(BASE + 'served-counts.json')
print('served-counts.json', code, json.loads(sc)['measured_build'])
