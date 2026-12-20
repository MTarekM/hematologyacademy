import datetime, json, re

s = open('/downloads/z299/index.html', encoding='utf-8').read()
assert s.count('step1-8edc3281.js') == 1, s.count('step1-8edc3281.js')
s = s.replace('step1-8edc3281.js', 'step1-4a77068bb4bda573.js')
assert s.count('<meta name="ha-build" content="z489"/>') == 1
s = s.replace('<meta name="ha-build" content="z489"/>', '<meta name="ha-build" content="z490"/>')
open('/downloads/z299/index.html', 'w', encoding='utf-8').write(s)

v = json.load(open('/downloads/z299/version.json'))
v['build'] = 'z490'
v['at'] = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
open('/downloads/z299/version.json', 'w').write(json.dumps(v, separators=(',', ':')))

t = open('/downloads/z299/sw.js').read()
assert t.count("const BUILD = 'z489';") == 1
open('/downloads/z299/sw.js', 'w').write(t.replace("const BUILD = 'z489';", "const BUILD = 'z490';"))

print('step1 refs:', re.findall(r'src="\./(step1-[0-9a-f]+\.js)"', s))
print('version.json', open('/downloads/z299/version.json').read())
print('sw.js BUILD line:', re.findall(r"const BUILD = '[^']+';", open('/downloads/z299/sw.js').read()))
