"""Build the reporter's bank-match index: one fingerprint per report-bank image that is on disk.
Run from the repo root: python3 -I _dev/morph-match/build_index.py assets/morph-reports-<hash>.js
Writes morph-match-<sha16>.json at the root and prints its name. Fingerprint = 256-bit gradient hash
(17x16 box grid of grey) + 4x4 mean colour grid, both taken after trimming flat page borders.
The same steps run in report.html (fingerprint()) on the shrunk upload."""
import sys, os, json, subprocess, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fingerprint import sig, trim
from PIL import Image
mod = sys.argv[1]
keys = json.loads(subprocess.check_output(['node', '--input-type=module', '-e',
    'const m=await import(process.argv[1]);const d=Object.values(m).find(v=>v&&typeof v==="object");'
    'process.stdout.write(JSON.stringify(Object.keys(d)))', os.path.abspath(mod)]))
rows = []
for k in keys:
    p = k.split(':')
    if p[0] in ('bca', 'bly', 'bmy') and os.path.exists('atlas/' + p[1]):
        b, c = sig(trim(Image.open('atlas/' + p[1])))
        rows.append([k, bytes(b).hex(), bytes(int(min(255, max(0, v))) for v in c).hex()])
out = json.dumps({'v': 1, 'reports': os.path.basename(mod), 'n': len(rows), 'rows': rows}, separators=(',', ':'))
name = 'morph-match-%s.json' % hashlib.sha256(out.encode()).hexdigest()[:16]
open(name, 'w').write(out)
print(name, len(rows), len(out))
