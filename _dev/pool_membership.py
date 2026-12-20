import csv, json, re, collections

rows = list(csv.DictReader(open('/downloads/atlas-rows-z475.csv')))
for coll in ('Clinical Hematology Atlas', 'Blood Cells Atlas', 'Bain lymphoid', 'Bain myeloid'):
    sample = [r for r in rows if r['collection'] == coll][:2]
    print(coll, '->', [(r['row_key'], r['plate'], r['page']) for r in sample])

text = open('/tmp/c3.js', encoding='utf-8', errors='replace').read()
i = text.index('var haMorphReports=')
start = text.index('{', i)
depth = 0
for j in range(start, len(text)):
    if text[j] == '{':
        depth += 1
    elif text[j] == '}':
        depth -= 1
        if depth == 0:
            break
served = json.loads(text[start:j + 1])
cons = json.load(open('/downloads/morphology-reports-consolidated-f7246932.json'))

served_pref = {k for k in served if re.match(r'^(bca|bly|bmy|ash):', k)}
cons_pref = {k for k in cons if re.match(r'^(bca|bly|bmy|ash):', k)}
print('\nserved prefixed keys', len(served_pref), '| consolidated prefixed', len(cons_pref))
print('served prefixed keys NOT in the consolidated:', len(served_pref - cons_pref), sorted(served_pref - cons_pref)[:5])

# pool membership: the pool builds rk as bca:${o.plate}:${o.n}; the extract recorded row_key, plate, page
pool = collections.defaultdict(set)
for r in rows:
    pool[r['collection']].add(r['row_key'])
    pool[r['collection']].add('%s:%s' % (r['plate'], r['page']))
mapping = {'bca': 'Blood Cells Atlas', 'bly': 'Bain lymphoid', 'bmy': 'Bain myeloid'}
for pre, coll in mapping.items():
    keys = [k for k in cons if k.startswith(pre + ':')]
    hit = [k for k in keys if k in pool[coll] or k.split(':', 1)[1] in pool[coll]]
    print('%-4s consolidated %4d keys | matched to %s rows: %4d | unmatched: %4d %s'
          % (pre, len(keys), coll, len(hit), len(keys) - len(hit), [k for k in keys if k not in hit][:3]))
