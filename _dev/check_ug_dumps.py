import collections, json

for f in ('/downloads/c-ug-items-dump-2026-12-12.json',
          '/downloads/ug-items-served-z385-4783-2026-12-12.json',
          '/downloads/served-ug-ids-2026-12-11-pre-push.json'):
    try:
        d = json.load(open(f))
    except Exception as e:
        print(f, 'unreadable', type(e).__name__)
        continue
    rows = d if isinstance(d, list) else (d.get('rows') or d.get('items') or d.get('data') or [])
    print('---', f)
    print('   type', type(d).__name__, 'rows', len(rows) if isinstance(rows, list) else '?')
    if isinstance(rows, list) and rows and isinstance(rows[0], dict):
        print('   fields', list(rows[0].keys())[:14])
        print('   step counts', dict(collections.Counter(str(r.get('step')) for r in rows)))
        s3 = [r for r in rows if str(r.get('step')) == '3']
        print('   step3 rows', len(s3), 'sample id', s3[0].get('id') if s3 else None)
