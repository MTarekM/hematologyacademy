import base64, gzip, json, re, subprocess

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())

hits = subprocess.run(['bash', '-lc', "grep -rl 'c2a704a0' /downloads/z299 --include='*.js' --include='*.json' --include='*.html' 2>/dev/null | head -5"],
                      capture_output=True, text=True)
print('files in the tree containing c2a704a0:', hits.stdout.strip() or '(none)')

m = json.load(open('/tmp/served-meta.json'))
p = [x for x in m['files'] if x['k'] == 'x'][0]
subprocess.run(['curl', '-sS', '-L', '--max-time', '100', '-o', '/tmp/xp.bin', BASE + p['n']], capture_output=True)
raw = open('/tmp/xp.bin', 'rb').read()
d = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), raw, None)))
print('x part type', type(d).__name__, 'keys' , list(d)[:8] if isinstance(d, dict) else '')
s = json.dumps(d)
print('x part contains c2a704a0:', 'c2a704a0' in s)
for mm in re.finditer(r'c2a704a0[0-9a-f\-]*', s):
    print('  found', mm.group(0), '| context:', s[max(0, mm.start() - 90):mm.start() + 70].replace('\n', ' '))
    break
