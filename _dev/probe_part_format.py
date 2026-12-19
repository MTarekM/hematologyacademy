import base64, gzip, json, subprocess, sys, zlib

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open('/tmp/served-meta.json'))
parts = meta['files']


def fetch(name):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '100', '-o', '/tmp/p1.bin', BASE + name], capture_output=True)
    return open('/tmp/p1.bin', 'rb').read()


def decode(p):
    raw = fetch(p['n'])
    plain = AESGCM(KEY).decrypt(base64.b64decode(p['iv']), raw, None)
    head = plain[:4]
    for name, fn in (('gzip', gzip.decompress), ('zlib', zlib.decompress), ('raw-json', lambda b: b)):
        try:
            out = fn(plain)
            d = json.loads(out)
            n = len(d) if hasattr(d, '__len__') else 1
            return 'ok', name, n, len(plain)
        except Exception:
            continue
    return 'fail', repr(head), None, len(plain)


for p in [x for x in parts if x['k'] in ('L0', 'L3', 'x')][:3]:
    st, fmt, n, plen = decode(p)
    print('%-6s %-22s %9d B  -> %s via %s, entries %s, plaintext %d B' % (p['k'], p['n'], p['sz'], st, fmt, n, plen))
