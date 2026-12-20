import gzip
import json
import re
from collections import Counter

pack = json.loads(gzip.decompress(open('/tmp/ug-pack-plain.bin', 'rb').read()))
aks = [str(r.get('ak') or '') for r in pack]

def fam(a):
    if re.fullmatch(r'q[a-z0-9]{6,15}', a):
        return 'q + lowercase alnum, 7-16'
    if re.fullmatch(r'aqS3-[A-Za-z0-9-]+', a):
        return 'aqS3-<id>'
    if re.fullmatch(r'aq[A-Za-z0-9-]+', a):
        return 'aq + other'
    return 'other: %r' % a[:20]

c = Counter(fam(a) for a in aks)
for k, v in c.most_common():
    print('%-28s %d' % (k, v))
print('\ndistinct ak %d of %d rows' % (len(set(aks)), len(aks)))
print('step values:', Counter(r.get('step') for r in pack).most_common())
print('\nsample per family:')
seen = set()
for r in pack:
    f = fam(str(r.get('ak') or ''))
    if f not in seen:
        seen.add(f)
        print('  %-28s id %-12s ak %r step %r' % (f, r.get('id'), r.get('ak'), r.get('step')))
