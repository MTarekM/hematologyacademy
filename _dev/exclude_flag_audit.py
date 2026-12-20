"""Which rows do the bank files mark exclude_from_cut, and are they still served?"""
import json
import glob
from collections import Counter

raw = open('/tmp/s1.js', encoding='utf-8', errors='surrogateescape').read()
served = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
served_ids = {str(x.get('id') or '') for x in served}
served_flag = {str(x.get('id')): x.get('exclude_from_cut') for x in served if 'exclude_from_cut' in x}

files = ['/downloads/gated-payload-manifest-2026-12-12-ef2b3ba9.json',
         '/downloads/step1-bank-of-record-2026-12-12.json',
         '/downloads/step1-merged-bank-2026-12-11.json',
         '/downloads/served-bank-swept-2026-12-11.json',
         '/downloads/swept_bank_v7_548c2030.json']

for path in files:
    try:
        d = json.load(open(path, encoding='utf-8'))
    except Exception as e:
        print('%s unreadable: %s' % (path, e))
        continue
    rows = d['rows'] if isinstance(d, dict) and 'rows' in d else (d if isinstance(d, list) else [])
    if not rows and isinstance(d, dict):
        for v in d.values():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                rows = v
                break
    flagged = [r for r in rows if isinstance(r, dict) and r.get('exclude_from_cut')]
    print('\n%s: %d rows, %d flagged exclude_from_cut' % (path.split('/')[-1], len(rows), len(flagged)))
    if flagged:
        ids = [str(r.get('id')) for r in flagged]
        print('  flagged ids: %s' % ids[:16])
        still = [i for i in ids if i in served_ids]
        print('  still in the served chunk: %d of %d %s' % (len(still), len(ids), still[:10]))
        print('  carrying the flag in the served chunk: %s'
              % [i for i in ids if served_flag.get(i) is True])
print('\nserved rows carrying the field at all: %s' % served_flag)
