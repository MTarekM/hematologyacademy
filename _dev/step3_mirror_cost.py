import base64, gzip, hashlib, json, os, subprocess
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


def fetch(n):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '120', '-o', '/tmp/s3.bin', BASE + n], capture_output=True)
    return open('/tmp/s3.bin', 'rb').read()


meta = json.loads(fetch('meta.json'))
part = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
rows = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(part['iv']), fetch(part['n']), None)))
s3 = [r for r in rows if str(r.get('step')) == '3']
body = json.dumps(s3, separators=(',', ':'), ensure_ascii=False)
js = 'window.__S3DATA=' + body + ';\n'
print('step3 rows', len(s3))
print('mirror as JS bytes', len(js.encode()), 'sha256', hashlib.sha256(js.encode()).hexdigest()[:16])
print('options total', sum(len(r.get('options') or []) for r in s3))
print('chapters', len({r.get('chapter') for r in s3}), 'sample', sorted({r.get('chapter') for r in s3})[:6])
print('ids unique', len({r['id'] for r in s3}))
# would the existing length-cue check even have something to say?
import re
long_side = 0
for r in s3:
    o = r.get('options') or []
    if not isinstance(o, list) or len(o) < 2:
        continue
    try:
        a = int(r.get('answer'))
    except Exception:
        continue
    if not (0 <= a < len(o)):
        continue
    key = len(str(o[a]))
    others = [len(str(x)) for i, x in enumerate(o) if i != a]
    if others and key - max(others) >= 11:
        long_side += 1
print('step3 rows with a long-side length cue at an 11-char margin', long_side)
