import hashlib, json, os, re, shutil, subprocess

BASE = 'https://mtarekm.github.io/hematologyacademy/'
ROOT = '/downloads/z299'
NEW = '/downloads/entry-183a234fe1297baa-b275edd4.js'
NEW_SHA = '183a234fe1297baa9a066bdf1f39fa18f5b40555ff9cfb8aa8a66d5b1c80b60d'
OLD_NAME = 'entry-40b21eaa9d156373.js'
NEW_NAME = 'entry-183a234fe1297baa.js'


def sha(b):
    return hashlib.sha256(b).hexdigest()


new = open(NEW, 'rb').read()
print('delivered entry', len(new), sha(new))
assert sha(new) == NEW_SHA, 'delivered entry sha does not match'

subprocess.run(['curl', '-sS', '-L', '--max-time', '120', '-o', '/tmp/served-entry.js',
                BASE + 'assets/' + OLD_NAME], capture_output=True)
old = open('/tmp/served-entry.js', 'rb').read()
print('served entry  ', len(old), sha(old))

# independent check of the 34-byte insertion claim
i = 0
while i < min(len(old), len(new)) and old[i] == new[i]:
    i += 1
print('first differing byte at offset', i, 'of', len(old))
ins = len(new) - len(old)
print('length difference', ins, 'bytes')
if i + ins <= len(new) and new[:i] + new[i + ins:] == old:
    print('removing %d bytes at %d reproduces the served entry byte for byte' % (ins, i))
else:
    print('WARNING: removing the difference does not reproduce the served entry')

shutil.copyfile(NEW, os.path.join(ROOT, 'assets', NEW_NAME))
print('wrote assets/%s %d B sha %s' % (NEW_NAME, os.path.getsize(os.path.join(ROOT, 'assets', NEW_NAME)),
                                       sha(open(os.path.join(ROOT, 'assets', NEW_NAME), 'rb').read())))

idx = os.path.join(ROOT, 'index.html')
s = open(idx, encoding='utf-8').read()
print('occurrences of the old entry name in index.html:', s.count(OLD_NAME))
assert s.count(OLD_NAME) == 2, s.count(OLD_NAME)
s = s.replace(OLD_NAME, NEW_NAME)
assert s.count('<meta name="ha-build" content="z488"/>') == 1
s = s.replace('<meta name="ha-build" content="z488"/>', '<meta name="ha-build" content="z489"/>')
open(idx, 'w', encoding='utf-8').write(s)
print('index.html updated:', s.count(NEW_NAME), 'references to the new entry, ha-build z489')

v = json.load(open(os.path.join(ROOT, 'version.json')))
v['build'] = 'z489'
v['entry'] = 'assets/' + NEW_NAME
import datetime
v['at'] = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
open(os.path.join(ROOT, 'version.json'), 'w').write(json.dumps(v, separators=(',', ':')))
print('version.json', json.dumps(v, separators=(',', ':')))

t = open(os.path.join(ROOT, 'sw.js')).read()
assert t.count("const BUILD = 'z488';") == 1
open(os.path.join(ROOT, 'sw.js'), 'w').write(t.replace("const BUILD = 'z488';", "const BUILD = 'z489';"))
print('sw.js BUILD z489')

# the importmap key must not change
m = re.search(r'<script type="importmap">(.*?)</script>', s)
print('importmap now:', m.group(1))
