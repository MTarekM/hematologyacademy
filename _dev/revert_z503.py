import json
OLD = {'n': '1145443b0474ad36.bin', 'iv': 'zLjtnyfYxXyKa/FF', 'sz': 1641490,
       'h': '1145443b0474ad366bbd6c796f52b11520a0631ade88c9a89b44baa546cc3ac9'}
meta = json.load(open('meta.json'))
for x in meta['files']:
    if x['k'] == 'c:mrcp-items':
        x.update(OLD)
        print('reverted entry', json.dumps(x))
json.dump(meta, open('meta.json', 'w'), separators=(',', ':'))

t = open('index.html', encoding='utf-8').read()
assert t.count('content="z503"') == 1
open('index.html', 'w', encoding='utf-8').write(t.replace('content="z503"', 'content="z504"'))

v = json.load(open('version.json'))
v['build'] = 'z504'
json.dump(v, open('version.json', 'w'), separators=(',', ':'))

s = open('sw.js', encoding='utf-8').read()
assert s.count("const BUILD = 'z503';") == 1
open('sw.js', 'w', encoding='utf-8').write(s.replace("const BUILD = 'z503';", "const BUILD = 'z504';"))
print(open('version.json').read())
