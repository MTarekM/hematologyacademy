import re

s = open('/downloads/z299/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()
for pat in [r'\bio\s*=\s*\[', r'\bio=\[', r'\["data/imgsbaAsh1"\]']:
    for m in re.finditer(pat, s):
        print(pat, 'at', m.start(), repr(s[m.start():m.start() + 120]))
        break
i = s.find('__poolExtraRaw=')
print('\npoolExtraRaw def context:', s[i:i + 200].replace('\n', ' '))
# find where io is defined
m = re.search(r'[,;]\s*io\s*=\s*', s)
print('\nio definition at', m.start() if m else None)
if m:
    print(s[m.start():m.start() + 300].replace('\n', ' '))
