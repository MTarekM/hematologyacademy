"""What the SERVED Step 1 chunk actually says about exclude_from_cut, and about 4138."""
import json
import re
from collections import Counter

raw = open('/tmp/s1.js', encoding='utf-8', errors='surrogateescape').read()
items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
print('served Step 1 items %d' % len(items))

fields = Counter()
for x in items:
    for k in x:
        fields[k] += 1
print('\nfields present across items (field -> rows carrying it):')
for k, v in fields.most_common(30):
    print('  %-22s %d' % (k, v))

flag = [k for k in fields if 'excl' in k.lower() or 'cut' in k.lower()]
print('\nexclusion-ish fields: %s' % flag)
for k in flag:
    vals = Counter(str(x.get(k)) for x in items if k in x)
    print('  %s values: %s' % (k, vals.most_common(5)))

ids = [str(x.get('id') or '') for x in items]
print('\nid 4138-ish present:', [i for i in ids if '4138' in i][:5])
print('endo/gi-ish ids sample:', [i for i in ids if re.match(r's1-(endo|gi)', i)][:5])
print('total s1-endo*: %d, s1-gi*: %d' % (sum(1 for i in ids if i.startswith('s1-endo')),
                                          sum(1 for i in ids if i.startswith('s1-gi'))))
