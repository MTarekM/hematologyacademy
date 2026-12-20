import hashlib, json, re, subprocess, time

BASE = 'https://mtarekm.github.io/hematologyacademy/'
NEW = 'entry-183a234fe1297baa.js'
NEW_SHA = '183a234fe1297baa9a066bdf1f39fa18f5b40555ff9cfb8aa8a66d5b1c80b60d'


def get(url):
    r = subprocess.run(['curl', '-sS', '-L', '--max-time', '120', '-o', '/tmp/e.bin', '-w', '%{http_code}', url],
                       capture_output=True)
    return r.stdout.decode().strip(), open('/tmp/e.bin', 'rb').read()


build = None
for i in range(30):
    try:
        build = json.loads(get(BASE + 'version.json')[1]).get('build')
    except Exception:
        build = None
    print('poll', i, build)
    if build == 'z489':
        break
    time.sleep(12)

code, ver = get(BASE + 'version.json')
v = json.loads(ver)
print('version.json', code, json.dumps(v))
code, idx = get(BASE + 'index.html')
s = idx.decode('utf-8', 'replace')
print('index.html', code, len(idx), 'sha256', hashlib.sha256(idx).hexdigest())
print('  ha-build', re.findall(r'ha-build"\s+content="([^"]+)"', s))
print('  ha-entry', re.findall(r'ha-entry"\s+content="([^"]+)"', s))
print('  importmap', re.findall(r'<script type="importmap">(.*?)</script>', s))
print('  new entry name count in index.html:', s.count(NEW), '| old name count:', s.count('entry-40b21eaa9d156373.js'))
code, ent = get(BASE + 'assets/' + NEW)
print('entry', code, len(ent), 'sha256', hashlib.sha256(ent).hexdigest(), '| matches:', hashlib.sha256(ent).hexdigest() == NEW_SHA)
code, sw = get(BASE + 'sw.js')
print('sw.js', code, re.findall(r"BUILD = '([^']+)'", sw.decode('utf-8', 'replace')))
code, old = get(BASE + 'assets/entry-40b21eaa9d156373.js')
print('old entry still served:', code, len(old))
