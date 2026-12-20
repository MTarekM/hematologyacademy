import csv, collections, json, re

rows = list(csv.DictReader(open('/downloads/atlas-rows-z475.csv')))
print('rows', len(rows))
print('columns', list(rows[0].keys()))
for col in rows[0].keys():
    vals = collections.Counter(r[col] for r in rows)
    if 1 < len(vals) <= 8:
        print('  %-10s %s' % (col, dict(vals)))
a6 = [r for r in rows if re.fullmatch(r'a6\d+', (r.get('plate') or ''))]
print('rows whose plate is a6<digits>:', len(a6))
if a6:
    print('  sample', a6[0])
