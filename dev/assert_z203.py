import hashlib, json, sys
sys.path.insert(0, '/tmp/w164/dev')
import strip_served as S

NEW = sys.argv[1] if len(sys.argv) > 1 else '/tmp/w164/step1-147d1310.js'
LIVE = '/tmp/strip/live-step1-c32b91f0.js'
KEYS = ['status', 'writer_chapter', 'review_kind', 'verdict_file', 'verdict_file_id', 'reviewer', 'qn']

raw = open(NEW, 'rb').read()
print('new step1   ', NEW, len(raw), 'md5', hashlib.md5(raw).hexdigest())
_, items, _ = S.load(NEW)
print('items       ', len(items))

lraw = open(LIVE, 'rb').read()
_, litems, _ = S.load(LIVE)
lids = [x['id'] for x in litems]
nids = [x['id'] for x in items]
print('live items  ', len(litems), 'md5', hashlib.md5(lraw).hexdigest())
print('ids equal and in the same order:', nids == lids, '| new', len(nids), 'live', len(lids))
if nids != lids:
    print('first difference at', next(i for i, (a, b) in enumerate(zip(nids, lids)) if a != b))
h = lambda ids: hashlib.md5('\n'.join(ids).encode()).hexdigest()[:16]
print('order-hash  new', h(nids), '| live', h(lids))

def ne(v):
    return bool(str(v or '').strip())

with_d = [x['id'] for x in items if ne(x.get('distractors'))]
with_n = [x['id'] for x in items if isinstance(x.get('option_notes'), list) and len(x['option_notes']) == 5]
n5 = [x['id'] for x in items if isinstance(x.get('option_notes'), list)]
both_empty = [x['id'] for x in items if not ne(x.get('distractors')) and not (isinstance(x.get('option_notes'), list) and len(x['option_notes']) == 5)]
print('non-empty distractors      ', len(with_d))
print('option_notes of exactly 5  ', len(with_n))
print('option_notes is a list     ', len(n5), '(lengths:', sorted({len(x['option_notes']) for x in items if isinstance(x.get('option_notes'), list)}), ')')
print('distractors-only           ', len([i for i in with_d if i not in set(with_n)]))
print('option_notes-only          ', len([i for i in with_n if i not in set(with_d)]))
print('both empty                 ', len(both_empty))
print('distractors set == notes set', set(with_d) == set(with_n))

leak = {k: sum(1 for x in items if k in x) for k in KEYS}
print('internal keys still present', leak, '| total', sum(leak.values()))
print('c1203', any(x['id'] == 's1-imm-c1203' for x in items), 'c1204', any(x['id'] == 's1-imm-c1204' for x in items))
for f in ['fact_source', 'evidence']:
    print(f, sum(1 for x in items if f in x))
print('quoted fragment in source', sum(1 for x in items if isinstance(x.get('source'), str) and ('"' in x['source'] or chr(8220) in x['source'])))
