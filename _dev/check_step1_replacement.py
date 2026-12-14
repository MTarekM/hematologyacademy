import base64, collections, gzip, json, subprocess
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


def fetch(n):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '100', '-o', '/tmp/x.bin', BASE + n], capture_output=True)
    return open('/tmp/x.bin', 'rb').read()


def js(b):
    t = b.decode('utf-8')
    return json.loads(t[t.index('['):t.rindex(']') + 1])


old = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode('w/TNN9cMsysp71iw'),
                                                     open('/downloads/z299/a99fa003604990b9.bin', 'rb').read(), None)))
old1 = {str(r['id']): r for r in old if str(r.get('step')) == '1'}
s1 = {str(r['id']): r for r in js(fetch('step1-8edc3281.js'))}
print('pack step values for the 23 old step1 rows:', dict(collections.Counter(str(r.get('step')) for r in old if str(r.get('id')) in old1)))
print('plaintext step values for the same ids:', dict(collections.Counter(str(s1[i].get('step')) for i in old1)))
for i in list(old1)[:6]:
    print('  ', i, 'pack step', repr(old1[i].get('step')), '-> plaintext step', repr(s1[i].get('step')))
