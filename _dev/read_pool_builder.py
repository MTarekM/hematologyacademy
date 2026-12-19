import re, sys

p = '/downloads/z299/assets/app-8aa95b89ffcb5f1b.js'
s = open(p, encoding='utf-8', errors='replace').read()
i = s.find('window.__poolExtraRaw')
print('poolExtraRaw at', i)
seg = s[i:i + 9000]
# print the five builder blocks with their card object literals
for m in re.finditer(r'(gr|hl|ml|oo|lo)\.forEach\(', s):
    start = m.start()
    print('\n===== %s at %d' % (m.group(1), start))
    print(s[start:start + 900].replace('\n', ' ')[:900])
