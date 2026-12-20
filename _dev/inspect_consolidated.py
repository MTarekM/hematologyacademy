import json, collections, re, sys

d = json.load(open('/downloads/morphology-reports-consolidated-f7246932.json'))
print('entries', len(d))
k0 = sorted(d)[0]
print('sample key', k0)
print(json.dumps(d[k0], indent=1)[:1500])
pref = collections.Counter(k.split(':')[0] for k in d)
print('key prefixes', dict(pref))
fields = collections.Counter()
for v in d.values():
    if isinstance(v, dict):
        fields.update(v.keys())
print('field names', dict(fields))
# how many carry an image key
pat = re.compile(r'^(ash|bca|bly|bmy):')
img = [k for k in d if pat.match(k)]
print('keys that start with an image prefix:', len(img))
# look for an image locator inside the values
locs = collections.Counter()
for v in d.values():
    if isinstance(v, dict):
        for kk, vv in v.items():
            if isinstance(vv, str) and pat.match(vv.strip()):
                locs[kk] += 1
print('fields whose value is an image key:', dict(locs))
