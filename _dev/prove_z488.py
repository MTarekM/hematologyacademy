import hashlib, json, re, subprocess, time

BASE = 'https://mtarekm.github.io/hematologyacademy/'
AFTER = 'ed4364790f61a55ac863d777241d5c2c65bdd5a1886e829e02de7b5f9e1a38ae'


def get(url):
    r = subprocess.run(['curl', '-sS', '-L', '--max-time', '120', '-o', '/tmp/z.bin', '-w', '%{http_code}', url],
                       capture_output=True)
    return r.stdout.decode().strip(), open('/tmp/z.bin', 'rb').read()


build = None
for i in range(30):
    try:
        build = json.loads(get(BASE + 'version.json')[1]).get('build')
    except Exception:
        build = None
    print('poll', i, build)
    if build == 'z488':
        break
    time.sleep(12)

code, ver = get(BASE + 'version.json')
print('version.json', code, ver.decode().strip())
code, idx = get(BASE + 'index.html')
s = idx.decode('utf-8', 'replace')
print('index.html', code, len(idx), 'sha256', hashlib.sha256(idx).hexdigest())
print('  after-sha match:', hashlib.sha256(idx).hexdigest() == AFTER)
print('  ha-build', re.findall(r'ha-build"\s+content="([^"]+)"', s))
print('  has haDiag:', s.count('function haDiag('), 'repairCache:', s.count('function repairCache('), 'repairRecord:', s.count('function repairRecord('))
print('  four defer tags:', s.count('<script defer src='))
print('  any async data tag:', len(re.findall(r'<script async src="\./(?:step1|s2data)-', s)))
code, sw = get(BASE + 'sw.js')
print('sw.js', code, re.findall(r"BUILD = '([^']+)'", sw.decode('utf-8', 'replace')))
code, sc = get(BASE + 'served-counts.json')
print('served-counts.json', code, json.loads(sc)['measured_build'])
