"""What id and ak shapes does the ug-items pack actually hold?

Answers the Step 2 CK lane's question from the artefact rather than from memory: the
pack the app decrypts, 4,783 rows.
"""
import gzip
import json
import re
from collections import Counter

pack = json.loads(gzip.decompress(open('/tmp/ug-pack-plain.bin', 'rb').read()))
print('rows', len(pack))

ids = [str(r.get('id') or '') for r in pack]
def fam(i):
    m = re.match(r'([a-z0-9]+-[a-z]+)-', i)
    return m.group(1) if m else (re.match(r'([a-z0-9]+)-', i).group(1) if re.match(r'([a-z0-9]+)-', i) else '?')
print('\nid families:', Counter(fam(i) for i in ids).most_common(12))
print('ids that are not <family>-<number>:', [i for i in ids if not re.search(r'-\d+$', i)][:8])

ren = [r for r in pack if str(r.get('id', '')).startswith('s2ck-ren')]
print('\ns2ck-ren rows in the pack: %d' % len(ren))
for r in ren[:4]:
    print('  %-12s n=%r ak=%r step=%r sec=%r' % (r.get('id'), r.get('n'), r.get('ak'), r.get('step'), r.get('sec')))

print('\nn field shapes:', Counter(type(r.get('n')).__name__ for r in pack).most_common())
ns = [r.get('n') for r in pack if isinstance(r.get('n'), int)]
print('  int n: min %s max %s, distinct %d, sample %s' % (min(ns), max(ns), len(set(ns)), sorted(set(ns))[:5]) if ns else '  no int n')
print('  n as string samples:', [r.get('n') for r in pack if isinstance(r.get('n'), str)][:6])

aks = [str(r.get('ak') or '') for r in pack]
print('\nak shapes:')
print('  empty ak: %d of %d' % (sum(1 for a in aks if not a), len(aks)))
print('  prefixes:', Counter(a[:2] for a in aks if a).most_common(8))
print('  lengths:', Counter(len(a) for a in aks if a).most_common(8))
print('  samples:', [a for a in aks if a][:6])
print('  ak starting nr:', sum(1 for a in aks if a.startswith('nr')), 'of', sum(1 for a in aks if a))
