import base64, gzip, json, subprocess
from concurrent.futures import ThreadPoolExecutor

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open('/tmp/served-meta.json'))
parts = meta['files']
print('parts in served meta.json', len(parts))


def head(p):
    r = subprocess.run(['curl', '-sS', '-I', '-L', '--max-time', '40', '-o', '/dev/null', '-w', '%{http_code} %{size_download}',
                        BASE + p['n']], capture_output=True)
    return p['n'], r.stdout.decode().strip()


with ThreadPoolExecutor(max_workers=12) as ex:
    res = list(ex.map(head, parts))
missing = [n for n, c in res if not c.startswith('200')]
print('parts not returning 200:', len(missing), missing[:10])

big = sorted(parts, key=lambda p: -p['sz'])[:3]
for p in big:
    subprocess.run(['curl', '-sS', '-L', '--max-time', '110', '-o', '/tmp/bp.bin', BASE + p['n']], capture_output=True)
    raw = open('/tmp/bp.bin', 'rb').read()
    try:
        d = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), raw, None)))
        n = len(d) if isinstance(d, list) else len(d)
        print('  %-22s %-10s %9d B -> decrypt+parse ok, %d top-level entries' % (p['k'], p['n'], len(raw), n))
    except Exception as e:
        print('  %-22s %-10s %9d B -> FAILED %s' % (p['k'], p['n'], len(raw), type(e).__name__))
