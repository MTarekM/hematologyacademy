import collections, json

r = json.load(open('/tmp/part-sweep.json'))
print('parts', len(r), 'bytes', sum(x['fetched'] for x in r))
eof = [x for x in r if 'gzip-partial' in x['status']]
print('gzip EOFError parts:', len(eof))
for x in eof:
    print('   %-14s %-24s sz %9d h %s plain %d bytes_out %s' % (x['k'], x['n'], x['sz'], x['h'], x.get('plain', 0), x.get('bytes_out')))
print()
byfam = collections.defaultdict(collections.Counter)
for x in r:
    fam = x['k'] if not x['k'].startswith('dl:') else 'dl:*'
    st = ('json' if x['status'] == 'ok json' else
          'gzip-eof' if 'gzip-partial' in x['status'] else
          'binary' if x['status'].startswith('decrypt ok') else 'FAIL')
    byfam[fam][st] += 1
for fam in sorted(byfam):
    print('  %-16s %s' % (fam, dict(byfam[fam])))
