import json
t = open('/downloads/z299/index.html', encoding='utf-8').read()
assert t.count('content="z506"') == 1
open('/downloads/z299/index.html', 'w', encoding='utf-8').write(t.replace('content="z506"', 'content="z507"'))
v = json.load(open('/downloads/z299/version.json'))
assert 'at' not in v
v['build'] = 'z507'
json.dump(v, open('/downloads/z299/version.json', 'w'), separators=(',', ':'))
s = open('/downloads/z299/sw.js', encoding='utf-8').read()
assert s.count("const BUILD = 'z506';") == 1
open('/downloads/z299/sw.js', 'w', encoding='utf-8').write(s.replace("const BUILD = 'z506';", "const BUILD = 'z507';"))
print(open('/downloads/z299/version.json').read())
