import re

s = open('/downloads/z299/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()
for pat in [r'\bPg\b', r'\bBg\b']:
    idx = [m.start() for m in re.finditer(pat, s)]
    print(pat, len(idx), idx[:10])
i = s.find('Pg.forEach')
print('\nPg.forEach at', i)
if i > 0:
    print(s[i:i + 800].replace('\n', ' '))
i = s.find('Pg.map')
print('\nPg.map at', i)
if i > 0:
    print(s[i:i + 800].replace('\n', ' '))
