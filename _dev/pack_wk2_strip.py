import json, base64, gzip, hashlib, os, subprocess
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
CHUNK = 4194304

out = subprocess.run(['node', '-e', """
const fs=require('fs'),zlib=require('zlib');
const plain=fs.readFileSync('/tmp/wk2_stripped.json');
const gz=zlib.gzipSync(plain,{level:9});
fs.writeFileSync('/tmp/wk2_stripped.gz', gz);
console.log(gz.length);
"""], capture_output=True, text=True)
assert out.returncode == 0, out.stderr
gz = open('/tmp/wk2_stripped.gz', 'rb').read()
print('gzip bytes', len(gz), 'parts needed', -(-len(gz) // CHUNK))

m = json.load(open(ROOT + '/meta.json'))
sidx = [i for i, f in enumerate(m['files']) if f['k'] == 's']
assert len(sidx) == 3, sidx
chunks = [gz[i:i + CHUNK] for i in range(0, len(gz), CHUNK)]
print('chunks', [len(c) for c in chunks])
assert len(chunks) == 3, 'part count would change; stop'

newentries = []
for i, c in zip(sidx, chunks):
    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, c, None)
    name = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
    open(os.path.join(ROOT, name), 'wb').write(ct)
    e = {'n': name, 'iv': base64.b64encode(iv).decode(), 'k': 's', 'sz': len(ct), 'h': hashlib.sha256(ct).hexdigest()}
    newentries.append((i, e))
    print(' part', i, name, len(ct))

for i, e in newentries:
    m['files'][i] = e
json.dump(m, open(ROOT + '/meta.json', 'w'), separators=(',', ':'))

# round-trip from the written files, exactly as the app would reassemble
plains = []
for i, e in newentries:
    ct = open(os.path.join(ROOT, e['n']), 'rb').read()
    assert hashlib.sha256(ct).hexdigest() == e['h']
    plains.append(AESGCM(KEY).decrypt(base64.b64decode(e['iv']), ct, None))
rt = json.loads(gzip.decompress(b''.join(plains)))
rows = rt['data/wk2']['wk2hb']
pat_ok = sum(1 for r in rows if isinstance(r.get('rationale'), str) and r['rationale'].startswith('Answer key'))
print('round-trip rows', len(rows), 'still prefixed', pat_ok, 'entries', len(rt))
assert pat_ok == 0 and len(rt) == 262
print('OK')
