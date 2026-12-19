import collections, json

r = json.load(open('/tmp/part-sweep.json'))
c = collections.Counter(x['status'] for x in r)
print('parts', len(r))
for k, v in c.most_common():
    print('  %-44s %d' % (k, v))
print('total bytes fetched', sum(x['fetched'] for x in r))
jsonb = [x for x in r if x['status'] == 'ok json']
print('json parts', len(jsonb), 'entries total', sum(x.get('entries', 0) for x in jsonb))
binary = [x['k'] for x in r if x['status'].startswith('decrypt ok, not gzip')]
print('binary families:', sorted(set(binary)))
