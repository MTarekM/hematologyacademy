import json, collections, re

d = json.load(open('/downloads/morphology-reports-consolidated-f7246932.json'))
deck = {k: v for k, v in d.items() if k.startswith('morph/')}
print('deck-ish entries', len(deck))
for k in sorted(deck)[:6]:
    v = deck[k]
    print(' ', k, '| app_key=', v['app_key'], '| deck_ordinal=', v['deck_ordinal'], '| ash_image_id=', v['ash_image_id'])
appkeys = [v['app_key'] for v in deck.values()]
print('deck entries with an app_key:', sum(1 for a in appkeys if a))
print('distinct app_keys:', len({a for a in appkeys if a}))
dupes = [a for a, c in collections.Counter(appkeys).items() if a and c > 1]
print('duplicate app_keys:', dupes[:5], len(dupes))
# image-key entries with an app_key
img = {k: v for k, v in d.items() if not k.startswith('morph/')}
print('image-key entries', len(img), 'with app_key:', sum(1 for v in img.values() if v['app_key']))
# compare with the served table's keys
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
print('served z482 table keys', len(served))
new_keys = set()
for k, v in d.items():
    new_keys.add(v['app_key'] or k)
print('proposed new table keys', len(new_keys))
missing = sorted(set(served) - new_keys)
print('served keys that would DISAPPEAR:', len(missing), missing[:10])
extra = sorted(new_keys - set(served))
print('new keys not in the served table:', len(extra), extra[:10])
