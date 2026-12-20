import csv, json, re, collections

rows = list(csv.DictReader(open('/downloads/atlas-rows-z475.csv')))
cons = json.load(open('/downloads/morphology-reports-consolidated-f7246932.json'))
by_coll = collections.defaultdict(set)
for r in rows:
    by_coll[r['collection']].add((r['plate'], r['row_key']))
mapping = {'bca': 'Blood Cells Atlas', 'bly': 'Bain lymphoid', 'bmy': 'Bain myeloid'}
total_unmatched = 0
for pre, coll in mapping.items():
    keys = [k for k in cons if k.startswith(pre + ':')]
    pairs = [k.split(':', 1)[1].rsplit(':', 1) for k in keys]
    ok = [p for p in pairs if tuple(p) in by_coll[coll]]
    bad = [p for p in pairs if tuple(p) not in by_coll[coll]]
    total_unmatched += len(bad)
    print('%-4s %4d keys | matched (plate,row_key) to %s: %4d | unmatched: %3d %s'
          % (pre, len(keys), coll, len(ok), len(bad), bad[:3]))
print('unmatched total:', total_unmatched)
print('atlas rows with no report key:', {
    c: len(by_coll[c]) - len([1 for k in cons if k.startswith({'Blood Cells Atlas': 'bca', 'Bain lymphoid': 'bly', 'Bain myeloid': 'bmy'}[c] + ':')])
    for c in mapping.values()})
