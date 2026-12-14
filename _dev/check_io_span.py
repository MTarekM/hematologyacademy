import re, json

s = open('/downloads/z299/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()
m = re.search(r',io=\[', s)
start = s.index('[', m.start())
depth = 0
for j in range(start, len(s)):
    if s[j] == '[':
        depth += 1
    elif s[j] == ']':
        depth -= 1
        if depth == 0:
            break
seg = s[start:j + 1]
print('io span length', len(seg))
print('occurrences of {id:', seg.count('{id:'))
print('occurrences of id:"', seg.count('id:"'))
print('occurrences of id:\\d', len(re.findall(r'id:\d', seg)))
ids = re.findall(r'id:"([^"]+)"', seg)
print('quoted ids', len(ids), 'distinct', len(set(ids)))
print('sample ids', ids[:5], ids[-3:])
open('/tmp/io_span.txt', 'w').write(seg)
